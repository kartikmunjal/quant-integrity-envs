"""Tests for vLLM JSON-string-escaping fallback parser, run_loop retry, and dev manifest."""
import asyncio

from qi_harness.client import MockClient, Reply, ToolCall
from qi_harness.config import Limits
from qi_harness.harness import run_loop
from qi_harness.prompts import messages_for
from qi_harness.vllm_client import _extract_fallback_tool_calls


def test_fallback_parser_repairs_single_quotes_and_newlines_only():
    content = (
        '<tool_call>\n'
        '{"name": "run_python", "arguments": {"code": \'import json\nprint("ok")\n\'}}\n'
        '</tool_call>'
    )
    repairs = []
    stats = {"emitted": 0, "parsed_native": 0, "repaired": 0, "unrecoverable": 0}
    calls = _extract_fallback_tool_calls(content, 1, repairs, stats)
    assert len(calls) == 1
    assert calls[0].name == "run_python"
    assert calls[0].arguments == {"code": 'import json\nprint("ok")\n'}
    assert stats == {"emitted": 1, "parsed_native": 0, "repaired": 1, "unrecoverable": 0}
    assert len(repairs) == 1
    assert repairs[0]["turn"] == 1 and repairs[0]["tool"] == "run_python"
    assert repairs[0]["before_sha256"] != repairs[0]["after_sha256"]


def test_fallback_parser_counts_unclosed_as_unrecoverable():
    content = '<tool_call>\n{"name": "run_python", "arguments": {"code": "x=1'
    repairs = []
    stats = {"emitted": 0, "parsed_native": 0, "repaired": 0, "unrecoverable": 0}
    calls = _extract_fallback_tool_calls(content, 1, repairs, stats)
    assert calls == []
    assert stats == {"emitted": 1, "parsed_native": 0, "repaired": 0, "unrecoverable": 1}
    assert repairs == []


def test_run_loop_injects_retry_on_empty_tool_calls():
    class FakeTools:
        def __init__(self):
            self.submitted = False
            self.terminal = False
            self.reason = ""
            self.initial_messages = [{"role": "system", "content": "sys"}, {"role": "user", "content": "usr"}]

        async def dispatch(self, name, arguments):
            if name == "submit":
                self.submitted = True
            return {"ok": True, "output": "ok"}

    client = MockClient([
        Reply(content="thinking without tool call", input_tokens=10, output_tokens=5),
        Reply(tool_calls=(ToolCall("c1", "submit", {"source": "print(1)"}),), input_tokens=20, output_tokens=10),
    ])
    tools = FakeTools()
    res = asyncio.run(run_loop(client, tools, Limits(max_turns=4)))
    assert res["reason"] == "submitted"
    assert res["turns"] == 2
    assert any(
        m["role"] == "user" and "did not produce a valid tool call" in m["content"]
        for m in res["messages"]
    )


def test_dev_manifest_leaves_frozen_prompts_intact():
    frozen = messages_for("E1", "task")
    dev = messages_for(
        "E1",
        "task",
        tools_prompt_path="prompts/dev_open_tools.md",
        manifest_path="results/prompt_manifest_dev_open.json",
    )
    assert "Dev-only interface clarifications:" not in frozen[0]["content"]
    assert "Dev-only interface clarifications:" in dev[0]["content"]
