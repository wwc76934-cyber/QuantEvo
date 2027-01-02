import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date, float64, NaN-safe."""
    x = df.astype("float64")
    mu = x.mean(axis=1, skipna=True)
    sd = x.std(axis=1, skipna=True, ddof=0)
    sd = sd.replace(0.0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")
    prev_close = close.shift(1)

    # Intraday range normalised by previous close (no open, no overnight gap)
    rng = (high - low) / prev_close
    rng = rng.replace([np.inf, -np.inf], np.nan)

    # Trailing 20-day mean of range, strictly shifted by 1 (causal)
    base = rng.shift(1).rolling(20, min_periods=10).mean()
    rnorm = rng / base
    rnorm = rnorm.replace([np.inf, -np.inf], np.nan)

    # Range expansion score, negated: wide range -> low expected return
    f = -_cs_z(rnorm)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(mask)
    return f.astype("float64")
