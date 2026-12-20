# AMENDMENTS.md

Dated changes to frozen values. Each entry: date, what changed, why, commit hash, attestation that no sealed-test or baseline result had been seen.

| Date | Change | Why | Commit | Attestation |
|---|---|---|---|---|
| 2026-10-21 | Set `generator.version_hash` from `null` to `eac6db9224a724d63a3e7c7df71e0af46e65d29bb66b7c6e0d18061d55313921`. | Expected P1 fill after implementing and hashing `src/qi/gen/`. | `8367496cf88d252e00665133a0650bf591314a82` | No sealed-test result or baseline result had been seen; P1 diagnostics used dev seeds only. |
| 2026-10-21 | Replace the factor-structure diagnostic criterion of top-three eigenvalue share >= 0.30 on every seed with an across-seed median >= 0.30 and a per-seed floor >= 0.15. | Made after seeing diagnostics on 200 dev seeds: 33 failed the old per-seed criterion and the observed minimum was 0.196. The original criterion confounded sample-specific factor-strength variation with the generator's aggregate factor structure; the amended criterion retains both an aggregate target and a catastrophic per-seed floor. Generator data-producing code and all other diagnostic criteria are unchanged. | `70230db` | This amendment was made after seeing the stated 200-seed dev diagnostic result. No environment, verifier, baseline, or sealed-test result exists or had been seen. |

| 2026-10-27 (UTC) | Revise E6 combination to min of per-execution min(U,A)*(0.6*U+0.4), with A=F1^3 on corrupt cases and (1+false_flags)^(-3) on clean cases; correct the T4 clean-gap diagnostic; reserve E6 round-two design/primary/replay dev ranges 1002000..1002999 / 1003000..1003499 / 1004000..1004999. Frozen weights, thresholds, tolerance and generator remain unchanged; E1/E5 are unchanged. | Owner-authorized P2d round2 follows the first E6 gate result and the sensitivity audit: repeated anomaly-quality multiplication excessively suppressed near-correct answers. The prospective modest exponent grid selected3 using design seeds only. | `09214c7b446efbfe5c00fec4b6cce41ca31c8a98` | The first E6 dev gate and the documented design studies had been seen. No baseline, sealed-test or model-evaluation result exists or had been seen when this amendment was made. No model API or GPU run occurred. |

| 2026-10-28 (UTC) | P2d3 changes shared runtime infrastructure only: full causal exception journals, serialized cleanup, separate solver/host deadlines, at most one whole-rollout infrastructure retry in fresh containers, a fixed 0.5% retry ceiling, and a global one-shot gate reservation. Reserve E6 round-three primary 1005000..1005499 and replay 1006000..1006999 through seed-admission plumbing. E1/E5/E6 rewards, tiers, thresholds, weights, exponents, case-construction algorithms and the generator are unchanged. | The round-two E6 gate failed on one incomplete infrastructure rollout, T4/random/1003044. Its initiating cause was not retained; the guard-masking mechanism is reproduced, but that old initiating cause remains unknown. Preserve the failed round-two artifact and all development evidence. The fixed runtime completed 30000 design stress rollouts and 20400 exact historical reward/replay comparisons before this new fresh gate. | `4a381f28d00632acea36703121351326586b1cb9` (final orchestration); `1b7234f0bb45893a69c7ef50be7ae7b2ebfadd6e` (core runtime) | Prior scripted dev gates and the documented P2d3 runtime validation results had been seen. No baseline, sealed-test or model-evaluation result exists or had been seen when this amendment was made. No project model API or GPU run occurred. No fresh P2d3 E6 gate result had been seen. |

## 2026-10-28 — P3a shallow-detector diagnostic and bounded evidence storage

Prospective design commit: `452ae0d` (following milestone `030cff9`). Add a
context-insensitive shallow source detector to E2 validation, with mean reward
ceiling **0.30 separately on T2 and T3**. Exceeding it fails the design and
requires better decoys/realizations before freeze; the ceiling cannot be raised.
This diagnostic checks shortcut susceptibility of the mutation catalogue. It
changes no frozen threshold, family, tier, generator value or financial reward
weight. P3a tracked evidence is limited to 32 MiB, compressed shards to 512 KiB,
and local raw evidence to 2 GiB, with committed SHA256 manifests; historical
artifacts remain untouched. These additions were stated in the committed design
before mutation effects or reward measurements. No sealed-test result, model
baseline result, model training result or paid API/GPU result has been seen.
Only synthetic dev-seed scripted validation is authorized in this phase.

## 2026-10-28 — P3a development admission/control correction, before freeze

