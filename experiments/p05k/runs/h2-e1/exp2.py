import numpy as np
import pandas as pd

def compute(d):
    close = d['hfq_close'].to_numpy(dtype='float64')
    high = d['hfq_high'].to_numpy(dtype='float64')
    low = d['hfq_low'].to_numpy(dtype='float64')
    act = ((d['in_csi500'] == 1) & (d['tradable'] == 1)).to_numpy()
    idx = d['hfq_close'].index
    cols = d['hfq_close'].columns
    n, m = close.shape
    with np.errstate(divide='ignore', invalid='ignore'):
        rng = high - low
        loc = np.where(rng > 0, (close - low) / rng - 0.5, np.nan)
    loc = np.where(act, loc, np.nan)
    # causal 5-session mean via cumulative sums
    cs = np.cumsum(np.nan_to_num(loc, nan=0.0), axis=0)
    cnt = np.cumsum(np.isfinite(loc).astype('float64'), axis=0)
    F = np.full((n, m), np.nan)
    F[4:] = (cs[4:] - cs[:-4]) / 5.0
    F[4:] = np.where(cnt[4:] - cnt[:-4] == 5, F[4:], np.nan)
    # ret5
    ret5 = np.full((n, m), np.nan)
    with np.errstate(divide='ignore', invalid='ignore'):
        ret5[5:] = close[5:] / close[:-5] - 1.0
    mask = act & np.isfinite(F) & np.isfinite(ret5)
    F = np.where(mask, F, np.nan)
    good = np.isfinite(F).sum(axis=1) >= 30
    F = np.where(good[:, None], F, np.nan)
    # challenge: per-date OLS residual of F on [1, ret5]
    R = np.full((n, m), np.nan)
    for t in range(n):
        msk = np.isfinite(F[t]) & np.isfinite(ret5[t])
        k = msk.sum()
        if k < 30:
            continue
        y = F[t, msk]
        x = ret5[t, msk]
        xm = x.mean(); ym = y.mean()
        dx = x - xm
        sxx = (dx * dx).sum()
        if sxx <= 0:
            continue
        b = (dx * (y - ym)).sum() / sxx
        R[t, msk] = y - ym - b * dx
    return pd.DataFrame(R, index=idx, columns=cols, dtype='float64')
