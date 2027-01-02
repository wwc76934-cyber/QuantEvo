import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Final factor: equal-weight rank composite of value (BP) and 60-day
    low realized volatility (LV60), direction +1.

    score = 0.5 * rank(1/pb_mrq) + 0.5 * rank(-vol60)

    Selected head-to-head over both standalone legs because it delivers the
    best NET biweekly Top-50 TS-CSNet V2 performance (1x-fee Ann_Excess
    +0.32% vs -0.48% BP and -1.68% LV60; 2x-fee -0.62% vs -1.06%/-2.99%)
    with intermediate turnover (3.31x) — the value leg offsets the pure
    low-vol leg's high turnover (4.67x) and low ExPost_Beta (0.607).

    Causality: only backward-looking rolling stats (past 60d returns,
    min_periods=45) and same-date cross-sectional ranks; no shift(-k),
    no full-sample normalization; masked to in_csi500==1 & tradable==1.
    """
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # Leg A: book-to-price (guard non-positive book -> NaN)
    pb = d["pb_mrq"]
    bp = 1.0 / pb.where(pb > 0)
    bp = bp.where(uni).rank(axis=1)

    # Leg B: 60-day low realized volatility (higher score = lower vol)
    ret1 = d["hfq_close"].pct_change(fill_method=None)
    vol60 = ret1.rolling(60, min_periods=45).std()
    lv60 = (-vol60).where(uni).rank(axis=1)

    score = 0.5 * bp + 0.5 * lv60
    return score.where(uni)
