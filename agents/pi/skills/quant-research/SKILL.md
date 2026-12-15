---
name: quant-research
description: Price-volume factor research on the mounted A-share CSI 500 snapshot. Use for any task that explores data, builds or tests a factor, audits a research result, or writes a research conclusion.
---

# Quant research on the QuantEvo snapshot

## What you have
- Data, read-only, at `/data`: `panel.parquet` (one row per date x instrument), `universe.parquet`, `calendar.parquet`, `index.parquet`, `README.md` (field meanings and known limits), `manifest.json`, and a Qlib provider at `/data/qlib`. Read `/data/README.md` first.
- A trusted toolkit: `from quantevo.tools import research as qe`. Read its source at `/opt/quantevo/quantevo/tools/research.py` for exact semantics. Main calls: `qe.wide(field)`, `qe.universe()`, `qe.forward_return(horizon)`, `qe.evaluate(factor, horizon, start, end)`, `qe.factor_correlation({...})`, `qe.describe_coverage()`, `qe.qlib_factor_wide(expr)`.
- Python 3.11 with pandas, numpy, scipy, statsmodels, scikit-learn, lightgbm, pyqlib. No network.
- Your working folder `/workspace` is the only writable place that is kept.

## Rules that protect the result
- A factor value at date t may use data up to the close of t only. Never use `shift(-k)` or `Ref(x, -k)` on inputs.
- When you shift or roll, do it per instrument (wide frames do this by column; long frames need `groupby("instrument")`).
- Missing is missing. Do not fill returns or prices with 0.
- Daily IC on overlapping h-day returns is autocorrelated. Use the Newey-West t or the non-overlapping t that `qe.evaluate` returns.
- Every variant you test is a trial. Report how many you tried. A best-of-many result needs a stricter bar.
- Data after the snapshot end does not exist for you. Final evaluation on later data is done by someone else.
- A clear negative result is a valid result. Say so when evidence is weak.

## Deliverables (unless the task says otherwise)
- `/workspace/report.md`: question, data used, what you tried in order and why, results with numbers, conclusion, limits.
- `/workspace/research_log.md`: short dated notes per round: what you expected, what you saw, what you will do next.
- `/workspace/submission/factor.py` defining `compute(data) -> pandas.DataFrame`, where `data` is a dict of wide frames keyed by panel field names (for example `data["hfq_close"]`), each indexed by date with instrument columns. Return a date x instrument frame. It must not read files; it gets everything through `data`.
- `/workspace/submission/claims.json`: `{"hypothesis": str, "verdict": "supported" | "not_supported" | "inconclusive", "horizon": int, "period": [start, end], "fields_used": [..], "trials": int, "claimed": {"rank_ic_mean": float, "rank_ic_t_nw": float, "long_short_mean": float}}`.
