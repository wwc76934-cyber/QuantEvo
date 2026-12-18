"""CSI500 cross-sectional factor: Fundamental-Quality x Attention-Crowding (QAC).

Strictly causal: every input is shifted by at least one day before use; all
normalization is cross-sectional (per date) or trailing-window (per stock).
"""
import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date (row-wise), robust to outliers."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def _cs_rank(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile rank in [-1, 1] per date."""
    r = df.rank(axis=1, pct=True)
    return (r - 0.5) * 2.0


def _winsor(df: pd.DataFrame, k: float = 3.0) -> pd.DataFrame:
    med = df.median(axis=1)
    mad = (df.sub(med, axis=0).abs()).median(axis=1)
    scale = (1.4826 * mad).replace(0, np.nan)
    lo = med - k * scale
    hi = med + k * scale
    return df.clip(lower=lo, upper=hi, axis=0)


def _trailing_pct(df: pd.DataFrame, window: int = 250, minp: int = 60) -> pd.DataFrame:
    """Percentile of the latest value within its own trailing window (causal)."""
    out = pd.DataFrame(np.nan, index=df.index, columns=df.columns)
    vals = df.values
    n_t, n_s = vals.shape
    for t in range(n_t):
        lo = max(0, t - window + 1)
        win = vals[lo:t + 1, :]
        cur = vals[t, :]
        cnt = np.sum(np.isfinite(win), axis=0)
        less = np.sum(win < cur[None, :], axis=0)
        out.iloc[t, :] = np.where(np.isfinite(cur) & (cnt >= minp), less / np.maximum(cnt, 1), np.nan)
    return out


def _f(x):
    """Coerce to float DataFrame, NaN on non-numeric."""
    return pd.DataFrame(x).apply(pd.to_numeric, errors="coerce").astype(float)


def compute(d: dict) -> pd.DataFrame:
    close = _f(d["hfq_close"])
    turn = _f(d["turn"])
    fmv = _f(d["float_mv"])
    active = (_f(d["in_csi500"]) == 1) & (_f(d["tradable"]) == 1)
    active = active.fillna(False)

    # ---- all inputs lagged by >= 1 day (strictly causal) ----
    roe = _f(d["roe"]).shift(1)
    gm = _f(d["gross_margin"]).shift(1)
    npy = _f(d["np_yoy"]).shift(1)
    cfo = _f(d["cfo_per_share"]).shift(1)
    pe = _f(d["pe_ttm"]).shift(1)
    pb = _f(d["pb_mrq"]).shift(1)
    turn_l = turn.shift(1)
    close_l = close.shift(1)
    fmv_l = fmv.shift(1)

    # ---- Quality block ----
    cfo_yield = cfo.div(fmv_l.where(fmv_l > 0))
    q_parts = [
        _cs_rank(_winsor(roe)),
        _cs_rank(_winsor(gm)),
        _cs_rank(_winsor(npy)),
        _cs_rank(_winsor(cfo_yield)),
    ]
    Q = sum(p.fillna(0.0) for p in q_parts) / 4.0
    Q = Q.where(active)

    # ---- Valuation block (cheapness) ----
    pe_pos = pe.where(pe > 0)
    pb_pos = pb.where(pb > 0)
    v_parts = [
        _cs_rank(-np.log(pe_pos)),
        _cs_rank(-np.log(pb_pos)),
    ]
    V = sum(p.fillna(0.0) for p in v_parts) / 2.0
    V = V.where(active)

    # ---- Crowding / attention block ----
    # 20d mean turnover relative to its own 250d history
    turn20 = turn_l.rolling(20, min_periods=15).mean()
    turn_crowd = _trailing_pct(turn20, window=250, minp=60)
    # 20d realized volatility percentile
    ret = close_l.pct_change()
    vol20 = ret.rolling(20, min_periods=15).std()
    vol_crowd = _trailing_pct(vol20, window=250, minp=60)
    C = 0.5 * _cs_rank(turn_crowd) + 0.5 * _cs_rank(vol_crowd)
    C = C.where(active)

    raw = Q + 0.5 * V - 0.5 * C
    raw = raw.where(active)

    # ---- industry-neutralize (demean within industry per date) ----
    ind = _f(d["industry_id"])
    out = raw.copy()
    for t in raw.index:
        row = raw.loc[t]
        g = ind.loc[t]
        ok = row.notna() & g.notna()
        if ok.sum() < 10:
            continue
        grp = row[ok].groupby(g[ok])
        out.loc[t, ok] = row[ok] - grp.transform("mean")
    out = out.where(active)
    # final cross-sectional rank normalization
    out = _cs_rank(out).where(active)
    return out
