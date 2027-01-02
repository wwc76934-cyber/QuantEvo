import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].astype("float64")
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    vol = d["volume"].astype("float64")

    win = 20
    lp = np.log(close.where(close > 0))
    t = np.arange(win, dtype="float64")
    tc = t - t.mean()
    denom = float((tc * tc).sum())
    slope = lp.rolling(win).apply(lambda y: np.dot(tc, y) / denom, raw=True)
    noise = lp.rolling(win).std()
    snr = slope.abs() / noise.replace(0, np.nan)
    signed_snr = np.sign(slope) * snr

    lv = np.log(vol.where(vol > 0))
    quiet = -lv.rolling(win).std()

    r = close.pct_change()
    rng = (high - low) / close.replace(0, np.nan)
    eff = (r.abs() / rng.replace(0, np.nan)).rolling(win).mean()

    def _z(df):
        m = df.mean(axis=1)
        s = df.std(axis=1)
        return df.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)

    score = (_z(signed_snr).clip(-4, 4) + _z(quiet).clip(-4, 4) + _z(eff).clip(-4, 4)) / 3.0
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    out = score.where(mask).reindex(index=close.index, columns=close.columns)
    return out.astype("float64")
