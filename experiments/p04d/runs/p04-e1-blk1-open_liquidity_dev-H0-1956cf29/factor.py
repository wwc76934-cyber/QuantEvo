"""Liquidity-Flow Instability (LFI) — incremental version.

Raw LFI: rolling std (5d) of day-over-day log changes in dollar volume (amount).
Pre-registered hypothesis: higher LFI predicts LOWER 5-day forward returns (direction -1).

This module returns raw LFI by default (RAW_ONLY=True). With RAW_ONLY=False it returns the
INCREMENTAL factor: the daily cross-sectional rank-regression residual of raw LFI after
removing 5-day reversal (ret5) and 20-day volatility (vol20).
Pre-registration, results and falsifiers: notes.md; full discussion: report.md.
"""

import numpy as np

LOOKBACK = 5   # window of daily liquidity-flow changes
MIN_OBS = 3    # require at least 3 valid daily changes in the window
RAW_ONLY = True  # primary submission = raw LFI; residual (incremental) version in git-style history exp-002


def compute(data):
    """Return a float DataFrame (dates x instruments), NaN for gaps, no imputation."""
    amount = data["amount"]
    close = data["hfq_close"]

    # --- raw LFI: dispersion of recent liquidity-flow innovations ---
    pos = amount.where(amount > 0)
    log_amt = np.log(pos)
    dlog = log_amt - log_amt.shift(1)
    lfi = dlog.rolling(LOOKBACK, min_periods=MIN_OBS).std()
    lfi = lfi.where(amount.notna())

    if RAW_ONLY:
        return lfi.astype(float)

    # --- controls: basic reversal and volatility ---
    ret1 = close.pct_change(fill_method=None)
    ret5 = close.pct_change(5, fill_method=None)
    vol20 = ret1.rolling(20, min_periods=10).std()

    # --- cross-sectional rank orthogonalization (nan-aware, per day) ---
    def xrank(df):
        return df.rank(axis=1, pct=True)

    y = xrank(lfi).values.astype(float)                                  # (T, N)
    C = np.stack([xrank(ret5).values.astype(float),
                  xrank(vol20).values.astype(float)], axis=2)            # (T, N, 2)
    with np.errstate(all="ignore"):
        y_c = y - np.nanmean(y, axis=1, keepdims=True)
        C_c = C - np.nanmean(C, axis=1, keepdims=True)
        num = np.nansum(C_c * y_c[:, :, None], axis=(1, 2))
        den = np.nansum(C_c ** 2, axis=(1, 2))
        beta = np.where(den > 0, num / np.where(den > 0, den, 1.0), 0.0)
        fit = np.nansum(C_c * beta[:, None, None], axis=2)
        res = y_c - fit

    return __import__("pandas").DataFrame(res, index=lfi.index, columns=lfi.columns).astype(float)
