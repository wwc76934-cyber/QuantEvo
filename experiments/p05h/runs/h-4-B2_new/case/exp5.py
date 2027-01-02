import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    x = df.astype("float64")
    mu = x.mean(axis=1, skipna=True)
    sd = x.std(axis=1, skipna=True, ddof=0)
    sd = sd.replace(0.0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0)


def _cs_resid(y: pd.DataFrame, x: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional OLS residual of y on x, per date, float64."""
    y = y.astype("float64")
    x = x.astype("float64")
    xm = x.mean(axis=1, skipna=True)
    ym = y.mean(axis=1, skipna=True)
    xc = x.sub(xm, axis=0)
    yc = y.sub(ym, axis=0)
    cov = (xc * yc).sum(axis=1, skipna=True)
    var = (xc * xc).sum(axis=1, skipna=True).replace(0.0, np.nan)
    beta = cov / var
    return yc.sub(xc.mul(beta, axis=0), axis=0)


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
    amb = (1.0 - clv.abs()).clip(0.0, 1.0)
    z_amb = _cs_z(amb)

    # interaction: ambiguity = wide range AND mid-range close
    f = z_rng * z_amb

    # --- CHALLENGE: strip the short-term reversal channel ---
    # 5-day trailing return (causal, ends at t) is the known reversal predictor.
    # If the ambiguity signal is merely a repackaging of short-term reversal,
    # residualising it against ret5 should kill the IC.
    ret5 = (close / close.shift(5) - 1.0).replace([np.inf, -np.inf], np.nan)
    f = _cs_resid(f, ret5)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return f.where(mask).astype("float64")
