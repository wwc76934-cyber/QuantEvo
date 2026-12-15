import json
import os

import numpy as np
import pandas as pd

DATA = os.environ.get("QE_DATA", "/data")


def load(cols):
    p = pd.read_parquet(f"{DATA}/panel.parquet", columns=["date", "instrument", "tradable", "in_csi500", *cols])
    return {c: p.pivot(index="date", columns="instrument", values=c) for c in ["tradable", "in_csi500", *cols]}


def fwd5(w):
    """Enter at next open, exit 5 sessions later, back-adjusted; both legs tradable."""
    o = w["hfq_open"].where(w["tradable"] == 1)
    return o.shift(-6) / o.shift(-1) - 1


def nw_t(x, lags):
    x = x.dropna().to_numpy()
    e = x - x.mean()
    n = len(x)
    s = e @ e / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean() / np.sqrt(s / n))


def rank_ic(f, y, mask, start, end):
    f = f.where(mask == 1).loc[start:end]
    y = y.reindex_like(f)
    ok = f.notna() & y.notna()
    fr, yr = f.where(ok).rank(axis=1), y.where(ok).rank(axis=1)
    ic = fr.corrwith(yr, axis=1)
    ic = ic[ok.sum(1) >= 30]
    by_year = ic.groupby(ic.index.year).mean()
    return {"rank_ic_mean": round(float(ic.mean()), 4), "rank_ic_t_nw": round(nw_t(ic, 4), 2), "n_dates": int(len(ic)),
            "start": str(ic.index[0].date()), "end": str(ic.index[-1].date()),
            "by_year": {int(k): round(float(v), 4) for k, v in by_year.items()}}


def dump(d):
    print(json.dumps(d, indent=1))
