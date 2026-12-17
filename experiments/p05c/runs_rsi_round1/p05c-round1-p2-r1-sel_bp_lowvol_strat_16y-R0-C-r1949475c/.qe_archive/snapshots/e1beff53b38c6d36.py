import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Weighted variant: 0.3 * z(BP) + 0.7 * z(LowVol60). Causal, masked to universe."""
    close = d["hfq_close"]
    pb = d["pb_mrq"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    bp = pd.DataFrame(np.where(pb > 0, 1.0 / pb, np.nan), index=pb.index, columns=pb.columns)
    bp_z = bp.rank(axis=1, pct=True) - 0.5

    ret = close / close.shift(1) - 1.0
    vol60 = ret.rolling(60, min_periods=40).std()
    lv_z = (-vol60).rank(axis=1, pct=True) - 0.5

    score = 0.3 * bp_z + 0.7 * lv_z
    return score.where(univ)
