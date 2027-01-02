"""Variant A: PIT quality + low-turnover additive blend (direction +1).

Causal contract:
- turn60 uses only trailing 60d turnover.
- Quality legs are PIT pub_date-aligned quarterly fields; cross-sectional
  normalization is within-date only (no full-sample stats, no future shifts).
- Output masked to active universe (in_csi500==1 & tradable==1), NaN elsewhere.
"""
import numpy as np
import pandas as pd

_CLIP = 3.0


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional robust z-score (median/MAD), clipped."""
    med = df.median(axis=1)
    mad = (df.sub(med, axis=0)).abs().median(axis=1)
    scale = (1.4826 * mad).replace(0.0, np.nan)
    z = df.sub(med, axis=0).div(scale, axis=0)
    return z.clip(-_CLIP, _CLIP)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    turn = d["turn"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- low-turnover leg (direction +1: low turnover -> high score) ---
    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60
    z_turn = _cs_z(low_turn).where(active)

    # --- PIT quality composite: robust mean of available cross-sectional legs ---
    legs = []
    for col in ("roe", "gross_margin", "cfo_per_share"):
        raw = d[col].where(active)
        if raw.notna().any().any():
            legs.append(_cs_z(raw))
    if legs:
        stack = pd.concat(legs, axis=1)  # dates x (stocks * legs)
        n_valid = stack.notna().groupby(level=0).sum() if False else None
        # mean over legs ignoring NaN: reshape via keys
        arr = np.stack([l.values for l in legs], axis=0)  # (legs, dates, stocks)
        with np.errstate(all="ignore"):
            quality = np.nanmean(arr, axis=0)
        quality = pd.DataFrame(quality, index=turn.index, columns=turn.columns)
    else:
        quality = pd.DataFrame(np.nan, index=turn.index, columns=turn.columns)
    quality = quality.where(active)
    z_q = _cs_z(quality).where(active)

    factor = z_turn + 0.5 * z_q
    return factor.where(active)
