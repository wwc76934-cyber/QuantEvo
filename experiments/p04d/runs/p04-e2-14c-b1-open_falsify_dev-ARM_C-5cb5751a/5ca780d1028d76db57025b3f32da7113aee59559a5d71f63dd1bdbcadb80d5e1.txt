import numpy as np
import pandas as pd


def _xsz(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score, NaN-safe."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1)
    return df.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)


def compute(data: dict) -> pd.DataFrame:
    close = data['hfq_close']
    amount = data['amount']

    # daily close-to-close return
    ret1 = close.pct_change()

    # controls
    vol10 = ret1.rolling(10, min_periods=8).std()
    ret5 = close / close.shift(5) - 1.0

    # liquidity instability
    log_amt = np.log(amount.where(amount > 0))
    liq_vol = log_amt.rolling(10, min_periods=8).std()            # 10d log-amount vol
    amt_mean = amount.rolling(20, min_periods=12).mean()
    amt_cv = amount.rolling(20, min_periods=12).std() / amt_mean.where(amt_mean > 0)
    liq = 0.5 * (_xsz(liq_vol) + _xsz(amt_cv))

    # leak-free cross-sectional residualization: liq ~ 1 + vol10 + ret5, per date
    rows = []
    idx = liq.index
    for i in range(len(idx)):
        y = liq.iloc[i]
        x1 = vol10.iloc[i]
        x2 = ret5.iloc[i]
        m = y.notna() & x1.notna() & x2.notna()
        out = y.copy()
        if m.sum() >= 30:
            X = np.column_stack([np.ones(m.sum()),
                                 x1[m].values, x2[m].values])
            yy = y[m].values
            beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
            fit = beta[0] + beta[1] * x1[m].values + beta[2] * x2[m].values
            out.loc[m] = yy - fit
        rows.append(out)
    resid = pd.DataFrame(rows, index=idx, columns=liq.columns)

    # standardize residual cross-sectionally (higher = more residual instability)
    sig = _xsz(resid)
    return sig.replace([np.inf, -np.inf], np.nan)
