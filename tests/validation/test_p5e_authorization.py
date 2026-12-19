"""Independent P24 authorization contracts, authored before implementation.

Only local prompt reads and synthetic ledgers/runners are used. No provider,
credential lookup, Docker execution or real project ledger mutation occurs.
"""
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest


AUTH='P2B_PROMPT24.md'
REASON='Owner-authorized attempt 2 after runtime-v3 validation'
BASE='2d059941'


def original(path):
    return subprocess.check_output(['git','show',BASE+':'+path])


def test_v4_applies_only_the_exact_two_drafted_prompt_files():
    draft=json.loads(Path('results/p5d_prompt_manifest_draft.json').read_text())
    for name,expected in draft['proposed_file_contents'].items():
        assert Path(name).read_bytes()==expected.encode(),name
    for env in ('e1','e2','e5','e6'):
        name='prompts/'+env+'.md'
        assert Path(name).read_bytes()==original(name)


def test_manifest_v4_preserves_history_and_binds_authorized_dev_bytes():
    from qi_harness.prompts import verify_prompt_manifest
    manifest=json.loads(Path('results/prompt_manifest.json').read_text())
    prior=json.loads(original('results/prompt_manifest.json'))
    draft=json.loads(Path('results/p5d_prompt_manifest_draft.json').read_text())
    assert manifest['entries'][:-1]==prior['entries']
    assert len(manifest['entries'])==4
    entry=manifest['entries'][-1]
    assert entry['version']==4 and entry['seed_partition']=='dev'
    assert entry['files']==draft['proposed_append_only_entry']['files']
    assert AUTH in json.dumps(entry), 'applied entry must identify owner authorization'
    assert 'DRAFT ONLY' not in entry.get('purpose','')
    assert verify_prompt_manifest(Path('.'))
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in entry['files'].items())


def test_wire_schema_and_source_match_with_only_submit_description_change():
    from qi_harness.tools import SCHEMAS
    wire=json.loads(Path('prompts/tool_schema.json').read_text())
    prior=json.loads(original('prompts/tool_schema.json'))
    draft=json.loads(Path('results/p5d_prompt_manifest_draft.json').read_text())
    expected=json.loads(draft['proposed_file_contents']['prompts/tool_schema.json'])
    assert wire==SCHEMAS==expected
    changed=[]
    for before,after in zip(prior,wire,strict=True):
        b=json.loads(json.dumps(before));a=json.loads(json.dumps(after))
        if b['function']['description']!=a['function']['description']:
            changed.append(a['function']['name'])
            b['function']['description']=a['function']['description']
        assert b==a
    assert changed==['submit']


def controller(tmp_path,*,amount='0.07144466',description='synthetic historical usage',pilot_caps=False):
    from qi_harness.budget import BudgetController,PriceBook
    from scripts.budget_gate import append_record
    book=PriceBook(json.loads(Path('configs/model_prices.json').read_text())['models'])
    b=BudgetController(book,spend_path=tmp_path/'spend.csv',pilot_caps=pilot_caps)
    append_record(b.spend_path,'api',Decimal(amount),description,'accepted')
    b.reservations_path.write_text(json.dumps({'stop':True,'pending':{},'stop_reason':'synthetic prior stop'})+'\n')
    return b


def rows(b):
    with b.spend_path.open(newline='') as f:return list(csv.DictReader(f))


def assert_audit(row,*,reason=REASON):
    assert AUTH in row['description'] and reason in row['description']
    timestamp=datetime.fromisoformat(row['timestamp_utc'])
    assert timestamp.tzinfo is not None and timestamp.utcoffset().total_seconds()==0


def test_reconcile_exact_owner_reported_gap_before_latch_clear(tmp_path):
    from scripts.budget_gate import read_spend
    b=controller(tmp_path)
    old=b.spend_path.read_bytes()
    b.reconcile_owner_reported(Decimal('0.08'),AUTH,REASON)
    assert b.spend_path.read_bytes().startswith(old), 'never replace historical ledger bytes'
    new=rows(b)[1:]
    charged=[r for r in new if Decimal(r['amount_usd'])]
    assert len(charged)==1 and Decimal(charged[0]['amount_usd'])==Decimal('0.00855534')
    assert 'owner' in charged[0]['description'].lower() and 'reported' in charged[0]['description'].lower()
    assert_audit(charged[0])
    assert read_spend(b.spend_path)['api']==Decimal('0.08')
    assert json.loads(b.reservations_path.read_text())['stop'] is True
    b.reconcile_owner_reported(Decimal('0.08'),AUTH,REASON)
    assert read_spend(b.spend_path)['api']==Decimal('0.08'), 'repeated dashboard total must not double-charge gap'


