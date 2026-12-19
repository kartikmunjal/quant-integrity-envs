P2B PROMPT 24: clean pilot, attempt 2 (spend authorized)

Owner facts (authoritative):
- Dashboard spend for qi-pilot project: 0.08. -  Ledger shows
  $0.07144466 through P5c2. Reconcile any gap in the ledger as
  owner-reported; do not invent values.
- QI_PILOT_API_KEY is set in this shell. Never print, log or commit it.
- Models: gpt-6-luna, gpt-6-sol, reasoning_effort "none" for both
  (non-reasoning mode, disclose in the report).

Step 0: from runtime-v3 create branch pilot-v2. Read reports/P5c2.md,
reports/P5c3.md, reports/P5d.md, results/p5d_prompt_manifest_draft.json.

Step 1: Owner authorizations (tests first, independent session,
retained failing evidence for each):
 a) Apply the version-4 dev prompt manifest and the matching narrow
    submit/common-statement description update. No other prompt change.
    Add consistency tests binding manifest, SCHEMAS and prompt files.
 b) Clear the persistent stop latch via the documented procedure in
    scripts/budget_gate.py, recording owner authorization, reason and
    timestamp. Confirm no pending reservations first.
 c) Implement bounded retry for transient provider errors only: HTTP
    429, 500, 502, 503, 504 and network timeouts; max 2 retries per
    request; each attempt conservatively reserved and logged; never
    retry 400, 401, 403, missing usage fields or schema errors; any
    other provider error stops dispatch.

Step 2: Smoke. One episode per model (E1 T1, a fresh seed from the
committed window, not used in attempt 1). Cap $2. Stop and report on
any unexpected terminal reason or flag.

Step 3: Pilot attempt 2. Fresh population: first+3 and first+4 seeds
from each committed environment window, per tier: 2 episodes per
env-tier cell, 32 per model. Concurrency 2, single sample per turn,
no best-of. Caps total $10, per model $5, stop at 80%. Commit the
plan before dispatch. Use the corrected stop monitor.

Step 4: Report in reports/P5e.md. Per model and per env-tier cell:
mean reward, fraction of episodes with reward > 0, mean turns, mean
tokens, cost. Two views: all records and model-attributable only,
with every exclusion listed. Also report: share of episodes ending
in max_total_tokens; count of solver nonzero exits and the kinds of
error visible in diagnostic stderr (including any import errors
after the v4 text); failure taxonomy; hack monitors; full-baseline
cost projection from measured per-cell cost with the frozen
fallback order. Compare attempt 1 and attempt 2 qualitatively only.
State clearly: pilot, n=2 per cell, dev seeds, single sample,
non-reasoning mode, no statistical claims, no baseline.

Rules: commit locally on pilot-v2, no push, no README change, no
change to rewards, verifiers, generators, runtime or freezes. Stop
for owner review after the report.
