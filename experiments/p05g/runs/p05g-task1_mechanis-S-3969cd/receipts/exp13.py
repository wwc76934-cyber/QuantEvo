import numpy as np
import pandas as pd


def _cs_z(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def _cs_resid(y, X):
    """Row-wise OLS residual of y on X (with intercept). Same-date cross-section only."""
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    for dt in y.index:
        yy = y.loc[dt].values.astype(float)
        XX = X.loc[dt].values.astype(float)
        ok = np.isfinite(yy) & np.all(np.isfinite(XX), axis=1)
        if ok.sum() < 20:
            continue
        A = np.column_stack([np.ones(ok.sum()), XX[ok]])
        beta, *_ = np.linalg.lstsq(A, yy[ok], rcond=None)
        res = yy[ok] - A @ beta
        row = np.full(len(yy), np.nan)
        row[ok] = res
        out.loc[dt] = row
    return out


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60
    mom = close.shift(20) / close.shift(240) - 1.0

    z_turn = _cs_z(low_turn.where(mask))
    z_mom = _cs_z(mom.where(mask))
    combo = 0.5 * z_turn + 0.5 * z_mom

    ret = close.pct_change(fill_method=None)
    mkt = ret.mean(axis=1)
    beta = ret.rolling(60, min_periods=40).cov(mkt).div(
        mkt.rolling(60, min_periods=40).var(), axis=0)
    vol10 = ret.rolling(10, min_periods=8).std()
    ret5 = close / close.shift(5) - 1.0
    log_mv = np.log(d["float_mv"].where(d["float_mv"] > 0))

    ctrl = pd.DataFrame({
        "mv": _cs_z(log_mv.where(mask)).stack(),
        "beta": _cs_z(beta.where(mask)).stack(),
        "vol": _cs_z(vol10.where(mask)).stack(),
        "ret5": _cs_z(ret5.where(mask)).stack(),
        "turn": _cs_z(turn60.where(mask)).stack(),
    })
    ind = d["industry_id"].where(mask).stack()
    ind_d = pd.get_dummies(ind.astype("Int64").astype(str), dtype=float)
    ind_d.index = ind.index
    Xall = pd.concat([ctrl, ind_d], axis=1).unstack()

    resid = _cs_resid(combo.where(mask), Xall)
    return _cs_z(resid.where(mask)).where(mask)
