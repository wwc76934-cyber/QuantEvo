import numpy as np
import pandas as pd


def _xs_rank_z(x: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional rank transform to centered uniform scores, per date (causal)."""
    r = x.rank(axis=1, pct=True)          # NaN-preserving cross-sectional pct rank
    return r - 0.5


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Composite Value + Low-Volatility factor (direction +1).

    score = 0.5 * z(BP) + 0.5 * z(LowVol60)
      - BP       = 1 / pb_mrq          (book-to-price; NaN when pb_mrq <= 0)
      - LowVol60 = -std(daily returns over past 60 trading days)

    Strictly causal: only past data (t and earlier); cross-sectional ranks use
    same-date information only. Masked to active universe.
    """
    close = d["hfq_close"]
    pb = d["pb_mrq"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- Leg 1: Book-to-Price ---
    bp = pd.DataFrame(
        np.where(pb > 0, 1.0 / pb, np.nan),
        index=pb.index, columns=pb.columns,
    )
    bp_z = _xs_rank_z(bp)

    # --- Leg 2: 60-day low realized volatility (negative of realized vol) ---
    ret = close / close.shift(1) - 1.0        # uses only info up to t
    vol60 = ret.rolling(60, min_periods=40).std()
    lowvol = -vol60
    lv_z = _xs_rank_z(lowvol)

    # --- Composite: equal-weight average of the two legs ---
    score = 0.5 * bp_z + 0.5 * lv_z

    return score.where(univ)
