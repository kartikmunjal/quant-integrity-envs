"""P5c contracts independently reviewed and extended before implementation.

Reviewer/extension author: /root/independent_tests; synthetic responses only.
The initial untracked file pre-existed this session; its original authorship
cannot be verified. This session reviewed those contracts and added cases.
"""
import asyncio
from decimal import Decimal
import json
import pytest

MODELS = {
    'gpt-6-luna': {'input_per_million':'0.10','output_per_million':'0.50','cached_input_per_million':'0.01'},
    'gpt-6-sol': {'input_per_million':'2','output_per_million':'10','cached_input_per_million':'0.20'},
}


def budget(tmp_path, *, smoke=False):
    from qi_harness.budget import PriceBook, BudgetController
    return BudgetController(PriceBook(MODELS), spend_path=tmp_path/'spend.csv', pilot_caps=True, smoke=smoke)


def configuration(**overrides):
    from qi_harness.client import ClientConfig
    values=dict(base_url='https://api.openai.com/v1', model='gpt-6-luna',
                key_env_name='QI_PILOT_API_KEY', confirm_spend=True)
    values.update(overrides)
    return ClientConfig(**values)


def install_response(monkeypatch, payload):
    from qi_harness import client as module
    calls=[]
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,size):return json.dumps(payload).encode()
    class Opener:
        def open(self,request,timeout):
            calls.append(request)
            assert request.full_url=='https://api.openai.com/v1/chat/completions'
            return Response()
    monkeypatch.setattr(module,'build_opener',lambda *args:Opener())
    return calls


