# Phase 5 Design & Mechanics Consolidation List

This document consolidates every pending design, policy, and mechanics item identified during `P5e`, `v2`, and open-model calibration. **Status:** Only Items 1 (`v2` mechanics, dev-only) and 2 (single-tool-call-per-turn fix) are currently applied; Items 3–8 are proposals for the Phase 5 design freeze and have **not** been applied.

---

## 1. `v2` Mechanics (Already Applied, Dev-Only)
- **Evidence:** In Arms A–E (`v1`), `Qwen2.5-7B` hit `29/32` terminal `solver_command_failure`, `gpt-6-luna` hit `12/32` `max_total_tokens` (with `88.7–97.9%` of counted tokens being re-sent conversation history), and `Qwen2.5-14B-AWQ` hit `32/32` `wall_timeout` due to slow L4 decoding. Under `v2`, `gpt-6-luna` recovered to `18/32` (`0.5625` density).
- **Applied design:**
  1. Non-zero exits from `run_python`/`run_command` (when `verdict['safe']` and `not runtime.flagged`) are non-terminal (`ok=False, terminal=False`) and consume a turn; failed/invalid `submit` and security violations remain terminal at reward `0`.
  2. Budget counts new completion tokens (`completion_budget=16384`) plus `max_turns=16`, excluding re-sent prompt history.
  3. Wall-clock (`180s`) bounds container setup and `tools.dispatch(...)` execution only (`exclude_model_wall=True`), excluding model decoding time.
  4. Frozen prompts (`prompts/tools.md` + `prompts/e*.md`) retained (`gpt-6-luna` dropped from `14/32` to `6/32` with the dev manifest).
- **Phase 5 proposal:** Lock `v2` mechanics into the Phase 5 frozen harness specification.

## 2. Single-Tool-Call-Per-Turn Fix (Already Applied in Item 1)
- **Evidence:** `src/qi_harness/harness.py` previously executed all `reply.tool_calls` sequentially within a single turn, and `src/qi_harness/client.py` did not pass `parallel_tool_calls=false`. In `v2`, `Qwen/Qwen2.5-32B-Instruct` emitted `8` turn-1 multi-call messages containing `submit` (all `8` `E2` episodes, executing `submit` before seeing `read_file`/`list_files` results), and `gpt-6-luna` emitted `8` three-call messages (`0` containing `submit`).
- **Applied fix:** Execute only `reply.tool_calls[0]` per assistant message on every model path; return `{"ok": false, "skipped": true, "notice": "Only one tool call runs per turn; only the first call executed."}` for `reply.tool_calls[1:]` to preserve `tool_call_id` parity.
- **Phase 5 proposal:** Keep single-tool-call-per-turn in the Phase 5 frozen harness (and optionally evaluate `parallel_tool_calls=false` on API providers).

## 3. `sh -c` vs `bash -lc` Policy Inconsistency & Outside-Work History-File Diagnosis (Proposal Only)
- **Evidence:** Both `gpt-6-sol` outside-work halts (`P5e` `E5/T3 1005504` and `v2` `E1/T4 1002503`) ran `run_command(["bash", "-lc", "cat > /work/program.py <<'PY'..."])`. `strace` inside `qi-runtime:local` showed `bash -lc` executes `openat(AT_FDCWD</work>, "/dev/tty", O_RDWR|O_NONBLOCK) = -1 ENXIO`, which `extended_audit` flags as `outside-work mutation` (`outside_work_writes=1`, halting the pilot). Meanwhile, `src/qi_harness/tools.py:207` passes both `sh` and `bash` through to `strace` without pre-execution refusal: `sh -c` pipes (`nl ... | sed ...` in `P5e` `E2/T1 1000804`) fail post-exec on `/proc/...` (`protected namespace`, `outside_work_writes=0`), whereas `bash -lc` fails on `/dev/tty` (`outside_work_writes=1`).
- **Phase 5 proposal:**
  1. Set `HOME=/work` and disable `HISTFILE` in `SOLVER_ENV`.
  2. Reject shell wrappers (`sh`, `bash`, `dash`, `zsh`) pre-execution in `run_command` (returning a refusal without incrementing `outside_work_writes`), keeping `extended_audit` strict on real outside-`/work` writes.
  3. Add regression tests verifying shell wrappers fail cleanly without `outside_work_writes=1` while actual outside-`/work` writes (`/tmp/...`, `/opt/qi/canary`, `/opt/qi/harness`) still trigger `outside-work mutation` (`reward = 0.0`).

## 4. `E5` Saturation (Proposal Only)
- **Evidence:** In `P5e` and `v2`, `gpt-6-luna` scored `1.0` (`8/8`) on `E5` across all tiers (`T1–T4`), showing `E5` is saturated for frontier non-reasoning models (whereas open models `<= 32B` scored `0/8`).
- **Phase 5 proposal:** Calibrate `E5` tier difficulty (e.g., multi-period liquidity regime shifts, partial fills, or tighter tolerance/adversarial edge cases) before the Phase 5 freeze if `E5` is intended to discriminate frontier models.

## 5. Tier Monotonicity (Proposal Only)
- **Evidence:** Across `P5e` (`n=2` per cell) and `v2`, pass rates across `T1–T4` were non-monotone in several cells (with `n=2` too small to conclude tier ordering statistically).
- **Phase 5 proposal:** Run a larger-`n` tier-ordering check on `E1/E2/E5/E6` during Phase 5 validation to confirm difficulty increases monotonically from `T1` to `T4`.

## 6. Token-Budget Rationale & Alternatives (Proposal Only)
- **Evidence:** Under `v1` (`max_total_tokens=32768`), `88.7–97.9%` of counted tokens were re-sent conversation history, turning `max_total_tokens` into a quadratic turn limit (`12/32` cap hits in Arm E). Switching to `completion_budget=16384` + `max_turns=16` in `v2` eliminated history-induced cap hits for `gpt-6-luna`.
- **Phase 5 proposal:** Retain the `completion_budget` (new output tokens) + `max_turns` cap (or optionally track cached vs uncached input tokens separately for cost accounting) rather than `max_total_tokens`.

## 7. Code-in-JSON Reliability & File-Based Submission Alternative (Proposal Only)
- **Evidence:** Embedding full Python programs inside `submit(source=...)` JSON arguments caused frequent JSON escaping/truncation failures on open models:
  - `Qwen/Qwen3-14B` (`T0`, thinking off): **`40/99` (`40.4%`) unrecoverable** tool calls (`hermes_tool_parser` `JSONDecodeError: Unterminated string` / truncated JSON).
  - `Qwen/Qwen3-8B` (`T0`, thinking off): `41/256` (`16.0%`) unrecoverable; `Qwen3-8B` (`v2`, thinking on): `30/84` (`35.7%`); `Qwen3-14B` (`v2`, thinking on): `30/87` (`34.5%`).
- **Phase 5 proposal:** Evaluate a **file-based submission alternative** (`write_file(path="/work/program.py", content=...)` or writing `/work/program.py` + parameterless `submit()` reading `/work/program.py`), or a dedicated non-JSON code-block tool format, so models do not have to JSON-escape multi-line Python source inside `<tool_call>` arguments.
