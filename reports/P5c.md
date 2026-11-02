# P5c — STOP: credential unavailable before smoke

P2B_PROMPT17 authorized the first paid pilot. Step 1 is implemented and tested;
Steps 2–4 are blocked because `QI_PILOT_API_KEY` is unset or empty in this session.
Only its availability was inspected. No provider connection was attempted.
This is an incomplete phase, not a successful pilot or baseline.

## Changes and separation

The existing `pilot` branch already pointed to local `main`'s M2 commit
`08d732bae0351ca4a9e476e77fbb1c426a1a1daf`; both references were checked before
work. Work stayed on `pilot`; no push occurred.

Independent test/review session `/root/independent_tests` reviewed and extended
an already untracked test file before implementation. Its original authorship
could not be verified; the adopted file states this explicitly. Test-first
commits: `80aa9ed8`, `4d9f93d1`, `7aa37cf6`. Initial new contracts produced
33 expected failures and one pass; the prospective price assertion failed;
the retained generic-budget lock regression passed. Evidence is in
`logs/p5c_provider_tests_first.txt`, `logs/p5c_price_contract_first.txt`, and
`logs/p5c_cap_lock_contract_first.txt`.

Implementation: `89179bd6`. The client requires explicit spend confirmation,
the exact authorized HTTPS origin/path, named key variable, named model, and a
pilot-cap controller. Redirects and environment proxies remain disabled.
Dry-run behavior remains unchanged. Prices are the owner's supplied USD per
million token values in `configs/model_prices.json`; cached input is discounted,
and reasoning is included once in total completion tokens. Required provider
usage fields must be valid before settlement; missing/invalid accounting stops
and retains an uncertain commitment. Unknown cost is never invented.

The unchanged budget-gate functions still enforce preregistered limits and log
actual usage. Additional pilot stops include concurrent commitments at 80% of
$15 total, $7.50 per model and $2 smoke. Actual overruns are recorded in full.
The complete API ledger is conservatively counted against pilot/smoke totals;
thus a future smoke attempt after pilot spending may be refused earlier.
No arbitrary cap override was added.

The independent session reviewed the production diff and found no blocking
Step 1 issue. Its separate rerun is in
`logs/p5c_independent_review_tests.txt`. No verifier was changed or authored.

## Gate status

| Criterion | Observed result | Status |
|---|---|---|
| Work on pilot from M2 main | Both initially at `08d732ba` | PASS |
| Independent tests before implementation | Three test commits listed above | PASS |
| Origin/redirect/key/cost/cap/secret contracts | 58 targeted tests passed | PASS |
| Full local suite | 900 passed, 38 skipped; 24.05 seconds | PASS with skips |
| Required credential available | False | BLOCKED |
| Smoke | 0 episodes for each model; no transcript or usage received | NOT RUN |
| Pilot | 0 of 32 episodes for each model | NOT RUN |
| Usage/cost reconciliation against provider | No provider usage exists | NOT RUN |
| Per-cell reward/density/turn/token/cost tables | No observations | UNAVAILABLE |
| Hack monitors and transcript failure taxonomy | No model trajectories | UNAVAILABLE |
| Full baseline projection | No measured episode costs | UNAVAILABLE |

The full-suite skips include Docker-dependent integration tests; this session
therefore does not certify a live Docker/model integration. Test output is
preserved in `logs/p5c_tests.txt`. Targeted output is in
`logs/p5c_provider_tests.txt`.

## Counts, spend and scope

`results/p5c_status.json` records the generator hash, environment source tree
hashes, exact implementation commit, zero episode/call counts, test results,
and ledger totals. Generator version is
`eac6db9224a724d63a3e7c7df71e0af46e65d29bb66b7c6e0d18061d55313921`.
There were no provider errors because no provider request occurred. No smoke
findings, accounting reconciliation, protocol fixes, reward measurements or
statistical conclusions exist. No prompt/tool-schema fix was made.

`logs/spend.csv` does not exist; the existing `read_spend` function reports API
$0 and GPU $0. No metered entry was fabricated. Compute was local CPU testing
only; no GPU run or paid API call occurred. CPU utilization was not metered.

The pilot CLI remains locked. Its paid execution, transient-error retry logging,
concurrency-two orchestration, smoke/pilot populations and stored-result analysis
are not implemented in this blocked partial delivery. Supplying a key alone
will not start a run; resume P5c explicitly with the remaining implementation
and review before spending. No other credential source was consulted.

A completed pilot must state n=2 per cell, development seeds, one sample,
provider-default sampling, pilot not baseline, and no statistical claims.
Full-baseline affordability cannot be assessed here: both API observations and
open-model/GPU costs are missing. The frozen fallback order remains fewer
baseline models (at least two API and two open), then fewer training seeds
(at least one); no fallback has been selected or protocol reduced.

The unexpected initial state was an existing pilot branch and an untracked test
file. Both were preserved and their provenance limitations recorded. No README,
verifier, reward, threshold, generator, runtime, freeze, sealed material, license
or project name changed. Only `P2B_PROMPT17.md` is deleted; the pre-existing
untracked `P2B_PROMPT1.md` is preserved.

The final report/status commit is identified by `git log -1 -- reports/P5c.md`.
The owner performs the scan and push, after reviewing this blocked result:

```bash
uv run python scripts/release_review.py && git push -u origin pilot
```

The scan reads the owner's terms file through the approved script; this session
did not open that file or run the scan. STOP. Await owner; do not start another phase.
