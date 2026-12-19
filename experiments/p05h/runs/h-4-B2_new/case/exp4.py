import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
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

    # --- legA: range expansion vs own trailing 20d mean (causal) ---
    rng = (high - low) / prev_close
    rng = rng.replace([np.inf, -np.inf], np.nan)
    base = rng.shift(1).rolling(20, min_periods=10).mean()
    rnorm = (rng / base).replace([np.inf, -np.inf], np.nan)
    z_rng = _cs_z(rnorm)

    # --- legB: close location value, sign flipped (mid-range close = ambiguity) ---
    span = (high - low).replace(0.0, np.nan)
    clv = (((close - low) - (high - close)) / span).clip(-1.0, 1.0)
    z_clv = _cs_z(clv)

    # interaction: ambiguity is the PRODUCT of wide range and mid-range close.
    # A wide bar that closes at an extreme is decisive, not ambiguous; a tight
    # bar closing mid-range is noise, not disagreement. Only the conjunction
    # should carry the reversal premium.
    amb = (1.0 - clv.abs()).clip(0.0, 1.0)          # 1 at mid-range, 0 at extreme
    z_amb = _cs_z(amb)
    f = z_rng * z_amb

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return f.where(mask).astype("float64")
