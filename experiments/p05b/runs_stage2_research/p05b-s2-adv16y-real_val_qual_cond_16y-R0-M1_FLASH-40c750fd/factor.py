"""V4: EP-only (earnings yield). Isolates the strongest value component."""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    act = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    pe = d["pe_ttm"].where(act)
    ep = 1.0 / pe.replace(0, np.nan)
    return ep.rank(axis=1, pct=True).where(act)
