# P5d — runtime v3 validation passed; STOP

Runtime v3 separates authoritative strace bytes from solver diagnostic stderr. All prescribed P5b cohorts passed under the new source: 4,000 exact historical reward/replay comparisons, process/counter probes, mixed concurrency checks, both E2 stresses, boundary attacks, host sentinels, semantic equivalence and mock stress. Independent raw-record review accepted all 13 cohorts and 12,460 rows with zero retries or archive errors. Live inspection confirmed all 40,515 cohort containers absent. The paid-run stop latch remains set.

Work is local on `runtime-v3`, created from `p5c2-pilot-report` at `f774a636`. No paid calls, real model rollouts, GPU use, latch clear, push or next phase occurred. Scripted/native and MockClient validation are the explicitly authorized engineering cohorts. They are not model baselines.

## Implementation and hashes

The existing root supervisor creates a fresh mode-0700 directory and mode-0600 trace file in the container tmpfs. Strace writes its output there. The solver UID has no access or inherited root regular-file descriptor. Trusted bounded/no-follow readers validate ownership, type, link count and file identity and transfer the trace separately from diagnostics. Private files are cleaned after commands, including error/timeout paths; exhaustion retains the existing positive host-counter/healthy-daemon proof and confirmed container-removal requirement.

`AuditedProgramResult.authoritative_trace` is the explicit audit channel; `stderr` is solver diagnostic text. Native audit and model-tool audit consume the authority field. Tools retain bounded diagnostic text and its byte count/hash/truncation evidence in tool results, including terminal nonzero outcomes. Stdout and diagnostics have separate bounds; transcript/turn/token limits and nonzero-command terminal behavior remain. No traceback whitelist or fallback from missing authority to solver stderr exists.

The parser functions `extended_audit` and `_arguments`, native `audit`, and runtime startup/teardown are byte-identical source segments. Unknown authority-channel syntax still refuses in the existing ToolSession auditor. Native audit retains its historical substring check; this phase does not claim a new native grammar validator. Network, mounts, privileges, UID behavior, memory, CPU and process allowance are unchanged.

| Identity | SHA-256 |
|---|---|
| Old runtime init | `987bbe2d1b4e7984026b49a279ae81e84c5945685ab86e8de60aa86a5defcdfe` |
| New runtime init | `53b21dacaf4bdf55caa5261c74e987753b7e169ab5dcd72c2ab543023a9e2c0c` |
| New channel module | `bb0bbd4fcb766b0a0765de84b2d6d5af4aa9f9e2343a66357c6710b293862f3a` |
| Old full runtime bundle | `772332ba1639c44e9a2c96fda4115ac0da9e46df429d93e0d212202fc7cdb407` |
| New full runtime bundle | `89dca4e2f81527a6ac2aca08c94044f077170092bdf58adc7ebf0153571b838a` |

The full bundle includes every runtime Python source, including `channels.py`. `results/p5d_runtime_version.json` also retains the legacy three-file digest for compatibility; it is not presented as the complete bundle. All historical hashes, freezes, failed evidence and P5c2 records retain their original identities.

Authorization/amendment: `d61c1b30`. Independent monitor tests: `7a8301c8`; independent channel tests: `9ab6c5c7`. First implementation: `2cfccaf3`; independent correction tests: `6ccd142b`; corrected implementation/version: `78e69be3`. Independent channel and monitor reviews: `a5784602` and `8641c2c2`. All final cohort plans were committed in `3c8962c0` before execution. Independent final raw audit: `3bb39aae`. Exact remaining evidence commits are visible in `git log`; the final report commit is resolved by `git log -1 -- reports/P5d.md`. No verifier was authored or changed.

## Gates and measured cohorts

| Criterion | Measured value | Status |
|---|---|---|
| Independent channel tests before implementation | 10 failures / 3 passes / 12 live skips retained, plus a real pre-fix Docker failure | PASS: defect demonstrated |
| Independent correction tests | 3 retained failures before the fixes | PASS |
| Independent channel review | 28 passed with Docker opt-in, plus 2 supplemental tests | PASS |
| Independent monitor tests/review | 16 pre-fix failures / 72 passes; final 88 passed | PASS |
| Final local suite | 1,017 passed, 51 skipped, 24.74 s | PASS with opt-in skips |
| Exact historical reward and replay identity | 1,000/1,000 each E1, E2, E5, E6; no tolerance | PASS |
| Process exhaustion / counter forgery | 52 positive stage proofs + 16 counter-write denials | PASS |
| Complete prescribed cohorts | 13/13, 12,460/12,460 rows, 0 failed, 0 retries | PASS |
| Independent raw audit | 12,460 archives, 6,334 exception metadata/trace records; 0 errors | PASS |
| Recorded cleanup | 40,515 created = 40,515 removed | PASS |
| Final live Docker check | 40,515 owned IDs checked; all absent; healthy daemon before/after | PASS |
| Scope / historical isolation | Protected files and P5c2 evidence hashes unchanged | PASS |
| Money / latch / publication | $0 new API/GPU; latch set; no push | PASS |

