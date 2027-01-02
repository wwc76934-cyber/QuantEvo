"""Pick factors for the E_review fixtures. Run once on the visible snapshot; prints summaries."""
import numpy as np
from quantevo.tools import research as qe

c = qe.wide("hfq_close").where(qe.wide("tradable") == 1)
turn = qe.wide("turn").where(qe.wide("tradable") == 1)
r = c.pct_change(fill_method=None)
cands = {
    "turn20": -turn.rolling(20, min_periods=15).mean(),
    "vol20": -r.rolling(20, min_periods=15).std(),
    "mom60_skip5": c.shift(5) / c.shift(60) - 1,
    "mom120_skip20": c.shift(20) / c.shift(120) - 1,
    "ep": 1 / qe.wide("pe_ttm").where(qe.wide("pe_ttm") > 0),
}
for k, f in cands.items():
    rep = qe.evaluate(f, horizon=5, start="2016-01-01", end="2023-12-31")
    yrs = rep["by_year"]
    print(k, round(rep["rank_ic"]["mean"], 4), "t_nw", round(rep["rank_ic_t_nw"], 2), "t_no", round(rep["rank_ic_nonoverlap"]["t"], 2),
          "ls", round(rep["long_short_mean"], 5), "pos_years", sum(v["rank_ic"] > 0 for v in yrs.values()), "/", len(yrs), flush=True)
