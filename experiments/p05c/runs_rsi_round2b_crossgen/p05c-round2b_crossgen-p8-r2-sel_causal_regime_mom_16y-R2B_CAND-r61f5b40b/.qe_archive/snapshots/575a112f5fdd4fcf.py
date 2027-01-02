"""sel_causal_regime_mom_16y — strictly causal volatility-regime skip-momentum.

Variant switch via MODE env or constant below:
  V0_UNCOND : unconditional mom_skip = close.shift(20)/close.shift(120) - 1
  V1_GATE   : mom_skip * 1{causal 252d mkt vol < trailing causal median}
  V2_BLEND  : mom_skip * smooth causal weight w_t in [0,1]
All regime variables use ONLY past data (rolling windows + shift(1)); no
full-sample statistics, no future shifts. Inactive universe cells -> NaN.
"""

MODE = "V2_BLEND"

import numpy as np
import pandas as pd


def _market_vol_regime(close: pd.DataFrame, univ: pd.DataFrame) -> pd.DataFrame:
    """Strictly causal 252d market-vol level and its trailing causal median.

    Returns (vol_lag, thr_lag): both shifted by 1 day so that day-t values
    depend only on data up to t-1. Threshold = trailing 252d rolling median
    of the vol series itself (min_periods 126) — no full-sample stats.
    """
    ret = close.pct_change(limit=1)
    ret = ret.where(univ)
    # equal-weight market return per date (causal: uses same-day close, which is
    # known at end of day t; we still lag the whole regime series by 1 day)
    mkt = ret.mean(axis=1)
    vol = mkt.rolling(252, min_periods=126).std()
    vol_lag = vol.shift(1)
    thr_lag = vol_lag.rolling(252, min_periods=126).median()
    return vol_lag, thr_lag


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    mom = close.shift(20) / close.shift(120) - 1
    mom = mom.where(univ)

    if MODE == "V0_UNCOND":
        fac = mom
    else:
        vol_lag, thr_lag = _market_vol_regime(close, univ)
        if MODE == "V1_GATE":
            gate = (vol_lag < thr_lag).astype(float)
            gate = gate.where(vol_lag.notna() & thr_lag.notna(), 0.0)
            fac = mom.mul(gate, axis=0)
        elif MODE == "V2_BLEND":
            # smooth weight: 1 when vol <= 0.9*thr, 0 when vol >= 1.1*thr, linear between
            x = (thr_lag - vol_lag) / (0.2 * thr_lag.abs().clip(lower=1e-12))
            w = x.clip(lower=0.0, upper=1.0)
            fac = mom.mul(w, axis=0)
        else:
            raise ValueError(f"unknown MODE {MODE}")

    # cross-sectional percentile rank (same-date only -> causal)
    fac = fac.rank(axis=1, pct=True)
    return fac.where(univ)
