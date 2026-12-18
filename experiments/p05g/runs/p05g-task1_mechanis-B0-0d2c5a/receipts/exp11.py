"""Low-turnover x Momentum factor family for dynamic CSI500 (2009-2025).

Strictly causal: every signal at date t uses only data with index <= t.

Variants are selected by the module-level constant VARIANT so that each
evaluate.py / backtest.py call tests one pre-registered hypothesis.
"""
import numpy as np
import pandas as pd

VARIANT = "combo_inter"

# ---------------------------------------------------------------- helpers
def _zscore(df):
    """Cross-sectional z-score per date (row), robust to NaN."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def _rank_pct(df):
    return df.rank(axis=1, pct=True)


def _winsor(df, k=3.0):
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    lo = mu.sub(k * sd, axis=0)
    hi = mu.add(k * sd, axis=0)
    return df.clip(lower=lo, upper=hi, axis=0)


def _ret(close, n):
    return close / close.shift(n) - 1.0


def _beta(close, bench, win=60):
    """Rolling 60d beta of each stock's daily return on the equal-weight
    CSI500 return, using only data up to t."""
    r = close.pct_change()
    b = bench.pct_change()
    # rolling covariance / variance, per column
    cov = r.rolling(win, min_periods=win // 2).cov(b)
    var = b.rolling(win, min_periods=win // 2).var()
    return cov.div(var, axis=0)


def _controls(data):
    """Build the control matrix used for residualisation."""
    close = data["hfq_close"]
    amount = data["amount"]
    fmv = data["float_mv"]
    ind = data["industry_id"]

    # size: log float market cap
    size = np.log(fmv.where(fmv > 0))
    # liquidity: 20d mean log amount (higher = more liquid)
    liq = np.log(amount.where(amount > 0)).rolling(20, min_periods=10).mean()
    # beta: 60d rolling beta vs equal-weight universe
    bench = close.pct_change().mean(axis=1)
    beta = _beta(close, bench, 60)
    return size, liq, beta, ind


def _residualise(y, data, extra=None):
    """Cross-sectional OLS of y on industry dummies + size + liq + beta
    (+ optional extra controls), per date. Returns residual DataFrame."""
    size, liq, beta, ind = _controls(data)
    ctrl = [size, liq, beta]
    if extra is not None:
        ctrl = ctrl + list(extra)
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    ind_vals = ind.values
    for i in range(len(y.index)):
        yi = y.iloc[i].values.astype(float)
        cols = [c.iloc[i].values.astype(float) for c in ctrl]
        iv = ind_vals[i]
        # one-hot industry dummies (drop first present category)
        cats = pd.unique(iv[~pd.isna(iv)])
        dummies = []
        if len(cats) > 1:
            for c in cats[1:]:
                dummies.append((iv == c).astype(float))
        X = np.column_stack([np.ones(len(yi))] + cols + dummies)
        mask = np.isfinite(yi) & np.all(np.isfinite(X), axis=1)
        if mask.sum() < 20:
            continue
        Xm = X[mask]
        ym = yi[mask]
        # ridge-stabilised OLS
        try:
            coef, *_ = np.linalg.lstsq(Xm, ym, rcond=None)
            resid = ym - Xm @ coef
            row = np.full(len(yi), np.nan)
            row[mask] = resid
            out.iloc[i] = row
        except Exception:
            continue
    return out


# ---------------------------------------------------------------- signals
def _lowturn(data):
    """Low-turnover score: negative 60d mean turnover, cross-sectionally
    ranked. Higher score = lower turnover."""
    turn = data["turn"]
    t60 = turn.rolling(60, min_periods=40).mean()
    return -_rank_pct(t60)


def _momentum(data):
    """12-1 momentum: 230d return skipping the most recent 20d."""
    close = data["hfq_close"]
    m = close.shift(20) / close.shift(250) - 1.0
    return _rank_pct(m)


def _combo_add(data):
    a = _lowturn(data)
    b = _momentum(data)
    return _zscore(a) + _zscore(b)


def _combo_inter(data):
    a = _zscore(_lowturn(data))
    b = _zscore(_momentum(data))
    return a + b + a * b


# ---------------------------------------------------------------- dispatch
def compute(data):
    v = VARIANT
    if v == "lowturn":
        out = _lowturn(data)
    elif v == "momentum":
        out = _momentum(data)
    elif v == "combo_add":
        out = _combo_add(data)
    elif v == "combo_inter":
        out = _combo_inter(data)
    elif v == "lowturn_resid":
        out = _residualise(_lowturn(data), data)
    elif v == "momentum_resid":
        out = _residualise(_momentum(data), data)
    elif v == "combo_add_resid":
        out = _residualise(_combo_add(data), data)
    elif v == "combo_inter_resid":
        out = _residualise(_combo_inter(data), data)
    elif v == "lowturn_neutral":
        out = _portfolio_neutral(_lowturn(data), data)
    elif v == "momentum_neutral":
        out = _portfolio_neutral(_momentum(data), data)
    elif v == "combo_add_neutral":
        out = _portfolio_neutral(_combo_add(data), data)
    elif v == "combo_inter_neutral":
        out = _portfolio_neutral(_combo_inter(data), data)
    else:
        raise ValueError(v)
    return out.reindex_like(data["hfq_close"])


def _portfolio_neutral(sig, data):
    """Portfolio-level risk neutralisation: within each date, demean the
    signal within industry x size-tercile x beta-tercile x liquidity-tercile
    buckets, then re-rank. This neutralises *holdings* exposures rather than
    the factor itself."""
    size, liq, beta, ind = _controls(data)
    out = pd.DataFrame(np.nan, index=sig.index, columns=sig.columns)
    for i in range(len(sig.index)):
        s = sig.iloc[i].values.astype(float)
        sz = size.iloc[i].values.astype(float)
        lq = liq.iloc[i].values.astype(float)
        bt = beta.iloc[i].values.astype(float)
        iv = ind.iloc[i].values
        mask = np.isfinite(s) & np.isfinite(sz) & np.isfinite(lq) & np.isfinite(bt)
        if mask.sum() < 30:
            continue
        # terciles
        def terc(x):
            q = np.nanquantile(x, [1/3, 2/3])
            return np.digitize(x, q)
        b_sz = terc(sz)
        b_lq = terc(lq)
        b_bt = terc(bt)
        key = pd.Series(list(zip(iv, b_sz, b_lq, b_bt)))
        row = np.full(len(s), np.nan)
        for k, idx in key.groupby(key).groups.items():
            idx = np.array(list(idx))
            idx = idx[mask[idx]]
            if len(idx) < 3:
                continue
            row[idx] = s[idx] - s[idx].mean()
        out.iloc[i] = row
    return _rank_pct(out)
