import numpy as np
import pandas as pd


def compute(data):
    """Liquidity Instability Factor (incremental over vol/reversal/liquidity-level).

    instab = rolling std (20d) of daily change in log(amount).
    Each day the signal is cross-sectionally orthogonalized against
    vol20 (return volatility), rev5 (past 5-day return) and liq20
    (rolling mean log amount, liquidity level) via OLS on z-scores.
    Returns a float DataFrame (dates x instruments), NaN where undefined.
    """
    close = data["hfq_close"]
    amount = data["amount"]

    # daily liquidity flow change (differencing removes slow volume trends)
    log_amt = np.log(amount.where(amount > 0))
    d_liq = log_amt - log_amt.shift(1)

    # v3 instability: liquidity EVAPORATION risk — 20d std of the negative part
    # of daily log-amount changes (clip at 0: up-volume days contribute zero,
    # genuine data gaps stay NaN). Captures frequency x magnitude of drawdowns.
    d_liq_down = d_liq.clip(upper=0)
    instab = d_liq_down.rolling(20, min_periods=12).std()

    # controls
    ret = close.pct_change(limit=1)
    vol20 = ret.rolling(20, min_periods=12).std()
    rev5 = close.pct_change(5, limit=1)
    liq20 = log_amt.rolling(20, min_periods=12).mean()

    # per-day cross-sectional OLS orthogonalization on z-scores
    dates = instab.index
    cols = instab.columns
    out = pd.DataFrame(np.nan, index=dates, columns=cols)

    X_all = pd.concat(
        [instab, vol20, rev5, liq20],
        axis=1, keys=["f", "vol", "rev", "liq"],
    )
    f_v = X_all["f"].values
    c_v = np.stack([X_all["vol"].values, X_all["rev"].values, X_all["liq"].values], axis=2)

    for i in range(len(dates)):
        f = f_v[i]
        C = c_v[i]
        ok = np.isfinite(f) & np.isfinite(C).all(axis=1)
        if ok.sum() < 30:
            continue
        fv = f[ok]
        Cv = C[ok]
        fz = (fv - fv.mean()) / (fv.std() + 1e-12)
        Cz = (Cv - Cv.mean(axis=0)) / (Cv.std(axis=0) + 1e-12)
        A = np.column_stack([np.ones(len(Cz)), Cz])
        beta, *_ = np.linalg.lstsq(A, fz, rcond=None)
        resid = fz - A @ beta
        out.iloc[i, np.where(ok)[0]] = resid

    return out
