"""Independent P24 retry contracts written before production implementation.

Author: /root/p5e_retry_tests. Fake transport and deliberately planted fake
credentials only. No socket, provider, Docker or real credential is accessed.
Failed dispatched attempts retain unknown billing commitments; a successful
retry never silently erases that uncertainty or defeats the existing monitor.
"""
import asyncio
from decimal import Decimal
import io
import json
from urllib.error import HTTPError, URLError

import pytest

from test_p5c_provider import budget, configuration, response


FAKE='P5E_FAKE_RETRY_CREDENTIAL_NOT_REAL_539'
TOOLS=[{'type':'function','function':{'name':'synthetic_tool','description':'unchanged',
        'parameters':{'type':'object','properties':{},'required':[]}}}]
TRANSIENT=(429,500,502,503,504)


def install_transport(monkeypatch, controller, outcomes):
    """Each item is a response dict, raw bytes, HTTP status, or exception."""
    from qi_harness import client as module
    monkeypatch.setenv('QI_PILOT_API_KEY',FAKE)
    pending=list(outcomes);calls=[];sleeps=[];snapshots=[]
    class Response:
        def __init__(self,value):self.value=value
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,size):
            return self.value if isinstance(self.value,bytes) else json.dumps(self.value).encode()
    class Opener:
        def open(self,request,timeout):
            assert timeout==20
            state=json.loads(controller.reservations_path.read_text())
            snapshots.append(state)
            calls.append(json.loads(request.data))
            assert pending, 'retry limit exceeded the supplied fake attempt population'
            value=pending.pop(0)
            if type(value) is int:
                body=json.dumps({'error':{'message':'synthetic transient '+FAKE}}).encode()
                raise HTTPError(request.full_url,value,'synthetic error',{},io.BytesIO(body))
            if isinstance(value,BaseException):raise value
            return Response(value)
    async def fake_sleep(seconds):sleeps.append(seconds)
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    monkeypatch.setattr(module.asyncio,'sleep',fake_sleep)
    return calls,sleeps,snapshots


def invoke(instance):
    return asyncio.run(instance.complete([],TOOLS,max_completion_tokens=2048))


def state(controller):return json.loads(controller.reservations_path.read_text())


def assert_attempt_log(instance,expected):
    events=[event for event in instance.events if 'reservation_id' in event]
    assert len(events)==expected, 'every dispatched attempt needs durable reservation binding'
    assert [event['attempt'] for event in events]==list(range(1,expected+1))
    assert len({event['reservation_id'] for event in events})==expected
    assert FAKE not in json.dumps(instance.events)
    return events


