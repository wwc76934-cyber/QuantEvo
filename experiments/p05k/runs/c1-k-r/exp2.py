"""Primary signal: short-horizon (5-day) reversal on dynamic CSI 500.

signal = -ret5, ret5 = hfq_close / hfq_close.shift(5) - 1  (adjusted close).
Causal, vectorized, as-of t only. Missing values preserved as NaN.
"""
import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].astype("float64")
    # 5-session simple return, no filling of missing prices
    ret5 = close.pct_change(5, fill_method=None)
    sig = -ret5
    # restrict to current active cross section; NaN elsewhere
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    sig = sig.where(active)
    sig = sig.replace([np.inf, -np.inf], np.nan)
    return sig.astype("float64")

_k_primary = compute
"""Challenge variant: 5-day reversal orthogonalized to 1-day reversal and turnover level.

challenge = cross-sectional OLS residual of primary (-ret5) on
[-ret1, low_turn60] with intercept, computed on the same common mask as the
primary. Tests whether the multi-day reversal is distinct from a mechanical
extension of 1-day reversal / turnover-level proxy.

Fix note: previous version failed with "synthetic valid sample differs from
primary" because the challenge dropped rows where the extra control columns
(-ret1, low_turn60) were missing, shrinking the valid sample relative to the
primary. The challenge must keep the primary's exact valid sample: the
regression is run on the primary's non-NaN rows, and where a control is
missing the design uses only the available controls (intercept + available
columns) so no row is dropped. Output is NaN exactly where primary is NaN.
"""
import numpy as np
import pandas as pd


def challenge(d, primary):
    close = d["hfq_close"].astype("float64").reindex(index=primary.index, columns=primary.columns)
    turn = d["turn"].astype("float64").reindex(index=primary.index, columns=primary.columns)

    ret1 = close.pct_change(1, fill_method=None)
    low_turn60 = -turn.rolling(60, min_periods=60).mean()

    P = primary.to_numpy(dtype="float64")
    X1 = (-ret1).to_numpy(dtype="float64")
    X2 = low_turn60.to_numpy(dtype="float64")

    valid = np.isfinite(P)
    n_dates, n_sec = P.shape
    out = np.full((n_dates, n_sec), np.nan, dtype="float64")

    for i in range(n_dates):
        m = valid[i]
        k = int(m.sum())
        if k < 5:
            continue
        y = P[i, m]
        cols = [np.ones(k)]
        a1 = X1[i, m]
        a2 = X2[i, m]
        if np.all(np.isfinite(a1)):
            cols.append(a1)
        if np.all(np.isfinite(a2)):
            cols.append(a2)
        if len(cols) == 1:
            # no usable control: residual is demeaned primary
            resid = y - y.mean()
        else:
            M = np.column_stack(cols)
            if np.linalg.matrix_rank(M) < M.shape[1]:
                # drop collinear control columns, keep intercept
                keep = [0]
                for j in range(1, M.shape[1]):
                    trial = M[:, keep + [j]]
                    if np.linalg.matrix_rank(trial) == trial.shape[1]:
                        keep.append(j)
                M = M[:, keep]
            coef, *_ = np.linalg.lstsq(M, y, rcond=None)
            resid = y - M @ coef
        out[i, m] = resid

    out = np.where(np.isfinite(out), out, np.nan)
    return pd.DataFrame(out, index=primary.index, columns=primary.columns, dtype="float64")

def compute(d):
    return challenge(d, _k_primary(d))
