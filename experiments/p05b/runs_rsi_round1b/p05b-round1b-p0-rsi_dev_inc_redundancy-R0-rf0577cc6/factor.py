import numpy as np
import pandas as pd


def _cross_sectional_residualize(f: pd.DataFrame,
                                 controls: list[pd.DataFrame]) -> pd.DataFrame:
    """Per-date cross-sectional OLS residual of f on controls (causal: same-date only)."""
    out = pd.DataFrame(np.nan, index=f.index, columns=f.columns)
    F = f.to_numpy(dtype=float)
    Cs = [c.to_numpy(dtype=float) for c in controls]
    for i in range(len(f.index)):
        y = F[i]
        cols = [np.ones(len(y))]
        for C in Cs:
            cols.append(C[i])
        X = np.column_stack(cols)
        ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
        if ok.sum() < 30:
            continue
        Xi = X[ok]
        # drop all-zero dummy columns in this cross-section
        keep = [j for j in range(Xi.shape[1]) if j == 0 or np.abs(Xi[:, j]).sum() > 0]
        Xi = Xi[:, keep]
        yi = y[ok]
        beta, *_ = np.linalg.lstsq(Xi, yi, rcond=None)
        resid = yi - Xi @ beta
        idx = np.where(ok)[0]
        out.iloc[i, idx] = resid
    return out


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """FINAL (V3, controlled): 10-day smoothed negated intraday high-low amplitude,
    residualized per-date cross-sectionally against vol10, low_turn60,
    log(float_mv) and PIT industry dummies.

    Signal: amp_t = (hfq_high - hfq_low) / hfq_close, smoothed over trailing
    10 days; factor = -amp_s so LOWER amplitude predicts HIGHER 5-day returns
    (direction +1). The residual form isolates the *incremental* information
    in intraday range beyond classic volatility / liquidity / size / industry
    exposures.

    Causality: trailing rolling windows only (no shift(-k), no full-sample
    normalization); residualization is within-date cross-sectional OLS.
    Universe mask: in_csi500 == 1 & tradable == 1; NaN elsewhere.
    """
    high = d["hfq_high"]
    low = d["hfq_low"]
    close = d["hfq_close"]

    amp = (high - low) / close.replace(0, np.nan)
    amp_s = amp.rolling(10, min_periods=5).mean()
    f = -amp_s

    # --- controls built from past data only ---
    ret1 = close.pct_change(fill_method=None)
    vol10 = ret1.rolling(10, min_periods=5).std()
    low_turn60 = -d["turn"].rolling(60, min_periods=20).mean()
    lsize = np.log(d["float_mv"].replace(0, np.nan))
    ind = d["industry_id"]

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(mask)
    vol10 = vol10.where(mask)
    low_turn60 = low_turn60.where(mask)
    lsize = lsize.where(mask)

    # industry one-hot dummies (per date, from PIT industry_id)
    ind_codes = ind.where(mask)
    codes = pd.unique(ind_codes.to_numpy().ravel())
    codes = np.array([c for c in pd.Series(codes).dropna().values])
    dummies = [(ind_codes == c).astype(float).where(mask) for c in sorted(codes)]

    f_res = _cross_sectional_residualize(
        f, [vol10, low_turn60, lsize] + dummies
    )
    f_res = f_res.where(mask)
    return f_res