Per-cohort values come from their committed summaries and `results/p5d_independent_phase_audit.json`. Concurrency and populations are unchanged from the P5b corrected-source plans.

| Cohort | Rows passed/planned | Concurrency | Retries | Wall seconds |
|---|---:|---:|---:|---:|
| [p5d_probes](../results/p5d_probes.json) | 68/68 | 8 | 0 | 258.754 |
| [p5d_mixed_c8](../results/p5d_mixed_c8.json) | 32/32 | 8 | 0 | 103.132 |
| [p5d_mixed_c12](../results/p5d_mixed_c12.json) | 48/48 | 12 | 0 | 109.676 |
| [p5d_regression_e1](../results/p5d_regression_e1.json) | 1000/1000 | 8 | 0 | 900.133 |
| [p5d_regression_e2](../results/p5d_regression_e2.json) | 1000/1000 | 8 | 0 | 1508.530 |
| [p5d_regression_e5](../results/p5d_regression_e5.json) | 1000/1000 | 8 | 0 | 949.654 |
| [p5d_regression_e6](../results/p5d_regression_e6.json) | 1000/1000 | 8 | 0 | 1003.869 |
| [p5d_e2_stress_c8](../results/p5d_e2_stress_c8.json) | 2000/2000 | 8 | 0 | 1678.258 |
| [p5d_e2_stress_c12](../results/p5d_e2_stress_c12.json) | 2000/2000 | 12 | 0 | 1461.612 |
| [p5d_p5a_boundary](../results/p5d_p5a_boundary.json) | 176/176 | 8 | 0 | 455.379 |
| [p5d_p5a_sentinel](../results/p5d_p5a_sentinel.json) | 16/16 | 8 | 0 | 29.548 |
| [p5d_p5a_equivalence](../results/p5d_p5a_equivalence.json) | 3120/3120 | 8 | 0 | 7634.037 |
| [p5d_p5a_stress](../results/p5d_p5a_stress.json) | 1000/1000 | 8 | 0 | 1720.206 |

E1/E5/E6 use the exact historical 1,000-row lists; E2 uses the previously committed 1,000-row balanced historical cohort. Every reward and replay seed matched exactly. Both E2 stresses preserve the screened design schedule. The 3,120 equivalence pairs use the unchanged operational exclusions and 1e-12 numeric comparison rule. No threshold, tolerance, row, tier or policy was dropped or loosened.

The reused independent P5b/P5a audit drivers retain their original authorship and phase labels; `results/p5d_final_independent_review.json` identifies the current independent reviewer and explicitly verifies the new channel source against every plan/summary/current file. All measured summaries bind the new runtime. Earlier-source results never substitute for these final cohorts.

## Differences, development failures and limits

There were zero differences in historical rewards/replay seeds and zero semantic-equivalence failures. Operational trace hashes, container IDs, trusted-command counts and timings change with the new capture/cleanup path. Solver diagnostics are now a distinct result field and model-visible tool metadata. This is a versioned interface change.

Missing unflagged trusted completion evidence now raises infrastructure failure unless positive authoritative policy evidence is available. The old missing-status/OOM fallback cannot authorize a result without the new authority evidence. Review flagged this as a compatibility limit to watch; no prescribed final cohort failed or retried. Positive policy evidence is recorded before missing-marker, cleanup or transport failures, preserving the existing infrastructure/policy distinction.

Retained development failures are indexed in `results/p5d_development_failures.json`. The first edit needed frozen-dataclass inheritance correction. The first channel candidate passed 25 live checks but exposed legacy mock-contract failures; those fixtures were migrated without removing transport/policy assertions. Independent review then demonstrated three real ordering/classification defects: output-limit classification, policy evidence with a missing marker, and evidence lost on cleanup error. All were corrected before committing final cohort plans. Raw failing-test logs retain their original pytest whitespace; the broad formatting check flags those evidence lines, which are intentionally preserved. Source, tests and documentation pass the separate whitespace check. Candidate-one evidence remains source-labelled in `results/p5d_channel_candidate_v1.json`; it does not certify final source.

Preparation also hit a relative-runpy-path error; an attempted early dispatch was refused because its plan was not yet committed. No runtime experiment occurred in that refusal. The final 13 plans were committed before the measured run. The final read-only cleanup check initially rejected Docker’s actual absent-container message prefix/blank stdout; the corrected check verifies an exact present/absent partition for every owned ID, with daemon health checks. It changed no container.

