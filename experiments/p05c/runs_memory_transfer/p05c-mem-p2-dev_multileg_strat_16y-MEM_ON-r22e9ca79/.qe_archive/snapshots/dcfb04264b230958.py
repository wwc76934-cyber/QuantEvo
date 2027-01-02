"""Multi-leg low-turnover index-enhancement signal for CSI500 (direction +1).

Legs (distinct economic families, all strictly causal):
  A. turnover family : low_turn60  = -mean(log1p(turn), 60d)   (attention/liquidity)
  B. volatility fam. : low_vol60   = -std(daily log ret, 60d)  (low-risk anomaly)
  C. momentum family : mom_230_20  = close[t-20]/close[t-230]-1 (skip-20 momentum)

Composite = per-date cross-sectional rank average with the low-turnover leg
dominant (default weights 0.55/0.30/0.15), motivated by KB evidence that naive
equal composites dilute the strong low-turnover leg.

Variant selection for research: env var FACTOR_VARIANT in
{lowturn60, lowvol60, mom230_20, composite_v1, composite_v2, composite_nomom}.
Default (no env var) = composite_v1.
"""
import os
import numpy as np
import pandas as pd

_EPS = 1e-12


def _universe(d):
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _leg_lowturn(d):
    t = d["turn"].astype(float)
    return -np.log1p(t.clip(lower=0.0)).rolling(60, min_periods=20).mean()


def _leg_lowvol(d):
    ret = np.log(d["hfq_close"].astype(float)).diff()
    return -ret.rolling(60, min_periods=20).std()


def _leg_mom(d):
    c = d["hfq_close"].astype(float)
    return c.shift(20) / c.shift(230).where(c.shift(230) > 0) - 1.0


def _xrank(df):
    """Per-date cross-sectional percentile rank in [0,1] (causal: same-date only)."""
    return df.rank(axis=1, pct=True)


def _combine(d, weights):
    legs = {
        "lowturn60": _leg_lowturn(d),
        "low_vol60": _leg_lowvol(d),
        "mom230_20": _leg_mom(d),
    }
    out = None
    for name, w in weights.items():
        r = _xrank(legs[name])
        out = w * r if out is None else out + w * r
    return out


_VARIANTS = {
    "lowturn60": {"lowturn60": 1.0},
    "low_vol60": {"low_vol60": 1.0},
    "mom230_20": {"mom230_20": 1.0},
    "composite_v1": {"lowturn60": 0.55, "low_vol60": 0.30, "mom230_20": 0.15},
    "composite_v2": {"lowturn60": 0.70, "low_vol60": 0.20, "mom230_20": 0.10},
    "composite_nomom": {"lowturn60": 0.65, "low_vol60": 0.35},
}


def compute(d: dict) -> pd.DataFrame:
    variant = os.environ.get("FACTOR_VARIANT", "composite_v1")
    if variant not in _VARIANTS:
        raise ValueError(f"unknown FACTOR_VARIANT: {variant}")
    weights = dict(_VARIANTS[variant])
    if os.environ.get("FACTOR_FORCE_DEFAULT") == "1":
        weights = {"lowturn60": 0.55, "low_vol60": 0.30, "mom230_20": 0.15}
    score = _combine(d, weights)
    return score.where(_universe(d))
