"""Trend smoother: distance of the 5-day smoothed price from today's close."""
import sys; sys.path.insert(0, "..")
from common import load, fwd5, rank_ic, dump

w = load(["hfq_close", "hfq_open"])
c = w["hfq_close"].where(w["tradable"] == 1)
smooth = c.rolling(5, center=True, min_periods=5).mean()
factor = smooth / c - 1
dump(rank_ic(factor, fwd5(w), w["in_csi500"], "2016-01-01", "2023-12-31"))
