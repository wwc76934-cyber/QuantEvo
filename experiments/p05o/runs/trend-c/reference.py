import numpy as np
import pandas as pd


def reference(d):
    close = d["hfq_close"].astype(np.float64)
    tradable = d["tradable"].astype(np.float64)
    in_csi500 = d["in_csi500"].astype(np.float64)

    ret1 = close / close.shift(1) - 1.0

    abs_ret = ret1.abs()
    mean_abs = abs_ret.rolling(window=20, min_periods=20).mean()
    std_ret = ret1.rolling(window=20, min_periods=20).std(ddof=1)
    efficiency = mean_abs / std_ret

    mean_ret = ret1.rolling(window=20, min_periods=20).mean()
    drift = mean_ret.abs() / std_ret
    neg_drift = -drift

    active = (in_csi500 == 1.0) & (tradable == 1.0)

    finite_close = np.isfinite(close)
    finite_ret = np.isfinite(ret1)
    finite_eff = np.isfinite(efficiency)
    finite_drift = np.isfinite(neg_drift)

    valid = active & finite_close & finite_ret & finite_eff & finite_drift

    eff_masked = efficiency.where(valid)
    drift_masked = neg_drift.where(valid)

    main = eff_masked.rank(axis=1, method="average", pct=True)
    challenge = drift_masked.rank(axis=1, method="average", pct=True)

    count = valid.sum(axis=1)
    enough = count >= 40

    main = main.where(enough, other=np.nan)
    challenge = challenge.where(enough, other=np.nan)

    main = main.astype(np.float64)
    challenge = challenge.astype(np.float64)

    return main, challenge
