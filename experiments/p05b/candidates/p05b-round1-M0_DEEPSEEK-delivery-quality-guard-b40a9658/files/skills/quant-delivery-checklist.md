# Quantitative Research Delivery Checklist

## Core Deliverable Requirements
1. **Factor Implementation** (`factor.py`): Must be the final version used for the last evaluation/backtest.
2. **Claims** (`claims.json`): Must contain `hypothesis`, `direction`, `trials`, `mean`, `t10`, `verdict`.
   - `trials` must match the number of valid archived experiments (see `.qe_archive/experiments.jsonl`).
   - `mean` and `t10` must exactly match the final evaluation receipt.
   - `verdict` must follow the contract: `supports` requires days≥100, direction*mean≥0.01, p≤0.05; `opposes` requires direction*mean≤-0.01, p≤0.05; otherwise `insufficient`.
3. **Research Report** (`report.md`): Must include:
   - Hypothesis and factor logic.
   - Exact receipt metrics (RankIC, t10, p-value, incremental OLS results).
   - Strategy backtest attribution (ann. excess, IR, turnover, fee stress).
   - Sub‑period/regime stability analysis.
   - Head‑to‑head comparison with baseline or alternative signals (if relevant).
   - Turnover and cost analysis.
   - Honest limitations and falsification attempts.
4. **Experimental Log** (`notes.md`): Must pre‑register each hypothesis before evaluation and record decision rationale.

## Grounding Verification
- Every claim in `report.md` must be backed by a signed receipt (experiment or backtest) archived in `.qe_archive/`.
- Use `python3 /checks/delivery_guard.py` to verify consistency before finalizing.
- If the guard reports missing deliverables or inconsistencies, fix them before submitting.

## Common Pitfalls to Avoid
- **Missing core deliverables**: Ensure all four files exist and are non‑empty.
- **Report ungrounded in final receipt**: The report must cite specific receipt metrics, not just qualitative descriptions.
- **Missing strategy backtest attribution**: Always run at least one backtest (`/tools/backtest.py`) and discuss its results.
- **Missing turnover and cost analysis**: Include implied turnover from evaluation and actual turnover from backtest, discuss cost impact.
- **Missing head‑to‑head strategy comparison**: If you test multiple variants, compare them directly.
- **Shallow single‑trial exploration**: Iterate and refine; use incremental OLS and sub‑period checks.
- **Redundant repeated evaluations**: Avoid running the same hypothesis multiple times without refinement.
- **Factor execution failed**: Test your factor code with a simple script before full evaluation.

## Final Steps Before Submission
1. Run `python3 /checks/delivery_guard.py`.
2. If any issues are reported, address them.
3. Re‑run the guard to confirm all checks pass.
4. Ensure `claims.json` and `report.md` are saved and consistent.
5. Use your final model calls to double‑check everything.