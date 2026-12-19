"""Loopback-only OpenAI-compatible client for tunneled local/remote vLLM endpoints."""
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import re
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

from qi_harness.client import (
    ProviderError,
    ProviderTimeout,
    Reply,
    ToolCall,
    _NoRedirect,
    read_key,
)

_TOOL_CALL_BLOCK_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)
_VALID_JSON_ESCAPES = set('"\\/bfnrtu')


def _repair_json_strings(text: str) -> str:
    """Repair only string quoting (single quotes) and unescaped control chars inside string literals."""
    out = []
    i = 0
    n = len(text)
    quote = None
    while i < n:
        ch = text[i]
        if quote is None:
            if ch in ('"', "'"):
                quote = ch
                out.append('"')
            else:
                out.append(ch)
            i += 1
        else:
            if ch == "\\" and i + 1 < n:
                nxt = text[i + 1]
                if quote == "'" and nxt == "'":
                    out.append("'")
                elif quote == "'" and nxt == '"':
                    out.append('\\"')
                elif nxt in _VALID_JSON_ESCAPES:
                    out.append("\\" + nxt)
                else:
                    out.append("\\\\" + nxt)
                i += 2
            elif ch == quote:
                quote = None
                out.append('"')
                i += 1
            elif ch == '"':
                out.append('\\"')
                i += 1
            elif ch == "\n":
                out.append("\\n")
                i += 1
            elif ch == "\r":
                out.append("\\r")
                i += 1
            elif ch == "\t":
                out.append("\\t")
                i += 1
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _extract_fallback_tool_calls(content: str, turn: int, repairs: list, stats: dict) -> list[ToolCall]:
    """Parse <tool_call>...</tool_call> blocks when vLLM hermes parser returns tool_calls=[]."""
    if "<tool_call>" not in content:
        return []
    blocks = _TOOL_CALL_BLOCK_RE.findall(content)
    if not blocks:
        # Unclosed <tool_call> (e.g. truncated mid-JSON)
        stats["emitted"] += content.count("<tool_call>")
        stats["unrecoverable"] += content.count("<tool_call>")
        return []
    calls = []
    for idx, block in enumerate(blocks):
        stats["emitted"] += 1
        obj = None
        try:
            obj = json.loads(block)
            if isinstance(obj, dict) and isinstance(obj.get("name"), str) and isinstance(obj.get("arguments"), dict):
                stats["parsed_native"] += 1
            else:
                obj = None
        except Exception:
            obj = None
        if obj is None:
            repaired = _repair_json_strings(block)
            try:
                cand = json.loads(repaired)
                if isinstance(cand, dict) and isinstance(cand.get("name"), str) and isinstance(cand.get("arguments"), dict):
                    obj = cand
                    stats["repaired"] += 1
                    repairs.append(
                        {
                            "turn": turn,
                            "call_index": idx,
                            "tool": cand["name"],
                            "before_sha256": hashlib.sha256(block.encode("utf-8")).hexdigest(),
                            "after_sha256": hashlib.sha256(repaired.encode("utf-8")).hexdigest(),
                        }
                    )
            except Exception:
                obj = None
        if obj is None:
            stats["unrecoverable"] += 1
            continue
        calls.append(ToolCall(f"repaired_{turn}_{idx}", obj["name"], obj["arguments"]))
    return calls


