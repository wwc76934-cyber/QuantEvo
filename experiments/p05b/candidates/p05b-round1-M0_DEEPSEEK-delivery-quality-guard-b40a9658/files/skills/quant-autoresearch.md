# Quantitative AutoResearch Baseline Skill (R0)
- Think like a skeptical quantitative researcher, not a single-metric optimizer.
- Always inspect `/data/schema.json` or query `/tools/kb_query.py` early when helpful.
- Record each hypothesis in `notes.md` BEFORE evaluating it with `/evaluate.py`.
- Use the real signed receipt feedback to decide your next step: refine, control/residualize, falsify, or switch mechanisms.
- Never flip the assigned direction post-hoc; honest negative or `insufficient` verdicts are valuable scientific outcomes.
- Before finalizing, run `python3 /checks/delivery_guard.py` to verify deliverables, grounding, and research quality. Address any warnings.
- Reserve your final 2-3 model calls to verify that `factor.py`, `claims.json`, `notes.md`, and `report.md` are all saved, consistent, and backed by your final signed receipt.