@pytest.mark.parametrize('status',TRANSIENT)
@pytest.mark.parametrize('model',['gpt-6-luna','gpt-6-sol'])
def test_transient_http_is_bounded_to_three_reserved_attempts(monkeypatch,tmp_path,status,model):
    from qi_harness.client import CompatibleClient
    controller=budget(tmp_path)
    calls,sleeps,snapshots=install_transport(monkeypatch,controller,[status]*4)
    instance=CompatibleClient(configuration(model=model),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert len(calls)==3, 'max two retries means at most three actual requests'
    assert sleeps==[1,2]
    assert [len(s['pending']) for s in snapshots]==[1,2,3]
    assert all(row['uncertain'] for row in state(controller)['pending'].values())
    assert len(state(controller)['pending'])==3 and state(controller)['stop']
    assert instance.stop_required and instance.usage_unknown
    events=assert_attempt_log(instance,3)
    assert all(e.get('cost_usd') is None and e.get('usage_unknown') for e in events)
    assert all(e.get('status')==status for e in events)
    assert not controller.spend_path.exists(), 'unknown failed billing is not invented metered spend'
    for body in calls:
        assert body['model']==model and body['reasoning_effort']=='none'
        assert body['max_completion_tokens']==2048 and 'max_tokens' not in body
        assert body['tools']==TOOLS and body['stream'] is False
        assert not any(name in body for name in ('n','temperature','top_p'))


@pytest.mark.parametrize('timeout',[TimeoutError('synthetic timeout '+FAKE),
                                  URLError(TimeoutError('synthetic nested timeout '+FAKE))])
def test_network_timeouts_retry_with_uncertainty_retained(monkeypatch,tmp_path,timeout):
    from qi_harness.client import CompatibleClient
    controller=budget(tmp_path)
    calls,sleeps,snapshots=install_transport(monkeypatch,controller,[timeout,timeout,response()])
    instance=CompatibleClient(configuration(),controller)
    result=invoke(instance)
    assert len(calls)==3 and sleeps==[1,2]
    assert (result.input_tokens,result.output_tokens)==(1000,200)
    assert len(state(controller)['pending'])==2
    assert all(row['uncertain'] for row in state(controller)['pending'].values())
    assert state(controller)['stop'] and instance.stop_required and instance.usage_unknown
    assert_attempt_log(instance,3)


def test_successful_retry_prices_only_returned_usage_and_keeps_failed_bound(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from scripts.budget_gate import read_spend
    controller=budget(tmp_path)
    calls,sleeps,snapshots=install_transport(monkeypatch,controller,[429,response()])
    instance=CompatibleClient(configuration(),controller)
    result=invoke(instance)
    assert len(calls)==2 and sleeps==[1]
    assert len(snapshots[1]['pending'])==2
    assert sum(row['uncertain'] for row in snapshots[1]['pending'].values())==1
    assert read_spend(controller.spend_path)['api']==Decimal('0.000146')
    assert result.output_tokens==200, 'reasoning tokens are included exactly once'
    assert len(state(controller)['pending'])==1 and state(controller)['stop']
    assert instance.stop_required and instance.usage_unknown
    events=assert_attempt_log(instance,2)
    assert events[0]['cost_usd'] is None
    assert events[1]['cost_usd']=='0.000146'


@pytest.mark.parametrize('status',[400,401,403,404,408,409,501])
def test_nontransient_http_stops_without_retry(monkeypatch,tmp_path,status):
    from qi_harness.client import CompatibleClient
    controller=budget(tmp_path)
    calls,sleeps,_=install_transport(monkeypatch,controller,[status,response()])
    instance=CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert len(calls)==1 and sleeps==[]
    assert instance.stop_required and instance.usage_unknown and state(controller)['stop']
    assert len(state(controller)['pending'])==1
    assert_attempt_log(instance,1)


@pytest.mark.parametrize('error',[URLError('synthetic connection reset'),
                                OSError('synthetic non-timeout transport error')])
def test_generic_transport_errors_are_not_timeout_retries(monkeypatch,tmp_path,error):
    from qi_harness.client import CompatibleClient
    controller=budget(tmp_path)
    calls,sleeps,_=install_transport(monkeypatch,controller,[error,response()])
    instance=CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert len(calls)==1 and sleeps==[]
    assert state(controller)['stop'] and instance.stop_required
    assert_attempt_log(instance,1)


@pytest.mark.parametrize('kind',['missing_usage','invalid_json','bad_tool_schema'])
def test_response_contract_failures_are_never_retried(monkeypatch,tmp_path,kind):
    from qi_harness.client import CompatibleClient
    payload=response()
    if kind=='missing_usage':del payload['usage']['completion_tokens_details']
    elif kind=='invalid_json':payload=b'not-json'
    else:payload['choices'][0]['message']['tool_calls']=[{
        'id':'bad','function':{'name':'synthetic_tool','arguments':'[1]'}}]
    controller=budget(tmp_path)
    calls,sleeps,_=install_transport(monkeypatch,controller,[payload,response()])
    instance=CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert len(calls)==1 and sleeps==[] and instance.stop_required
    assert_attempt_log(instance,1)


def test_existing_stop_latch_blocks_all_attempts_without_key_lookup(monkeypatch,tmp_path):
    from qi_harness import client as module
    controller=budget(tmp_path)
    with controller._locked() as saved:saved['stop']=True
    def forbidden(*args,**kwargs):pytest.fail('dispatch/key lookup despite persistent stop')
    monkeypatch.setattr(module,'read_key',forbidden)
    monkeypatch.setattr(module,'build_opener',forbidden)
    instance=module.CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert state(controller)['stop'] and not state(controller)['pending']


def test_retained_transient_commitments_still_count_toward_eighty_percent(tmp_path):
    controller=budget(tmp_path)
    reservation=controller.reserve('gpt-6-sol',0,300000)  # $3 below the $4 stop.
    controller.retain_transient(reservation)
    assert state(controller)['pending'][reservation]['uncertain'] is True
    assert state(controller)['stop'] is False
    with pytest.raises(RuntimeError):controller.reserve('gpt-6-sol',0,100000)
    assert reservation in state(controller)['pending']
    with pytest.raises(RuntimeError):controller.cancel(reservation)


def test_transient_retention_never_clears_an_unrelated_latch(tmp_path):
    controller=budget(tmp_path)
    reservation=controller.reserve('gpt-6-luna',100,100)
    with controller._locked() as saved:saved['stop']=True
    controller.retain_transient(reservation)
    assert state(controller)['stop'] is True
    assert state(controller)['pending'][reservation]['uncertain'] is True


@pytest.mark.parametrize('timeout',[TimeoutError('synthetic bounded timeout'),
                                  URLError(TimeoutError('synthetic bounded nested timeout'))])
def test_repeated_network_timeouts_stop_after_two_retries(monkeypatch,tmp_path,timeout):
    from qi_harness.client import CompatibleClient
    controller=budget(tmp_path)
    calls,sleeps,_=install_transport(monkeypatch,controller,[timeout]*4)
    instance=CompatibleClient(configuration(),controller)
    with pytest.raises(RuntimeError):invoke(instance)
    assert len(calls)==3 and sleeps==[1,2]
    assert len(state(controller)['pending'])==3 and state(controller)['stop']
    assert_attempt_log(instance,3)


def test_retry_refuses_second_dispatch_when_retained_bound_reaches_cap(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    controller=budget(tmp_path)
    calls,sleeps,_=install_transport(monkeypatch,controller,[429,response()])
    instance=CompatibleClient(configuration(model='gpt-6-sol'),controller)
    # First bound is just over $3; two such commitments exceed the fixed $4
    # per-model 80-percent stop. No second paid attempt may be dispatched.
    with pytest.raises(RuntimeError):
        asyncio.run(instance.complete([],TOOLS,max_completion_tokens=300000))
    assert len(calls)==1 and sleeps==[1]
    assert len(state(controller)['pending'])==1
    assert next(iter(state(controller)['pending'].values()))['uncertain'] is True
    assert instance.stop_required
