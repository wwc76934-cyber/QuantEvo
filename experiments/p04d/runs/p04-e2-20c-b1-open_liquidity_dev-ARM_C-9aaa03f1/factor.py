import numpy as np
import pandas as pd


def compute(data):
    """Liquidity Instability factor (residualized vs basic volatility & reversal).

    Returns float DataFrame dates x instruments, NaN where inputs are NaN.
    """
    close = data["hfq_close"]
    volume = data["volume"]
    tradable = data["tradable"]

    amount = data["amount"]
    # Variant B: instability of Amihud price impact (|ret| per yuan traded).
    ret0 = close.pct_change(fill_method=None).abs()
    amihud = ret0 / amount.replace(0, np.nan)
    raw_inst = np.log(amihud.where(amihud > 0)).rolling(20, min_periods=10).std()

    # Controls for incremental value: basic volatility (20d ret std) and
    # basic reversal (past 5d cumulative return).
    ret1 = close.pct_change(fill_method=None)
    vol20 = ret1.rolling(20, min_periods=10).std()
    rev5 = close.pct_change(5, fill_method=None)

    # Cross-sectional residualization, day by day, member stocks only.
    def xs_residual(y, X):
        mask = y.notna() & X.notna().all(axis=1)
        out = pd.Series(np.nan, index=y.index)
        if mask.sum() >= 10:
            Xm = X[mask]
            ym = y[mask]
            Xm = Xm - Xm.mean()
            if np.linalg.matrix_rank(Xm.values) < Xm.shape[1]:
                return out
            beta, *_ = np.linalg.lstsq(Xm.values, ym.values, rcond=None)
            out[mask] = ym.values - Xm.values @ beta
        return out

    cols = raw_inst.columns
    resid = {}
    for dt in raw_inst.index:
        y = raw_inst.loc[dt]
        X = pd.DataFrame(
            {"vol": vol20.loc[dt], "rev": rev5.loc[dt]}, index=cols
        )
        resid[dt] = xs_residual(y, X)
    factor = pd.DataFrame(resid).T.reindex(index=raw_inst.index, columns=cols)

    # Winsorize cross-sectionally at 3 MAD to limit outlier dominance.
    med = factor.median(axis=1)
    mad = (factor.sub(med, axis=0)).abs().median(axis=1)
    upper = med + 3 * 1.4826 * mad
    lower = med - 3 * 1.4826 * mad
    factor = factor.clip(lower=lower, axis=0).clip(upper=upper, axis=0)

    return factor.astype(float)
