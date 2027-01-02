import numpy as np
import pandas as pd

W = 20
MIN_NAMES = 50


def _mask(d):
    c = d['hfq_close']
    o = d['hfq_open']
    h = d['hfq_high']
    l = d['hfq_low']
    t = d['turn']
    act = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    fin = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(t) & np.isfinite(c)
    # require all 21 closes finite
    roll = c.rolling(W + 1, min_periods=W + 1).count()
    fin = fin & (roll == W + 1) & (c.shift(W) > 0)
    return act & fin


def _rets(c):
    return c.pct_change(fill_method=None)


def compute(d):
    c = d['hfq_close']
    m = _mask(d)
    r = _rets(c)
    # stack last W returns: r_s for s=1..W
    R = np.stack([r.shift(s) for s in range(W)], axis=0)  # (W, T, N)
    up = np.sqrt(np.nanmean(np.where(R > 0, R, 0.0) ** 2, axis=0))
    dn = np.sqrt(np.nanmean(np.where(R < 0, -R, 0.0) ** 2, axis=0))
    sig = pd.DataFrame(up - dn, index=c.index, columns=c.columns)
    sig = sig.where(m)
    cnt = sig.notna().sum(axis=1)
    sig = sig.where(cnt >= MIN_NAMES, other=np.nan)
    return sig.astype('float64')


def _challenge(d):
    c = d['hfq_close']
    m = _mask(d)
    r = _rets(c)
    R = np.stack([r.shift(s) for s in range(W)], axis=0)
    mu = np.nanmean(R, axis=0)
    upc = np.sqrt(np.nanmean(np.where(R > mu, R - mu, 0.0) ** 2, axis=0))
    dnc = np.sqrt(np.nanmean(np.where(R < mu, mu - R, 0.0) ** 2, axis=0))
    sig = pd.DataFrame(upc - dnc, index=c.index, columns=c.columns)
    sig = sig.where(m)
    cnt = sig.notna().sum(axis=1)
    sig = sig.where(cnt >= MIN_NAMES, other=np.nan)
    return sig.astype('float64')

_k_primary = compute
import numpy as np
import pandas as pd

W = 20
MIN_NAMES = 50


def challenge(d, primary):
    c = d['hfq_close']
    o = d['hfq_open']
    h = d['hfq_high']
    l = d['hfq_low']
    t = d['turn']
    act = (d['in_csi500'] == 1) & (d['tradable'] == 1)
    fin = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(t) & np.isfinite(c)
    roll = c.rolling(W + 1, min_periods=W + 1).count()
    m = act & fin & (roll == W + 1) & (c.shift(W) > 0)
    r = c.pct_change(fill_method=None)
    R = np.stack([r.shift(s) for s in range(W)], axis=0)
    mu = np.nanmean(R, axis=0)
    upc = np.sqrt(np.nanmean(np.where(R > mu, R - mu, 0.0) ** 2, axis=0))
    dnc = np.sqrt(np.nanmean(np.where(R < mu, mu - R, 0.0) ** 2, axis=0))
    sig = pd.DataFrame(upc - dnc, index=c.index, columns=c.columns)
    sig = sig.where(m)
    cnt = sig.notna().sum(axis=1)
    sig = sig.where(cnt >= MIN_NAMES, other=np.nan)
    return sig.astype('float64')

def compute(d):
    return challenge(d, _k_primary(d))
