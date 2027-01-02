import numpy as np
import pandas as pd


def _mask(d: pd.DataFrame) -> pd.DataFrame:
    """Valid active universe mask: CSI500 member and tradable."""
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def downside_semivol(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Trailing 60d std of strictly negative daily returns (downside semi-volatility).

    Strictly causal: uses only past close-to-close returns via rolling window.
    Returns the raw downside semivol (NOT negated).
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)
    neg_ret = ret.where(ret < 0.0)
    dsv = neg_ret.rolling(60, min_periods=20).std(ddof=1)
    return dsv


def neutralize_cs(x: pd.DataFrame, d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Per-date cross-sectional OLS residual of x on industry dummies + log(float_mv).

    Uses only same-date information (no time-series lookahead). Cells outside the
    valid universe are NaN in x and stay NaN.
    """
    ind = d["industry_id"]
    size = np.log(d["float_mv"].where(d["float_mv"] > 0))
    valid = _mask(d) & x.notna() & ind.notna() & size.notna()

    out = x.copy() * np.nan
    xv = x.values
    iv = ind.values
    zv = size.values
    vv = valid.values
    n_dates = xv.shape[0]

    for t in range(n_dates):
        m = vv[t]
        if m.sum() < 10:
            continue
        xi = xv[t][m].astype(float)
        ii = iv[t][m]
        zi = zv[t][m].astype(float)
        codes, inv = np.unique(ii, return_inverse=True)
        k = len(codes)
        X = np.zeros((len(xi), k))
        X[np.arange(len(xi)), inv] = 1.0
        X = np.column_stack([X[:, 1:], zi])  # drop first dummy to avoid collinearity
        X = np.column_stack([np.ones(len(xi)), X])
        coef, *_ = np.linalg.lstsq(X, xi, rcond=None)
        out.values[t][m] = xi - X @ coef
    return out


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v2 FINAL factor: industry+size neutralized NEGATIVE 60d downside semi-volatility.

    Lower downside risk => higher factor value => predicted higher 5-day return
    (direction +1). Cross-sectionally neutralized each date against PIT
    industry_id dummies and log float market cap (same-date data only, causal).
    """
    dsv = downside_semivol(d)
    raw = -dsv
    resid = neutralize_cs(raw, d)
    valid = _mask(d)
    return resid.where(valid)
