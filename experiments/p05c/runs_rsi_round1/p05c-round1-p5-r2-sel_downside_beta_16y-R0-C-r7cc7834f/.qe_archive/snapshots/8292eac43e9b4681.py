import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Downside semi-volatility (60d), negated, industry/size-neutralized.

    factor = -std(negative daily returns over trailing 60 trading days),
    then per-date cross-sectional OLS residualized on PIT industry dummies
    and log(float_mv). Strictly causal: only past returns and same-date
    (known-at-t) characteristics are used. Masked to active universe.
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)

    # Negative returns only; positive days become NaN and are skipped by rolling std.
    neg_ret = ret.where(ret < 0.0)
    semivol = neg_ret.rolling(window=60, min_periods=20).std()
    raw = -semivol

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    raw = raw.where(mask)

    # Per-date cross-sectional residualization: industry dummies + log float_mv.
    log_mv = np.log(d["float_mv"].where(d["float_mv"] > 0))
    ind = d["industry_id"]

    def neutralize(row_raw: pd.Series, row_mv: pd.Series, row_ind: pd.Series) -> pd.Series:
        valid = row_raw.notna() & row_mv.notna() & row_ind.notna()
        if valid.sum() < 30:
            return pd.Series(np.nan, index=row_raw.index)
        y = row_raw[valid].to_numpy(dtype=float)
        x_mv = row_mv[valid].to_numpy(dtype=float)
        x_ind = pd.get_dummies(row_ind[valid]).to_numpy(dtype=float)
        X = np.column_stack([np.ones(valid.sum()), x_mv, x_ind])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        out = pd.Series(np.nan, index=row_raw.index)
        out.loc[valid] = resid
        return out

    resids = [
        neutralize(raw.iloc[i], log_mv.iloc[i], ind.iloc[i])
        for i in range(len(raw))
    ]
    factor = pd.DataFrame(resids, index=raw.index, columns=raw.columns)

    return factor.where(mask)
