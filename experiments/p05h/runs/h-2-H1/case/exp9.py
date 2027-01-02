import numpy as np
import pandas as pd

def compute(d):
    close = d["hfq_close"].astype("float64")
    win = 20
    lp = np.log(close.where(close > 0))
    t = np.arange(win, dtype="float64")
    tc = t - t.mean()
    denom = float((tc * tc).sum())
    slope = lp.rolling(win).apply(lambda y: np.dot(tc, y) / denom, raw=True)
    noise = lp.rolling(win).std()
    snr = slope.abs() / noise.replace(0, np.nan)
    signed_snr = np.sign(slope) * snr
    def _z(df):
        m = df.mean(axis=1); s = df.std(axis=1)
        return df.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)
    # shape term: SNR orthogonalised to trend and vol by construction (ratio)
    score = _z(snr).clip(-4, 4)
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return score.where(mask).reindex(index=close.index, columns=close.columns).astype("float64")
