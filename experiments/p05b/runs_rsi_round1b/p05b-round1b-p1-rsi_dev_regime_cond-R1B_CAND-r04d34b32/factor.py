import numpy as np
import pandas as pd

# MODE switches the variant under test:
#   uncond    : unconditional medium-horizon momentum (baseline)
#   flip      : momentum sign-flipped in causal high-vol regime (binary)
#   cont      : momentum scaled continuously by causal vol gap (soft)
#   rsi_flip  : RSI(14)-dev sign-flipped in causal high-vol regime
MODE = "rsi_flip"
RSI_N = 28


def _valid_mask(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _momentum(close):
    """Medium-horizon momentum: 120d return skipping the most recent 20d."""
    return close.shift(20) / close.shift(120) - 1.0


def _rsi_dev(close, n=14):
    """RSI(n) deviation from 50, in [-50, 50]. Wilder smoothing (causal)."""
    delta = close.diff()
    up = delta.clip(lower=0.0)
    dn = (-delta).clip(lower=0.0)
    au = up.ewm(alpha=1.0 / RSI_N, adjust=False, min_periods=RSI_N).mean()
    ad = dn.ewm(alpha=1.0 / RSI_N, adjust=False, min_periods=RSI_N).mean()
    rs = au / ad.replace(0.0, np.nan)
    rsi = 100.0 - 100.0 / (1.0 + rs)
    return rsi - 50.0


def _market_vol_regime(d, vol_win=20, regime_win=252):
    """Strictly causal market volatility regime.

    mkt_vol_t  = cross-sectional median of per-stock trailing vol_win realized vol
    regime_t   = trailing regime_win-day median of the mkt_vol time series
    high_vol_t = mkt_vol_t > regime_t   (boolean, uses only data <= t)
    """
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1.0
    stock_vol = ret.rolling(vol_win, min_periods=vol_win // 2).std()
    mask = _valid_mask(d)
    mkt_vol = stock_vol.where(mask).median(axis=1)
    regime = mkt_vol.rolling(regime_win, min_periods=regime_win // 2).median()
    high_vol = (mkt_vol > regime) & regime.notna()
    vol_gap = (mkt_vol - regime) / regime.replace(0.0, np.nan)
    return high_vol, vol_gap


def compute(d):
    close = d["hfq_close"]
    mask = _valid_mask(d)

    if MODE in ("rsi_flip", "rsi_uncond"):
        base = _rsi_dev(close)
    else:
        base = _momentum(close)

    high_vol, vol_gap = _market_vol_regime(d)

    if MODE in ("uncond", "rsi_uncond"):
        signal = base
    elif MODE in ("flip", "rsi_flip"):
        # +1 in low-vol (momentum), -1 in high-vol (reversal); broadcast per date
        sign_s = pd.Series(np.where(high_vol.to_numpy(), -1.0, 1.0), index=close.index)
        signal = base.mul(sign_s, axis=0)
    elif MODE == "cont":
        # soft regime weight in [-1, 1]: +1 deep low-vol, -1 deep high-vol
        w_s = (-vol_gap).clip(-1.0, 1.0)
        signal = base.mul(w_s, axis=0)

    signal = signal.where(mask)
    return signal
