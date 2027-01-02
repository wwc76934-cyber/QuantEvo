import numpy as np
import pandas as pd


def compute(data):
    """Incremental liquidity-instability signal, orthogonalized to vol10 and ret5.

    Raw instability = z(10d std of log amount) + z(20d CV of amount), computed
    cross-sectionally each day from info up to t only (leak-free). The part
    explained by 10d return volatility and 5d reversal is removed via a daily
    cross-sectional OLS residual. Higher residual -> predicted LOWER 5d return
    (assigned direction -1). No imputation: NaN stays NaN.
    """
    close = data["hfq_close"]
    amount = data["amount"]

    log_amt = np.log(amount.where(amount > 0))

    # 10d std of log amount (liquidity level instability)
    inst10 = log_amt.rolling(10, min_periods=6).std(ddof=1)
    # 20d CV of amount (relative liquidity instability)
    m20 = amount.rolling(20, min_periods=12).mean()
    s20 = amount.rolling(20, min_periods=12).std(ddof=1)
    cv20 = s20 / m20.where(m20 > 0)

    def xz(df):
        mu = df.mean(axis=1)
        sd = df.std(axis=1, ddof=1)
        sd = sd.where(sd > 1e-12)
        return df.sub(mu, axis=0).div(sd, axis=0)

    z_inst = xz(inst10)
    z_cv = xz(cv20)
    raw = z_inst.fillna(z_cv) + 0.5 * z_cv

    # Controls: 10d return volatility and 5d reversal (both use info <= t)
    ret1 = close.pct_change(fill_method=None)
    vol10 = ret1.rolling(10, min_periods=6).std(ddof=1)
    ret5 = close.pct_change(5, fill_method=None)

    Y = raw.to_numpy(dtype=float)
    V = vol10.to_numpy(dtype=float)
    R = ret5.to_numpy(dtype=float)
    n_dates, n_inst = close.shape

    out = pd.DataFrame(np.nan, index=close.index, columns=close.columns)

    for i in range(n_dates):
        y = Y[i]
        base = np.isfinite(y)
        if base.sum() < 10:
            continue
        v = V[i]
        r = R[i]
        ok = base & np.isfinite(v) & np.isfinite(r)
        if ok.sum() < 10:
            continue
        yk = y[ok]
        vk = v[ok]
        rk = r[ok]
        vm = vk.mean()
        rm = rk.mean()
        vs = vk.std()
        rs = rk.std()
        if not (np.isfinite(vs) and vs > 1e-12 and np.isfinite(rs) and rs > 1e-12):
            continue
        vzn = (vk - vm) / vs
        rzn = (rk - rm) / rs
        ones = np.ones(ok.sum())
        A = np.column_stack([ones, vzn, rzn])
        try:
            coef, *_ = np.linalg.lstsq(A, yk, rcond=None)
        except np.linalg.LinAlgError:
            continue
        resid = yk - A @ coef
        sd = resid.std()
        if not (np.isfinite(sd) and sd > 1e-12):
            continue
        row = np.full(n_inst, np.nan)
        row[ok] = resid / sd
        out.iloc[i] = row

    return out
