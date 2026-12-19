P2B PROMPT 22: trace-syntax diagnosis and stop-monitor fix ($0, no paid calls)

Step 0: git checkout pilot (or the branch holding P5c2). Read
reports/P5c2.md, results/p5c2_pilot_summary.json, results/p5c2_status.json
and the local raw artifacts/p5c2/pilot_execution.json. Do not delete
any evidence.

Step 1: Diagnose offline. From the retained raw records, extract the
exact trace lines and the model commands behind each of the 5
"unknown syscall trace syntax" refusals. Report the unrecognized
syntax forms, which commands triggered them, and whether the same
forms appear in any of the 16 submitted episodes. State plainly if the
syntax is a benign strace output form (for example signal, exit or
resumed/unfinished lines) or something that could be solver-forged
output. No speculative fixes.

Step 2: Fix the pilot stop monitor. Write tests first in an independent
session: the runner must stop dispatch at the FIRST terminal reason
outside an allowed set (submitted, max_total_tokens, max_turns), not
only top-level errors, including tool-refusal reasons and runtime flags.
Retained failing evidence required.

Step 3: Fix the reporting: aggregates shown two ways (all records, and
model-attributable only, excluding infra refusals and budget-latch
client errors), with the exclusions listed. Do not alter or drop any
stored record.

Step 4: Propose, but do NOT implement, the runtime change. Write
docs/trace_syntax_proposal.md with: the minimal parser change, why it
stays fail-closed for anything unrecognized, adversarial tests
(forged trace lines in solver stdout and in files), the effect on
historical hashes, and the regression cohort needed (as in P5b).

Rules: no paid calls, no runtime/verifier/reward/generator change, no
README change, no push. Commit locally. Report as reports/P5c3.md and
stop for owner authorization.
