"""Small compatible chat protocol with a fail-closed owner-authorized provider access."""
import asyncio
from dataclasses import dataclass
import json
import os
import re
import uuid
from datetime import datetime,timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class Reply:
    content: str = ''
    tool_calls: tuple = ()
    input_tokens: int = 0
    output_tokens: int = 0

    def __post_init__(self):
        if any(type(x) is not int or x < 0 for x in (self.input_tokens,self.output_tokens)):
            raise ValueError('invalid token usage')


@dataclass(frozen=True)
class ClientConfig:
    base_url: str
    model: str
    key_env_name: str
    allow_loopback_test: bool = False
    dry_run: bool = False
    confirm_spend: bool = False

    def __post_init__(self):
        u=urlsplit(self.base_url)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError('invalid base URL')
        if not self.model or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',self.key_env_name):
            raise ValueError('model and key variable NAME required')


def read_key(name):
    """Call-time only. Provider lock must be checked before invoking this helper."""
    value=os.environ.get(name)
    if not value:raise RuntimeError('configured credential is unavailable')
    return value


class MockClient:
    def __init__(self,replies):
        self.replies=iter(replies)
        self.calls=0

    async def complete(self,messages,tools,*,max_completion_tokens):
        try:result=next(self.replies)
        except StopIteration:raise RuntimeError('mock replies exhausted') from None
        self.calls+=1
        return result


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise RuntimeError('redirect refused')


class ProviderError(RuntimeError):
    def __init__(self,status,detail):
        self.status=status
        self.detail=detail
        super().__init__('provider HTTP '+str(status)+': '+json.dumps(detail,sort_keys=True))


class ProviderTimeout(RuntimeError):
    pass


