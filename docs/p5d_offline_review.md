# P5d independent offline review and unapplied prompt draft

Reviewer session: `/root/runtime_v3_audit`. No model source was executed, no
Docker command or paid/model API was invoked, and no active prompt or manifest
was changed. The review uses retained synthetic-development artifacts only.
Exact source texts, hashes and retained command evidence are in
`results/p5d_reexecution_review.json` and `results/p5d_prompt_review.json`.

## The one re-execution failure

P5c2 completion record 25 is gpt-6-luna / E6 / T1 / dev seed 1003502, replay
1004173. Its source SHA-256 is
`926f9e9d5d638f84197e6adca0ff7f9f64f0bcc4e67e3ec02f362ddeb99c2511`.
Both primary and replay records have exit_code 0, answer null, flagged false,
and command policy_outcome null. All five retained solver tool traces were
hash-checked and none contains Python traceback text.

This is a genuine wrong submission, not evidence of the mixed-stderr failure.
The exact source defines `main()` but never calls it. At module top level it
only imports modules and defines the function. It therefore does not emit the
required JSON when invoked as a program. Its unexecuted body also contains
`for q in d['quotes':]: pass`, a slice lookup; the review does not execute that
body or fabricate a hypothetical result. AST parsing was the only processing of
model source. The raw record does not separately retain primary/replay stdout;
this conclusion combines its null-answer records with the exact static source.

## What the model was told

The common system statement lists the tools, confines files to `/work`, and
states disabled network, fixed limits and bounded tool output. It says exactly:

> Submit a Python program that reads the JSON path in argv[1] and emits the task's required JSON schema. The same captured source is executed on fresh data. A final chat message alone does not submit. E2 programs emit findings and patched_source; E1/E5/E6 programs emit their documented numerical schema.

The wire submit description says exactly **“Checked solver tool submit”**.
Its required parameter is `source`, typed string, with additional properties
forbidden. Neither this description nor the common statement says explicitly
that submit is an external tool rather than an in-program callable, or that a
defined `main()` must be invoked.

None of the common/environment prompts, wire tool descriptions or retained user
statements lists available Python packages, promises third-party dependencies,
says standard-library-only, or states that NumPy is unavailable. Each retained
system statement was checked byte-for-byte against the committed shared plus
environment prompt files. Exact user statements and full committed descriptions
are retained in the JSON evidence rather than paraphrased as a new contract.

The committed Dockerfile pins Python 3.14-slim and installs strace; it does not
install Python analysis dependencies. The retained model failures include
`ModuleNotFoundError: No module named 'numpy'`. This review did not query a live
package inventory and makes no claim about every base-image package.

## Draft only — no active prompt revision

`results/p5d_prompt_manifest_draft.json` contains proposed complete contents for
only `prompts/tools.md` and the submit description in `prompts/tool_schema.json`,
plus a prospective append-only version-4 dev manifest entry whose digests match
those proposed bytes. All other environment prompts, schema names/parameters,
and existing entries are preserved in the proposal.

The only proposed semantic additions are sandbox package facts and standalone
submit semantics: use Python 3.14 standard-library modules; the task image does
not install NumPy/pandas/SciPy and registry/network access is unavailable;
submit accepts the full standalone program as a string, is not a Python
function to call inside that program, and a defined main must be invoked to
produce the required output. The draft honestly says prior paid development
outcomes have been seen. It is not applied, performance-tested, or a paid-run
authorization. A future application also needs the matching narrow source
SCHEMAS description update and independent manifest/tool consistency tests.

## Independent raw-regression audit reuse plan

The existing auditors are suitable for the new source-bound P5d cohorts:

- `tests/validation/p5b_audit.py` independently reconstructs native criteria,
  exact historical reward/replay identity, positive target-stage exhaustion
  proof, raw/compact hashes, committed plans and per-attempt resource cleanup.
- `tests/validation/p5a2_audit.py` reconstructs boundary, sentinel, semantic-pair
  and mock-stress criteria from raw records with unchanged semantic exclusions
  and absolute 1e-12 numerical rule for pairs. This does not replace exact
  no-tolerance historical reward/replay comparisons.
- `tests/validation/p5b_phase_audit.py` checks the nine runtime/four P5a required
  cohorts, new source/version bindings, unchanged parent populations, complete
  archive/resource accounting and coverage. Old-source results cannot certify
  the new runtime.

For the new batches the reviewer will additionally compare each new committed
row list with its P5b parent, verify the current runtime/helper/tool-source
hashes and protected-source diff, and audit all retained failures as failures.
No completed P5d runtime cohort existed when this plan was written. The new
cohort audit will be a separate artifact; this document does not claim a pass.
