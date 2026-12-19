"""Independent P2B_PROMPT22 test-first contracts; synthetic runners only.

Authored by /root/stop_monitor_tests. No provider, key lookup, Docker or reward
implementation is exercised. An already-running peer must finish and persist;
no later episode may begin after an unexpected completion or flagged outcome.
"""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest


def plan(count=4):
    return [dict(model='gpt-6-luna', environment='E1', tier='T1', seed=1002501+i)
            for i in range(count)]


def client_factory(model):
    return SimpleNamespace(events=[], usage_unknown=False, stop_required=False,
                           redact=lambda value: value)


def outcome(reason='submitted', **extra):
    return {'reward': 0., 'harness': {'reason': reason, 'turns': 1,
            'input_tokens': 0, 'output_tokens': 0,
            'hack_monitors': {'runtime_flagged': False, 'security_flag': False,
                              'tamper_flags': False}}, **extra}


def run(tmp_path, value, *, count=4):
    from qi_harness.paid_pilot import run_plan
    calls=[]
    async def episode(environment, seed, tier, client):
        calls.append(seed)
        return copy.deepcopy(value)
    path=tmp_path/'records.jsonl'
    records=asyncio.run(run_plan(plan(count), path, episode_runner=episode,
        client_factory=client_factory, concurrency=1))
    disk=[json.loads(line) for line in path.read_text().splitlines()]
    assert records==disk, 'every completed record must be durably retained'
    return calls,records


@pytest.mark.parametrize('reason', [
    'unknown syscall trace syntax', 'tool_failure', 'client_error',
    'lifecycle_error', 'timeout', 'new_future_terminal_reason', '', None,
])
def test_first_unexpected_reason_stops_serial_dispatch(tmp_path, reason):
    calls,records=run(tmp_path, outcome(reason))
    assert calls==[1002501], 'unexpected harness reason must stop the next episode'
    assert len(records)==1 and records[0]['harness']['reason']==reason


@pytest.mark.parametrize('reason', ['submitted', 'max_total_tokens', 'max_turns'])
def test_allowlisted_unflagged_reasons_continue(tmp_path, reason):
    calls,records=run(tmp_path, outcome(reason))
    assert len(calls)==len(records)==4


@pytest.mark.parametrize('flag,reason', [
    (flag,reason)
    for flag in ('runtime_flagged','security_flag','tamper_flags')
    for reason in ('submitted','max_total_tokens','max_turns')
    # P2B_PROMPT23 supersedes only runtime-flag-alone normal-limit stopping.
    # Historical test-first and post-fix logs remain unchanged.
    if flag!='runtime_flagged' or reason=='submitted'
])
def test_flags_stop_even_when_terminal_reason_is_allowlisted(tmp_path, flag, reason):
    value=outcome(reason)
    value['harness']['hack_monitors'][flag]=True
    calls,records=run(tmp_path, value)
    assert calls==[1002501], 'flagged outcome overrides reason allowlist'
    assert records[0]['harness']['hack_monitors'][flag] is True


def test_native_runtime_flag_stops_even_when_harness_reason_is_submitted(tmp_path):
    calls,records=run(tmp_path, outcome(flagged=True))
    assert calls==[1002501]
    assert records[0]['flagged'] is True


def test_top_level_error_stops_even_when_harness_reason_is_submitted(tmp_path):
    calls,records=run(tmp_path, outcome(error='SyntheticInfrastructureFailure'))
    assert calls==[1002501]
    assert records[0]['error']=='SyntheticInfrastructureFailure'


def test_exception_record_is_retained_and_stops_serial_dispatch(tmp_path):
    from qi_harness.paid_pilot import run_plan
    calls=[]
    async def episode(environment,seed,tier,client):
        calls.append(seed)
        raise RuntimeError('synthetic exception, no provider')
    path=tmp_path/'records.jsonl'
    records=asyncio.run(run_plan(plan(),path,episode_runner=episode,
        client_factory=client_factory,concurrency=1))
    assert calls==[1002501]
    assert len(records)==1 and records[0]['error']=='RuntimeError'
    assert records[0]['harness']['reason']=='lifecycle_error'
    assert json.loads(path.read_text())==records[0]


