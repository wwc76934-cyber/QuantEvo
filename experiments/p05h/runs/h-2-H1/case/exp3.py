import numpy as np
import pandas as pd

def _cs_z(df):
    m = df.mean(axis=1)
    s = df.std(axis=1)
    return df.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)

def compute(d):
    close = d["hfq_close"].astype("float64")
    cfo = d["cfo_per_share"].astype("float64")
    roe = d["roe"].astype("float64")
    gm = d["gross_margin"].astype("float64")
    npy = d["np_yoy"].astype("float64")
    mv = d["float_mv"].astype("float64")
    pe = d["pe_ttm"].astype("float64")

    cash_yield = cfo / close.replace(0, np.nan)
    eps_backing = (pe * cash_yield).clip(-5, 5)
    roe_chg = roe - roe.shift(20)
    gm_chg = gm - gm.shift(20)
    growth = npy.clip(-200, 200)

    parts = [
        _cs_z(cash_yield).clip(-4, 4),
        _cs_z(eps_backing).clip(-4, 4),
        _cs_z(roe).clip(-4, 4),
        _cs_z(roe_chg).clip(-4, 4),
        _cs_z(gm).clip(-4, 4),
        _cs_z(gm_chg).clip(-4, 4),
        _cs_z(growth).clip(-4, 4),
    ]
    score = sum(parts) / len(parts)

    logmv = np.log(mv.where(mv > 0))
    ind = d["industry_id"]
    # vectorised size neutralisation (per-date OLS on const + logmv)
    def _resid(y, x):
        xm = x.mean(axis=1)
        ym = y.mean(axis=1)
        xc = x.sub(xm, axis=0)
        yc = y.sub(ym, axis=0)
        b = (xc * yc).sum(axis=1) / (xc * xc).sum(axis=1).replace(0, np.nan)
        return yc - xc.mul(b, axis=0)

    resid = _resid(score, logmv)
    # industry demeaning
    ind_vals = ind.stack().rename("ind")
    r_stack = resid.stack().rename("r")
    tmp = pd.concat([r_stack, ind_vals], axis=1).dropna()
    tmp["r"] = tmp["r"] - tmp.groupby([tmp.index.get_level_values(0), "ind"])["r"].transform("mean")
    resid = tmp["r"].unstack().reindex(index=close.index, columns=close.columns)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    out = resid.where(mask).reindex(index=close.index, columns=close.columns)
    return out.astype("float64")
