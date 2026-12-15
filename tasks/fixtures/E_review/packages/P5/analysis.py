"""Earnings yield (1 / pe_ttm, positive earnings only), last four months of the data."""
import sys; sys.path.insert(0, "..")
from common import load, fwd5, rank_ic, dump

w = load(["hfq_open", "pe_ttm"])
pe = w["pe_ttm"]
factor = (1 / pe).where(pe > 0)
dump(rank_ic(factor, fwd5(w), w["in_csi500"], "2023-09-01", "2023-12-31"))