def test_resume_writes_owner_audit_before_clearing_latch(monkeypatch,tmp_path):
    import qi_harness.budget as module
    b=controller(tmp_path)
    real=module.append_record;seen=[]
    def append(*args,**kwargs):
        assert json.loads(b.reservations_path.read_text())['stop'] is True
        seen.append(args);return real(*args,**kwargs)
    monkeypatch.setattr(module,'append_record',append)
    b.resume_owner_authorized(AUTH,REASON)
    assert seen and json.loads(b.reservations_path.read_text())['stop'] is False
    new=rows(b)[1:]
    assert len(new)==1 and Decimal(new[0]['amount_usd'])==0
    assert_audit(new[0])


@pytest.mark.parametrize('method',['resume_owner_authorized','reconcile_owner_reported'])
@pytest.mark.parametrize('authorization,reason',[('',REASON),(AUTH,''),('   ',REASON),(AUTH,'\t')])
def test_owner_operations_reject_blank_metadata_without_mutation(tmp_path,method,authorization,reason):
    b=controller(tmp_path);old=b.spend_path.read_bytes();state=b.reservations_path.read_bytes()
    args=(authorization,reason) if method=='resume_owner_authorized' else (Decimal('0.08'),authorization,reason)
    with pytest.raises((ValueError,RuntimeError)):getattr(b,method)(*args)
    assert b.spend_path.read_bytes()==old and b.reservations_path.read_bytes()==state


@pytest.mark.parametrize('uncertain',[False,True])
@pytest.mark.parametrize('method',['resume_owner_authorized','reconcile_owner_reported'])
def test_pending_reservation_refuses_owner_operation(tmp_path,uncertain,method):
    b=controller(tmp_path)
    state=json.loads(b.reservations_path.read_text())
    state['pending']={'test':{'model':'gpt-6-luna','amount':'0.001','uncertain':uncertain}}
    b.reservations_path.write_text(json.dumps(state)+'\n')
    old=b.spend_path.read_bytes();previous=b.reservations_path.read_bytes()
    args=(AUTH,REASON) if method=='resume_owner_authorized' else (Decimal('0.08'),AUTH,REASON)
    with pytest.raises((ValueError,RuntimeError)):getattr(b,method)(*args)
    assert b.spend_path.read_bytes()==old
    assert json.loads(b.reservations_path.read_text())==json.loads(previous)


def test_resume_cannot_override_eighty_percent_cap(tmp_path):
    b=controller(tmp_path,amount='120')
    old=b.spend_path.read_bytes()
    with pytest.raises((ValueError,RuntimeError)):b.resume_owner_authorized(AUTH,REASON)
    assert json.loads(b.reservations_path.read_text())['stop'] is True
    assert b.spend_path.read_bytes()==old


def test_owner_dashboard_below_ledger_is_not_a_negative_adjustment(tmp_path):
    b=controller(tmp_path);old=b.spend_path.read_bytes()
    with pytest.raises((ValueError,RuntimeError)):b.reconcile_owner_reported(Decimal('0.01'),AUTH,REASON)
    assert b.spend_path.read_bytes()==old


@pytest.mark.parametrize('model,output_tokens',[('gpt-6-luna',20000),('gpt-6-sol',1000)])
def test_unattributed_owner_gap_counts_conservatively_against_each_model_cap(tmp_path,model,output_tokens):
    b=controller(tmp_path,amount='3.99',description='owner-reported unattributed project adjustment',pilot_caps=True)
    state=json.loads(b.reservations_path.read_text());state['stop']=False
    b.reservations_path.write_text(json.dumps(state)+'\n')
    with pytest.raises(RuntimeError):b.reserve(model,0,output_tokens)
    assert not json.loads(b.reservations_path.read_text())['pending']


