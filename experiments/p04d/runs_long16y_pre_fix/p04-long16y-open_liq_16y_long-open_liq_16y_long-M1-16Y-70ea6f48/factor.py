import numpy as np
import pandas as pd


def _cs_z(df):
    m = df.mean(axis=1)
    s = df.std(axis=1, ddof=1)
    s = s.where(s > 0)
    return df.sub(m, axis=0).div(s, axis=0)


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]
    float_mv = data["float_mv"]
    industry = data["industry_id"]

    # ---------- liquidity instability (strictly causal, trailing windows) ----------
    amt_pos = amount.where(amount > 0)
    log_amt = np.log(amt_pos)

    vol_amt10 = log_amt.rolling(10, min_periods=6).std(ddof=1)   # raw 10d log-amount vol
    m20 = amt_pos.rolling(20, min_periods=10).mean()
    s20 = amt_pos.rolling(20, min_periods=10).std(ddof=1)
    cv20 = s20 / m20.where(m20 > 0)                              # 20d amount CV

    r1 = vol_amt10.rank(axis=1, pct=True)
    r2 = cv20.rank(axis=1, pct=True)
    comb = ((r1 + r2) / 2.0).where(vol_amt10.notna() & cv20.notna())

    # ---------- controls ----------
    ret1 = close / close.shift(1) - 1
    vol10 = ret1.rolling(10, min_periods=6).std(ddof=1)
    ret5 = close / close.shift(5) - 1
    lmv = np.log(float_mv.where(float_mv > 0))

    z_vol10 = _cs_z(vol10)
    z_ret5 = _cs_z(ret5)
    z_lmv = _cs_z(lmv)

    dates = close.index
    cols = close.columns
    out = pd.DataFrame(np.nan, index=dates, columns=cols, dtype=float)

    comb_v = comb.to_numpy(dtype=float, na_value=np.nan)
    zv = z_vol10.to_numpy(dtype=float, na_value=np.nan)
    zr = z_ret5.to_numpy(dtype=float, na_value=np.nan)
    zl = z_lmv.to_numpy(dtype=float, na_value=np.nan)
    ind_df = industry.copy()
    ind_df = ind_df.where(ind_df.notna(), other="NA")
    ind_s = ind_df.astype(str)
    ind_s = ind_s.where(~ind_s.isin(["nan", "NaN", "<NA>", "None"]), "NA")
    ind_arr = ind_s.to_numpy(dtype=object)

    uniq, inv = np.unique(ind_arr, return_inverse=True)
    inv = np.asarray(inv).reshape(ind_arr.shape)

    n_dates = len(dates)
    for i in range(n_dates):
        c = comb_v[i]
        ok = np.isfinite(c) & np.isfinite(zv[i]) & np.isfinite(zr[i]) & np.isfinite(zl[i])
        idx = np.flatnonzero(ok)
        n = idx.size
        if n < 30:
            continue
        y = c[idx]
        X = np.column_stack([np.ones(n), zv[i][idx], zr[i][idx], zl[i][idx]])
        codes = inv[i][idx]
        levels = np.unique(codes)
        if levels.size > 1:
            D = (codes[:, None] == levels[1:][None, :]).astype(float)
            X = np.column_stack([X, D])
        resid = None
        try:
            XtX = X.T @ X
            Xty = X.T @ y
            beta = np.linalg.solve(XtX + 1e-8 * np.eye(XtX.shape[0]), Xty)
            resid = y - X @ beta
        except Exception:
            resid = None
        if resid is None or not np.all(np.isfinite(resid)):
            resid = y.copy()
        lo, hi = np.percentile(resid, [1.0, 99.0])
        resid = np.clip(resid, lo, hi)
        out.iloc[i, idx] = resid

    return out
