import numpy as np
import pandas as pd


def compute(data):
    """Residual liquidity-instability signal (direction: -1).

    Hypothesis under test: 10d log-amount volatility (liquidity instability)
    predicts LOWER 5-day returns *incrementally*, i.e. beyond standard
    10d return volatility (vol10) and 5d reversal (ret5).

    Construction (leak-free, point-in-time):
      inst   = rolling std of log(amount) over 10 days   (instability)
      vol10  = rolling std of daily log returns over 10d (control)
      ret5   = close(t)/close(t-5) - 1                   (control, reversal)
      Each cross-section: OLS residual of inst ~ [1, vol10, ret5],
      estimated only on stocks with all inputs present that day.
      Residual > 0 => instability unusually HIGH given vol/rev profile
      => expected LOWER forward 5d return (assigned direction -1).

    No imputation: any NaN input propagates to NaN output.
    """
    close = data['hfq_close']
    amount = data['amount']
    tradable = data['tradable']
    in_idx = data['in_csi500']

    # Daily log returns
    ret = np.log(close) - np.log(close.shift(1))

    # Instability: 10d std of log amount (require strictly positive amount)
    log_amt = np.log(amount.where(amount > 0))
    inst = log_amt.rolling(10, min_periods=10).std()

    # Controls
    vol10 = ret.rolling(10, min_periods=10).std()
    ret5 = close / close.shift(5) - 1.0

    # Eligibility mask: member, tradable, all inputs present
    mask = (tradable == 1) & (in_idx == 1)
    base_ok = inst.notna() & vol10.notna() & ret5.notna() & mask

    inst_m = inst.where(base_ok)
    vol_m = vol10.where(base_ok)
    r5_m = ret5.where(base_ok)
    ones = pd.DataFrame(1.0, index=inst.index, columns=inst.columns)

    # Per-date cross-sectional OLS residual via normal equations
    out = pd.DataFrame(np.nan, index=inst.index, columns=inst.columns)
    X = np.stack([
        ones.to_numpy(), vol_m.to_numpy(), r5_m.to_numpy()
    ], axis=0)  # (3, T, N)
    y = inst_m.to_numpy()  # (T, N)
    ok = base_ok.to_numpy()

    for t in range(X.shape[1]):
        m = ok[t]
        if m.sum() < 10:
            continue
        Xt = X[:, t, m]           # (3, k)
        yt = y[t, m]              # (k,)
        # Guard against singular design (e.g. degenerate controls)
        try:
            beta, *_ = np.linalg.lstsq(Xt.T, yt, rcond=None)
        except np.linalg.LinAlgError:
            continue
        fitted = beta @ Xt
        resid = yt - fitted
        out.iloc[t, np.where(m)[0]] = resid

    return out