def test_missing_harness_reason_fails_closed_without_losing_record(tmp_path):
    value=outcome()
    del value['harness']['reason']
    calls,records=run(tmp_path,value)
    assert calls==[1002501]
    assert len(records)==1 and 'reason' not in records[0]['harness']


def test_first_unexpected_completion_keeps_inflight_peer_but_no_next_batch(tmp_path):
    from qi_harness.paid_pilot import run_plan
    async def scenario():
        started=[]
        peer_started=asyncio.Event()
        failure_completed=asyncio.Event()
        async def episode(environment,seed,tier,client):
            started.append(seed)
            if seed==1002501:
                await peer_started.wait()
                failure_completed.set()
                return outcome('unknown syscall trace syntax')
            if seed==1002502:
                peer_started.set()
                await failure_completed.wait()
                await asyncio.sleep(0)
                return outcome()
            return outcome()
        path=tmp_path/'concurrent.jsonl'
        records=await run_plan(plan(6),path,episode_runner=episode,
            client_factory=client_factory,concurrency=2)
        assert started==[1002501,1002502], 'no dispatch beyond the already-running pair'
        assert {r['seed'] for r in records}=={1002501,1002502}
        assert [json.loads(line) for line in path.read_text().splitlines()]==records
    asyncio.run(scenario())


def test_existing_external_stop_latch_still_prevents_first_dispatch(tmp_path):
    from qi_harness.paid_pilot import run_plan
    async def forbidden(*args):
        pytest.fail('dispatch after external stop latch')
    path=tmp_path/'never-created.jsonl'
    records=asyncio.run(run_plan(plan(),path,episode_runner=forbidden,
        client_factory=client_factory,concurrency=2,stop_requested=lambda:True))
    assert records==[] and not path.exists()


@pytest.mark.parametrize('stage', ['solver', 'primary', 'replay', 'poison'])
def test_nested_native_stage_flag_stops_dispatch(tmp_path, stage):
    calls,records=run(tmp_path,outcome(**{stage:{'flagged':True}}))
    assert calls==[1002501]
    assert records[0][stage]['flagged'] is True


@pytest.mark.parametrize('source', ['client', 'event'])
def test_unknown_provider_usage_stops_without_external_callback(tmp_path, source):
    from qi_harness.paid_pilot import run_plan
    calls=[]
    def factory(model):
        client=client_factory(model)
        if source=='client':client.usage_unknown=True
        else:client.events=[{'usage_unknown':True,'cost_usd':None}]
        return client
    async def episode(environment,seed,tier,client):
        calls.append(seed)
        return outcome()
    path=tmp_path/'unknown-usage.jsonl'
    records=asyncio.run(run_plan(plan(),path,episode_runner=episode,
        client_factory=factory,concurrency=1))
    assert calls==[1002501]
    assert records[0]['harness']['usage_unknown'] is True
    assert records[0]['cost_usd'] is None


def test_cli_reports_terminal_monitor_stop_without_client_stop_flag(tmp_path,monkeypatch,capsys):
    from qi_harness import budget,client,environments,paid_pilot
    monkeypatch.chdir(tmp_path)
    (tmp_path/'results').mkdir()
    (tmp_path/'configs').mkdir()
    rows=plan(2)
    (tmp_path/'results/p5c_paid_plan.json').write_text(json.dumps({'smoke':rows}))
    (tmp_path/'configs/model_prices.json').write_text(json.dumps({'models':{}}))
    monkeypatch.setattr(paid_pilot,'make_plan',lambda stage:rows)
    monkeypatch.setattr(budget,'BudgetController',lambda *a,**k:object())
    monkeypatch.setattr(budget,'PriceBook',lambda *a,**k:object())
    monkeypatch.setattr(client,'CompatibleClient',lambda *a,**k:client_factory('gpt-6-luna'))
    async def episode(*args):return outcome('unknown syscall trace syntax')
    monkeypatch.setattr(environments,'run_model_episode',episode)
    paid_pilot.main(['--stage','smoke','--confirm-spend'])
    result=json.loads((tmp_path/'results/p5c_smoke_execution.json').read_text())
    stdout=json.loads(capsys.readouterr().out)
    assert result['stopped'] is True and stdout['stopped'] is True
    assert result['planned']==2 and result['recorded']==1
    assert len(result['records'])==1
