import numpy as np
import pandas as pd

def compute(d):
    turn = d["turn"].astype("float64")
    # causal rolling means; min_periods guards
    s5 = turn.rolling(5, min_periods=3).mean()
    s60 = turn.rolling(60, min_periods=40).mean()
    base = s60.where(s60 > 0)
    shock = s5 / base - 1.0
    sig = -shock
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")

_k_primary = compute
import numpy as np
import pandas as pd

def challenge(d, primary):
    # Residual of signed primary on size, industry, low_turn60, vol10, ret5 (no beta).
    # Diagnosis of prior sample mismatch: the residual was NaN on rows where a control
    # was missing (e.g. early ret5/vol10 history), shrinking the valid sample vs primary.
    # Fix: impute missing controls cross-sectionally with the date's control median
    # (0 if none) so every primary-valid cell receives a residual; mask stays primary's.
    close = d["hfq_close"].astype("float64").reindex(index=primary.index, columns=primary.columns)
    ret5 = close / close.shift(5) - 1.0
    vol10 = np.log(close / close.shift(1)).rolling(10, min_periods=10).std(ddof=1)
    turn = d["turn"].astype("float64").reindex(index=primary.index, columns=primary.columns)
    low_turn60 = -turn.rolling(60, min_periods=40).mean()
    fmv = d["float_mv"].astype("float64").reindex(index=primary.index, columns=primary.columns)
    size = np.log(fmv.where(fmv > 0))
    ind = d["industry_id"].reindex(index=primary.index, columns=primary.columns)
    ind_v = ind.to_numpy(dtype="float64")
    codes = np.full(ind_v.shape, -1, dtype="int64")
    fin = np.isfinite(ind_v)
    uniq = np.unique(ind_v[fin])
    for k, u in enumerate(uniq):
        codes[ind_v == u] = k
    n_ind = len(uniq)
    P = primary.to_numpy(dtype="float64")
    C = [size.to_numpy(dtype="float64"), low_turn60.to_numpy(dtype="float64"),
         vol10.to_numpy(dtype="float64"), ret5.to_numpy(dtype="float64")]
    out = np.full(P.shape, np.nan, dtype="float64")
    for t in range(P.shape[0]):
        y = P[t]
        ok = np.isfinite(y)
        if ok.sum() < 20:
            continue
        cols = []
        for x in C:
            v = x[t].copy()
            med = np.nanmedian(v[ok]) if np.isfinite(v[ok]).any() else 0.0
            v = np.where(np.isfinite(v), v, med)
            cols.append(v[ok])
        c = np.column_stack(cols)
        cd = codes[t][ok]
        cd = np.where(cd >= 0, cd, -1)
        D = np.zeros((ok.sum(), n_ind + 1), dtype="float64")
        D[np.arange(ok.sum()), np.where(cd >= 0, cd, n_ind)] = 1.0
        A = np.column_stack([np.ones(ok.sum()), c, D])
        keep = np.ones(A.shape[1], dtype=bool)
        keep[1:] = np.nanstd(A[:, 1:], axis=0) > 0
        A = A[:, keep]
        coef, *_ = np.linalg.lstsq(A, y[ok], rcond=None)
        out[t, ok] = y[ok] - A @ coef
    return pd.DataFrame(out, index=primary.index, columns=primary.columns, dtype="float64")

def compute(d):
    return challenge(d, _k_primary(d))
