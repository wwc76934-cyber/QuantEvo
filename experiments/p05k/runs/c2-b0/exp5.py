import numpy as np
import pandas as pd


def compute(d):
    close = d["hfq_close"].astype("float64")
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    r1 = close.pct_change(fill_method=None)
    mom20 = close.pct_change(20, fill_method=None)
    vol20 = r1.rolling(20, min_periods=20).std(ddof=1)

    factor = mom20 / vol20
    factor = factor.where(mask)
    factor = factor.replace([np.inf, -np.inf], np.nan)
    return factor.astype("float64")

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    # Discriminating control: industry-neutralized 20-day risk-adjusted momentum.
    close = d["hfq_close"].astype("float64")
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ind = d["industry_id"]

    r1 = close.pct_change(fill_method=None)
    mom20 = close.pct_change(20, fill_method=None)
    vol20 = r1.rolling(20, min_periods=20).std(ddof=1)

    mom20_m = mom20.where(mask)
    ind_m = ind.where(mask)
    # cross-sectional industry mean of mom20 per date
    stacked = mom20_m.stack().rename("m")
    ind_s = ind_m.stack().rename("i")
    df = pd.concat([stacked, ind_s], axis=1)
    df["mean"] = df.groupby(level=0)["m"].transform(lambda s: s.groupby(df.loc[s.index, "i"]).transform("mean"))
    ind_mean = df["mean"].unstack().reindex(index=mom20_m.index, columns=mom20_m.columns)
    resid = mom20_m - ind_mean
    factor = resid / vol20
    factor = factor.where(mask & primary.notna())
    factor = factor.replace([np.inf, -np.inf], np.nan)
    return factor.astype("float64")

def compute(d):
    return challenge(d, _k_primary(d))
