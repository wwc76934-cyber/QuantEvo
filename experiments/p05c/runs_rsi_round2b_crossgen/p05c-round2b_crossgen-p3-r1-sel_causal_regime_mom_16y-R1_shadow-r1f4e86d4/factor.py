"""Strictly causal volatility-regime-gated medium-term skip momentum (120d window, 20d skip).

Variants (switch via env FACTOR_VARIANT):
  v0_uncond : unconditional skip momentum (baseline)
  v1_hard   : keep mom only in LOW-vol regime (causal expanding-median threshold), NaN otherwise
  v2_soft   : continuous causal gate w in [0,1] applied to cross-sectional z-scored mom
All statistics use only past data (shift(+k), rolling/expanding from the past side).
"""
import os
import numpy as np
import pandas as pd

VARIANT = os.environ.get("FACTOR_VARIANT", "v0_uncond")


def _xsz(x: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score over masked (active) cells only."""
    m = x.where(mask)
    mu = m.mean(axis=1)
    sd = m.std(axis=1)
    z = m.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    return z.where(mask)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mask = mask.fillna(False)

    # --- core signal: medium-term skip momentum, strictly backward looking ---
    mom = close.shift(20) / close.shift(120) - 1.0
    z = _xsz(mom, mask)

    variant = os.environ.get("FACTOR_VARIANT", VARIANT)

    if variant == "v0_uncond":
        out = z
    else:
        # --- strictly causal market volatility regime ---
        # equal-weighted market daily return from past prices only
        ret1 = close.pct_change(fill_method=None)
        mkt_ret = ret1.where(mask).mean(axis=1)
        vol252 = mkt_ret.rolling(252, min_periods=126).std()
        # causal threshold: expanding median of PAST vol252 values only (shift(1))
        thr = vol252.shift(1).expanding(min_periods=126).median()

        if variant == "v1_hard":
            low_vol = (vol252 <= thr).fillna(False)
            out = z.where(low_vol)
        elif variant == "v2_soft":
            # w=1 deep in low-vol, w=0 once vol exceeds thr by 25% of thr
            w = (1.0 - (vol252 - thr) / (0.25 * thr.abs().replace(0.0, np.nan)))
            w = w.clip(lower=0.0, upper=1.0)
            out = z.mul(w, axis=0)
        else:
            raise ValueError(f"unknown FACTOR_VARIANT: {variant}")

    return out.where(mask)
