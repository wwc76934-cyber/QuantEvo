"""LIQ-INST: daily instability of trading liquidity (CSI500 panel).

Composite of two scale-free instability measures over a trailing 20-day window:
  A) coefficient of variation of daily traded value (amount),
  B) volatility of daily log-changes in the Amihud price-of-liquidity
     (|ret| / amount), i.e. instability of the *price* of liquidity.
Cross-sectionally rank-averaged. No imputation: any missing input propagates NaN.
"""
import numpy as np
import pandas as pd

WINDOW = 20
MIN_PERIODS = 12


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]

    ret = close.pct_change(fill_method=None)

    amt = amount.where(amount > 0)  # invalid/zero turnover -> NaN, not imputed
    amihud = ret.abs() / amt

    # A) relative swing of traded value
    m = amt.rolling(WINDOW, min_periods=MIN_PERIODS).mean()
    s = amt.rolling(WINDOW, min_periods=MIN_PERIODS).std()
    cv_amount = s / m

    # B) instability of the price of liquidity (log-change vol of Amihud)
    lam = np.log1p(amihud * 1e9)
    inst_amihud = lam.diff().rolling(WINDOW, min_periods=MIN_PERIODS).std()

    ra = cv_amount.rank(axis=1, pct=True)
    rb = inst_amihud.rank(axis=1, pct=True)
    f = 0.5 * ra + 0.5 * rb  # NaN if either component missing

    tradable = data["tradable"].astype(float).fillna(0.0) > 0
    member = data["in_csi500"].astype(float).fillna(0.0) > 0
    f = f.where(tradable & member)

    return f.astype(float)
