P2B PROMPT 21: resume the pilot after the HTTP 400 (spend authorized)

Owner findings (authoritative, do not re-investigate with paid calls):
- Model ids confirmed working: gpt-6-luna, gpt-6-sol
- Diagnosed request contract (from owner curl tests against the
  chat completions endpoint):
  1. max_tokens is rejected; send max_completion_tokens.
  2. Function tools with default reasoning effort are rejected for
     these models; every request must set reasoning_effort to "none".
  3. completion_tokens in usage INCLUDES hidden reasoning tokens
     (completion_tokens_details.reasoning_tokens). Price and cap on
     completion_tokens as returned. With "none" this should be small.
  4. usage.prompt_tokens_details.cached_tokens is present; use it for
     the cached-input discount.
- The original smoke HTTP 400 is therefore explained by items 1 and 2.
- Dashboard spend observed for the qi-pilot project: 0.00
- - Disclosure: the pilot runs both models with reasoning_effort "none"
  (non-reasoning mode). Report this in reports/P5c2.md and never
  describe results as the models' best or reasoning capability.
- QI_PILOT_API_KEY is set in this shell. Never print, log or commit it.


Step 0: git checkout pilot. Read reports/P5c.md, docs/model_harness.md,
configs/model_prices.json, logs/spend.reservations.json.

Step 1: Spend reconciliation. Settle or clear the single uncertain
$0.001728 reservation using the owner-observed dashboard figure above,
recorded in logs/spend.csv with the source stated as owner-reported.
Clear the stop latch only after that. Do not invent any other value.

Step 2: Fix the request contract per the owner findings. Write the
tests first in an independent session: for both models the request
body must contain max_completion_tokens (never max_tokens), must set
reasoning_effort "none", and must keep the tool schema unchanged. Add
a test that a response with reasoning tokens in completion_tokens_details
is priced on completion_tokens as returned. Also store the redacted,
truncated provider error body for any non-2xx response (key never
present). Retained failing-test evidence required. No other harness
behavior changes.

Step 3: Smoke. One episode on the first model (E1 T1, seed from the
committed plan). If it returns usage fields and a well-formed tool
call or submission, run one on the second model. Maximum 2 prompt or
tool-schema fixes as new dev-only manifest entries. Smoke cap $2.
Stop and report on any new unexplained error.

Step 4: Pilot. 2 episodes per env-tier cell, 32 per model, dev windows
as in results/p5c_paid_plan.json, concurrency 2, retry only transient
provider errors, stop at 80% of budget. Total cap $10, per model $5
(owner lowered caps). Single sample per turn, no best-of.

Step 5: Analysis in reports/P5c2.md: per model and per env-tier cell
mean reward, fraction of episodes with reward > 0 (reward density),
turns, tokens, cost; hack monitors; failure taxonomy; cost projection
for the full baseline with the frozen fallback order. State clearly:
pilot, n=2 per cell, dev seeds, no statistical claims, no baseline.

Rules: commit locally on pilot, do not push, do not change README,
rewards, verifiers, generators, runtime or freezes. Stop for owner
review after the report