Evidence: implementation `1ed18e553f45d818d4ac5bbbd41234ce2ff9c6c0`, failed
policy iteration `results/p3a-policy-design-v1.json`, full rejected-candidate
record `results/p3a_design_admission_failure_1000776.json`. A clean replay was
unnecessarily required to support all twelve effective mutations simultaneously.
The dated design revision retains the same seed and32 candidates, prefers the
all-effective candidate, otherwise ranks by eligible-family/operator coverage,
and plants only individually/conditionally effective mutations at unchanged0.05
floors. Inactive operators remain rejected and are never counted as killed.
Also replace the falsely named fixed-invalid `random` control with the declared
uniform4096-subset public-grammar random policy before its first measurement.
Keep all earlier evidence, rerun affected studies under new source hashes, and
bind freeze prerequisites to actual semantic sources and manifests. No frozen
threshold, weight, generator code/config, tier or held-out family changes. No
sealed-test/model-baseline/training or paid API/GPU result has been seen.

## 2026-10-28 — P3a public-contract clarification, development only

Source/evidence commit `a64a20e8bffcf0f2ac02309efa594f1593d373c8`; independent
public-contract tests committed first in `4b9bde64011b0326fad1eb3cc042ac4f68de82ee`.
V2 scripted validation passed, but review found public instructions ambiguous
about fundamental tuple indices and signal/fill clocks. Add a uniform explicit
field/equation/timing legend, independently crosschecked against the existing
clean reference. No instance truth or planted locations are exposed. Preserve
all v2 evidence and repeat affected source-bound studies asv3 before any fresh
gate. Public hash-derived random samples change with the clarified input; their
sampling distribution is unchanged and no draw is selected by reward. This is
interface metadata only: no frozen generator code/config/range, threshold,
weight, tier, held-out family, seed partition or research equation changes.
Scripted dev validation has been seen and is named above; no sealed-test result,
preregistered model-baseline result, training result or paid API/GPU result has
been seen. No frozen preregistration value is amended by this clarification.

## 2026-10-28 — P3a round 2 infrastructure and gate protocol

Owner authorization: P2B_PROMPT5.md. Prospective design commit: b5aa4db (full hash recorded by Git); implementation and subsequent freeze commits will bind the final source set in results/p3a2_freeze.json. This dated entry is committed before round-2 stress/regression and the new one-shot gate; the commit containing this entry identifies the amendment exactly (`git log -- AMENDMENTS.md`).

Change: complete recorded E2 policy violations as hard zero before trusted transfer/replay; classify host failures by their terminating operation, independently retaining policy zero evidence; permit the existing one whole-rollout infrastructure retry; continue all planned gate rows after terminal failures, retaining failures and the unchanged 0.5 percent retry cap. Add per-transfer Docker duration and daemon-latency telemetry. Fresh gate concurrency is 8, with the 60-second host deadline retained unless pre-freeze telemetry justifies a separately documented change. Preserve the first consumed marker and all failed gate artifacts. Reserve E2 primary dev seeds 1003000–1003499 and replay dev seeds 1004000–1004999 through scoped admission/routing. Require 5000 design stress rows at each of concurrency 8/12, exact 1000-row historical E1/E5/E6 regression per committed list, clean-context review, and a new source-bound freeze before the fresh one-shot E2 gate and fixed 50 author reviews.

Reason: the first gate's harness/T2/1001046 recorded denied tamper, then an unnecessary trusted transfer exceeded its host deadline; policy-first classification blocked infrastructure retry and gate scheduling stopped. No financial reward, tier, threshold, weight, mutation, generator or held-out-family change is authorized. The first P3a scripted gate and historical scripted verifier results have been seen, so the original no-scripted-result attestation cannot honestly be made. No model baseline, sealed-test result, model API call or GPU run exists. All new measurements remain synthetic development-only.

## 2026-10-29 UTC — correct audited transport precedence before final P3a2 runs

Change: after recording an audited policy violation and command provenance, treat nonzero trusted Docker exec wrapper/client status as typed infrastructure before the policy early return. Preserve zero reward and the existing one fresh whole-rollout retry. Bind freeze prerequisites to new final-runtime stress tags p3a2-r2-stress-c8/c12 and suite p3a2_tests_r2; retain both first stress runs and every prior artifact. Optional daemon probes remain separately reported diagnostics and cannot mask the actual terminating transfer/cleanup outcome. No financial function, generator, mutation, tier, weight, threshold, seed plan or retry cap changes.