class CompatibleClient:
    def __init__(self,config,budget=None):
        self.config=config
        self.budget=budget
        self.stop_required=False
        self.usage_unknown=False
        self._secrets=[]
        self.events=[]
        if config.allow_loopback_test:
            u=urlsplit(config.base_url)
            if u.scheme!='http' or u.hostname not in ('127.0.0.1','::1'):
                raise ValueError('test transport requires literal loopback HTTP')
            if not config.key_env_name.startswith('P5A_FAKE_'):
                raise ValueError('loopback tests require a deliberately fake key variable')

    def redact(self,value):
        if isinstance(value,str):
            for secret in self._secrets:value=value.replace(secret,'[REDACTED]')
            return value
        if isinstance(value,list):return [self.redact(v) for v in value]
        if isinstance(value,dict):return {self.redact(k):self.redact(v) for k,v in value.items()}
        return value

    async def complete(self,messages,tools,*,max_completion_tokens):
        if self.config.dry_run:return Reply(content='dry-run: no credential lookup or connection')
        paid=not self.config.allow_loopback_test
        if paid:
            if not self.config.confirm_spend:
                raise RuntimeError('provider locked: --confirm-spend required')
            u=urlsplit(self.config.base_url)
            if (u.scheme!='https' or u.hostname!='api.openai.com' or u.port not in (None,443)
                    or u.path.rstrip('/')!='/v1'):
                raise ValueError('provider origin is not owner-authorized')
            if self.config.key_env_name!='QI_PILOT_API_KEY':
                raise ValueError('owner-authorized key variable required')
            if self.budget is None or not self.budget.pilot_caps:
                raise ValueError('pilot budget caps required')
            if self.config.model not in ('gpt-6-luna','gpt-6-sol'):
                raise ValueError('model is not owner-authorized')
        if type(max_completion_tokens) is not int or max_completion_tokens<=0:
            raise ValueError('positive completion limit required')
        body={'model':self.config.model,'messages':messages,'tools':tools,
              'max_completion_tokens':max_completion_tokens,'reasoning_effort':'none','stream':False}
        raw=json.dumps(body,allow_nan=False).encode()
        if len(raw)>2_097_152:raise ValueError('request exceeds bound')
        if self.budget is None:raise ValueError('priced budget authorization required')
        request_id=uuid.uuid4().hex
        retained=[]
        try:
            for attempt in range(1,4):
                try:reservation=self.budget.reserve(self.config.model,len(raw)+4096,max_completion_tokens)
                except RuntimeError:
                    self.stop_required=True
                    self.events.append({'error':'budget reservation refused; no provider dispatch',
                                        'attempt':attempt,'request_id':request_id})
                    raise
                meta={'attempt':attempt,'reservation_id':reservation,'request_id':request_id,
                      'timestamp_utc':datetime.now(timezone.utc).isoformat(),
                      'reserved_usd':str(self.budget.book.cost(self.config.model,len(raw)+4096,max_completion_tokens))}
                try:key=read_key(self.config.key_env_name)
                except BaseException:
                    self.budget.cancel(reservation);raise
                if key not in self._secrets:self._secrets.append(key)
                def request():
                    # No proxy/environment discovery, redirects or provider SDK.
                    opener=build_opener(ProxyHandler({}),_NoRedirect())
                    req=Request(self.config.base_url.rstrip('/')+'/chat/completions',data=raw,
                                headers={'Content-Type':'application/json','Authorization':'Bearer '+key})
                    try:
                        with opener.open(req,timeout=20) as response:
                            data=response.read(2_097_153)
                        if len(data)>2_097_152:raise RuntimeError('bounded response exceeded')
                        return json.loads(data)
                    except HTTPError as error:
                        lookahead=max((len(secret.encode()) for secret in self._secrets),default=0)
                        try:error_bytes=error.read(16385+lookahead)
                        except Exception as body_error:
                            raise ProviderError(error.code,{'body':'','body_unavailable':True,
                                'body_read_error':type(body_error).__name__}) from None
                        bounded_body=self.redact(error_bytes.decode('utf-8',errors='replace'))
                        bounded_body=bounded_body.encode('utf-8')[:16384].decode('utf-8',errors='ignore')
                        detail={'body':bounded_body,'body_truncated':len(error_bytes)>16384}
                        try:
                            payload=json.loads(bounded_body).get('error',{})
                            detail.update({name:self.redact(str(payload[name]))[:1024] for name in ('code','type','message') if name in payload})
                        except Exception:detail['message']='bounded error body is not parseable JSON'
                        raise ProviderError(error.code,detail) from None
                    except TimeoutError:
                        raise ProviderTimeout('network timeout; details omitted') from None
                    except URLError as error:
                        if isinstance(error.reason,TimeoutError):
                            raise ProviderTimeout('network timeout; details omitted') from None
                        raise RuntimeError('compatible transport failed; response/headers omitted') from None
                    except Exception:
                        raise RuntimeError('compatible transport failed; response/headers omitted') from None
                try:data=await asyncio.to_thread(request)
                except BaseException as error:
                    transient=(isinstance(error,ProviderError) and error.status in (429,500,502,503,504)) or isinstance(error,ProviderTimeout)
                    retry=transient and attempt<3
                    self.events.append({**meta,'error':str(error) if isinstance(error,ProviderError) else type(error).__name__,
                                        'status':getattr(error,'status',None),'usage_unknown':True,'cost_usd':None,
                                        'transient':transient,'will_retry':retry})
                    self.usage_unknown=True
                    if retry:
                        self.budget.retain_transient(reservation);retained.append(reservation)
                        await asyncio.sleep(attempt)
                        continue
                    self.stop_required=True;self.budget.uncertain(reservation)
                    raise
                break
            try:
                usage=data['usage']
                cached=0
                if paid:
                    counts=[usage['prompt_tokens'],usage['completion_tokens'],usage['total_tokens']]
                    cached=usage['prompt_tokens_details']['cached_tokens']
                    reasoning=usage['completion_tokens_details']['reasoning_tokens']
                    if (any(type(n) is not int or n<0 for n in counts+[cached,reasoning])
                            or cached>counts[0] or reasoning>counts[1] or counts[2]!=counts[0]+counts[1]):
                        raise ValueError('invalid usage counts')
                decision=self.budget.settle(reservation,usage['prompt_tokens'],usage['completion_tokens'],cached_tokens=cached)
                self.stop_required=decision.stop_required
                self.events.append({**meta,'usage':self.redact(usage),'cost_usd':str(self.budget.book.cost(self.config.model,
                    usage['prompt_tokens'],usage['completion_tokens'],cached_tokens=cached))})
            except (KeyError,TypeError,ValueError):
                self.usage_unknown=True
                self.stop_required=True
                self.events.append({**meta,'error':'response usage missing or invalid','usage_unknown':True,'cost_usd':None})
                self.budget.uncertain(reservation)
                raise RuntimeError('response usage missing; budget reconciliation required') from None
            try:
                message=self.redact(data['choices'][0]['message']);usage=data['usage']
                calls=[]
                for call in message.get('tool_calls',[]):
                    function=call['function'];arguments=json.loads(function['arguments'])
                    if not isinstance(arguments,dict):raise ValueError('object tool arguments required')
                    calls.append(ToolCall(call['id'],function['name'],arguments))
                return Reply(content=message.get('content') or '',tool_calls=tuple(calls),
                             input_tokens=usage['prompt_tokens'],output_tokens=usage['completion_tokens'])
            except (KeyError,TypeError,ValueError,IndexError,AttributeError):
                self.stop_required=True
                self.events.append({'error':'invalid bounded compatible response; tool/message protocol incompatible'})
                raise RuntimeError('invalid bounded compatible response') from None
        finally:
            if retained:
                # Unknown failed-attempt billing is never erased by a good
                # retry. Finish this bounded chain, then stop for reconciliation.
                self.usage_unknown=True;self.stop_required=True
                self.budget.uncertain(retained[0])
