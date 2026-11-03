"""Independent P5c runner contracts, authored by /root/pilot_tests before production.

Synthetic runners only: no provider, key lookup, generator or Docker execution.
"""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

MODELS=('gpt-6-luna','gpt-6-sol')


def test_prospective_smoke_and_pilot_populations():
    from qi_harness.paid_pilot import make_plan
    windows=json.loads(Path('results/p5a_seed_windows.json').read_text())['windows']
    smoke=make_plan('smoke');pilot=make_plan('pilot')
    assert len(smoke)==2 and len(pilot)==64
    assert {row['model'] for row in smoke}==set(MODELS)
    assert all(row['environment']=='E1' and row['tier']=='T1' for row in smoke)
    assert all(row['seed']==windows['E1'][0] for row in smoke)
    for model in MODELS:
        rows=[row for row in pilot if row['model']==model]
        assert len(rows)==32
        for env,(first,last) in windows.items():
            for tier in ('T1','T2','T3','T4'):
                selected=[r for r in rows if r['environment']==env and r['tier']==tier]
                assert len(selected)==2
                assert {r['seed'] for r in selected}=={first+1,first+2}
                assert all(first<=r['seed']<=last for r in selected)
    with pytest.raises(ValueError):make_plan('sealed')


def factory(model):
    return SimpleNamespace(config=SimpleNamespace(model=model),events=[],stop_required=False,
                           usage_unknown=False,redact=lambda value:value)


def test_runner_keeps_errors_and_writes_each_episode(tmp_path):
    from qi_harness.paid_pilot import make_plan,run_plan
    plan=make_plan('pilot')[:3]
    calls=[]
    async def episode(environment,seed,tier,client):
        calls.append((environment,seed,tier))
        if len(calls)==1:raise RuntimeError('synthetic lifecycle failure')
        return {'reward':0.,'harness':{'reason':'max_turns','turns':1,'input_tokens':0,'output_tokens':0}}
    path=tmp_path/'episodes.jsonl'
    records=asyncio.run(run_plan(plan,path,episode_runner=episode,client_factory=factory,
                                concurrency=2,stop_requested=lambda:False))
    # P2B_PROMPT22 supersedes continuation after a lifecycle error. Preserve
    # both already-scheduled batch records, but do not dispatch the third.
    assert len(records)==len(calls)==2
    disk=[json.loads(line) for line in path.read_text().splitlines()]
    assert len(disk)==2
    assert sum(bool(r.get('error')) for r in disk)==1
    assert all(r['reward']==0 for r in disk)
    assert {(r['model'],r['environment'],r['tier'],r['seed']) for r in disk}=={
        (r['model'],r['environment'],r['tier'],r['seed']) for r in plan[:2]}


def test_runner_obeys_concurrency_two_and_durable_completion(tmp_path):
    from qi_harness.paid_pilot import make_plan,run_plan
    active=0;maximum=0
    async def episode(environment,seed,tier,client):
        nonlocal active,maximum
        active+=1;maximum=max(maximum,active)
        await asyncio.sleep(.001)
        active-=1
        return {'reward':.5,'harness':{'reason':'submitted','turns':1,'input_tokens':0,'output_tokens':0}}
    path=tmp_path/'records.jsonl'
    records=asyncio.run(run_plan(make_plan('pilot')[:6],path,episode_runner=episode,
                                client_factory=factory,concurrency=2,stop_requested=lambda:False))
    assert maximum==2 and len(records)==6
    assert len(path.read_text().splitlines())==6


def test_stop_checked_before_any_dispatch(tmp_path):
    from qi_harness.paid_pilot import make_plan,run_plan
    async def forbidden(*args,**kwargs):pytest.fail('dispatch after stop')
    records=asyncio.run(run_plan(make_plan('smoke'),tmp_path/'records.jsonl',
        episode_runner=forbidden,client_factory=factory,concurrency=2,stop_requested=lambda:True))
    assert records==[]