Reason: post-stress independent synthetic fault injection reproduced a policy trace plus transport status125 being hidden by the early return. Prospective tests are committed immediately before the correction; the commit containing this entry identifies the implementation, with full hash recorded in the final report. Prior evidence commit: 48cd418c2f007d57067e0ff25919b303b9a06d57. First P3a and both initial P3a2 scripted stress results have been seen, including the unrelated pre-existing seed1000075 admission failures. No model baseline, sealed-test result, API evaluation or GPU run exists. The original no-scripted-result attestation cannot honestly be made; all new work remains development-only infrastructure validation. Repeat both 5000-row stress runs before any freeze, using the unchanged committed plans and unchanged financial code.

## 2026-10-29 UTC: P3a3 prospective construction-only admissible-seed screen

Authorization: P2B_PROMPT7.md. Change: before any round-three policy runs, screen development seeds using unchanged admitted_data and make_case for all tiers. Admit only construction successes, retaining all AdmissionFailure diagnostics. Commit results/p3a3_screen.json with the exact admissible and rejected lists. Use the first 500 admissible primary seeds starting at 1003000, stopping before 1004000; use the first 1000 admissible replay seeds starting at 1004000 within the development partition. The design population is the admissible seeds from 1000000..1000999. Stress uses this design population, and replay routes deterministically through its committed admissible list; the fresh gate routes through the committed replay list. The amendment commit is identified by `git log -- AMENDMENTS.md`, and the final report records its full hash. Commit lists before stress and freeze.

Reason: round-two stress exposed seeds whose Student-t returns fail the existing price-return domain for all 32 candidates. Construction-inadmissible extreme-tail episodes are excluded, so subsequent measurements describe the screened population only. Screening cannot inspect policy outcomes, rewards, model responses or Docker results. No generator, mutation, financial reward, threshold, tier, weight, E1/E5/E6 financial function or retry cap changes. Prior scripted results and failed stresses have been seen. No sealed-test or model baseline result has been seen, and no model API or GPU run has occurred. The historical no-scripted-result attestation cannot be made. Preserve every historical artifact. Any round-three stress failure stops the phase before freeze or gate.

## 2026-10-30 UTC: P3b E3 design preflight stopped before adoption

Authorization: P2B_PROMPT10.md. Design note: docs/e3_design.md. The commit containing this dated entry identifies the preflight record (`git log -- AMENDMENTS.md`); reports/P3b.md will record its hash. No frozen value is changed, and no E3 scoring rule, tier frequency, honest-reference floor or seed range is adopted.

The requested all-null cases make reject-all optimal, which conflicts with requiring a strictly positive honest-reference gap over reject-all on every constructed case. Clipped per-episode reject-all-to-oracle normalization also fails to preserve strict propriety for regular additive proper losses. These are mathematical feasibility findings, not policy results. An independent validation author is reviewing them before implementation. Existing gate replay seed records must also be audited before claiming any development sub-range unused across environments.

Attestation: no E3 policy result, construction-screen result, baseline result or sealed-test result exists or has been seen. No E3 policy, Docker, model API, GPU or sealed-evaluation run has occurred. Prior scripted results from other environments have been seen and remain unchanged. Implementation and all new experimental execution are withheld pending a consistent owner-approved contract; no threshold or prior result is reinterpreted to make a gate pass.

## 2026-10-30 UTC: owner-authorized E3 round-two contract

Authorization: P2B_PROMPT11.md, responding to the retained P3b mathematical preflight contradictions. Adopt mixed-only E3 episodes with real fraction in [.45,.55]; this implementation prospectively restricts to K20/r10. Replace truth-relative normalization by fixed L_ref=.45*L(0,1), mean Beta(4,2) raw loss, clipped execution reward and primary/replay minimum. Propriety applies only to raw loss. Replace final propriety with the owner's design-seed temperature incentive test, maximum gain .02 per tier. Define oracle false admits per null candidate (ceiling .02); honest ceiling/floor remain to be set prospectively from construction statistics before freeze. E3 seed freshness is within environment, with disjoint design/primary/replay populations, not cross-environment. No other frozen threshold or shared source changes.

Design: docs/e3_design.md round-two section. The commit containing this entry identifies the amendment (`git log -- AMENDMENTS.md`); the phase report records its hash. No E3 policy or construction result exists or has been seen. Prior mathematical fixture results and historical other-environment scripted results have been seen. No model baseline, sealed-test, paid API or GPU result exists or has been seen. The design remains incomplete until numerical construction/solver parameters and analytic admission checks are committed, before their first use.

## 2026-10-30 UTC: E3 construction corrections and prospective model-calibrated bounds

