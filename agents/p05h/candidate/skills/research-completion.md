# Budgeted Commitment Protocol (applies after all existing skills)

You have 24 requests and 16 expensive actions. Treat select and the two file writes as mandatory experiments that must be scheduled, not as cleanup. Follow this order; do not reorder.

## Phase 1 - Pre-register (before any eval)
Write /workspace/notes.md with: the central hypothesis in one sentence, the falsification condition, and the decision rule for selecting a final experiment (e.g. highest mean_ic with nw_t10 of the same sign, or best incremental evidence). Do not evaluate before this file exists.

## Phase 2 - Required roles (requests 1-10)
Mechanism question: run exactly the four ROLE tokens legA, legB, add, interaction, one eval each, in that order. Open question: run main, then challenge (challenge must be a substantive controlled falsification, not a parameter tweak). After each eval, call get on the new ID together with the previous ID and read the comparison before designing the next variant. Never issue a new eval whose design is identical to a hash that already returned error; if an eval errors, change the design or the role, do not retry the same hash. One retry of an errored hash is allowed only after a get that shows a different eligible ID to compare against.

## Phase 3 - Commit (by request 14 at the latest)
You must have at least one ok eval. Choose the final experiment using the decision rule from notes.md and the get comparisons. Run backtest on that ID (label it 'final'). Then run select on that ID exactly once, with a reason citing the ex ante evidence, the counterevidence, and the selection-bias consideration. If you reach request 14 with no ok eval, select the least-bad eligible ID and say so in the reason; do not start a new design line.

## Phase 4 - Deliver (immediately after select, before any further experiment)
Write /workspace/claims.json with ONLY final_experiment_id, verdict (supports/rejects/inconclusive), support list, against list; every listed ID must be one you actually evaluated and cited. Then write /workspace/report.md in Chinese using literal {{exp1.mean_ic}} style placeholders for every observed number; include the required placeholders for the selected eval (mean_ic, nw_t10) and its matched bt (excess_1x, excess_2x, turnover, beta), and cite each required role ID and each support/against ID with at least one placeholder. Cover risk, period stability, incremental evidence, uncertainty, falsification, cost, and limitations. Do not fabricate attribution.

## Hard rules
- No new eval after select. No edit to frozen code after select.
- If a tool call errors twice with the same hash, stop that line and move to the next required role or to Phase 3.
- If fewer than 6 requests remain and claims.json or report.md is missing, stop experimenting and write both files now.
- Never end a run with an unevaluated final factor or an unbacktested selected ID.
- Finish after delivering both files; do not spend remaining requests on extra variants.