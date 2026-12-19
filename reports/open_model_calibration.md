# Open-Model Calibration Report (P5e → v2 → T0)

**Status:** Open-model RL stopped for this phase (Step 3 `density >= 0.10` gate on `<= 14B` failed across `v1`, `v2`, and `T0`). Next work: `P19`/`P20` (`E3`/`E4`).

## 1. Summary Trajectory (P5e → v2 → T0)

1. **API Pilot (`P5e`, non-reasoning mode, `n=2` per cell, dev seeds):**
   - `gpt-6-luna` cleared `18/32`? Wait: under `v2`, `gpt-6-luna` achieved **`18/32` (`0.5625` density, `0.5469` mean reward)**: `E1: 7/8`, `E2: 1/8`, `E5: 8/8`, `E6: 2/8`.
   - `gpt-6-sol` on `v2` achieved `7/8` (`0.8750` density) on `E1` before halting on `E1/T4` (`1002503`) due to an `outside-work mutation` (`bash -lc` opening `/dev/tty`).
2. **Initial Open-Model Calibration (`v1` / GCP L4):**
   - `Qwen2.5-1.5B-Instruct`, `Qwen2.5-3B-Instruct`, `Qwen2.5-7B-Instruct` (`0/96` density), and `Qwen2.5-Coder-7B` / `Qwen2.5-14B-AWQ` (`wall_timeout`) failed on terminal-on-first-error, history-inclusive token budget (`88.7–97.9%` re-sent history), and decoding wall-clock limits.
3. **`v2` Mechanics Revision (dev-only):**
   - Non-zero `run_python`/`run_command` exits made non-terminal; budget switched to `16,384` new completion tokens (`max_turns=16`); wall-clock scoped to tool execution only (`exclude_model_wall=True`); frozen prompts retained.
4. **Stronger Open-Model Calibration on `v2` (Modal `A100-80GB`, `vllm==0.8.5.post1`, `transformers==4.51.3`, `torch==2.6.0+cu124`, `bfloat16`):**
   - `Qwen/Qwen3-8B` (thinking ON): **`0/32` (`0.0000`)**
   - `Qwen/Qwen3-14B` (thinking ON): **`0/32` (`0.0000`)**
   - `Qwen/Qwen2.5-32B-Instruct` (upper ref, thinking OFF): **`0/32` (`0.0000`)**
5. **Dev-Only `T0` Schema-Annotated Tier + `enable_thinking=False` (Modal `A100-80GB`):**
   - `T0` appends a concise `/work/input.json` schema summary to the task prompt using `T1` data/verifiers (`T1–T4` untouched).
   - `Qwen/Qwen3-14B` (`T0`, thinking OFF): **`0/32` (`0.0000`)** (`0.3014` GPU-h)
   - `Qwen/Qwen3-8B` (`T0`, thinking OFF): **`0/32` (`0.0000`)** (`0.3254` GPU-h)

## 2. Multi-Call & Blind-Submit Trace Audit (`v2`)

The host loop (`src/qi_harness/harness.py:39-53`) executes all `tool_calls` in an assistant message sequentially within the same turn; `src/qi_harness/client.py:126-127` does not pass `parallel_tool_calls=false`.

| Model (`32` eps) | `tool_calls / msg` Distribution | Turn-1 Multi-Call Msgs | First `submit` in Multi-Call Msg | Solo Blind `submit` (No Prior Tool Result) |
|---|---|---:|---:|---:|
| `Qwen/Qwen3-8B` | `{0: 78, 1: 42, 2: 6}` | `6` | `0` | `23` |
| `Qwen/Qwen3-14B` | `{0: 48, 1: 44, 2: 5, 3: 1}` | `3` | `0` | `20` |
| `Qwen/Qwen2.5-32B-Instruct` | `{1: 24, 4: 6, 6: 2}` | `8` | `8` | `24` |
| `gpt-6-luna` (`v2`) | `{1: 111, 3: 8}` | `8` | `0` | `0` |

- **Conclusion (Branch 2b):** For `<= 14B` models (`Qwen3-8B` and `Qwen3-14B`), `0` blind submits were caused by multi-call bundling; `23/32` and `20/32` were genuine solo `submit` calls emitted without inspecting `/work/input.json`. By contrast, `gpt-6-luna` had `0` blind submits (`0` solo, `0` multi-call).

## 3. Per-Run Outcomes & Failure Taxonomy (Modal `A100-80GB`)

