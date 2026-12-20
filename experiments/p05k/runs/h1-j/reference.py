import numpy as np
import pandas as pd


def reference(d):
    def _get(name):
        return d[name].astype(np.float64)

    open_ = _get("hfq_open")
    close = _get("hfq_close")
    high = _get("hfq_high")
    low = _get("hfq_low")
    tradable = _get("tradable")
    in_csi500 = _get("in_csi500")

    body = (close - open_).abs()
    rng = high - low
    ratio = body / rng.where(rng > 0)

    primary = ratio.rolling(window=5, min_periods=5).mean().shift(1)

    ret5 = close / close.shift(5) - 1.0

    active = (in_csi500 == 1) & (tradable == 1)
    finite_primary = np.isfinite(primary)
    finite_ret5 = np.isfinite(ret5)

    base_mask = active & finite_primary & finite_ret5

    counts = base_mask.sum(axis=1)
    enough = counts >= 30
    common_mask = base_mask & enough.reindex(base_mask.index, fill_value=False).to_numpy()[:, None]

    main = primary.where(common_mask)

    challenge = pd.DataFrame(np.nan, index=primary.index, columns=primary.columns, dtype=np.float64)

    for dt in primary.index:
        row_mask = common_mask.loc[dt].to_numpy()
        if not row_mask.any():
            continue
        y = primary.loc[dt].to_numpy()[row_mask]
        x = ret5.loc[dt].to_numpy()[row_mask]
        if not (np.isfinite(y).all() and np.isfinite(x).all()):
            continue
        A = np.column_stack([np.ones_like(x), x])
        coef, _, _, _ = np.linalg.lstsq(A, y, rcond=None)
        fitted = A @ coef
        resid = y - fitted
        vals = np.full(primary.shape[1], np.nan, dtype=np.float64)
        vals[row_mask] = resid
        challenge.loc[dt] = vals

    return main, challenge
