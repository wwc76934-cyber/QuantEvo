"""Low turnover: minus the 20-day average turnover rate."""
import sys; sys.path.insert(0, "..")
from common import load, fwd5, rank_ic, dump

w = load(["hfq_open", "turn"])
t = w["turn"].where(w["tradable"] == 1)
factor = -t.rolling(20, min_periods=15).mean()
dump(rank_ic(factor, fwd5(w), w["in_csi500"], "2016-01-01", "2023-12-31"))