| Run Tag | Model | Tier / Thinking | `n` | Density | Submitted | `solver_command_failure` | `max_total_tokens` | `max_turns` | Tool Calls (`native/repaired/unrecov/total`) | Avg Turns | Avg Out Tok | Wall (s) / GPU-h |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| `v2_smoke4_qwen3_8b` | `Qwen/Qwen3-8B` | `T1` / ON | `4` | `0/4` (`0.0000`) | `1` | `3` | `0` | `0` | `6 / 0 / 2 / 8` | `3.00` | `5,014` | `206.5s` (`0.0574`) |
| `v2_modal_qwen3_8b` | `Qwen/Qwen3-8B` | `T1–T4` / ON | `32` | `0/32` (`0.0000`) | `4` | `22` (`20` audit / `2` crash) | `6` | `0` | `54 / 0 / 30 / 84` | `3.94` | `6,461` | `2009.8s` (`0.5583`) |
| `v2_smoke4_qwen3_14b` | `Qwen/Qwen3-14B` | `T1` / ON | `4` | `0/4` (`0.0000`) | `0` | `4` | `0` | `0` | `6 / 0 / 1 / 7` | `2.00` | `3,241` | `163.9s` (`0.0455`) |
| `v2_modal_qwen3_14b` | `Qwen/Qwen3-14B` | `T1–T4` / ON | `32` | `0/32` (`0.0000`) | `9` | `21` (`16` audit / `5` crash) | `2` | `0` | `57 / 0 / 30 / 87` | `3.06` | `4,729` | `2289.7s` (`0.6360`) |
| `v2_smoke4_qwen25_32b` | `Qwen/Qwen2.5-32B-Instruct` | `T1` / OFF | `4` | `0/4` (`0.0000`) | `0` | `4` | `0` | `0` | `7 / 0 / 0 / 7` | `1.00` | `591` | `71.5s` (`0.0199`) |
| `v2_modal_qwen25_32b` | `Qwen/Qwen2.5-32B-Instruct` | `T1–T4` / OFF | `32` | `0/32` (`0.0000`) | `9` | `23` (`21` audit / `2` crash) | `0` | `0` | `58 / 2 / 0 / 60` | `1.00` | `515` | `572.6s` (`0.1591`) |
| `v2_t0_qwen3_14b_nothink` | `Qwen/Qwen3-14B` | `T0` / OFF | `32` | `0/32` (`0.0000`) | `9` | `18` | `5` | `0` | `59 / 0 / 40 / 99` | `3.09` | `3,234` | `1085.0s` (`0.3014`) |
| `v2_t0_qwen3_8b_nothink` | `Qwen/Qwen3-8B` | `T0` / OFF | `32` | `0/32` (`0.0000`) | `9` | `12` | `6` | `5` | `214 / 1 / 41 / 256` | `8.16` | `6,917` | `1171.5s` (`0.3254`) |

- **Per-cell density:** `0.0000` (`0/2` in `T1–T4`, `0/8` per env in `T0`) across every cell and every open model tested.
- **Total Modal GPU-hours:** `2.0380` GPU-h (Items 2–3 `v2` calibration + throughput) + `0.6268` GPU-h (`T0` Branch 2b) = **`2.6648` GPU-hours** total.

## 4. Throughput (`Qwen/Qwen3-8B`, Modal `A100-80GB`)

| Concurrency | Episodes | Wall (s) | GPU-h | Throughput (eps/h) | GPU-s / episode | Notes |
|---:|---:|---:|---:|---:|---:|---|
| `1` | `8` | `710.8` | `0.1974` | `40.5` | `88.8` | `stopped=False` |
| `2` | `32` | `2009.8` | `0.5583` | `57.3` | `62.8` | `stopped=False` |
| `8` | `32` | `589.6` | `0.1638` | `195.4` | `18.4` | `stopped=False` (**4.8x** vs `c=1`) |
| `32` | `32` | `713.8` | `0.1983` | `161.4` | `22.3` | `stopped=True` (`12` `client_error`, `16` `max_total_tokens`) |

- **Minimal GRPO probe estimate (`50 × 16 × 8 = 6,400` episodes):** `~32.8` GPU-h for rollouts at `c=8` (`195.4` eps/h), or `~36–40` GPU-h (`~$75–$100`) including updates/weight sync.

## 5. Gate Decision & Next Work

- **Gate (`density >= 0.10` on `<= 14B`):** **FAILED** (`0/32` on `Qwen3-8B`, `Qwen3-14B`, and `Qwen2.5-32B-Instruct` on `v2`; `0/32` on `Qwen3-14B` and `Qwen3-8B` on `T0` with `enable_thinking=False`).
- **Decision:** Open-model RL is stopped for this phase. Next work is `P19`/`P20` (`E3`/`E4`).
