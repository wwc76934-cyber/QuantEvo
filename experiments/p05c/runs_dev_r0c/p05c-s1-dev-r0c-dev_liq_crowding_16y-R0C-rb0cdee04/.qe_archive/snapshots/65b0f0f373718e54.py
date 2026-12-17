import os
import numpy as np
import pandas as pd

# Variant switch: V1 raw | V2 neutralized (size+industry residual) | V3 smoothed
VARIANT = os.environ.get("FACTOR_VARIANT", "V1")


def _mask(d):
    """Valid active universe mask: CSI500 member and tradable today."""
    m = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return m.astype(float).replace(0.0, np.nan)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    vol = d["volume"]

    # --- core signal: abnormally quiet 20d volume vs own 120d baseline ---
    vol20 = vol.rolling(20, min_periods=15).mean()
    vol120 = vol.rolling(120, min_periods=90).mean()
    ratio = (vol20 / vol120.replace(0.0, np.nan)).clip(lower=1e-6)
    f_raw = -np.log(ratio)

    mask = _mask(d)
    f_raw = f_raw * mask  # NaN outside active universe

    if VARIANT == "V1":
        f = f_raw

    elif VARIANT == "V2":
        # Neutralized/controlled variant: cross-sectional OLS residual of f_raw
        # on intercept + log(float_mv) + PIT industry dummies (same-date info only).
        f = f_raw.copy()
        lmv = np.log(d["float_mv"].replace(0.0, np.nan).clip(lower=1.0)) * mask
        ind = d["industry_id"] * mask
        dates = f_raw.index
        for dt in dates:
            y = f_raw.loc[dt]
            ok = y.notna() & lmv.loc[dt].notna() & ind.loc[dt].notna()
            n = int(ok.sum())
            if n < 30:
                continue
            yv = y[ok].values.astype(float)
            inds = ind.loc[dt][ok].values
            # industry dummies (drop first level)
            levels = np.unique(inds)
            X = [np.ones(n), lmv.loc[dt][ok].values.astype(float)]
            for lv in levels[1:]:
                X.append((inds == lv).astype(float))
            X = np.column_stack(X)
            try:
                beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
                resid = yv - X @ beta
                f.loc[dt, ok[ok].index] = resid
            except np.linalg.LinAlgError:
                continue

    elif VARIANT == "V3":
        # Smoothed variant: 10-day trailing MA of the daily V1 signal (strictly past).
        f = f_raw.rolling(10, min_periods=6).mean() * mask

    elif VARIANT == "V4":
        # Heavier smoothing: 20-day trailing MA of the daily V1 signal (strictly past).
        f = f_raw.rolling(20, min_periods=12).mean() * mask

    else:
        raise ValueError(f"unknown VARIANT {VARIANT}")

    return f
