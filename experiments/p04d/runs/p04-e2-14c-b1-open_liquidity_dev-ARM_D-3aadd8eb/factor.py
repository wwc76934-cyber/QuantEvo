import numpy as np
import pandas as pd


def compute(data):
    """Liquidity churn instability (LCI).

    Rolling 20d std of daily log turnover changes (turnover = volume/tradable),
    winsorized cross-sectionally at 1%/99%. Returns dates x instruments
    DataFrame, NaN where inputs are missing.
    """
    vol = data["volume"]
    trad = data["tradable"]
    close = data["hfq_close"]

    # turnover; guard against non-positive values without imputing gaps
    tv = vol / trad.replace(0, np.nan)
    tv = tv.where(tv > 0)
    logtv = np.log(tv)

    # daily log liquidity change
    dliq = logtv - logtv.shift(1)

    # raw LCI: 20d rolling std, min 10 obs
    raw = dliq.rolling(20, min_periods=10).std()
    # winsorize cross-sectionally at 1/99 pct to tame tails
    raw = raw.clip(
        lower=raw.quantile(0.01, axis=1), upper=raw.quantile(0.99, axis=1), axis=0
    )

    return raw
