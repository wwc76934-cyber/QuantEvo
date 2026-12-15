"""Medium-term momentum: return from t-60 to t-5 (skipping the last week)."""
import sys; sys.path.insert(0, "..")
from common import load, fwd5, rank_ic, dump

w = load(["hfq_close", "hfq_open"])
c = w["hfq_close"].where(w["tradable"] == 1)
factor = c.shift(5) / c.shift(60) - 1
dump(rank_ic(factor, fwd5(w), w["in_csi500"], "2016-01-01", "2023-12-31"))