def response():
    return {'choices':[{'message':{'content':'done','tool_calls':[]}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':200,'total_tokens':1200,
                     'prompt_tokens_details':{'cached_tokens':600},
                     'completion_tokens_details':{'reasoning_tokens':150}}}


@pytest.mark.parametrize('url', ['http://api.openai.com/v1','https://evil.invalid/v1',
    'https://api.openai.com.evil.invalid/v1','https://api.openai.com:444/v1',
    'https://api.openai.com@evil.invalid/v1'])
def test_paid_allowlist_rejects_other_hosts_before_dispatch(monkeypatch,tmp_path,url):
    from qi_harness import client as module
    def forbidden(*args,**kwargs):raise AssertionError('forbidden dispatch/key read')
    monkeypatch.setattr(module,'build_opener',forbidden)
    monkeypatch.setattr(module,'read_key',forbidden)
    with pytest.raises((ValueError,RuntimeError)):
        instance=module.CompatibleClient(configuration(base_url=url),budget(tmp_path))
        asyncio.run(instance.complete([],[],max_completion_tokens=8))


def test_no_confirmation_precedes_key_or_connection(monkeypatch,tmp_path):
    from qi_harness import client as module
    def forbidden(*args,**kwargs):raise AssertionError('key/network before confirmation')
    monkeypatch.setattr(module,'read_key',forbidden)
    monkeypatch.setattr(module,'build_opener',forbidden)
    with pytest.raises(RuntimeError):
        asyncio.run(module.CompatibleClient(configuration(confirm_spend=False),budget(tmp_path)).complete([],[],max_completion_tokens=8))


def test_missing_key_never_dispatches(monkeypatch,tmp_path):
    from qi_harness import client as module
    monkeypatch.delenv('QI_PILOT_API_KEY',raising=False)
    monkeypatch.setattr(module,'build_opener',lambda *args:pytest.fail('missing key dispatched'))
    with pytest.raises(RuntimeError):
        asyncio.run(module.CompatibleClient(configuration(),budget(tmp_path)).complete([],[],max_completion_tokens=8))
    assert not (tmp_path/'spend.csv').exists()


def test_redirect_handler_refuses_even_same_host():
    from qi_harness.client import _NoRedirect
    from urllib.request import Request
    for url in ('https://api.openai.com/other','https://evil.invalid/'):
        with pytest.raises(RuntimeError):
            _NoRedirect().redirect_request(Request('https://api.openai.com/v1'),None,302,'redirect',{},url)


def test_usage_cost_cached_and_reasoning_counted_once(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from scripts.budget_gate import read_spend
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_AUTH_NOT_REAL_873')
    calls=install_response(monkeypatch,response())
    controller=budget(tmp_path)
    reply=asyncio.run(CompatibleClient(configuration(),controller).complete([],[],max_completion_tokens=2048))
    assert len(calls)==1 and (reply.input_tokens,reply.output_tokens)==(1000,200)
    # 400 ordinary input, 600 cached input, 200 total output including reasoning.
    assert read_spend(controller.spend_path)['api']==Decimal('0.000146')


@pytest.mark.parametrize('field',['prompt_tokens','completion_tokens','prompt_tokens_details','completion_tokens_details'])
def test_missing_required_usage_stops_and_retains_uncertain_commitment(monkeypatch,tmp_path,field):
    from qi_harness.client import CompatibleClient
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_AUTH_NOT_REAL_874')
    payload=response();del payload['usage'][field]
    install_response(monkeypatch,payload);controller=budget(tmp_path)
    with pytest.raises(RuntimeError,match='usage|reconcil'):
        asyncio.run(CompatibleClient(configuration(),controller).complete([],[],max_completion_tokens=2048))
    state=json.loads(controller.reservations_path.read_text())
    assert state['stop'] and any(row['uncertain'] for row in state['pending'].values())
    assert not controller.spend_path.exists()


def test_fake_key_redacted_from_reply_and_all_artifacts(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    from qi_harness.transcripts import write_transcript
    fake='P5C_FAKE_SECRET_ECHO_271828'
    monkeypatch.setenv('QI_PILOT_API_KEY',fake)
    payload=response();payload['choices'][0]['message']['content']='Bearer '+fake
    install_response(monkeypatch,payload);controller=budget(tmp_path)
    instance=CompatibleClient(configuration(),controller)
    reply=asyncio.run(instance.complete([],[],max_completion_tokens=2048))
    assert fake not in repr(reply)
    write_transcript(tmp_path/'transcript.json',{'reply':reply.content},secrets=(fake,),max_bytes=4096)
    from qi_harness.config import SOLVER_ENV
    assert fake not in repr(SOLVER_ENV) and 'QI_PILOT_API_KEY' not in SOLVER_ENV
    for path in tmp_path.rglob('*'):
        if path.is_file():assert fake.encode() not in path.read_bytes()


def test_cached_token_price_exact_and_invalid_counts():
    from qi_harness.budget import PriceBook
    book=PriceBook(MODELS)
    assert book.cost('gpt-6-sol',1000000,1000000,cached_tokens=500000)==Decimal('11.1')
    for cached in (-1,1000001,True):
        with pytest.raises(ValueError):book.cost('gpt-6-sol',1000000,0,cached_tokens=cached)


@pytest.mark.parametrize('smoke,tokens',[(True,160000),(True,200000),(False,600000),(False,750000)])
def test_smoke_and_model_eighty_percent_and_hard_cap_refuse(tmp_path,smoke,tokens):
    controller=budget(tmp_path,smoke=smoke)
    with pytest.raises(RuntimeError):controller.reserve('gpt-6-sol',0,tokens)
    assert not controller.spend_path.exists()


def test_model_cap_accounts_inflight_and_total(tmp_path):
    controller=budget(tmp_path)
    first=controller.reserve('gpt-6-sol',0,500000) # $5 committed, below $6 stop.
    with pytest.raises(RuntimeError):controller.reserve('gpt-6-sol',0,100000) # $6 boundary.
    controller.cancel(first)
    assert controller.reserve('gpt-6-sol',0,500000)


def test_actual_cost_at_stop_boundary_logged_in_full(tmp_path):
    from scripts.budget_gate import read_spend
    controller=budget(tmp_path,smoke=True)
    reservation=controller.reserve('gpt-6-sol',0,100000)
    result=controller.settle(reservation,0,160000,cached_tokens=0)
    assert result.stop_required
    assert read_spend(controller.spend_path)['api']==Decimal('1.6')
    with pytest.raises(RuntimeError):controller.reserve('gpt-6-luna',1,1)


@pytest.mark.parametrize('details,value',[
    ('prompt_tokens_details',{'cached_tokens':1001}),
    ('prompt_tokens_details',{'cached_tokens':-1}),
    ('prompt_tokens_details',{}),
    ('completion_tokens_details',{'reasoning_tokens':201}),
    ('completion_tokens_details',{'reasoning_tokens':True}),
    ('completion_tokens_details',{}),
])
def test_invalid_or_missing_detail_usage_refused(monkeypatch,tmp_path,details,value):
    from qi_harness.client import CompatibleClient
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_AUTH_NOT_REAL_875')
    payload=response();payload['usage'][details]=value
    install_response(monkeypatch,payload);controller=budget(tmp_path)
    with pytest.raises(RuntimeError,match='usage|reconcil'):
        asyncio.run(CompatibleClient(configuration(),controller).complete([],[],max_completion_tokens=2048))
    state=json.loads(controller.reservations_path.read_text())
    assert state['stop'] and any(row['uncertain'] for row in state['pending'].values())


def test_dry_run_has_no_key_network_or_budget_effect(monkeypatch,tmp_path):
    from qi_harness import client as module
    def forbidden(*args,**kwargs):raise AssertionError('dry run side effect')
    monkeypatch.setattr(module,'read_key',forbidden)
    monkeypatch.setattr(module,'build_opener',forbidden)
    controller=budget(tmp_path)
    reply=asyncio.run(module.CompatibleClient(configuration(dry_run=True),controller).complete([],[],max_completion_tokens=8))
    assert 'dry-run' in reply.content
    assert not controller.spend_path.exists() and not controller.reservations_path.exists()


def test_fake_key_redacted_from_tool_arguments(monkeypatch,tmp_path):
    from qi_harness.client import CompatibleClient
    fake='P5C_FAKE_SECRET_TOOL_314159'
    monkeypatch.setenv('QI_PILOT_API_KEY',fake)
    payload=response();payload['choices'][0]['message']['tool_calls']=[{
        'id':'call1','type':'function','function':{'name':'write_file','arguments':json.dumps({'content':fake})}}]
    install_response(monkeypatch,payload)
    reply=asyncio.run(CompatibleClient(configuration(),budget(tmp_path)).complete([],[],max_completion_tokens=2048))
    assert fake not in repr(reply)
    for path in tmp_path.rglob('*'):
        if path.is_file():assert fake.encode() not in path.read_bytes()


@pytest.mark.parametrize('field,value',[('prompt_tokens',True),('completion_tokens',-1),('completion_tokens',1.5)])
def test_invalid_usage_counts_refused(monkeypatch,tmp_path,field,value):
    from qi_harness.client import CompatibleClient
    monkeypatch.setenv('QI_PILOT_API_KEY','P5C_FAKE_AUTH_NOT_REAL_876')
    payload=response();payload['usage'][field]=value
    install_response(monkeypatch,payload);controller=budget(tmp_path)
    with pytest.raises(RuntimeError,match='usage|reconcil'):
        asyncio.run(CompatibleClient(configuration(),controller).complete([],[],max_completion_tokens=2048))
    state=json.loads(controller.reservations_path.read_text())
    assert state['stop'] and any(row['uncertain'] for row in state['pending'].values())


def test_unpriced_model_refused_before_key_or_dispatch(monkeypatch,tmp_path):
    from qi_harness import client as module
    def forbidden(*args,**kwargs):raise AssertionError('unpriced dispatch/key read')
    monkeypatch.setattr(module,'read_key',forbidden)
    monkeypatch.setattr(module,'build_opener',forbidden)
    with pytest.raises((ValueError,RuntimeError)):
        asyncio.run(module.CompatibleClient(configuration(model='unpriced'),budget(tmp_path)).complete([],[],max_completion_tokens=8))


def test_smoke_cap_includes_other_model_and_inflight(tmp_path):
    controller=budget(tmp_path,smoke=True)
    controller.reserve('gpt-6-sol',0,100000) # $1.
    with pytest.raises(RuntimeError):controller.reserve('gpt-6-luna',0,1200000) # Additional $.6 reaches smoke 80%.


def test_paid_client_requires_pilot_cap_controller(monkeypatch,tmp_path):
    from qi_harness import client as module
    from qi_harness.budget import BudgetController,PriceBook
    def forbidden(*args,**kwargs):raise AssertionError('uncapped paid dispatch/key read')
    monkeypatch.setattr(module,'read_key',forbidden)
    monkeypatch.setattr(module,'build_opener',forbidden)
    generic=BudgetController(PriceBook(MODELS),spend_path=tmp_path/'spend.csv')
    with pytest.raises((ValueError,RuntimeError)):
        asyncio.run(module.CompatibleClient(configuration(),generic).complete([],[],max_completion_tokens=8))
