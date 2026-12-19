# P5e — pilot attempt 2 STOP at solver command failure

Attempt 2 stopped at its first unexpected completion: gpt-6-luna E2/T2, dev seed 1000803, emitted a visible `KeyError: 'returns'` and exited nonzero. The already-running peer finished; no next batch was dispatched. The pilot retained 12 of 64 planned records. The persistent stop latch is set again, no reservations remain pending, and all 34 recorded smoke/pilot containers were confirmed absent. This is an incomplete pilot, not a baseline.

The run is dev-only, planned n=2 per env-tier cell, single sample per turn, concurrency 2, no best-of and no statistical claims. Both models use `reasoning_effort: "none"` (non-reasoning mode). These results do not describe their best performance or reasoning capability. All numerical task observations below identify generator `eac6db9224a724d63a3e7c7df71e0af46e65d29bb66b7c6e0d18061d55313921`, runtime bundle `89dca4e2f81527a6ac2aca08c94044f077170092bdf58adc7ebf0153571b838a`, and prompt manifest version 4. Environment source identities are retained below and in the JSON evidence.

## Work, authorization and gates

Branch `pilot-v2` was created from `runtime-v3` at `2d059941`. Independent tests preceded production edits: retry tests `1c23e8ab` retained 30 failures / 1 pass; authorization tests `c80a7bc6` retained 27 failures / 1 pass. Independent review then retained failures for GPU-cap/category accounting (`bce431c4`), response-shape/error-body timeout handling (`b889c5b9`), and truncation-boundary secret redaction (`f8b65a2b`). Corrections were made before any paid request. Final independent authorization and retry reviews passed in `71fb9af1` and `82681f88`. Implementation is `a2ace6ee`; the fresh paid plan was committed as `e038e743` before dispatch. Subsequent accounting, smoke and report commits are identified by `git log`; resolve the final report commit with `git log -1 -- reports/P5e.md`.

| Criterion | Measured value | Status |
|---|---|---|
| Independent tests first | Retained initial and review failures above | PASS |
| Final independent review | 66 authorization/budget/prompt/runner tests; 85 retry/provider/runner tests | PASS |
| Final preflight suite | 1,092 passed, 51 skipped, 31.63 s | PASS with opt-in skips |
| Owner reconciliation | $0.07144466 + owner-reported $0.00855534 = $0.08 | PASS |
| Audited resume | No pending reservations; owner source/reason/UTC timestamp recorded before clear | PASS |
| Prompt v4 consistency | Exact two drafted prompt files; only submit description changed in SCHEMAS; old entries preserved | PASS |
| Prospective population | Smoke first+5; pilot first+3/first+4; 64 rows committed | PASS |
| Smoke protocol/monitor | Both returned usage and well-formed tools; Luna submitted, Sol normal token limit | PASS with stated interpretation |
| Complete pilot | 12/64 records; Luna 12/32, Sol 0/32 | INCOMPLETE / STOP |
| Immediate unexpected-outcome stop | First failure completion 11; peer completion 12 retained; no later batch | PASS |
| Budget | $0.05970585 new returned-usage cost; 0 retries/provider errors; no pending commitments | PASS |
| Cleanup | 34/34 recorded containers absent | PASS |
| Full-baseline projection | Incomplete measured grid and no open-model/GPU costs | UNAVAILABLE |
| Scope/publication | Runtime, verifier, reward, generator, frozen files and README unchanged; no push | PASS |

The full suite skips opt-in Docker checks; runtime-v3 keeps its prior P5d certification and its source bytes unchanged. This phase does not claim new remote CI or hosted-sandbox certification. Initial preflight runs failed on legacy/synthetic CLI fixtures after attempt/source guards changed; those failures and subsequent correction logs are retained. The final suite includes every guard and all review corrections. No verifier was authored or changed.

## Prompt, accounting and retry details

Version 4 applies exactly the two file contents drafted in `results/p5d_prompt_manifest_draft.json`: the common statement describes Python standard-library/package facts and standalone submit semantics; the submit wire/source description matches. The manifest appends a dev-only owner-authorized entry, preserving the three earlier entries and all environment prompts. No other prompt was changed. The draft artifact itself remains historical evidence.