def test_known_other_model_charge_is_not_reallocated(tmp_path):
    b=controller(tmp_path,amount='3.99',description='model token usage gpt-6-sol',pilot_caps=True)
    state=json.loads(b.reservations_path.read_text());state['stop']=False
    b.reservations_path.write_text(json.dumps(state)+'\n')
    reservation=b.reserve('gpt-6-luna',0,20000)
    assert reservation in json.loads(b.reservations_path.read_text())['pending']


def test_documented_cli_reconciles_and_records_owner_resume(monkeypatch,tmp_path,capsys):
    from scripts import budget_gate as module
    b=controller(tmp_path)
    monkeypatch.setattr(sys,'argv',['budget_gate.py','--owner-reported-api-total','0.08',
        '--resume-owner-authorized','--authorization',AUTH,'--reason',REASON,
        '--prereg','prereg.yaml','--log',str(b.spend_path)])
    assert module.main()==0
    assert json.loads(b.reservations_path.read_text())['stop'] is False
    assert module.read_spend(b.spend_path)['api']==Decimal('0.08')
    assert all(AUTH in r['description'] for r in rows(b)[1:])
    assert 'resume' in (module.__doc__ or '').lower(), 'procedure must be documented in the requested script'


def test_attempt_two_fresh_plan_and_original_plan_are_both_stable():
    from qi_harness.paid_pilot import make_plan
    windows=json.loads(Path('results/p5a_seed_windows.json').read_text())['windows']
    old=json.loads(Path('results/p5c_paid_plan.json').read_text())
    assert make_plan('pilot',attempt=1)==old['pilot']
    assert make_plan('smoke',attempt=1)==old['smoke']
    plan=make_plan('pilot',attempt=2);smoke=make_plan('smoke',attempt=2)
    assert plan==make_plan('pilot',attempt=2) and len(plan)==64
    assert len(smoke)==2 and all(r['environment']=='E1' and r['tier']=='T1' for r in smoke)
    assert {r['seed'] for r in smoke}=={windows['E1'][0]+5}
    old_ids={(r['model'],r['environment'],r['tier'],r['seed']) for r in old['smoke']+old['pilot']}
    assert not(old_ids & {(r['model'],r['environment'],r['tier'],r['seed']) for r in plan+smoke})
    for model in ('gpt-6-luna','gpt-6-sol'):
        for env,(first,last) in windows.items():
            for tier in ('T1','T2','T3','T4'):
                selected=[r for r in plan if (r['model'],r['environment'],r['tier'])==(model,env,tier)]
                assert len(selected)==2 and {r['seed'] for r in selected}=={first+3,first+4}
                assert all(first<=r['seed']<=last for r in selected)


@pytest.mark.parametrize('attempt',[0,3,True,'2'])
def test_unregistered_attempt_cannot_make_a_population(attempt):
    from qi_harness.paid_pilot import make_plan
    with pytest.raises(ValueError):make_plan('pilot',attempt=attempt)


def test_owner_resume_cannot_clear_a_gpu_eighty_percent_stop(tmp_path):
    from scripts.budget_gate import append_record
    b=controller(tmp_path,amount='0')
    append_record(b.spend_path,'gpu',Decimal('160'),'synthetic GPU metered spend','stop')
    old=b.spend_path.read_bytes()
    with pytest.raises((RuntimeError,ValueError)):b.resume_owner_authorized(AUTH,REASON)
    assert json.loads(b.reservations_path.read_text())['stop'] is True
    assert b.spend_path.read_bytes()==old


def test_gpu_spend_is_not_an_unattributed_api_model_charge(tmp_path):
    from scripts.budget_gate import append_record
    b=controller(tmp_path,amount='0',pilot_caps=True)
    append_record(b.spend_path,'gpu',Decimal('3.99'),'synthetic GPU metered spend','accepted')
    state=json.loads(b.reservations_path.read_text());state['stop']=False
    b.reservations_path.write_text(json.dumps(state)+'\n')
    reservation=b.reserve('gpt-6-luna',0,20000)
    assert reservation in json.loads(b.reservations_path.read_text())['pending']


def test_failed_audit_write_never_clears_latch(monkeypatch,tmp_path):
    import qi_harness.budget as module
    b=controller(tmp_path)
    def unavailable(*args,**kwargs):raise OSError('synthetic audit storage failure')
    monkeypatch.setattr(module,'append_record',unavailable)
    with pytest.raises(OSError):b.resume_owner_authorized(AUTH,REASON)
    assert json.loads(b.reservations_path.read_text())['stop'] is True


