P2B PROMPT 23: authorized runtime channel separation, monitor correction ($0, no paid calls)

Step 0: from branch p5c2-pilot-report create branch runtime-v3. Read
reports/P5c3.md, docs/trace_syntax_proposal.md, reports/P5b.md.

Owner authorization: implement ONLY the channel separation described
in docs/trace_syntax_proposal.md. The strace parser grammar stays
unchanged and fail-closed. Do not whitelist traceback text.

Step 1: Independent tests first (separate session, retained failing
evidence): (a) solver stderr (including Python tracebacks and
forged strace-looking lines) no longer reaches the auditor input;
(b) authoritative trace destination is not readable or writable by
the solver UID, in any stage, and cannot be replaced or forged via
stdout, files, FDs or symlinks; (c) unknown authoritative syntax
still refuses; (d) solver stderr is captured separately, bounded, and
returned to the model tool result; (e) cleanup removes the trace
file in all paths including timeout and process-exhaustion.

Step 2: Implement the minimal change. New runtime version hashes as
in P5b; historical hashes never relabeled.

Step 3: Full P5b regression under the new runtime: 1,000 exact
reward and replay-seed matches each for E1, E2, E5, E6; the 52 live
process-exhaustion probes and 16 counter-forgery checks; boundary
attacks, host sentinel, equivalence and mock stress cohorts; independent
raw-record audit. Every difference stated plainly; no tolerance
loosening.

Step 4: Monitor correction in paid_pilot.py, tests first: runtime_flagged
alone with terminal reason max_total_tokens or max_turns does NOT stop
dispatch. Stop on: any other terminal reason, security_flag,
tamper_flags, canary_reads, network_attempts, outside_work_writes, or
runtime_flagged combined with any other reason. The stop latch itself
stays set until the owner clears it.

Step 5: Offline only: re-examine the one re-execution failure in the
P5c2 records. State whether it is the same stderr-channel issue or a
genuine wrong submission.

Step 6: Offline only: inspect the committed task statement and tool
descriptions the model saw. Report exactly what they say about
available Python packages and about the submit tool. Draft, but do
not apply, a dev-only manifest revision that states the sandbox
facts. No other prompt change.

Rules: no paid calls, no model rollouts, no change to verifiers,
rewards, generators, README or frozen configuration, no push, no
latch clear. Commit locally on runtime-v3. Report as reports/P5d.md
and stop for owner review.
