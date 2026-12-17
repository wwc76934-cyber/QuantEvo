import numpy as np
import pandas as pd

# ============================================================
# sel_causal_regime_mom_16y — Tier 3
# Medium-term skip momentum: close.shift(20)/close.shift(120) - 1, direction +1
# V0: unconditional baseline (no regime gating)
# ============================================================

VARIANT = "V2_blended"  # V0_unconditional | V1_hard_gate | V2_blended


def _valid_universe(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _market_vol_regime(d):
    """Strictly causal 252d market volatility regime.

    mkt_ret_t  = equal-weighted mean daily return of valid-universe stocks (uses data <= t)
    vol252_t   = rolling std of mkt_ret over trailing 252 days (min_periods 126)
    hi_regime  = vol252_t > trailing 504d rolling median of vol252 (min_periods 252)
    No future shifts, no full-sample statistics.
    """
    close = d["hfq_close"]
    valid = _valid_universe(d)
    ret1 = close / close.shift(1) - 1.0
    mkt = ret1.where(valid).mean(axis=1)
    vol252 = mkt.rolling(252, min_periods=126).std()
    vol_med504 = vol252.rolling(504, min_periods=252).median()
    hi = (vol252 > vol_med504).astype(float)
    hi[vol252.isna() | vol_med504.isna()] = np.nan
    return vol252, hi


def compute(d):
    close = d["hfq_close"]
    valid = _valid_universe(d)

    # medium-term skip momentum (strictly past data only)
    mom = close.shift(20) / close.shift(120) - 1.0

    vol252, hi = _market_vol_regime(d)
    lo = 1.0 - hi  # low-vol regime indicator (NaN-safe handled below)

    if VARIANT == "V0_unconditional":
        sig = mom
    elif VARIANT == "V1_hard_gate":
        sig = mom.mul(lo, axis=0)
    elif VARIANT == "V2_blended":
        shape = mom.shape
        mask_hi = np.broadcast_to((hi == 0.0).values[:, None], shape)
        mask_na = np.broadcast_to(hi.isna().values[:, None], shape)
        w_arr = np.where(mask_hi, 1.0, 0.35)
        w_arr[mask_na] = np.nan  # unknown regime -> drop (strictly causal)
        w = pd.DataFrame(w_arr, index=mom.index, columns=mom.columns)
        sig = mom * w
    else:
        raise ValueError(VARIANT)

    sig = sig.where(valid)
    # cross-sectional rank -> [0,1]
    sig = sig.rank(axis=1, pct=True)
    return sig.where(valid)
