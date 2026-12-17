import numpy as np
import pandas as pd

WINDOW = 60          # trailing window per Tier-2 spec
MIN_NEG = 10         # min negative-return days for a valid semi-vol estimate


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Downside semi-volatility factor (negated).

    factor = -std(negative daily close-to-close returns over trailing 60d).
    Lower downside semi-vol => higher factor value => predicted higher 5d return (direction +1).
    Strictly causal: rolling window uses only past/current data; masked to active universe.
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)

    # negative returns only; NaN elsewhere (non-negative returns excluded from std)
    neg = ret.where(ret < 0.0)

    cnt = neg.rolling(WINDOW, min_periods=1).count()
    semi = neg.rolling(WINDOW, min_periods=WINDOW // 2).std()

    factor = -semi
    factor = factor.where(cnt >= MIN_NEG)  # require enough downside observations

    # active universe mask: CSI500 member and tradable today
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)
    return factor
