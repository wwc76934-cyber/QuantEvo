"""Six-month momentum: return from t-120 to t-20."""
import sys; sys.path.insert(0, "..")
from common import load, fwd5, rank_ic, dump

w = load(["hfq_close", "hfq_open"])
c = w["hfq_close"].where(w["tradable"] == 1)
factor = c.shift(20) / c.shift(120) - 1
dump(rank_ic(factor, fwd5(w), w["in_csi500"], "2016-01-01", "2023-12-31"))