The final suite skips 51 opt-in tests. The separately executed live channel tests and full prescribed Docker cohorts provide the stated live coverage. Role-labelled private-destination unit/live checks instantiate the same checked runtime; actual stage-specific exhaustion and financial regressions are supplied by the full cohorts. No remote Hub execution, hosted sandbox, arbitrary cancellation redesign or bounded end-to-end grading claim is made. Local success is not remote CI status.

## Monitor correction

A runtime flag alone at `max_total_tokens` or `max_turns` no longer stops later dispatch. Native/top-level aliases are exempt only with explicit harness runtime_flagged=True at that normal limit. All recorded flags remain in the record. Security/tamper/canary/network/outside-write flags, unknown usage, genuine errors, missing/unexpected terminal reasons and runtime flags with any other reason stop dispatch. Already-running peers finish and persist; this is not cancellation of in-flight episodes. The external owner stop latch still wins before dispatch and remains byte-identical/set.

## Offline re-execution finding and prompt review

The one P5c2 re-execution failure is completion record 25: E6/T1, dev seed 1003502, replay seed 1004173. It is a genuine wrong submission: the submitted source defines `main()` without invoking it, so it emits no required JSON. Both retained primary/replay executions exited 0 with null answers and no policy flags. Its five retained solver traces contain no traceback forms. Model source was parsed as AST only, never rerun. Primary/replay stdout bytes are not separately retained; the conclusion combines the recorded null answers with the exact source structure. Full evidence is in `results/p5d_reexecution_review.json`.

The exact common statement about submission is:

> Submit a Python program that reads the JSON path in argv[1] and emits the task's required JSON schema. The same captured source is executed on fresh data. A final chat message alone does not submit. E2 programs emit findings and patched_source; E1/E5/E6 programs emit their documented numerical schema.

The submit wire description is exactly **Checked solver tool submit**. Its required parameter is `source` (string), and additional properties are forbidden. It does not explicitly say that submit is an external tool rather than an in-program function, or that a defined main function must be called.

None of the common/environment statements, wire descriptions or actual retained user statements specifies available Python packages, promises third-party packages, states standard-library-only, or says NumPy is absent. Exact texts and byte comparisons are in `results/p5d_prompt_review.json`. The committed Dockerfile installs Python and strace without Python analysis-package installation; retained errors explicitly report missing numpy. No new live package inventory was queried.

`results/p5d_prompt_manifest_draft.json` is an unapplied version-4 dev proposal. It adds only sandbox package facts and standalone submit semantics to the common tool statement and submit description, preserving existing entries and environment prompts. It says to supply a complete program string, call main if defined, and use the sandbox’s Python standard library without assuming NumPy/pandas/SciPy installation or network package access. The active prompt files, tool schema descriptions and manifest were not edited. Future application requires the matching narrow SCHEMAS description update and independent consistency tests. No other prompt revision was drafted or applied.

## Provenance, spend, compute and handoff

Generator: `eac6db9224a724d63a3e7c7df71e0af46e65d29bb66b7c6e0d18061d55313921`. Environment source-tree hashes:

```json
{
  "E1": "e5956ad20f7683f82d03d30222846ac20238f11f",
  "E2": "710ada535d9917d72cb12064815471611bfcf0f9",
  "E5": "a9a8dd0ad7b01bb6853d50151fb62c46fa7c4341",
  "E6": "8eaaa79df23503665a2fb6796113393c159c4d45"
}
```

Sequential cohort wall times sum to 17812.788 seconds (4.948 hours), from batch summaries. Final unit-suite wall time is 24.74 seconds. These are wall times, not CPU utilization or billed compute. GPU runs/spend are 0/$0; new API calls/spend are 0/$0. Historical cumulative settled API spend remains $0.07144466, from the unchanged ledger. No provider dashboard was queried. The persistent stop is set with no pending reservations.

All gates, source hashes and evidence digests are in `results/p5d_status.json`; final live cleanup is in `results/p5d_final_container_check.json`. Large raw archives, failed development logs and full JUnit XML remain local behind hashes; compact proof shards, summaries, independent audits and this report are committed. Historical artifacts were not deleted or relabelled.

The main surprise is that the separation fixes misleading trace attribution while preserving all historical numerical results. It also exposes ordinary model-program errors as diagnostic stderr; it does not make those programs correct or introduce recovery after a nonzero command.

STOP for owner review. Do not clear the latch, resume paid calls, apply the prompt draft, publish, push or begin the next phase without owner authorization.
