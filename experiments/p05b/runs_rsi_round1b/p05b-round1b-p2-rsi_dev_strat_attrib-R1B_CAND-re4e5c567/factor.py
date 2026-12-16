"""
Tier 4 multi-factor composite for CSI500 enhancement (direction +1).
Components (all strictly causal, cross-sectional per-date z-scores only):
  C1 low-turnover : -z(log mean daily turnover rate over past 60d)
  C2 value        : 0.5*z(EP) + 0.5*z(BP)   (EP=1/PE, BP=1/PB, per-date median fill)
  C3 quality-vol  : 0.5*z(ROE ffill<=120d) - 0.5*z(60d return vol); ROE part drops out
                    gracefully (vol-only) before PIT fundamentals exist (2009-2013).
Composite = 0.45*C1 + 0.35*C2 + 0.20*C3.
Set env FACTOR_VARIANT in {c1,c2,c3,composite} to evaluate individual components.
"""
import os
import numpy as np
import pandas as pd

VARIANT = os.environ.get("FACTOR_VARIANT", "composite")


def _z_x(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date (row-wise) cross-sectional z-score of ranks. Causal: uses only date-t info."""
    r = df.rank(axis=1)  # average ranks, NaN preserved
    n = r.notna().sum(axis=1)
    mean = r.mean(axis=1)
    std = r.std(axis=1).replace(0.0, np.nan)
    z = r.sub(mean, axis=0).div(std, axis=0)
    return z.where(n >= 20)  # need a minimal cross-section


def _fill_x_median(df: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Fill NaN with that date's cross-sectional median (date-t info only)."""
    med = df.where(mask).median(axis=1)
    return df.fillna(pd.DataFrame({c: med for c in df.columns}, index=df.index))


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    u = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    u = u & d["hfq_close"].notna()

    close = d["hfq_close"].where(u)
    turn = d["turn"].where(u)

    # ---- C1: low turnover (60d mean of daily turnover rate) ----
    turn60 = turn.rolling(60, min_periods=30).mean()
    c1 = -_z_x(np.log1p(turn60.clip(lower=0)))

    # ---- C2: value (earnings yield + book yield) ----
    pe = d["pe_ttm"].where(u)
    pb = d["pb_mrq"].where(u)
    ep = np.where(pe > 0, 1.0 / pe, np.nan)
    bp = np.where(pb > 0, 1.0 / pb, np.nan)
    ep = pd.DataFrame(ep, index=d["pe_ttm"].index, columns=d["pe_ttm"].columns)
    bp = pd.DataFrame(bp, index=d["pb_mrq"].index, columns=d["pb_mrq"].columns)
    ep = _fill_x_median(ep, u)
    bp = _fill_x_median(bp, u)
    c2 = 0.5 * _z_x(ep) + 0.5 * _z_x(bp)

    # ---- C3: quality (ROE) minus volatility (60d) ----
    ret1 = close.pct_change(fill_method=None)
    vol60 = ret1.rolling(60, min_periods=30).std()
    v_part = -_z_x(vol60)
    roe = d["roe"].where(u).ffill(limit=120)  # PIT pub_date-aligned; only look back
    roe_s = roe.rolling(60, min_periods=20).mean()
    q_part = _z_x(roe_s)
    c3 = v_part.where(q_part.isna(), 0.5 * q_part + 0.5 * v_part)

    if VARIANT == "c1":
        out = c1
    elif VARIANT == "c2":
        out = c2
    elif VARIANT == "c3":
        out = c3
    else:
        out = 0.45 * c1 + 0.35 * c2 + 0.20 * c3

    return out.where(u)