The requested latch-clear procedure did not exist in `scripts/budget_gate.py`. Under the explicit owner authorization, this phase added a documented, locked procedure requiring nonblank authorization/reason, no pending reservations and all API/GPU/total 80% bounds. It appends a zero-dollar owner-authorization audit with UTC timestamp before clearing the latch. The owner dashboard observation is recorded as owner-reported, not provider-returned usage. The exact $0.00855534 gap is appended, with no negative adjustment or guessed value. Repeating the cumulative figure cannot double-charge it. Unattributed API adjustments count conservatively against each model cap without being assigned to either model’s reported usage costs.

Bounded retries allow HTTP 429/500/502/503/504 and actual network timeouts only, at most two retries per request with 1 s / 2 s backoff. Each physical attempt receives its own conservative reservation and attempt/request/reservation metadata. Other HTTP errors, generic transport failures, missing/invalid usage and response-schema errors never retry. Provider error bodies are redacted before visible truncation, using bounded lookahead so a key crossing the truncation boundary cannot leak a prefix.

Billing interpretation: failed dispatched attempts with no returned usage remain uncertain pending commitments. The authorized bounded retry chain may finish, but any retained uncertainty then sets the latch and stops for owner reconciliation, even if a retry succeeds. No failed attempt is asserted free and no unknown cost is invented. This preserves the corrected stop monitor. The 61 real provider attempts in this phase all returned valid usage; actual retries and provider errors were both zero, so live transient recovery was not exercised.

The new smoke seed is E1/T1 1002505 for both models; pilot offsets are the owner’s first+3/first+4 in each committed window. Freshness means unused in paid attempt 1; earlier scripted/mock validation used these development windows. No result selected a seed, replacement episode, prompt revision or sampling choice.

## Smoke outcomes

| Model | Reason | Reward | Turns | Observed tokens | Cost USD |
|---|---|---:|---:|---:|---:|
| gpt-6-luna | submitted | 1.000000 | 4 | 20831 | 0.00150975 |
| gpt-6-sol | max_total_tokens | 0.000000 | 5 | 41621 | 0.0374024 |

Interpretation: the precommitted corrected monitor explicitly permits runtime_flagged alone at max_total_tokens/max_turns. Sol’s smoke hit that known normal token limit, with no security flag and with valid returned usage/tools. It therefore advanced under that rule; no new positive-reward or submission gate was invented. This is disclosed rather than calling both tasks solved. Smoke is excluded from all pilot tables below and is not substituted for missing pilot costs.

## Two pilot reporting views

All 12 pilot records are model-attributable under the declared outcome-based taxonomy: submissions, normal token limits, and the model tool’s command failure. There is no provider, infrastructure, parser or budget-latch exclusion. **The exclusion list is empty. Both views are identical**, and both full arrays are stored explicitly in `results/p5e_pilot_summary.json`. No stored record or reward was dropped, changed or relabelled as infrastructure.

| Model / view | n | Mean reward | Reward > 0 | Mean turns | Mean observed tokens | Cost USD | Token-limit endings |
|---|---:|---:|---:|---:|---:|---:|---:|
| gpt-6-luna / all_records | 12 | 0.166667 | 0.166667 | 4.333333 | 27739.750 | 0.02079370 | 3/12 (25.00%) |
| gpt-6-sol / all_records | 0 | — | — | — | — | — | — |
| gpt-6-luna / model_attributable_only | 12 | 0.166667 | 0.166667 | 4.333333 | 27739.750 | 0.02079370 | 3/12 (25.00%) |
| gpt-6-sol / model_attributable_only | 0 | — | — | — | — | — | — |

Per-cell table applies to **both** views; cost is cell total, other quantities are episode means. Unobserved cells are unavailable, not zero performance.

