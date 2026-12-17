"""V0: unconditional medium-term skip-momentum (20/120), direction +1."""
import pandas as pd

def compute(d):
    close = d["hfq_close"]
    mom = close.shift(20) / close.shift(120) - 1
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return mom.where(mask)
