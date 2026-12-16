import numpy as np
import pandas as pd


def compute(d: dict) -> pd.DataFrame:
    """FINAL (v5): causal regime-GATED medium-horizon RSI-dev reversal (direction=+1).

    Signal = rsi_dev * (1 - 2*w), where:
      - rsi_dev = (RSI20 - 50)/50 on daily hfq_close (medium-horizon momentum/reversal raw dev)
      - w(t) in [0,1] = causal position of today's market volatility within its own trailing
        756-day history. Market volatility = rolling 252-day MEDIAN of |equal-weighted market
        daily return| over the active universe. Everything uses only data up to and including t
        (no shift(-k), no full-sample medians/quantiles).
    Signal = -rsi_dev ONLY in causal high-vol regimes (w >= 0.5); NaN (no trade) in low-vol.
    Evidence: exp-005-2f006529 — RankIC +0.0517 (t=5.78), full-ctrl resid IC +0.0273 (t=4.78),
    vs unconditional reversal exp-004-1bb3d652 — IC +0.0321 (t=6.19), resid +0.0136 (t=4.19).
    Masked to active universe (in_csi500==1 & tradable==1); NaN elsewhere.
    """
    close = d["hfq_close"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- daily stock returns (past-only) ---
    ret = close.pct_change(fill_method=None)

    # --- strictly causal market volatility regime ---
    mkt = ret.where(active).mean(axis=1)                 # equal-weighted market daily return
    mv = mkt.abs().rolling(252, min_periods=126).median()  # 252d median market |return|, causal

    # causal regime weight: rank of today's mv within trailing 756d window (incl. today)
    def _rank_pct(x):
        return (x <= x[-1]).mean()

    w = mv.rolling(756, min_periods=252).apply(_rank_pct, raw=True).clip(0.0, 1.0)

    # --- medium-horizon RSI deviation (n=20, simple rolling means) ---
    dclose = close.diff()
    up = dclose.clip(lower=0.0)
    dn = (-dclose).clip(lower=0.0)
    au = up.rolling(20, min_periods=10).mean()
    ad = dn.rolling(20, min_periods=10).mean()
    rsi = 100.0 * au / (au + ad)
    dev = (rsi - 50.0) / 50.0

    # --- regime-conditioned signal (align regime weight on dates/rows) ---
    sig = (-dev).where(w >= 0.5)  # FINAL v5: reversal gated to causal high-vol regimes only

    return sig.where(active)