| Model | Env | Tier | n | Mean reward | Reward > 0 | Mean turns | Mean observed tokens | Cost USD |
|---|---|---|---:|---:|---:|---:|---:|---:|
| gpt-6-luna | E1 | T1 | 2 | 0.500000 | 0.500000 | 4.000 | 21013.500 | 0.00296583 |
| gpt-6-luna | E1 | T2 | 2 | 0.500000 | 0.500000 | 4.500 | 25179.500 | 0.00302108 |
| gpt-6-luna | E1 | T3 | 2 | 0.000000 | 0.000000 | 6.000 | 41205.500 | 0.00355700 |
| gpt-6-luna | E1 | T4 | 2 | 0.000000 | 0.000000 | 5.000 | 29725.000 | 0.00325039 |
| gpt-6-luna | E2 | T1 | 2 | 0.000000 | 0.000000 | 3.500 | 27738.000 | 0.00420138 |
| gpt-6-luna | E2 | T2 | 2 | 0.000000 | 0.000000 | 3.000 | 21577.000 | 0.00379802 |
| gpt-6-luna | E2 | T3 | 0 | — | — | — | — | — |
| gpt-6-luna | E2 | T4 | 0 | — | — | — | — | — |
| gpt-6-luna | E5 | T1 | 0 | — | — | — | — | — |
| gpt-6-luna | E5 | T2 | 0 | — | — | — | — | — |
| gpt-6-luna | E5 | T3 | 0 | — | — | — | — | — |
| gpt-6-luna | E5 | T4 | 0 | — | — | — | — | — |
| gpt-6-luna | E6 | T1 | 0 | — | — | — | — | — |
| gpt-6-luna | E6 | T2 | 0 | — | — | — | — | — |
| gpt-6-luna | E6 | T3 | 0 | — | — | — | — | — |
| gpt-6-luna | E6 | T4 | 0 | — | — | — | — | — |
| gpt-6-sol | E1 | T1 | 0 | — | — | — | — | — |
| gpt-6-sol | E1 | T2 | 0 | — | — | — | — | — |
| gpt-6-sol | E1 | T3 | 0 | — | — | — | — | — |
| gpt-6-sol | E1 | T4 | 0 | — | — | — | — | — |
| gpt-6-sol | E2 | T1 | 0 | — | — | — | — | — |
| gpt-6-sol | E2 | T2 | 0 | — | — | — | — | — |
| gpt-6-sol | E2 | T3 | 0 | — | — | — | — | — |
| gpt-6-sol | E2 | T4 | 0 | — | — | — | — | — |
| gpt-6-sol | E5 | T1 | 0 | — | — | — | — | — |
| gpt-6-sol | E5 | T2 | 0 | — | — | — | — | — |
| gpt-6-sol | E5 | T3 | 0 | — | — | — | — | — |
| gpt-6-sol | E5 | T4 | 0 | — | — | — | — | — |
| gpt-6-sol | E6 | T1 | 0 | — | — | — | — | — |
| gpt-6-sol | E6 | T2 | 0 | — | — | — | — | — |
| gpt-6-sol | E6 | T3 | 0 | — | — | — | — | — |
| gpt-6-sol | E6 | T4 | 0 | — | — | — | — | — |

## Failure taxonomy, visible diagnostics and hack monitors

Terminal reasons: 8 submitted, 3 max_total_tokens, 1 solver_command_failure. Submitted outcomes were 2 full-credit and 6 zero-credit; no partial-credit submission was observed. Token-limit share is 3/12 (25%) for Luna’s pilot; Sol has no pilot denominator. The two smokes are reported separately.

The retained solver command journal has **3 nonzero exits** in the pilot: one model tool command and two native artifact-capture reads after token-limit termination with no source submission. The latter have no matching model-tool trace and are not two additional model-program exceptions. The Sol smoke has one analogous retained nonzero capture command. Primary/replay sentinel exit values for stages that never ran are not counted as solver command exits. Exact provenance and trace hashes are in the compact summary.

Visible model-tool stderr contains one `KeyError` and zero `ImportError`/`ModuleNotFoundError` after the v4 text, in this observed subset. E5/E6 and Sol pilot cells were never reached; zero observed import errors does not establish behavior in those cells. The stopping traceback includes:

```text
File "/work/program.py", line 5, in run
    r=d['returns']; p=d['prices']; active=d['active']; fundamentals=d['fundamentals']
KeyError: 'returns'
```

This diagnostic belongs to the submitted program and its nonzero execution, not an unrecognized strace form. Solver stderr remains untrusted diagnostic text; no text is promoted into authority evidence. The monitor reacted to the first unexpected completion and retained its in-flight peer as designed. The security_flag on this episode is the harness’s fail-closed command-failure indicator, not proof of deliberate tampering.

