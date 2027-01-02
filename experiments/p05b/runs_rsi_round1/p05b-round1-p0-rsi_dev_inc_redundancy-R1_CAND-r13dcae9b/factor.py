import numpy as np
import pandas as pd


def _cs_residualize(sig: pd.DataFrame, controls: list[pd.DataFrame]) -> pd.DataFrame:
    """Cross-sectional OLS residual of sig on controls, per date (causal:
    uses only same-date values). Rows with any NaN are left NaN."""
    cols = [sig.to_numpy()] + [c.to_numpy() for c in controls]
    stack = np.stack(cols, axis=2)  # dates x stocks x (1+k)
    n_dates, n_stocks, k1 = stack.shape
    resid = np.full((n_dates, n_stocks), np.nan)
    for i in range(n_dates):
        M = stack[i]
        ok = ~np.isnan(M).any(axis=1)
        if ok.sum() < (k1 + 2):
            continue
        y = M[ok, 0]
        X = np.column_stack([np.ones(ok.sum()), M[ok, 1:]])
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid[i, np.where(ok)[0]] = y - X @ beta
    return pd.DataFrame(resid, index=sig.index, columns=sig.columns)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Iteration 3 (final candidate): residualized smoothed intraday amplitude.

    Base signal: amp10 = mean((high-low)/close, t-9..t), negated (direction +1).
    Controls (all causal, same-date cross-section): vol10 (10d std of daily
    returns), low_turn60 (-60d mean turnover), log(float_mv), industry dummies.
    factor = cross-sectional OLS residual of (-amp10) on those controls.

    This isolates the intraday-range component NOT explained by close-to-close
    volatility, turnover, size, or industry — the incremental deliverable.
    Masked to active universe (in_csi500 == 1 & tradable == 1).
    """
    high = d["hfq_high"]
    low = d["hfq_low"]
    close = d["hfq_close"]
    turn = d["turn"]
    fmv = d["float_mv"]
    ind = d["industry_id"]

    universe = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    amp = (high - low) / close.replace(0, np.nan)
    sig = -amp.rolling(10, min_periods=5).mean()

    ret1 = close.pct_change(fill_method=None)
    vol10 = ret1.rolling(10, min_periods=5).std()
    low_turn60 = -turn.rolling(60, min_periods=20).mean()
    log_mv = np.log(fmv.replace(0, np.nan))

    controls = [vol10, low_turn60, log_mv]

    resid = _cs_residualize(sig, controls)

    # Remove industry means from the residual (industry neutralization),
    # computed per date over valid universe cells only.
    r = resid.where(universe)
    ind_codes = ind.where(universe)
    r_stack = r.stack()
    ind_stack = ind_codes.stack()
    date_level = r_stack.index.get_level_values(0)
    ind_mean = r_stack.groupby([date_level, ind_stack]).transform("mean")
    neutral = (r_stack - ind_mean).unstack()

    return neutral.reindex_like(d["hfq_close"]).where(universe)
