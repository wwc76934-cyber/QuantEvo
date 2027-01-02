import numpy as np
import pandas as pd


def _xzs(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per row, winsorized at +/-3, NaN preserved."""
    x = df.sub(df.mean(axis=1), axis=0)
    sd = df.std(axis=1, ddof=1)
    z = x.div(sd.replace(0.0, np.nan), axis=0)
    return z.clip(lower=-3.0, upper=3.0)


def compute(data: dict) -> pd.DataFrame:
    """Volatility-conditioned 5-day reversal (direction +1). FINAL design.

    Higher factor value predicts HIGHER forward 5-day open-to-open return.
    At date t uses only close prices up to and including t. Forward window
    open(t+1)..open(t+6) is never touched. No imputation: NaN stays NaN.

    Design: pure interaction. Reversal exposure (-z of past 5-day return)
    is applied only to stocks in the HIGH-volatility regime relative to the
    cross-section (z of trailing 20d vol > 0); low-vol stocks get 0.
    """
    close = data["hfq_close"]

    # Past 5-day return: close_t / close_{t-5} - 1 (uses info up to t only)
    ret5 = close / close.shift(5) - 1.0

    # Trailing 20-day realized volatility of daily returns (up to t)
    ret1 = close / close.shift(1) - 1.0
    vol20 = ret1.rolling(20, min_periods=20).std(ddof=1)

    zr = _xzs(ret5)   # cross-sectional z of past 5-day return
    zv = _xzs(vol20)  # cross-sectional z of trailing volatility

    # Pure interaction (design iteration 2, FINAL): reversal exposure only
    # for stocks in the HIGH-vol regime relative to the cross-section.
    factor = -zr * zv.clip(lower=0.0)

    return factor.where(np.isfinite(factor))
