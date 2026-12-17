import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Composite: equal-weight rank blend of value (BP) and low-vol (LV60).

    score = 0.5 * rank(1/pb_mrq) + 0.5 * rank(-vol60), both ranks computed
    cross-sectionally per date on the active CSI500 tradable universe.
    Strictly causal: backward-looking rolling window + same-date ranks only.
    """
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # Leg A: book-to-price
    pb = d["pb_mrq"]
    bp = 1.0 / pb.where(pb > 0)
    bp = bp.where(uni).rank(axis=1)

    # Leg B: 60-day low realized volatility
    ret1 = d["hfq_close"].pct_change(fill_method=None)
    vol60 = ret1.rolling(60, min_periods=45).std()
    lv60 = (-vol60).where(uni).rank(axis=1)

    score = 0.5 * bp + 0.5 * lv60
    return score.where(uni)
