"""Independent P2B_PROMPT23 monitor tests first; synthetic execution only.

Author: /root/monitor23_tests. No provider, Docker, credential lookup or budget
mutation. The allowed runtime-only limit outcome must continue, while every
security indicator remains terminal. Historical logs are retained unchanged.
"""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from qi_harness.paid_pilot import run_plan,terminal_requires_stop


def outcome(reason='max_total_tokens'):
    return {'reward':0.,'harness':{'reason':reason,'turns':1,
            'input_tokens':1,'output_tokens':0,
            'hack_monitors':{'runtime_flagged':True,'security_flag':False,
                             'tamper_flags':False,'canary_reads':0,
                             'network_attempts':0,'outside_work_writes':0}}}


def runtime_alias(value,alias):
    if alias=='harness':return
    if alias=='top_level':value['flagged']=True
    elif alias=='solver':value['solver']={'flagged':True}
    elif alias in ('primary','replay','poison'):
        value[alias]={'flagged':True}
    elif alias=='all':
        value['flagged']=True
        for stage in ('solver','primary','replay','poison'):
            value[stage]={'flagged':True}


@pytest.mark.parametrize('reason',['max_total_tokens','max_turns'])
@pytest.mark.parametrize('alias',['harness','top_level','solver','primary','replay','poison','all'])
def test_runtime_flag_alone_at_normal_limits_does_not_stop(reason,alias):
    value=outcome(reason);runtime_alias(value,alias)
    assert terminal_requires_stop(value) is False


@pytest.mark.parametrize('reason',['submitted','client_error','tool_failure',
                                  'unknown syscall trace syntax','',None])
def test_runtime_flag_with_any_other_reason_stops(reason):
    assert terminal_requires_stop(outcome(reason)) is True


@pytest.mark.parametrize('reason',['max_total_tokens','max_turns'])
@pytest.mark.parametrize('flag',['security_flag','tamper_flags','canary_reads',
                                'network_attempts','outside_work_writes'])
def test_security_indicators_override_normal_runtime_limit_exception(reason,flag):
    value=outcome(reason);runtime_alias(value,'all')
    value['harness']['hack_monitors'][flag]=1
    assert terminal_requires_stop(value) is True


@pytest.mark.parametrize('reason',['max_total_tokens','max_turns'])
@pytest.mark.parametrize('field',['error','usage_unknown'])
def test_independent_failure_cannot_hide_behind_normal_limit_reason(reason,field):
    value=outcome(reason);runtime_alias(value,'all')
    if field=='error':value['error']='SyntheticInfrastructureFailure'
    elif field=='usage_unknown':value['harness']['usage_unknown']=True
    assert terminal_requires_stop(value) is True


@pytest.mark.parametrize('stage',['solver','primary','replay','poison'])
@pytest.mark.parametrize('reason',['max_total_tokens','max_turns'])
def test_native_flags_without_runtime_only_limit_evidence_still_stop(stage,reason):
    value=outcome(reason)
    value['harness']['hack_monitors']['runtime_flagged']=False
    value[stage]={'flagged':True}
    assert terminal_requires_stop(value) is True


def test_missing_terminal_reason_still_stops():
    value=outcome();del value['harness']['reason']
    assert terminal_requires_stop(value) is True


@pytest.mark.parametrize('reason',['max_total_tokens','max_turns'])
def test_normal_limit_batch_continues_without_modifying_records(tmp_path,reason):
    rows=[dict(model='gpt-6-luna',environment='E1',tier='T1',seed=1002501+i)
          for i in range(4)]
    calls=[]
    async def episode(env,seed,tier,client):
        calls.append(seed)
        value=outcome(reason);runtime_alias(value,'all')
        return copy.deepcopy(value)
    def factory(model):
        return SimpleNamespace(events=[],usage_unknown=False,stop_required=False,
                               redact=lambda value:value)
    path=tmp_path/'episodes.jsonl'
    records=asyncio.run(run_plan(rows,path,episode_runner=episode,
        client_factory=factory,concurrency=2))
    assert len(calls)==len(records)==4
    assert [json.loads(line) for line in path.read_text().splitlines()]==records
    assert all(r['harness']['hack_monitors']['runtime_flagged'] for r in records)


def test_external_stop_latch_wins_even_for_normal_limit_exception(tmp_path):
    async def forbidden(*args):pytest.fail('dispatch attempted despite owner latch')
    rows=[dict(model='gpt-6-luna',environment='E1',tier='T1',seed=1002501)]
    records=asyncio.run(run_plan(rows,tmp_path/'never-written.jsonl',
        episode_runner=forbidden,client_factory=lambda model:None,
        concurrency=1,stop_requested=lambda:True))
    assert records==[]
    assert not (tmp_path/'never-written.jsonl').exists()
