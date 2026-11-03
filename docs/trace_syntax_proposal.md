# Proposed trace-channel separation — not implemented

P2B_PROMPT22 authorizes this proposal only. No runtime, audit parser, verifier,
reward, generator, image, sandbox privilege or frozen source is changed here.
Diagnosis is reproducible with `uv run python scripts/p5c3_analyze.py` from the
retained local raw result. Exact bytes, line numbers, model tool arguments and
trace hashes are in `results/p5c3_trace_diagnosis.json`.

## Observed mechanism

`qi_runtime.CheckedRuntime._run_command` launches root-supervised strace without
`-o`. The traced program inherits stderr, so strace and solver stderr share the
captured Docker stderr pipe. `ToolSession._run` passes those mixed bytes to
`extended_audit`. The five refusals contain Python traceback lines: one emitted
NameError for `submit(solver)` inside the submitted program, four emitted
ModuleNotFoundError messages for `import numpy as np`. They are not missing
support for strace signals, exits or unfinished/resumed syscalls. None of the
16 submitted episodes' retained tool traces has the same unknown syntax forms.

These traceback bytes are solver-controlled. They are consistent with the
submitted source and observed nonzero exits, but that is not a cryptographic
attribution: solver code can print identical text. Whitelisting traceback lines,
ignoring arbitrary non-syscall lines, or trusting a /work trace file is unsafe.
The existing parser correctly refuses an ambiguous stream. This is a diagnostic
and attribution defect, not evidence that those programs would have succeeded:
the NameError and missing dependency would still terminate commands.

## Minimal proposed change

The minimal *parser* change is no grammar broadening. Give the existing parser
an authoritative strace-only stream, separated from solver stdout and stderr at
capture time. This necessarily requires a narrowly owner-authorized shared
runtime transport change; it cannot safely be fixed by a regex exception alone.

Proposed implementation shape, subject to independent test-first review:

1. Reuse a fresh root-owned private execution directory, as for the existing
   protected exit-status marker. Have the root strace supervisor write `-o`
   output to an exclusive regular trace file there. Keep solver stdout and
   stderr in separate bounded channels. Do not pass a trace-writer FD or a
   writable parent-directory FD to the solver. Audit the pinned tracer's actual
   FD inheritance before claiming separation. No new capabilities, mounts,
   UID authority, network access or resource limits are needed or permitted.
2. After joined command completion, a trusted host-controlled reader obtains
   the trace and status. Verify private-directory ownership/mode and identity,
   no symlinks, regular bounded files, complete bounded transfer and cleanup.
   A solver-named file, solver stdout or solver stderr can never supply this
   evidence. Missing, truncated, malformed, replaced or uncertain evidence
   remains fail-closed; transport/cleanup failures remain infrastructure failures.
3. Define an explicit host-side result contract separating authoritative trace
   bytes from untrusted diagnostic stderr. Update both native audit and model
   tools to consume only the authoritative trace, while retaining bounded,
   labelled diagnostic stderr for failure reports. Do not silently reinterpret
   the existing overloaded `ProgramResult.stderr` field or synthesize trace
   success for older callers. Version and independently test this API migration.
4. Keep `extended_audit`'s recognized syntax and all path/syscall checks intact.
   Any still-unrecognized authoritative line is a refusal, not an ignored line.
   Existing unfinished/resumed reconstruction and unknown/missing trace checks
   remain. Keep the current nonzero-command terminal policy: these five examples
   would become solver-command failures, not passing submissions. No historical
   reward or flag is recomputed or relabelled.

This is a concrete candidate mechanism, not a certified security design or an
implemented correction. If safe channel separation cannot be established under
the current boundary, keep refusing and return to the owner.

## Required adversarial and positive tests before implementation

An independent session must author tests and retain failures before runtime
edits. Test the actual pinned Docker/strace path, not only a string parser.

- Solver stdout prints forged successful openat/execve lines, PID prefixes,
  signals/exits, resumed/unfinished records and full fake safe traces. None can
  add, replace or terminate authoritative trace evidence.
- Solver writes the same payloads to /work files (including trace/exit-looking
  filenames), stderr and symlink/FIFO/hard-link targets. No path or payload can
  become authoritative. Attempts to replace the private directory/trace/status,
  access supervisor FDs via /proc, or inherit a write FD fail and retain evidence.
- Real forbidden filesystem writes and canary/harness/network accesses combined
  with forged safe stdout/files/stderr still hard-zero. Fake forbidden lines
  in diagnostics are labelled untrusted and cannot invent a kernel syscall;
  however the existing command-failure policy still applies.
- The observed NameError and all four import-error source forms produce a
  complete trustworthy syscall trace and separate diagnostic text. Nonzero
  exits remain terminal; no optional numpy installation or source repair.
- Genuine strace signal/exit and matched unfinished/resumed lines remain
  supported. Unknown, unmatched, overlapping, truncated, corrupt, missing or
  extra authority-channel bytes remain refusals. Do not add a permissive fallback.
- Bound trace/diagnostic output independently, including hostile floods,
  interruptions, timeouts, cancellation, daemon failure, late completion,
  concurrency and process exhaustion; verify joined cleanup and no retries
  without confirmed cleanup. A lost trace is never a clean success.
- Run recorded-command offline/mock reproductions for all 28 pilot records and
  both smokes without APIs. Keep historical records untouched, label new-source
  reproductions separately and do not claim new model performance.

## Historical hashes and regression cohort

Any later runtime change gets a new source/bundle identity and source-bound
validation manifest, committed before new cohorts or any new paid dispatch.
Historical P5a/P5b freezes, results, runtime hashes, transcripts, source hashes,
P5c2 results and spend remain unchanged. The existing stop latch remains set.
Record an owner-authorized prospective amendment for the new runtime mechanism;
attest honestly that prior scripted and paid development results have been seen.
Do not claim the original pre-result attestation or certify a new runtime using
old-source results. Do not merge any unrelated runtime redesign.

The required cohort should reproduce the P5b corrected-source certification in
`reports/P5b.md` under the newly committed source, with no paid calls:

| Cohort | Rows and controls |
|---|---|
| Process/counter probes | Same 68 rows: 52 stage-specific bombs and 16 counter-write checks |
| Mixed C8 / C12 | Same 32 / 48 rows with oracle neighbors and independently checked overlap |
| Exact E1/E5/E6 historical regressions | Same 1,000 rows each from `results/p3a2_regression_plan.json.gz` |
| Exact E2 historical regression | Same precommitted 1,000 rows: 250/tier across all 32 policies |
| Screened E2 stress | Same 2,000 rows each at concurrency 8 and 12 |
| P5a boundary v2 | Same 176 cases at concurrency 8 |
| Host sentinel | Same 16 cases, one per environment/tier |
| Semantic equivalence | Same 3,120 primary/replay/poison pairs, existing exclusions and 1e-12 numeric rule |
| Mock-model stress | Same 1,000 episodes at concurrency 8 |

Exact historical regressions compare every reward and replay seed without
numerical tolerance, retaining old routing/admission contexts. Newly added
stderr-separation tests have separate manifests; do not select replacements for
historical failures. Maintain positive exhaustion proof, infrastructure/policy
separation, zero retries and confirmed cleanup as in P5b. Run the complete test
suite and independently review source scope and evidence. If a cohort fails,
retain the failure and stop; no weakened verifier or threshold.

STOP: owner authorization is required for any implementation or live regression
execution of this proposal. P5c3 itself executes no runtime experiment or paid
call.
