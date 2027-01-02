import numpy as np
import pandas as pd


def compute(data):
    """Liquidity Instability Score (LIS).

    Per stock, measure how erratic trading liquidity has been over the last
    5 days relative to its own 20-day norm, using two complementary views:
      (a) Amihud price-impact instability: 5d std of deviations of
          log(1 + 1e8 * |ret| / amount) from its 20d rolling median;
      (b) traded-amount instability: 5d std of deviations of log(amount)
          from its 20d rolling median.
    LIS = daily cross-sectional mean of the two z-scored components.
    Higher LIS = more unstable liquidity. Returns dates x instruments frame
    with the same axes as the inputs; NaN where inputs are missing.
    """
    close = data["hfq_close"]
    amount = data["amount"]
    tradable = data["tradable"]
    member = data["in_csi500"]

    ret = close.pct_change(fill_method=None)

    # (a) Amihud illiquidity in log space (scale to keep logs well-behaved)
    with np.errstate(divide="ignore", invalid="ignore"):
        illiq = ret.abs() / amount
    illiq = illiq.replace([np.inf, -np.inf], np.nan)
    log_illiq = np.log1p(illiq * 1e8)

    med_i = log_illiq.rolling(20, min_periods=10).median()
    dev_i = log_illiq - med_i
    inst_a = dev_i.rolling(5, min_periods=3).std()

    # (b) traded amount instability in log space
    log_amt = np.log(amount.where(amount > 0))
    med_a = log_amt.rolling(20, min_periods=10).median()
    dev_a = log_amt - med_a
    inst_b = dev_a.rolling(5, min_periods=3).std()

    def xz(df):
        mu = df.mean(axis=1)
        sd = df.std(axis=1)
        return df.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)

    lis = 0.5 * (xz(inst_a) + xz(inst_b))

    # --- residualization: remove basic volatility (vol10) and reversal (ret5)
    ret5 = close.pct_change(fill_method=None).rolling(5, min_periods=3).sum()
    vol10 = close.pct_change(fill_method=None).rolling(10, min_periods=5).std()

    def xrank(df):
        return df.rank(axis=1, pct=True)

    y = xrank(lis)
    x1 = xrank(vol10)
    x2 = xrank(ret5)
    resid = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    yv = y.to_numpy()
    a1 = x1.to_numpy()
    a2 = x2.to_numpy()
    ok = ~(np.isnan(yv) | np.isnan(a1) | np.isnan(a2))
    # per-date cross-sectional OLS on ranks
    idx = np.arange(y.shape[0])
    for i in idx:
        m = ok[i]
        if m.sum() < 30:
            continue
        X = np.column_stack([np.ones(m.sum()), a1[i][m], a2[i][m]])
        yy = yv[i][m]
        beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
        resid_v = yy - X @ beta
        # convert residual back to a cross-sectional percentile
        resid.iloc[i, np.where(m)[0]] = resid_v
    out = resid

    mask = (tradable == 1) & (member == 1)
    out = out.where(mask & out.notna())
    return out
