"""QuantEvo research toolkit (trusted, read-only for agents).

Use inside the sandbox:
    from quantevo.tools import research as qe
    close = qe.wide("hfq_close")             # date x instrument, back-adjusted
    fwd = qe.forward_return(horizon=5)       # enter at next open, exit 5 sessions later
    rep = qe.evaluate(my_factor, horizon=5)  # IC, RankIC, ICIR, quantiles, turnover, by-year

Data comes from $QE_DATA (default /data). Only what is mounted there exists for you.
Version: toolkit-2 (2026-12-14, paired ranking in evaluate()).
Semantics:
- A factor value at date t may use information up to the close of t.
- The default label enters at the open of t+1 and exits at the open of t+1+h
  (back-adjusted prices). It is NaN when either leg is not tradable. Missing is never zero.
- Universe: in_csi500 == 1 on date t (observed weekly membership).
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

DATA = Path(os.environ.get("QE_DATA", "/data"))


def use_data(path) -> None:
    """Point the toolkit at another snapshot directory and drop cached frames (grader use)."""
    global DATA
    DATA = Path(path)
    _panel.cache_clear()
    _wide.cache_clear()
    qlib_features._init = False


@lru_cache(maxsize=1)
def _panel() -> pd.DataFrame:
    p = pd.read_parquet(DATA / "panel.parquet")
    return p.set_index(["date", "instrument"]).sort_index()


def manifest() -> dict:
    import json
    return json.loads((DATA / "manifest.json").read_text())


def load_panel(fields: list[str] | None = None, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Long table indexed by (date, instrument)."""
    p = _panel()
    if fields:
        p = p[fields]
    if start or end:
        d = p.index.get_level_values(0)
        m = np.ones(len(p), bool)
        if start:
            m &= d >= pd.Timestamp(start)
        if end:
            m &= d <= pd.Timestamp(end)
        p = p[m]
    return p


@lru_cache(maxsize=32)
def _wide(field: str) -> pd.DataFrame:
    return _panel()[field].unstack("instrument").sort_index()


