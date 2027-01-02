"""Dynamic CSI500: 20-day amount stability x short-term reversal.

compute(d) -> DataFrame (dates x securities), strictly causal, float64.
Role is selected by the module-level ROLE constant so that the same
construction can be evaluated as legA / legB / add / interaction.
"""
import numpy as np
import pandas as pd

ROLE = "challenge"


def _z(df):
    """Cross-sectional z-score per date (float64), robust to NaN."""
    df = df.astype("float64")
    mu = df.mean(axis=1, skipna=True)
    sd = df.std(axis=1, skipna=True, ddof=1)
    sd = sd.replace(0.0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def _winsor(df, lo=0.01, hi=0.99):
    """Cross-sectional winsorization per date."""
    ql = df.quantile(lo, axis=1)
    qh = df.quantile(hi, axis=1)
    return df.clip(lower=ql, upper=qh, axis=0)


def _mask(d):
    m = None
    if "in_csi500" in d:
        m = d["in_csi500"] == 1
    if "tradable" in d:
        t = d["tradable"] == 1
        m = t if m is None else (m & t)
    return m


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"].astype("float64")
    amount = d["amount"].astype("float64")
    amount = amount.where(amount > 0)

    # --- 20-day amount stability: coefficient of variation of daily amount ---
    amt_mean = amount.rolling(20, min_periods=15).mean()
    amt_sd = amount.rolling(20, min_periods=15).std(ddof=1)
    cv20 = amt_sd / amt_mean
    cv20 = cv20.replace([np.inf, -np.inf], np.nan)
    stab = -_z(_winsor(cv20))

    # --- short-term reversal: negative 5-day return ---
    ret5 = close / close.shift(5) - 1.0
    rev = -_z(_winsor(ret5))

    if ROLE == "challenge":
        f = rev
    elif ROLE == "legA":
        f = stab
    elif ROLE == "legB":
        f = rev
    elif ROLE == "add":
        f = stab + rev
    elif ROLE == "interaction":
        f = stab * rev
    else:
        raise ValueError(ROLE)

    m = _mask(d)
    if m is not None:
        f = f.where(m)
    f = f.replace([np.inf, -np.inf], np.nan)
    return f.astype("float64")
