"""Independent P2B_PROMPT21 request contracts; synthetic HTTP only.

Authored by /root/contract_tests before the production contract correction.
"""
import asyncio
from copy import deepcopy
from decimal import Decimal
from io import BytesIO
import json
from urllib.error import HTTPError

import pytest

from qi_harness.budget import BudgetController, PriceBook
from qi_harness.client import ClientConfig, CompatibleClient, ProviderError
from scripts.budget_gate import read_spend


PRICES = {
    'gpt-6-luna': {'input_per_million': '0.10', 'output_per_million': '0.50', 'cached_input_per_million': '0.01'},
    'gpt-6-sol': {'input_per_million': '2', 'output_per_million': '10', 'cached_input_per_million': '0.20'},
}
TOOLS = [{'type': 'function', 'function': {'name': 'read_file', 'description': 'Read public file',
          'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}}, 'required': ['path'], 'additionalProperties': False}}}]


def make_client(monkeypatch, tmp_path, model, opener):
    from qi_harness import client as module
    monkeypatch.setenv('QI_PILOT_API_KEY', 'P5C2_FAKE_SECRET_161803398')
    monkeypatch.setattr(module, 'build_opener', lambda *args: opener)
    controller = BudgetController(PriceBook(PRICES), spend_path=tmp_path/'spend.csv', pilot_caps=True)
    return CompatibleClient(ClientConfig('https://api.openai.com/v1', model, 'QI_PILOT_API_KEY', confirm_spend=True), controller), controller


@pytest.mark.parametrize('model,expected_cost', [('gpt-6-luna', '0.000146'), ('gpt-6-sol', '0.00292')])
def test_owner_wire_contract_and_reasoning_usage(monkeypatch, tmp_path, model, expected_cost):
    requests = []
    payload = {'choices': [{'message': {'content': None, 'tool_calls': [{'id': 'call_1', 'type': 'function',
               'function': {'name': 'read_file', 'arguments': '{"path":"input.json"}'}}]}}],
               'usage': {'prompt_tokens': 1000, 'completion_tokens': 200, 'total_tokens': 1200,
                         'prompt_tokens_details': {'cached_tokens': 600},
                         'completion_tokens_details': {'reasoning_tokens': 150}}}
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, limit): return json.dumps(payload).encode()
    class Opener:
        def open(self, request, timeout):
            requests.append(json.loads(request.data))
            return Response()
    instance, controller = make_client(monkeypatch, tmp_path, model, Opener())
    tools = deepcopy(TOOLS)
    reply = asyncio.run(instance.complete([{'role': 'user', 'content': 'inspect'}], tools, max_completion_tokens=2048))
    wire = requests[0]
    assert wire.get('max_completion_tokens') == 2048
    assert 'max_tokens' not in wire
    assert wire.get('reasoning_effort') == 'none'
    assert wire['tools'] == TOOLS and tools == TOOLS
    assert reply.output_tokens == 200
    assert read_spend(controller.spend_path)['api'] == Decimal(expected_cost)
    assert reply.tool_calls[0].arguments == {'path': 'input.json'}


@pytest.mark.parametrize('status,body', [
    (400, 'plain rejection P5C2_FAKE_SECRET_161803398 ' + 'x'*20000),
    (429, json.dumps({'error': {'message': 'busy P5C2_FAKE_SECRET_161803398 ' + 'x'*20000}})),
    (503, '<html>temporarily unavailable P5C2_FAKE_SECRET_161803398</html>'),
])
def test_non_2xx_retains_redacted_bounded_body(monkeypatch, tmp_path, status, body):
    class Opener:
        def open(self, request, timeout):
            raise HTTPError(request.full_url, status, 'synthetic error', {}, BytesIO(body.encode()))
    instance, controller = make_client(monkeypatch, tmp_path, 'gpt-6-luna', Opener())
    with pytest.raises(ProviderError) as raised:
        asyncio.run(instance.complete([], TOOLS, max_completion_tokens=2048))
    detail = raised.value.detail
    assert isinstance(detail.get('body'), str)
    assert body[:12] in detail['body']
    assert 'P5C2_FAKE_SECRET_161803398' not in json.dumps(detail)
    assert len(detail['body'].encode()) <= 16384
    assert isinstance(detail.get('body_truncated'), bool)
    assert detail['body_truncated'] == (len(body.encode()) > 16384)
    assert instance.stop_required and instance.usage_unknown
    assert any('body' in event['error'] for event in instance.events)
    assert 'P5C2_FAKE_SECRET_161803398' not in json.dumps(instance.events)


@pytest.mark.parametrize('model,tokens', [('gpt-6-luna', 8000000), ('gpt-6-sol', 400000)])
def test_lowered_owner_per_model_stop(monkeypatch, tmp_path, model, tokens):
    controller = BudgetController(PriceBook(PRICES), spend_path=tmp_path/'spend.csv', pilot_caps=True)
    with pytest.raises(RuntimeError, match='80 percent|cap'):
        controller.reserve(model, 0, tokens)  # $4, 80% of owner's $5/model cap.


def test_lowered_owner_total_stop_includes_both_models(tmp_path):
    controller = BudgetController(PriceBook(PRICES), spend_path=tmp_path/'spend.csv', pilot_caps=True)
    controller.reserve('gpt-6-luna', 0, 7800000)  # $3.90.
    controller.reserve('gpt-6-sol', 0, 390000)  # $3.90.
    with pytest.raises(RuntimeError, match='80 percent|cap'):
        controller.reserve('gpt-6-luna', 0, 400000)  # Total $8 at owner's 80% stop.
