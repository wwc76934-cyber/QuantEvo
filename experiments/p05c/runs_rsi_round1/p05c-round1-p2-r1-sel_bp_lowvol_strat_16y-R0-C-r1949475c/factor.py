import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Composite Value + Low-Volatility factor (direction +1).

    score = 0.3 * z(BP) + 0.7 * z(LowVol60)
      - BP       = 1 / pb_mrq          (book-to-price; NaN when pb_mrq <= 0)
      - LowVol60 = -std(daily returns over past 60 trading days)

    Weights chosen by head-to-head evidence: the 30/70 blend beat both standalone
    legs and the 50/50 blend on RankIC, incremental OLS residual IC, and net
    Ann_Excess at 0x/1x/2x fees (see notes.md / report.md).

    Strictly causal: only past data (t and earlier); cross-sectional rank-z uses
    same-date information only. Masked to active universe (in_csi500 & tradable).
    """
    close = d["hfq_close"]
    pb = d["pb_mrq"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- Leg 1: Book-to-Price ---
    bp = pd.DataFrame(
        np.where(pb > 0, 1.0 / pb, np.nan),
        index=pb.index, columns=pb.columns,
    )
    bp_z = bp.rank(axis=1, pct=True) - 0.5

    # --- Leg 2: 60-day low realized volatility (negative of realized vol) ---
    ret = close / close.shift(1) - 1.0        # uses only info up to t
    vol60 = ret.rolling(60, min_periods=40).std()
    lv_z = (-vol60).rank(axis=1, pct=True) - 0.5

    # --- Composite: 0.3 * value + 0.7 * low-vol ---
    score = 0.3 * bp_z + 0.7 * lv_z

    return score.where(univ)