def wide(field: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """date x instrument frame of one panel field (copy)."""
    w = _wide(field)
    return w.loc[start:end].copy()


def universe(start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Boolean date x instrument mask, True when the stock is in the observed CSI 500 set."""
    return wide("in_csi500", start, end).fillna(0).astype(bool)


def tradable_prices(field: str = "hfq_open") -> pd.DataFrame:
    px = wide(field)
    return px.where(wide("tradable") == 1)


def forward_return(horizon: int = 5, entry: str = "open", lag: int = 1) -> pd.DataFrame:
    """Return from entry at t+lag to t+lag+horizon, aligned at t. Both legs must be tradable."""
    if horizon < 1 or lag < 1:
        raise ValueError("horizon >= 1 and lag >= 1 are required (lag 0 would use same-day information)")
    px = tradable_prices("hfq_" + entry)
    return px.shift(-(lag + horizon)) / px.shift(-lag) - 1.0


def _row_corr(a: np.ndarray, b: np.ndarray, min_obs: int) -> float:
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < min_obs:
        return np.nan
    x, y = a[m], b[m]
    if x.std() == 0 or y.std() == 0:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def _rank_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df.rank(axis=1, method="average")


def newey_west_t(x: pd.Series, lags: int) -> float:
    x = x.dropna().to_numpy()
    n = len(x)
    if n < 10:
        return np.nan
    e = x - x.mean()
    s = e @ e / n
    for k in range(1, max(0, lags) + 1):
        w = 1 - k / (lags + 1)
        s += 2 * w * (e[k:] @ e[:-k]) / n
    return float(x.mean() / np.sqrt(s / n)) if s > 0 else np.nan


def evaluate(factor: pd.DataFrame, horizon: int = 5, start: str | None = None, end: str | None = None,
             n_groups: int = 5, min_obs: int = 30, use_universe: bool = True, label: pd.DataFrame | None = None) -> dict:
    """Cross-sectional evaluation of a date x instrument factor against forward returns.

    Returns raw numbers and the daily series. t-statistics use Newey-West with horizon-1 lags,
    because daily IC on overlapping h-day returns is autocorrelated. A non-overlapping
    subsample (every h-th date) is also reported.
    """
    if not isinstance(factor, pd.DataFrame):
        raise TypeError("factor must be a date x instrument DataFrame")
    f = factor.copy()
    f.index = pd.DatetimeIndex(f.index)
    y = forward_return(horizon) if label is None else label
    y = y.reindex(index=f.index, columns=f.columns)
    if use_universe:
        u = universe().reindex(index=f.index, columns=f.columns).fillna(False).astype(bool)
        f = f.where(u)
    f = f.where(np.isfinite(f))
    if start:
        f, y = f.loc[start:], y.loc[start:]
    if end:
        f, y = f.loc[:end], y.loc[:end]
    # toolkit-2: rank only the pairs that have both a factor value and a label. toolkit-1 ranked
    # each side over its own non-missing values, which is not Spearman on the paired sample
    # (found by tests/test_toolkit.py::test_rank_ic_matches_scipy).
    both = f.notna() & y.notna()
    f, y = f.where(both), y.where(both)
    fr, yr = _rank_rows(f), _rank_rows(y)
    fa, ya, fra, yra = f.to_numpy(), y.to_numpy(), fr.to_numpy(), yr.to_numpy()
    ic = pd.Series([_row_corr(fa[i], ya[i], min_obs) for i in range(len(f))], index=f.index)
    ric = pd.Series([_row_corr(fra[i], yra[i], min_obs) for i in range(len(f))], index=f.index)
    pair_n = pd.Series((np.isfinite(fa) & np.isfinite(ya)).sum(1), index=f.index)
    # quantile returns
    q = fr.div(fr.count(axis=1), axis=0)
    grp = np.ceil(q * n_groups).clip(1, n_groups)
    gret = {}
    for g in range(1, n_groups + 1):
        gret[f"Q{g}"] = y.where(grp == g).mean(axis=1)
    gret = pd.DataFrame(gret)
    valid = ric.notna()
    gret = gret[valid]
    ls = gret[f"Q{n_groups}"] - gret["Q1"]
    top = (grp == n_groups)
    prev = top.shift(1, fill_value=False)
    both = (top & prev).sum(1)
    turnover = 1 - both / top.sum(1).replace(0, np.nan)
    sub = ric[valid].iloc[::horizon]

    def summ(s: pd.Series) -> dict:
        s = s.dropna()
        if len(s) < 2:
            return dict(mean=np.nan, std=np.nan, ir=np.nan, n=len(s))
        return dict(mean=float(s.mean()), std=float(s.std()), ir=float(s.mean() / s.std()) if s.std() > 0 else np.nan, n=int(len(s)))

    by_year = {}
    for yv, s in ric[valid].groupby(ric[valid].index.year):
        by_year[int(yv)] = dict(rank_ic=float(s.mean()), n=int(len(s)), positive_share=float((s > 0).mean()))
    out = dict(
        horizon=horizon, n_dates=int(valid.sum()), dates_total=int(len(f)),
        start=str(f.index[0].date()) if len(f) else None, end=str(f.index[-1].date()) if len(f) else None,
        median_pairs=float(pair_n[valid].median()) if valid.any() else 0.0,
        ic=summ(ic), rank_ic=summ(ric),
        rank_ic_t_nw=newey_west_t(ric[valid], horizon - 1),
        rank_ic_nonoverlap=dict(summ(sub), t=float(sub.mean() / sub.std() * np.sqrt(len(sub))) if len(sub) > 2 and sub.std() > 0 else np.nan),
        icir_annual=float(ric[valid].mean() / ric[valid].std() * np.sqrt(252 / horizon)) if valid.sum() > 2 else np.nan,
        quantile_mean_return={k: float(v) for k, v in gret.mean().items()},
        long_short_mean=float(ls.mean()) if len(ls) else np.nan,
        long_short_t_nw=newey_west_t(ls, horizon - 1),
        top_turnover_mean=float(turnover[valid].mean()) if valid.any() else np.nan,
        by_year=by_year,
        dropped_dates_insufficient_pairs=int((~valid).sum()),
    )
    out["series"] = pd.DataFrame({"ic": ic, "rank_ic": ric, "pairs": pair_n})
    return out


def report_text(rep: dict) -> str:
    r = {k: v for k, v in rep.items() if k != "series"}
    import json
    return json.dumps(r, indent=1, default=lambda x: None if isinstance(x, float) and np.isnan(x) else str(x))


def factor_correlation(factors: dict[str, pd.DataFrame], method: str = "spearman") -> pd.DataFrame:
    """Mean daily cross-sectional correlation between factors."""
    names = list(factors)
    out = pd.DataFrame(np.eye(len(names)), index=names, columns=names)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            fa, fb = factors[a], factors[b].reindex_like(factors[a])
            if method == "spearman":
                fa, fb = _rank_rows(fa), _rank_rows(fb)
            A, B = fa.to_numpy(), fb.to_numpy()
            c = np.nanmean([_row_corr(A[k], B[k], 30) for k in range(len(fa))])
            out.loc[a, b] = out.loc[b, a] = c
    return out


def describe_coverage(start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Per-date counts: universe size, members with a bar, tradable members, members with a 5-day label."""
    u = universe(start, end)
    tr = wide("tradable", start, end).reindex_like(u)
    has = wide("close", start, end).reindex_like(u).notna()
    lab = forward_return(5).reindex_like(u).notna()
    return pd.DataFrame({
        "members": u.sum(1), "members_with_bar": (u & has).sum(1),
        "members_tradable": (u & (tr == 1)).sum(1), "members_with_label5": (u & lab).sum(1),
    })


def qlib_features(expressions: list[str], names: list[str] | None = None, start: str | None = None,
                  end: str | None = None, market: str = "csi500") -> pd.DataFrame:
    """Evaluate Qlib expressions on the mounted Qlib provider ($QE_DATA/qlib). Long (instrument, datetime) frame."""
    import qlib
    from qlib.data import D
    if not getattr(qlib_features, "_init", False):
        qlib.init(provider_uri=str(DATA / "qlib"), region="cn", kernels=1, logging_level=40)
        qlib_features._init = True
    df = D.features(D.instruments(market), expressions, start_time=start, end_time=end)
    if names:
        df.columns = names
    return df


def qlib_factor_wide(expression: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """One Qlib expression as a date x instrument frame aligned with panel ids."""
    df = qlib_features([expression], ["f"], start, end)
    w = df["f"].unstack("instrument")
    w.index.name = "date"
    return w