def test_stop_after_completed_batch_prevents_further_dispatch(tmp_path):
    from qi_harness.paid_pilot import make_plan,run_plan
    stopped=False;calls=0
    async def episode(environment,seed,tier,client):
        nonlocal stopped,calls
        calls+=1;stopped=True
        return {'reward':0.,'harness':{'reason':'budget_stop','turns':1,'input_tokens':0,'output_tokens':0}}
    records=asyncio.run(run_plan(make_plan('pilot')[:6],tmp_path/'records.jsonl',
        episode_runner=episode,client_factory=factory,concurrency=2,stop_requested=lambda:stopped))
    assert 1<=calls<=2 and len(records)==calls


def test_unsupported_concurrency_refused_before_dispatch(tmp_path):
    from qi_harness.paid_pilot import make_plan,run_plan
    async def forbidden(*args,**kwargs):pytest.fail('invalid concurrency dispatched')
    with pytest.raises(ValueError):
        asyncio.run(run_plan(make_plan('pilot'),tmp_path/'records.jsonl',episode_runner=forbidden,
            client_factory=factory,concurrency=3,stop_requested=lambda:False))


def test_client_preserves_reported_usage_and_discounted_cost(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from test_p5c_provider import budget,configuration,install_response,response
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_EVIDENCE_KEY_991')
    payload=response();install_response(monkeypatch,payload)
    client=CompatibleClient(configuration(),budget(tmp_path))
    asyncio.run(client.complete([],[],max_completion_tokens=2048))
    event=client.events[-1]
    assert event['usage']==payload['usage']
    assert event['cost_usd']=='0.000146'
    assert 'P5C_FAKE_EVIDENCE_KEY_991' not in json.dumps(client.events)


def test_http_diagnostic_preserves_status_and_redacts_secret(monkeypatch,tmp_path):
    import io
    from urllib.error import HTTPError
    from qi_harness import client as module
    from test_p5c_provider import budget,configuration
    fake='P5C_FAKE_DIAGNOSTIC_KEY_992'
    monkeypatch.setenv('QI_PILOT_API_KEY',fake)
    payload={'error':{'code':'model_not_found','type':'invalid_request_error','message':'Unavailable '+fake}}
    class Opener:
        def open(self,request,timeout):
            raise HTTPError(request.full_url,404,'not found',{},io.BytesIO(json.dumps(payload).encode()))
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    client=module.CompatibleClient(configuration(),budget(tmp_path))
    with pytest.raises(module.ProviderError) as caught:
        asyncio.run(client.complete([],[],max_completion_tokens=2048))
    assert caught.value.status==404
    assert fake not in str(caught.value)
    assert fake not in json.dumps(client.events)
    assert 'model_not_found' in json.dumps(client.events)


def test_usage_event_extra_fields_cannot_persist_echoed_key(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from test_p5c_provider import budget,configuration,install_response,response
    fake='P5C_FAKE_USAGE_ECHO_993'
    monkeypatch.setenv('QI_PILOT_API_KEY',fake)
    payload=response();payload['usage']['unexpected_provider_metadata']=fake
    install_response(monkeypatch,payload)
    client=CompatibleClient(configuration(),budget(tmp_path))
    asyncio.run(client.complete([],[],max_completion_tokens=2048))
    assert fake not in json.dumps(client.events)


def test_incompatible_tool_response_stops_smoke_after_settled_usage(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from test_p5c_provider import budget,configuration,install_response,response
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_TOOL_PROTOCOL_994')
    payload=response()
    payload['choices'][0]['message']['tool_calls']=[{'id':'bad','function':{'name':'write_file','arguments':'[1,2]'}}]
    install_response(monkeypatch,payload)
    client=CompatibleClient(configuration(),budget(tmp_path))
    with pytest.raises(RuntimeError):asyncio.run(client.complete([],[],max_completion_tokens=2048))
    assert client.stop_required
    assert any('error' in event for event in client.events)
    assert not client.usage_unknown # usage was valid and settled before protocol parsing.


def test_budget_reservation_refusal_sets_pilot_stop_before_next_episode(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from test_p5c_provider import budget,configuration
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_CAP_REFUSAL_995')
    controller=budget(tmp_path,smoke=True)
    client=CompatibleClient(configuration(model='gpt-6-sol'),controller)
    with pytest.raises(RuntimeError):asyncio.run(client.complete([],[],max_completion_tokens=160000))
    assert client.stop_required
    assert not client.usage_unknown
    assert not controller.spend_path.exists()