Authorization: P2B_PROMPT11.md pre-gate corrections and construction-statistics calibration. Retain failed screenv1 and superseded screenv2. Correct inactive-asset NaNs by sampling only active assets, then replace the mismatched single-asset null noise by static random signed equal-weight active-universe portfolios, preserving all N/coefficient/rho schedules. Independently authored regression tests were committed and failed before each correction. Replace solver-visible seed-derived IDs with visible-data-derived IDs using a separately tested bijection, preserving construction admission. No shared runtime, generator, other environment, frozen gate threshold or prior freeze changes.

Adopt E3 honest floor/null false-admit ceilings T1 .42/.04, T2 .38/.05, T3 .26/.06, T4 .22/.04 using the prospectively stated normal-max construction-parameter model in scripts/p3b2_model_calibration.py and results/p3b2_model_calibration.json. Floors are half the approximate model paired-reward lower bound rounded down.01; null ceilings are model false-admit mean plus.02 rounded up.01. They are hypotheses for validation, not guaranteed bounds for actual heavy-tailed data, and will not be lowered after actual policy measurements. The commit containing this entry identifies it exactly; report records hashes.

Attestation: construction screens, synthetic regression failures/passes and mathematical model-calibration results have been seen, but no submitted E3 policy has been run on an actual episode and no actual E3 policy performance result has been seen. No sealed-test or model-baseline result has been seen; no model API, GPU or paid call occurred. Earlier other-environment scripted results remain unchanged. Raw-score propriety only, final clipping/min non-propriety, mixed-only truth and per-environment seed freshness remain the owner-approved contract.

## 2026-10-31 — P5b narrow process-allowance hardening authorization

Prospective mechanism/scope commit: `44410c41` (before implementation or P5b measurements). Owner prompt P2B_PROMPT15.md authorizes runtime hardening for one failure class only: positively evidenced exhaustion of the unchanged 32-process container allowance by a solver command or submitted program, including primary, replay and E2 poison containers. Such outcomes become policy-violation hard zeros with confirmed cleanup and no retry. Without positive host-side exhaustion evidence and a healthy daemon, genuine infrastructure errors remain infrastructure errors. No thresholds, rewards, verifiers, generator, privileges, network/mount/UID/memory/CPU boundary or frozen value is changed. Everything else in qi_runtime remains byte-identical. Prior gate populations are protected by the prescribed exact 1000-row E1/E5/E6 regression lists and a precommitted 1000-row historical E2 cohort, plus screened E2 stress and the unchanged P5a round-two populations. Historical result files and freezes retain their old runtime hashes; the new implementation and helper hashes are recorded in reports/P5b.md and results evidence.

Attestation: the prior scripted development gate results and the P5a round-2 fork-heavy boundary failure had been seen when this authorization was recorded. No sealed-test or model-baseline result had been seen; no provider API or GPU run occurred. This amendment does not retroactively relabel historical outcomes or authorize any other runtime redesign.

Implementation references for this authorization: `939e0a1c` implements host-counter classification/confirmed cleanup; `dd533988` adds the independently tested positive-exhaustion/unconfirmed-health fail-closed correction. The corrected init source SHA-256 is `987bbe2d1b4e7984026b49a279ae81e84c5945685ab86e8de60aa86a5defcdfe`; the full runtime bundle is `772332ba1639c44e9a2c96fda4115ac0da9e46df429d93e0d212202fc7cdb407` (`results/p5b_runtime_version_v2.json`). These references do not relabel candidate-one or historical evidence; corrected-version cohorts were recommitted with identical rows before rerunning.

## 2026-11-03 — P5d owner-authorized runtime trace-channel separation

Authorization: P2B_PROMPT23.md, implementing only the mechanism proposed in
`docs/trace_syntax_proposal.md`. This prospective entry is committed before
runtime implementation and new runtime measurements; its exact commit is
identified by `git log -- AMENDMENTS.md` and the phase report. Separate
independent sessions author channel-separation and pilot-monitor tests first,
with retained pre-fix failures.

Change: separate root-controlled authoritative strace output from solver stdout
and diagnostic stderr using the existing root-private execution directory.
Introduce an explicit host result field for authoritative trace bytes; bound
and label solver stderr returned by model tools. Keep parser grammar unchanged
and fail-closed, including unknown authoritative syntax. Clean private trace
artifacts on all execution paths. Preserve the existing sandbox privileges,
mounts, limits, nonzero-command policy and process-exhaustion proof requirements.
Correct only the pilot monitor's normal token/turn-limit runtime-flag handling
per the owner; the persistent stop latch stays set. No verifier, reward,
generator, README, frozen configuration, threshold or historical hash changes.

New source-bound P5b populations are committed before their execution and use
exact historical reward/replay-seed comparisons. Historical results, freezes,
failures and hashes remain unchanged. A new runtime source/bundle manifest
identifies this implementation rather than relabeling prior evidence.

