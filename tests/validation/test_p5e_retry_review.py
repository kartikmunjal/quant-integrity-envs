"""Independent review edge cases for P24 retry and billing safety.

Fake transports, local temporary budget files and planted fake credentials only.
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import io
import json
import threading
from urllib.error import HTTPError

import pytest

from test_p5c_provider import budget, configuration, response
from test_p5e_retries import FAKE, TOOLS, install_transport, invoke, state


@pytest.mark.parametrize('status,retry',[(500,True),(400,False)])
def test_error_body_network_timeout_preserves_http_retry_class(monkeypatch,tmp_path,status,retry):
    from qi_harness import client as module
    controller=budget(tmp_path);calls=[];sleeps=[]
    monkeypatch.setenv('QI_PILOT_API_KEY',FAKE)
    class TimeoutBody(io.BytesIO):
        def read(self,size=-1):raise TimeoutError('synthetic error-body timeout '+FAKE)
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,size):return json.dumps(response()).encode()
    class Opener:
        def open(self,request,timeout):
            calls.append(request)
            if len(calls)==1:raise HTTPError(request.full_url,status,'synthetic',{},TimeoutBody())
            return Response()
    async def sleep(seconds):sleeps.append(seconds)
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    monkeypatch.setattr(module.asyncio,'sleep',sleep)
    instance=module.CompatibleClient(configuration(),controller)
    if retry:
        assert invoke(instance).output_tokens==200
        assert len(calls)==2 and sleeps==[1]
    else:
        with pytest.raises(RuntimeError):invoke(instance)
        assert len(calls)==1 and sleeps==[]
    assert state(controller)['stop'] and instance.usage_unknown
    assert len(state(controller)['pending'])==1
    assert FAKE not in json.dumps(instance.events)


@pytest.mark.parametrize('kind',['empty_choices','nonobject_message'])
def test_malformed_message_shapes_stop_without_retry_after_settled_usage(monkeypatch,tmp_path,kind):
    from qi_harness.client import CompatibleClient
    from scripts.budget_gate import read_spend
    payload=response()
    if kind=='empty_choices':payload['choices']=[]
    else:payload['choices'][0]['message']='not an object'
    controller=budget(tmp_path)
    calls,sleeps,_=install_transport(monkeypatch,controller,[payload,response()])
    instance=CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert len(calls)==1 and sleeps==[] and instance.stop_required
    assert not instance.usage_unknown and not state(controller)['pending']
    assert read_spend(controller.spend_path)['api']==Decimal('0.000146')


def test_cancellation_during_dispatched_request_keeps_bound_and_never_retries(monkeypatch,tmp_path):
    from qi_harness import client as module
    controller=budget(tmp_path);entered=threading.Event();release=threading.Event();calls=[]
    monkeypatch.setenv('QI_PILOT_API_KEY',FAKE)
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,size):return json.dumps(response()).encode()
    class Opener:
        def open(self,request,timeout):
            calls.append(request);entered.set()
            assert release.wait(3), 'synthetic thread was not released'
            return Response()
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    instance=module.CompatibleClient(configuration(),controller)
    async def scenario():
        task=asyncio.create_task(instance.complete([],TOOLS,max_completion_tokens=2048))
        try:
            assert await asyncio.to_thread(entered.wait,2)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):await task
        finally:release.set()
    asyncio.run(scenario())
    assert len(calls)==1
    assert instance.stop_required and instance.usage_unknown and state(controller)['stop']
    assert len(state(controller)['pending'])==1
    assert next(iter(state(controller)['pending'].values()))['uncertain'] is True


def test_cancellation_during_backoff_latches_already_retained_uncertainty(monkeypatch,tmp_path):
    from qi_harness import client as module
    controller=budget(tmp_path)
    calls,_,_=install_transport(monkeypatch,controller,[429,response()])
    instance=module.CompatibleClient(configuration(),controller)
    async def scenario():
        entered=asyncio.Event();blocked=asyncio.Event()
        async def sleep(seconds):entered.set();await blocked.wait()
        monkeypatch.setattr(module.asyncio,'sleep',sleep)
        task=asyncio.create_task(instance.complete([],TOOLS,max_completion_tokens=2048))
        await entered.wait();task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
    asyncio.run(scenario())
    assert len(calls)==1
    assert instance.stop_required and instance.usage_unknown and state(controller)['stop']
    assert len(state(controller)['pending'])==1
    assert next(iter(state(controller)['pending'].values()))['uncertain'] is True


def test_concurrent_reservations_cannot_ignore_retained_bounds(tmp_path):
    controller=budget(tmp_path)
    def reserve(_):
        try:return controller.reserve('gpt-6-sol',0,100000)
        except RuntimeError:return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        accepted=[r for r in pool.map(reserve,range(8)) if r is not None]
    assert len(accepted)==len(set(accepted))==3
    for identifier in accepted:controller.retain_transient(identifier)
    saved=state(controller)
    assert set(saved['pending'])==set(accepted)
    assert all(row['uncertain'] for row in saved['pending'].values())
    with pytest.raises(RuntimeError):controller.reserve('gpt-6-sol',0,100000)
    assert set(state(controller)['pending'])==set(accepted)


def test_error_body_bound_does_not_expose_a_truncated_secret_prefix(monkeypatch,tmp_path):
    from qi_harness import client as module
    controller=budget(tmp_path)
    monkeypatch.setenv('QI_PILOT_API_KEY',FAKE)
    secret_prefix=FAKE[:12]
    raw=b'x'*(16384-len(secret_prefix))+FAKE.encode()+b' trailing diagnostic'
    class Opener:
        def open(self,request,timeout):
            raise HTTPError(request.full_url,400,'synthetic',{},io.BytesIO(raw))
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    instance=module.CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    serialized=json.dumps(instance.events)
    assert FAKE not in serialized
    assert secret_prefix not in serialized, 'truncate only after complete-secret redaction'
    assert instance.stop_required
