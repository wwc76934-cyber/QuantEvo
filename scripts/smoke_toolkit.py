"""Smoke test the toolkit on the visible snapshot: a 5-day reversal factor, with a SciPy cross-check."""
import json, time
import numpy as np
import pandas as pd
from scipy import stats
from quantevo.tools import research as qe

t = time.time()
c = qe.wide("hfq_close").where(qe.wide("tradable") == 1)
f = -(c / c.shift(5) - 1)
rep = qe.evaluate(f, horizon=5, start="2016-01-01", end="2023-12-31")
print(qe.report_text(rep)[:1500])
s = rep["series"]
# independent SciPy spearman on 5 random dates
y = qe.forward_return(5)
u = qe.universe()
rng = np.random.default_rng(0)
for d in rng.choice(s.dropna().index, 5, replace=False):
    a, b = f.loc[d].where(u.loc[d]), y.loc[d]
    m = a.notna() & b.notna()
    print(str(d.date()), round(stats.spearmanr(a[m], b[m]).statistic, 10), round(s.loc[d, "rank_ic"], 10))
print("cov", qe.describe_coverage("2023-06-01", "2023-06-10").to_dict("records")[:2])
print("sec", round(time.time() - t, 1))
