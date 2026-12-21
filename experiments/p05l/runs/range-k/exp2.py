import numpy as np
import pandas as pd

STRATEGY = {"top_k": 50, "frequency": "biweekly"}


def compute(d):
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    prev_close = close.shift(1)
    prev_close = prev_close.where(prev_close > 0)
    rng = (high - low) / prev_close
    rng = rng.clip(lower=0.0)

    short = rng.rolling(5, min_periods=5).mean()
    long = rng.rolling(60, min_periods=40).mean()
    long = long.where(long > 0)
    sig = short / long - 1.0

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    sig = sig.where(mask)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    # Matched falsification: strip contemporaneous reversal (ret5), volatility (vol10) and
    # turnover-level (low_turn60) exposures from the frozen primary signal within each date,
    # on the same mask and missingness, then test for retained positive IC.
    # FIX: the previous version required all control fields to be non-missing, which dropped
    # dates/names where a control was NaN and changed the valid sample vs primary. Now the
    # residual is computed on the primary's own valid cells; missing control values are
    # filled with the date's cross-sectional mean (zero after centring) so no cell is lost.
    close = d["hfq_close"].astype("float64")
    ret5 = close / close.shift(5) - 1.0
    logret = np.log(close.where(close > 0) / close.where(close > 0).shift(1))
    vol10 = logret.rolling(10, min_periods=10).std(ddof=1)
    turn = d["turn"].astype("float64")
    low_turn60 = -turn.rolling(60, min_periods=40).mean()

    out = pd.DataFrame(np.nan, index=primary.index, columns=primary.columns)
    ctrls = [ret5, vol10, low_turn60]
    for dt in primary.index:
        yv = primary.loc[dt].to_numpy(dtype="float64")
        m = np.isfinite(yv)
        if m.sum() < 10:
            continue
        yy = yv[m]
        cols = []
        for c in ctrls:
            v = c.loc[dt].to_numpy(dtype="float64")[m]
            fin = np.isfinite(v)
            if fin.sum() < 5:
                v = np.zeros_like(v)
            else:
                v = np.where(fin, v, np.nanmean(v))
            cols.append(v)
        A = np.column_stack([np.ones(m.sum())] + cols)
        for j in range(1, A.shape[1]):
            s = A[:, j].std()
            if s > 0:
                A[:, j] = (A[:, j] - A[:, j].mean()) / s
            else:
                A[:, j] = 0.0
        beta, *_ = np.linalg.lstsq(A, yy, rcond=None)
        res = yy - A @ beta
        row = np.full(primary.shape[1], np.nan)
        row[m] = res
        out.loc[dt] = row
    return out.astype("float64")

def compute(d):
    return challenge(d, _k_primary(d))