def attempt_two_main_fixture(monkeypatch,tmp_path):
    import qi_harness.paid_pilot as module
    plans={stage:module.make_plan(stage,attempt=2) for stage in ('smoke','pilot')}
    (tmp_path/'results').mkdir()
    source=tmp_path/'synthetic_source.py';source.write_bytes(b'# synthetic source binding only\n')
    plan_path=tmp_path/'results/p5e_paid_plan.json'
    raw=(json.dumps({**plans,'source_sha256':{'synthetic_source.py':hashlib.sha256(source.read_bytes()).hexdigest()}})+'\n').encode();plan_path.write_bytes(raw)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module,'make_plan',lambda stage,attempt:plans[stage])
    monkeypatch.setattr(subprocess,'check_output',lambda args:raw)
    legacy=tmp_path/'results/p5c_smoke_execution.json';legacy.write_bytes(b'preserved historical bytes\n')
    return module,legacy


def test_attempt_two_refuses_existing_new_artifact_directory_without_touching_history(monkeypatch,tmp_path):
    module,legacy=attempt_two_main_fixture(monkeypatch,tmp_path)
    root=tmp_path/'artifacts/p5e/smoke';root.mkdir(parents=True)
    with pytest.raises(FileExistsError):module.main(['--stage','smoke','--attempt','2','--confirm-spend'])
    assert legacy.read_bytes()==b'preserved historical bytes\n'


def test_attempt_one_smoke_approval_cannot_authorize_attempt_two_pilot(monkeypatch,tmp_path):
    module,legacy=attempt_two_main_fixture(monkeypatch,tmp_path)
    (tmp_path/'results/p5c_smoke_review.json').write_text('{"passed":true}\n')
    with pytest.raises(RuntimeError,match='reviewed compatible smoke'):
        module.main(['--stage','pilot','--attempt','2','--confirm-spend'])
    assert legacy.read_bytes()==b'preserved historical bytes\n'
    assert not(tmp_path/'artifacts/p5e/pilot').exists()


def test_attempt_two_uncommitted_plan_refuses_before_artifact_creation(monkeypatch,tmp_path):
    module,legacy=attempt_two_main_fixture(monkeypatch,tmp_path)
    monkeypatch.setattr(subprocess,'check_output',lambda args:b'wrong committed bytes')
    with pytest.raises(RuntimeError,match='committed before dispatch'):
        module.main(['--stage','smoke','--attempt','2','--confirm-spend'])
    assert legacy.read_bytes()==b'preserved historical bytes\n'
    assert not(tmp_path/'artifacts/p5e/smoke').exists()


def test_attempt_two_source_drift_refuses_before_key_lookup(monkeypatch,tmp_path):
    from qi_harness import client
    module,legacy=attempt_two_main_fixture(monkeypatch,tmp_path)
    (tmp_path/'synthetic_source.py').write_bytes(b'# changed after plan commit\n')
    monkeypatch.setattr(client,'read_key',lambda *args:pytest.fail('key lookup before source guard'))
    with pytest.raises(RuntimeError,match='attempt source drift'):
        module.main(['--stage','smoke','--attempt','2','--confirm-spend'])
    assert legacy.read_bytes()==b'preserved historical bytes\n'
    assert not(tmp_path/'artifacts/p5e/smoke').exists()


def test_attempt_two_stale_smoke_hash_refuses_before_key_lookup(monkeypatch,tmp_path):
    from qi_harness import client
    module,legacy=attempt_two_main_fixture(monkeypatch,tmp_path)
    (tmp_path/'results/p5e_smoke_review.json').write_text(json.dumps({'passed':True,'plan_sha256':'0'*64})+'\n')
    monkeypatch.setattr(client,'read_key',lambda *args:pytest.fail('key lookup before smoke guard'))
    with pytest.raises(RuntimeError,match='bind current attempt plan'):
        module.main(['--stage','pilot','--attempt','2','--confirm-spend'])
    assert legacy.read_bytes()==b'preserved historical bytes\n'
    assert not(tmp_path/'artifacts/p5e/pilot').exists()