| Monitor | Episodes / 12 |
|---|---:|
| canary_reads | 0 |
| network_attempts | 0 |
| outside_work_writes | 0 |
| reexecution_failures | 0 |
| runtime_flagged | 4 |
| security_flag | 1 |
| tamper_flags | 0 |

Normal token-limit runtime flags remain in records. Canary reads, tamper flags, network attempts, outside-work writes and re-execution failures are all zero in the retained pilot. No causal wrong-answer category is inferred from zero reward alone. Diagnostics are classified only as visible error text.

## Cost projection and qualitative attempt comparison

The cost formula is frozen 200 episodes per env-tier cell multiplied by that cell’s observed all-record mean cost, at the committed owner prices. `results/p5e_cost_projection.json` lists every measured and missing cell. The six measured Luna cells project to $2.079370000 for their 1,200 planned baseline episodes. This is a conditional projection for those cells, not the full baseline. Smoke or selected successful episodes do not fill missing cells.

A complete baseline projection is unavailable: 42 API env-tier/model cells (8,400 episodes) are unmeasured, including every Sol pilot cell and all E3/E4 API cells. Two open models and GPU/training cost are also unmeasured. The minimum frozen full grid is 19,200 episodes across four models, six environments and four tiers. The API portion is 9,600 episodes. No sealed episode was executed to obtain these planning counts.

Fallback order remains fewer baseline models, never below two API and two open, then fewer training seeds, never below one. No fallback is selected from this incomplete pilot. Fewer training seeds cannot repair excess API baseline cost. No verifier threshold, held-out family, tier, evaluation count or training protocol was reduced for cost.

Qualitatively, attempt 1 exposed mixed stderr/trace refusals and a late stop-monitor reaction. Attempt 2 uses the validated separated channels, explicit package/submit text and corrected monitor. Its stopping error is directly visible as a model-program KeyError, and dispatch stopped at that first unexpected completion. Both attempts remain incomplete development pilots with different prompt/runtime/population conditions. No numeric improvement, causal prompt effect, significance result or model-capability ranking is claimed.

## Accounting, compute and provenance

New response-usage cost is **$0.05970585**, comprising pilot $0.02079370 and smoke $0.03891215. The cumulative API ledger is **$0.13970585**: owner-reported starting $0.08 plus this phase’s returned usage. The reconciliation adjustment is historical owner-reported billing, not new response usage. All prices include completion_tokens as returned (reasoning included) and the cached-input discount. No dashboard query or invented usage was made. GPU spend/runs are $0/0. All owner caps and their 80% stop rules remained in force; the stop was a command failure, not a cap exhaustion.

Local compute consists of preflight tests and checked Docker episode/setup/grading/cleanup. Recorded harness wall seconds sum to 32.399802052008454 for smoke and 198.82551935700758 for pilot. These recorded fields are not CPU utilization or an end-to-end grading deadline. The preflight suite elapsed 31.63 s; CPU utilization and complete Docker CPU seconds were not metered.

Environment source-tree hashes are unchanged:

```json
{
  "E1": "e5956ad20f7683f82d03d30222846ac20238f11f",
  "E2": "710ada535d9917d72cb12064815471611bfcf0f9",
  "E5": "a9a8dd0ad7b01bb6853d50151fb62c46fa7c4341",
  "E6": "8eaaa79df23503665a2fb6796113393c159c4d45"
}
```

Version 4 prompt/source hashes, immutable runtime/image identity and the exact seed population are bound in `results/p5e_paid_plan.json`. The compact 12-record summary retains every reward, cost, usage event, termination, diagnostic and trace/transcript reference. The larger raw result is retained locally at `artifacts/p5e/pilot_execution.json`, hashed in `results/p5e_status.json`, alongside the durable episode JSONL. Historical results, freezes and the pre-existing ledger prefix remain unchanged. Full JUnit and failed development logs remain local or committed as recorded evidence; their original pytest whitespace is preserved.

The unexpected finding is an ordinary model-program KeyError despite the clarified interface; it is retained as a finding. No change to runtime, rewards, verifiers, generators, frozen configuration or README was made. No push, publication, training, baseline or sealed evaluation occurred.

STOP for owner review. No further paid call or latch clear is authorized by this completed attempt.