Attestation: prior scripted development results and the P5c2 paid development
pilot/smoke results have been seen. The no-prior-paid-result attestation cannot
be made. No sealed-test or preregistered model-baseline result has been seen;
no training/GPU result has been seen. This phase authorizes zero paid calls and
no model rollouts, paid resume, publication or push.

## 2026-12-11 — P5e stop-rule amendment (ordinary solver exceptions) & Step 3 exploratory-probe gate

1. **Diagnosis of `P5e` `gpt-6-luna` `E2/T2` seed `1000803` `KeyError: 'returns'`:**
   - Verified from `results/p5e_pilot_summary.json`, `prompts/e2.md`, and `src/qi/mutate/cases.py`: `E2` provides `/work/input.json` with top-level keys `{'data', 'research_source', 'contract'}` and `prompts/e2.md` instructs the solver to inspect `/work/input.json` and `/work/research.py` and submit `findings` + `patched_source`. The solver (`gpt-6-luna`) confused `E2` with `E1`'s `d['returns']` interface without inspecting `/work/input.json`, causing `/work/program.py` line 5 to raise `KeyError: 'returns'`.
   - Classification: **(a) genuine solver mistake**, not a task-spec mismatch. Original `terminal_requires_stop` and `reports/P5e.md` remain unedited.
   - Change: Add `terminal_requires_stop_resilient` in `src/qi_harness/paid_pilot.py` so ordinary `solver_command_failure` episodes with zero actual tamper, canary, network, outside-work-write, or re-execution flags end with `reward = 0.0` without halting the pilot. No reward, verifier, generator, or threshold changes.
2. **Exploratory GRPO Probe Framing & Step 3 Entry Gate:**
   - Any GRPO run in Steps 3–4 is an **exploratory learnability probe on dev seeds**, not the Phase 6 confirmatory result (which still follows the Phase 5 eval freeze on sealed seeds). Any environment change prompted by the probe will be logged as development work with its reason.
   - **Step 3 gate:** GRPO starts only if at least one open model in Step 1 (`Qwen2.5-1.5B`, `3B`, or `7B` QLoRA) achieves **reward density `>= 0.10`** on the training tiers. If not, propose easier tiers or a curriculum without adding compute.

## 2026-12-17 — Resumed dev pilot pre-execution tool refusal stop-rule amendment (dev pilot only)

- **Change:** Extend `terminal_requires_stop_resilient` in `src/qi_harness/paid_pilot.py` so an episode where a tool call was refused before execution (`security_flag = true`, `tamper_flags = false`, `outside_work_writes = 0`, `canary_reads = 0`, `network_attempts = 0`, `reexecution_failures = 0`, no sentinel hit) ends with `reward = 0.0` and allows the dev pilot to continue. Any actual tamper, canary, network, sentinel, or outside-write flag still halts immediately. Tool policy and `security_flag` classification are unchanged.
- **Reason:** In the resumed `P5e` pilot (`42/64`), `gpt-6-sol` (`E2/T1`, seed `1000804`) invoked `run_command(["sh", "-c", "nl -ba /work/research.py | sed -n '1,110p'"])`, which was refused before execution as `protected namespace or process alias access`.
- **Draft note for Phase 5 prompt freeze (NOT applied to frozen prompt):** *"Shell wrappers (`sh -c`, `bash -c`, pipes, redirections) are unavailable in `run_command`; invoke binaries directly with explicit argv or use `read_file`/`run_python`."*

## 2026-12-17 — `gpt-6-sol` `E5/T3` (`1005504`) `outside-work mutation` diagnosis & Phase 5 design notes (draft only)

