import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Controlled variant: turnover acceleration orthogonalized (daily cross-sectional
    rank regression) against causal confounds ret5, vol10, low_turn60.

    All controls use only past data (strictly causal). Residual keeps the ACC sign
    convention (direction +1 = rising turnover). Inactive cells are NaN.
    """
    turn = d["turn"]
    close = d["hfq_close"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    t = turn.where(mask)
    ma5 = t.rolling(5, min_periods=3).mean()
    ma20 = t.rolling(20, min_periods=10).mean()
    acc = (ma5 / ma20).replace([np.inf, -np.inf], np.nan)

    # causal confounds (past-only)
    ret5 = (close / close.shift(5) - 1.0).where(mask)
    vol10 = close.pct_change(fill_method=None).rolling(10, min_periods=5).std().where(mask)
    low_turn60 = 1.0 / t.rolling(60, min_periods=20).mean()

    def rk(x: pd.DataFrame) -> pd.DataFrame:
        return x.rank(axis=1, pct=True)

    Y = rk(acc)
    y = Y.to_numpy(dtype=float)
    xs = np.stack(
        [rk(ret5).to_numpy(dtype=float),
         rk(vol10).to_numpy(dtype=float),
         rk(low_turn60).to_numpy(dtype=float)],
        axis=-1,
    )
    ok = np.isfinite(y) & np.isfinite(xs).all(axis=-1)

    T, N = y.shape
    resid = np.full((T, N), np.nan)
    for i in range(T):
        m = ok[i]
        if m.sum() < 30:
            continue
        yi = y[i, m]
        Xd = np.column_stack([np.ones(int(m.sum())), xs[i, m]])
        try:
            beta, *_ = np.linalg.lstsq(Xd, yi, rcond=None)
            resid[i, m] = yi - Xd @ beta
        except np.linalg.LinAlgError:
            continue

    out = pd.DataFrame(resid, index=Y.index, columns=Y.columns)
    out = out.replace([np.inf, -np.inf], np.nan)
    return out.where(mask)
