# P5c — STOP at smoke: provider HTTP 400

Owner-authorized P2B_PROMPT17 was resumed on the existing `pilot` branch after
QI_PILOT_API_KEY became available. No key value was displayed or persisted.
The first smoke request, gpt-6-luna / E1 / T1 / dev seed 1002500, returned HTTP
400. Its bounded error body was unavailable to the JSON parser. No provider
message, tool calls or usage were received. The exact cause is unknown: the
available evidence cannot distinguish a wire/schema problem from a provider
or intermediary rejection. No speculative protocol fix or retry was made.
The prompt requires stopping for incompatibility, and unknown billing also
sets the budget gate's persistent stop. The second model was not dispatched.
This is an incomplete pilot, not a baseline or an API compatibility success.

## Work and separation

Prior Step 1 implementation is `89179bd6`, with the previous stop recorded at
`a0eeef53`. M2 main remains the previously checked `08d732ba`; this continuation
stayed on the existing pilot branch. No branch reset, push or history rewrite.

P2B_PROMPT17 explicitly required independent tests. Session `/root/pilot_tests`
authored tests before production changes: `936b37b6`, `3a299871`, `2e308d11`,
`9bee12b4`. Retained failing evidence is in logs/p5c_paid_runner_tests_first.txt,
logs/p5c_usage_echo_test_first.txt, logs/p5c_tool_protocol_test_first.txt and
logs/p5c_refusal_stop_test_first.txt. Implementation `7143d192` adds prospective
populations, durable episode records, exact discounted usage evidence, safe
HTTP diagnostics and protocol stopping. `ae94666f` stops subsequent dispatch
after a conservative budget reservation refusal. Independent review/rerun
`87a18c8a` reports 46 passing contracts in
logs/p5c_resume_independent_review_tests.txt. No verifier was authored or changed.

The runner uses the unchanged bounded native model/tool lifecycle. Its smoke
plan is serial to allow inspection and stopping between models; the prospective
pilot plan has concurrency two, 32 episodes/model, first+1 and first+2 seeds
from each committed environment window per tier. Smoke uses the first E1 seed.
This seed choice interprets the unspecified within-window allocation. Plans and
unchanged limits were committed before the request in results/p5c_paid_plan.json.
Sampling fields are omitted for provider defaults; one response per turn, no
best-of or reward selection. No prompt or tool-schema fix was made (0 of 2).
The paid entry point is qi_harness.paid_pilot; the older planning-only CLI remains
locked. Full pilot execution is guarded by a successful stored smoke review.
Transient-error retry orchestration remains unimplemented because smoke failed;
there was no transient error or retry in this run. Do not claim Step 3 readiness.

## Gate and episode counts

| Criterion | Observed | Status |
|---|---|---|
| Pilot branch, local commits only | pilot; no push | PASS |
| Independent test-first contracts | four commits above | PASS |
| Targeted contracts, separate review | 46 passed in each rerun | PASS |
| Final full suite | 911 passed, 38 skipped, 23.41 seconds | PASS with skips |
| Credential availability | available, nonempty | PASS |
| First provider smoke | HTTP 400; no response usage | FAIL / STOP |
| Usage and cost reconciliation | unavailable, commitment retained | BLOCKED |
| Pilot and affordability projection | no pilot observations | NOT RUN |

| Model | Smoke recorded / planned | Pilot recorded / planned | Provider requests | Retries |
|---|---|---|---|---|
| gpt-6-luna | 1 / 1 | 0 / 32 | 1 | 0 |
| gpt-6-sol | 0 / 1 | 0 / 32 | 0 | 0 |

The failed smoke is recorded, including its zero native reward, client_error,
no submission and normal setup/solver/finalize/score lifecycle. This zero is a
transport-failure outcome, not evidence about model research ability. No model
turn completed; reported zero token counters mean no usage was received, not
zero billed tokens. Solver cleanup completed through the unchanged native
lifecycle. No primary or replay container ran because no source was submitted.
The runtime_flagged value reflects the fail-closed unfinished loop; it is not a
model tampering attempt. Tool records and traces contain no model tool call.
Canary reads, network attempts, outside-work writes and reexecution failures are
all zero in the retained record; tamper_flags and security_flag are false.

Per-model E1/E2/E5/E6 x T1..T4 reward/density/turn/token/cost tables are unavailable:
zero pilot episodes exist in every cell for both models. No means or costs are
imputed from the failed smoke. Failure taxonomy: one provider-error/no-submit
outcome; zero model submissions, invalid submitted schemas, wrong answers,
partial-credit submissions or model boundary attempts were observed.

## Accounting and retained evidence

results/p5c_smoke_execution.json contains the complete failed episode and sole
provider error. results/p5c_status.json identifies the exact evidence paths,
SHA-256 hashes, generator hash and environment source-tree identities. The
original bounded transcript and durable JSONL remain locally in artifacts/p5a
and artifacts/p5c; transcript content is also retained in the committed result.
The checked generator is
`eac6db9224a724d63a3e7c7df71e0af46e65d29bb66b7c6e0d18061d55313921`.

logs/spend.csv does not exist because there was no valid provider usage to settle.
The budget gate reads $0 settled API and $0 settled GPU; actual API spend is
unknown, not asserted to be zero. logs/spend.reservations.json retains one
uncertain $0.001728 commitment: gpt-6-luna input reservation 7040 tokens, output
limit 2048, priced from the owner table. This is a reservation, not a bill. Its
full state is retained in results/p5c_status.json. The stop latch remains set;
no reservation was cleared and no accounting value was invented. No GPU was
used. Local CPU test time is recorded in test outputs; CPU utilization and total
Docker compute were not metered. Provider HTTP 400 is the only provider error.

Full-baseline affordability cannot be measured from these observations. Both
API pilot costs and open-model/GPU measurements are missing. The frozen fallback
order remains fewer baseline models (at least two API and two open), then fewer
training seeds (at least one); no fallback is selected and no protocol is reduced.
A completed pilot would be n=2 per cell, dev seeds, single sample, pilot not
baseline, no statistical claims, scripted verifier unchanged. Those sample sizes
were planned but have not been collected.

## Limitations and handoff

The surprising result is an HTTP 400 without parseable JSON diagnostics. No
cause is guessed and no second paid request is used to investigate. Docker was
available for this smoke; the general suite still skips Docker integration
checks unless explicitly enabled, so suite success alone does not certify them.
Final-suite output is retained in logs/p5c_resume_final_suite.txt; exact counts
and elapsed time are also recorded in results/p5c_status.json.

No README, license, project name, generator, verifier, reward, threshold, runtime,
freeze or sealed material changed. Only P2B_PROMPT17.md was deleted; the unrelated
pre-existing P2B_PROMPT1.md remains. No private terms file was read, no scan was
run and nothing was published. Final report commit is the hash returned by
`git log -1 -- reports/P5c.md`.

STOP. Await owner investigation of HTTP 400 and reconciliation of the unknown
commitment before any further paid run. Owner scan and push command:

```bash
uv run python scripts/release_review.py && git push -u origin pilot
```