class LocalVLLMClient:
    """Client for a vLLM OpenAI-compatible server reached over a literal loopback SSH tunnel."""

    def __init__(self, base_url, model, key_env_name="QI_VLLM_API_KEY", *, timeout_seconds=300, prompt_override=None, enable_thinking=None):
        u = urlsplit(base_url)
        if u.scheme != "http" or u.hostname not in ("127.0.0.1", "::1") or u.username or u.password or u.query or u.fragment:
            raise ValueError("vLLM client requires literal loopback HTTP URL (e.g. http://127.0.0.1:8000/v1)")
        if not model:
            raise ValueError("model required")
        if key_env_name != "QI_VLLM_API_KEY":
            raise ValueError("QI_VLLM_API_KEY env var required")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.key_env_name = key_env_name
        self.timeout_seconds = timeout_seconds
        self.prompt_override = prompt_override
        self.enable_thinking = enable_thinking
        self.stop_required = False
        self.usage_unknown = False
        self._secrets = []
        self.events = []
        self._turn = 0
        self.repairs = []
        self.tool_stats = {"emitted": 0, "parsed_native": 0, "repaired": 0, "unrecoverable": 0}

    def redact(self, value):
        if isinstance(value, str):
            for secret in self._secrets:
                value = value.replace(secret, "[REDACTED]")
            return value
        if isinstance(value, list):
            return [self.redact(v) for v in value]
        if isinstance(value, dict):
            return {self.redact(k): self.redact(v) for k, v in value.items()}
        return value

    async def complete(self, messages, tools, *, max_completion_tokens):
        if type(max_completion_tokens) is not int or max_completion_tokens <= 0:
            raise ValueError("positive completion limit required")
        self._turn += 1
        body = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "max_completion_tokens": max_completion_tokens,
            "stream": False,
        }
        if self.enable_thinking is not None:
            body["chat_template_kwargs"] = {"enable_thinking": bool(self.enable_thinking)}
        raw = json.dumps(body, allow_nan=False).encode()
        if len(raw) > 2_097_152:
            raise ValueError("request exceeds bound")
        request_id = uuid.uuid4().hex
        for attempt in range(1, 4):
            meta = {
                "attempt": attempt,
                "request_id": request_id,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }
            key = read_key(self.key_env_name)
            if key not in self._secrets:
                self._secrets.append(key)

            def request():
                opener = build_opener(ProxyHandler({}), _NoRedirect())
                req = Request(
                    self.base_url + "/chat/completions",
                    data=raw,
                    headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
                )
                try:
                    with opener.open(req, timeout=self.timeout_seconds) as response:
                        data = response.read(2_097_153)
                    if len(data) > 2_097_152:
                        raise RuntimeError("bounded response exceeded")
                    return json.loads(data)
                except HTTPError as error:
                    lookahead = max((len(secret.encode()) for secret in self._secrets), default=0)
                    try:
                        error_bytes = error.read(16385 + lookahead)
                    except Exception as body_error:
                        raise ProviderError(
                            error.code,
                            {"body": "", "body_unavailable": True, "body_read_error": type(body_error).__name__},
                        ) from None
                    bounded_body = self.redact(error_bytes.decode("utf-8", errors="replace"))
                    bounded_body = bounded_body.encode("utf-8")[:16384].decode("utf-8", errors="ignore")
                    detail = {"body": bounded_body, "body_truncated": len(error_bytes) > 16384}
                    try:
                        payload = json.loads(bounded_body).get("error", {})
                        detail.update(
                            {name: self.redact(str(payload[name]))[:1024] for name in ("code", "type", "message") if name in payload}
                        )
                    except Exception:
                        detail["message"] = "bounded error body is not parseable JSON"
                    raise ProviderError(error.code, detail) from None
                except TimeoutError:
                    raise ProviderTimeout("network timeout; details omitted") from None
                except URLError as error:
                    if isinstance(error.reason, TimeoutError):
                        raise ProviderTimeout("network timeout; details omitted") from None
                    raise RuntimeError("vllm transport failed; response/headers omitted") from None
                except Exception:
                    raise RuntimeError("vllm transport failed; response/headers omitted") from None

            try:
                data = await asyncio.to_thread(request)
            except BaseException as error:
                if isinstance(error, ProviderError) and error.status == 400:
                    msg = str(error.detail.get("message") or error.detail.get("body") or "")
                    m = re.search(r"maximum context length is (\d+) tokens.*?(\d+) in the messages", msg)
                    if m and attempt < 3:
                        max_ctx, used_ctx = int(m.group(1)), int(m.group(2))
                        avail = max_ctx - used_ctx - 16
                        if avail >= 64 and avail < body["max_completion_tokens"]:
                            body["max_completion_tokens"] = avail
                            raw = json.dumps(body, allow_nan=False).encode()
                            self.events.append({**meta, "error": "context_clamp_retry", "avail_completion": avail, "status": 400, "transient": True, "will_retry": True})
                            continue
                transient = (
                    isinstance(error, ProviderError) and error.status in (429, 500, 502, 503, 504)
                ) or isinstance(error, ProviderTimeout)
                retry = transient and attempt < 3
                self.events.append(
                    {
                        **meta,
                        "error": str(error) if isinstance(error, ProviderError) else type(error).__name__,
                        "status": getattr(error, "status", None),
                        "transient": transient,
                        "will_retry": retry,
                    }
                )
                if retry:
                    await asyncio.sleep(attempt)
                    continue
                raise
            break

        usage = data["usage"]
        self.events.append({**meta, "usage": self.redact(usage), "cost_usd": "0"})
        message = self.redact(data["choices"][0]["message"])
        native_calls = message.get("tool_calls") or []
        calls = []
        if native_calls:
            for call in native_calls:
                self.tool_stats["emitted"] += 1
                function = call["function"]
                raw_args = function["arguments"]
                if isinstance(raw_args, str):
                    try:
                        arguments = json.loads(raw_args)
                        self.tool_stats["parsed_native"] += 1
                    except Exception:
                        repaired = _repair_json_strings(raw_args)
                        arguments = json.loads(repaired)
                        self.tool_stats["repaired"] += 1
                        self.repairs.append(
                            {
                                "turn": self._turn,
                                "call_index": len(calls),
                                "tool": function["name"],
                                "before_sha256": hashlib.sha256(raw_args.encode("utf-8")).hexdigest(),
                                "after_sha256": hashlib.sha256(repaired.encode("utf-8")).hexdigest(),
                            }
                        )
                else:
                    arguments = raw_args
                    self.tool_stats["parsed_native"] += 1
                if not isinstance(arguments, dict):
                    raise ValueError("object tool arguments required")
                calls.append(ToolCall(call["id"], function["name"], arguments))
        else:
            content_str = message.get("content") or ""
            calls = _extract_fallback_tool_calls(content_str, self._turn, self.repairs, self.tool_stats)

        return Reply(
            content=message.get("content") or "",
            tool_calls=tuple(calls),
            input_tokens=usage["prompt_tokens"],
            output_tokens=usage["completion_tokens"],
        )