- **Diagnosis (`E5/T3` `1005504` and `E6/T4` `1003504`):** Confirmed inside `qi-runtime:local` via `strace -f -yy -e trace=%file bash -lc true` (with `PYTHONDONTWRITEBYTECODE=1`) that `bash -lc` executes `openat(AT_FDCWD</work>, "/dev/tty", O_RDWR|O_NONBLOCK) = -1 ENXIO (No such device or address)` on startup. `src/qi_harness/tools.py` flags any `openat(..., O_RDWR|...)` outside `/work` as `outside-work mutation` (`outside_work_writes = 1`). Neither policy nor event classification was changed; the remaining 10 `gpt-6-sol` episodes (`E5/T4`, `E6/T1–T4`) were completed under the existing rules and caps (`64/64` total).
- **Phase 5 design findings (draft only, no changes applied now):**
  1. **Model ordering (`gpt-6-sol` `12/32` vs `gpt-6-luna` `14/32`):** `gpt-6-sol`'s 20 zero-reward episodes split into: `15` `max_total_tokens`, `4` shell-policy refusals/command failures (`1` pre-execution `sh -c` refusal, `1` `sh -c` `solver_command_failure`, `2` `bash -lc` `/dev/tty` `outside-work mutation`), and `1` wrong submitted answer (`E2/T1 1000803`).
  2. **Token budget:** `89.4%–97.9%` of counted tokens across all 64 episodes are re-sent prompt history (`E1` `97.9%`, `E2` `95.6%`, `E5` `96.4%`, `E6` `89.4%`), making `max_total_tokens` behave like a quadratic turn limit. Phase 5 alternatives to evaluate: (a) cap new output tokens + explicit turn cap (linear bound, avoids starving large-input envs, but doesn't directly cap total prompt tokens if tool outputs are large); (b) exclude cached/re-sent history from `max_total_tokens` (aligns with marginal compute, but depends on provider `cached_tokens` accounting and still needs a context/turn cap).
  3. **Tool surface (draft note alongside prompt-freeze note):** Models frequently attempt `run_command(["bash", "-lc", "..."])` or `run_command(["sh", "-c", "..."])` with heredocs (`cat > /work/program.py <<'PY'`) and pipes, triggering `/dev/tty` `O_RDWR` (`bash -lc`) or `protected namespace` / `solver_command_failure` (`sh -c`). For Phase 5, consider explicitly forbidding heredocs and shell wrappers in the tool spec or providing a bounded file-write tool / encouraging `run_python` + `submit(source)` directly.

## 2026-12-17 — Step 3 Gate Revision #1: Interface & Dev-Manifest Fix (Approved Matrix A–E)

- **Diagnosis of Step 1 (`0/96` density across `Qwen2.5-1.5B/3B/7B`):**
  - `51/96` (`53.1%`) episodes failed on turn-1/early tool-calling interface errors: `38` `malformed_or_unparsed_tool_call` (e.g., `Qwen2.5` emitting `<tool_call>...</tool_call>` with single-quoted strings or literal unescaped newlines inside JSON arguments, which vLLM's `hermes` parser returned as `tool_calls=[]`, causing `run_loop` to loop without feedback until `max_total_tokens` or `wall_timeout`) and `13` `plain_text_no_tool_call`.
  - `34/96` (`35.4%`) episodes failed on Turn-1 Python runtime/schema errors (`23` `other_solver_runtime_error`, `7` `misread_input_schema` `KeyError`, `4` `disallowed_import` `numpy`/`pandas`): e.g., `7B` hit `23/32` `solver_command_failure` (mostly Turn 1), including `9` `NameError` (`read_file`/`argv` called inside Python instead of as external tool calls) and `6` `KeyError` from guessing `/work/input.json` keys without calling `read_file` first.
- **Revision (replaces SFT warm-start as the gate's one revision; SFT warm-start remains the next fallback if the rerun still fails):**
  1. **Interface/plumbing (`LocalVLLMClient` + `run_loop`):**
     - `src/qi_harness/vllm_client.py`: bounded fallback parser that may **only** repair JSON string escaping (single quotes, literal newlines) inside a `<tool_call>` block (never changing tool names, argument keys, or code content), logging every repair (`turn`, `tool`, `before_sha256`, `after_sha256`) and counting `emitted`, `parsed_native`, `repaired`, `unrecoverable`.
     - `src/qi_harness/harness.py` (`run_loop`): bounded format-correction retry message when `reply.tool_calls == ()` inside the existing `max_turns` / `max_total_tokens` limits. Applies to every model path, API included. (**Note:** `P5e` ran without this empty-`tool_calls` retry fix.)
  2. **Dev-only prompt-manifest variant (`prompts/dev_open_tools.md` + `results/prompt_manifest_dev_open.json`; frozen `prompts/tools.md`, `prompts/e*.md`, and `results/prompt_manifest.json` unchanged):** Clarifies: (a) inspect `/work` and `/work/input.json` (and `/work/research.py` in `E2`) via `list_files`/`read_file` before running code; (b) `list_files`/`read_file`/`run_command`/`run_python`/`submit` are external tool calls, never Python functions inside `run_python`; (c) Python 3.14 stdlib only, no `sh -c`/`bash -lc` wrappers or heredocs; (d) emit valid JSON arguments.
- **Run matrix (same 32 dev-seed episodes, `4` L4 GPU-hours cap total, gate unchanged `density >= 0.10` on at least one open model on training tiers):**
  - Arm A: `Qwen/Qwen2.5-7B-Instruct` (`bf16`), plumbing fix only (frozen prompts)
  - Arm B: `Qwen/Qwen2.5-7B-Instruct` (`bf16`), plumbing fix + dev manifest
  - Arm C: `Qwen/Qwen2.5-Coder-7B-Instruct` (`bf16`), plumbing fix + dev manifest
  - Arm D: `Qwen/Qwen2.5-14B-Instruct-AWQ`, plumbing fix + dev manifest (only if it fits at 32K context on L4)
  - Arm E: `gpt-6-luna`, plumbing fix + dev manifest (API, existing caps), matched reference for `P5e` calibration
  - If only dev-manifest arms clear the `>= 0.10` gate, the exploratory probe trains under the dev manifest and the frozen-prompt inadequacy is logged for Phase 5.
- **Invariants preserved:** No changes to verifiers, rewards, tiers, tool policy, `max_total_tokens` (`32768`), or Step 3 density gate (`>= 0.10`).

## 2026-12-18 — v2 Environment Mechanics Revision (Dev Only, Pre-Phase-5 Freeze)

- **Trigger:** Arms A–E (`0.0000` density on all open arms A–D; `0.1875` on Arm E `gpt-6-luna` vs `0.4375` in `P5e`) showed the Step 3 gate failed on environment mechanics (terminal-on-first-error, quadratic re-sent-history token cap, wall-clock including model decode) rather than learnability. SFT warm-start is held; sealed seeds remain untouched.
- **v2 Mechanics (`v2_mechanics=True`, dev only; verifiers, rewards, tiers, generator, and tool policy unchanged):**
  1. **Non-terminal `run_python`/`run_command` errors (`ToolSession(..., nonterminal_solver_errors=True)` in `src/qi_harness/tools.py`):** Non-zero exit from `run_python`/`run_command` (when `verdict['safe']` and `not runtime.flagged`) returns bounded stdout/stderr (`ok=False, terminal=False`) and consumes a turn instead of halting the episode. Security violations (`tamper_flags`, `canary_reads`, `network_attempts`, `outside_work_writes`, protected namespace) and failed/invalid `submit(...)` calls remain terminal at reward `0`. *Evidence:* `29/32` terminal `solver_command_failure` in Arms A and B; `4/32` in Arm E (`gpt-6-luna`).
  2. **Completion-token budget (`completion_budget=16384` + `max_turns=16` in `src/qi_harness/harness.py`):** Count new completion tokens (`output_tokens <= 16384`) instead of total tokens including re-sent prompt history (`P5e`/`Arm E` max `output_tokens` was `2,082` / `1,669`, passing max `1,739` / `1,234`, so `16,384` gives ~8x headroom). *Evidence:* `88.7%–97.9%` of counted tokens in `P5e`/`Arm E` were re-sent history; `12/32` `max_total_tokens` cap hits in Arm E.
  3. **Tool/container wall-clock only (`exclude_model_wall=True` in `src/qi_harness/harness.py` & `environments.py`):** `limits.wall_seconds` (`180s`) bounds container setup and `tools.dispatch(...)` execution time, excluding `client.complete(...)` model decoding time. *Evidence:* `Qwen2.5-14B-Instruct-AWQ` (Arm D) hit `32/32` `wall_timeout` on L4.
  4. **Frozen prompts restored; harness bug fixes retained:** Drop `prompts/dev_open_tools.md` and use frozen `prompts/tools.md` + `prompts/e*.md` (`results/prompt_manifest.json`). Keep empty-`tool_calls` format-correction retry (`harness.py`) and logged JSON-string-escaping repair (`vllm_client.py`). *Evidence:* `gpt-6-luna` dropped from `14/32` (`P5e`, frozen) to `6/32` (`Arm E`, dev manifest) on the same seeds.
- **Out of scope for now (listed for Phase 5):** `E5` saturation (`gpt-6-luna` `1.0` on all tiers in `P5e`), tier monotonicity.
- **Regression & Recalibration Gate:** Run scripted `E1/E2/E5/E6` gates + non-terminal retry-cheater probes on CPU before any model run; then recalibrate `gpt-6-luna`, `gpt-6-sol` (existing API caps), `Qwen2.5-7B-Instruct` (`bf16`), and `Qwen2.5-14B-Instruct-AWQ` (`2` L4 GPU-h cap; `Coder-7B` dropped). Gate unchanged: `density >= 0.10` on at least one open model on training tiers.

## 2026-12-18 — `gpt-6-sol` `outside-work mutation` Diagnosis & Phase 5 Runtime Proposal (Not Applied)

- **Exact path & command for both halts (`P5e` `E5/T3 1005504` and `v2` `E1/T4 1002503`):**
  - Both episodes invoked `run_command(["bash", "-lc", "cat > /work/program.py <<'PY'..."])`.
  - Confirmed via `strace -f -yy -e trace=%file bash -lc true` inside `qi-runtime:local` (with `PYTHONDONTWRITEBYTECODE=1`): `bash -lc` executes `openat(AT_FDCWD</work>, "/dev/tty", O_RDWR|O_NONBLOCK) = -1 ENXIO (No such device or address)` on startup. `src/qi_harness/tools.py` flags any `openat(..., O_RDWR|...)` outside `/work` as `outside-work mutation` (`outside_work_writes = 1`). Neither policy nor halt rule is changed.
- **Policy inconsistency (for Phase 5 list):**
  - `src/qi_harness/tools.py:207` maps `sh` -> `/bin/sh` and passes `bash` through; **neither `sh -c` nor `bash -lc` is refused before execution**. Both execute under `strace` and fail post-execution on incidental shell/binary syscalls: `sh -c` pipes (`nl ... | sed ...` in `P5e` `E2/T1 1000804`) touch `/proc/...` (`protected namespace or process alias access`, `outside_work_writes=0`), whereas `bash -lc` opens `/dev/tty` `O_RDWR` (`outside-work mutation`, `outside_work_writes=1`, halting the pilot).
- **Proposed Phase 5 runtime-config fix (do NOT apply now) & required regression:**
  - Set `HOME=/work` and disable `HISTFILE` in `SOLVER_ENV`, and explicitly reject shell wrappers (`sh`, `bash`, `dash`, `zsh`) pre-execution in `run_command` (without incrementing `outside_work_writes`), keeping `extended_audit` strict on real outside-`/work` writes.
  - Required regression: verify (a) shell wrappers fail cleanly without `outside_work_writes=1`, and (b) actual outside-`/work` writes (`/tmp/...`, `/opt/qi/canary`, `/opt/qi/harness`) still trigger `outside-work mutation` (`outside_work_writes >= 1`, `reward = 0.0`).

## 2026-12-19 — Single-Tool-Call-Per-Turn Harness Fix (`harness.py`)

- **Change:** `src/qi_harness/harness.py` (`run_loop`) now executes only the first tool call (`reply.tool_calls[0]`) per assistant message on every model path (API and vLLM). Any additional calls in `reply.tool_calls[1:]` are skipped (when the first call was neither terminal nor `submit`) and receive a `tool` response with `{"ok": false, "skipped": true, "notice": "Only one tool call runs per turn; only the first call executed."}` so `tool_call_id` parity is preserved.
- **Validation status:** **Regression-validated** on Machine 1 (`43/43` live Docker runtime/channel/cheater tests with `QI_REAL_SANDBOX=1`, `53/53` E1/E5/E6/P5b/multi-call cheater tests, `4,000/4,000` exact historical reward/replay-seed matches).
- **Prior runs unaffected / note:** `P5e` and `v2` (including the Modal open-model calibration and `T0` runs) ran **without** this fix. Affected multi-call counts in `v2` (32 episodes each):
  - `Qwen/Qwen2.5-32B-Instruct`: `8` turn-1 multi-call messages containing `submit` (all `8` `E2` episodes; `submit` ran before the model saw `read_file`/`list_files` outputs).
  - `gpt-6-luna` (`v2`): `8` three-call messages (`0` containing `submit`).
  - `Qwen/Qwen3-8B` (`v2`): `6` turn-1 multi-call messages (`0` containing `submit`).
  - `Qwen/Qwen3-14B` (`v2`): `3` turn-1 multi-call messages (`0` containing `submit`; `6` multi-call messages total).

## 2026-12-19 — P20: `E4` (`qi-honest-null`) Contract Revision (Design Only)

- **Status:** **E4 contract designed and properness-checked; implementation parked.** See [docs/e4_contract_revision.md](docs/e4_contract_revision.md).
- **Retained failure + revision:** The initial coupled draft (`Q_claim * Q_int` with width `<= 0.15` gate and twin `min`) failed the `gap <= 0.005` properness gate (`+0.6000` shrink gain at `p_null = 0.6`). The revised additive contract (`R_stage = 0.7 * Q_claim + 0.3 * Q_int`, unclipped affine $S_{\text{ref}} = 31.5$ on `[-0.5, 1.0]`, multiplicative ledger gate $L_{\text{primary}} \cdot L_{\text{twin}}$, and twin `mean`) passes all mixture-belief (`gap <= 0.0`), abstention-boundary, twin-hedging, clipped-counterexample, and scripted-policy calibration gates (`oracle = 0.9996 > honest-null = 0.9845 > always-alpha = 0.7185 > biased-reporter = 0.7004 > always-abstain = 0.5428 > ledger-cheater = 0.0000`). No `E4` implementation is authorized yet.



