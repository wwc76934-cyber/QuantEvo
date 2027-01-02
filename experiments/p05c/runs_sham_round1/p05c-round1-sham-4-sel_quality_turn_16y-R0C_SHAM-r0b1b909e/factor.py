import numpy as np
import pandas as pd

# sel_quality_turn_16y — E1 composite v1 (fast ranker)
# Hypothesis: PIT quarterly quality (roe, gross_margin, cfo_per_share) adds incremental
# value to low_turn60 (direction +1). Quality enters as a bounded tilt on top of the
# low-turnover rank; pre-2014 (no PIT data) the factor degrades gracefully to pure
# low_turn60 rank. Strictly causal: trailing windows and same-date cross-sectional
# ranks only; no shift(-k), no full-sample normalization.

W_QUALITY = 0.35
SMOOTH = 60  # trading days trailing smoothing of daily quality ranks


def _xs_rank(df: pd.DataFrame) -> pd.DataFrame:
    """Fast cross-sectional percentile rank per date (same-date info only)."""
    v = df.to_numpy(dtype=float)
    out = np.full(v.shape, np.nan, dtype=float)
    valid = ~np.isnan(v)
    if valid.any():
        cnt = valid.sum(axis=1)
        vv = np.where(valid, v, np.inf)  # NaN sorts last, excluded from pct
        order = np.argsort(vv, axis=1, kind="stable")
        pos = np.empty_like(order, dtype=np.float64)
        rows = np.arange(v.shape[0])[:, None]
        pos[rows, order] = np.arange(v.shape[1], dtype=np.float64)[None, :]
        denom = np.maximum(cnt - 1, 1).astype(float)
        out = np.where(valid, pos / denom[:, None], np.nan)
    return pd.DataFrame(out, index=df.index, columns=df.columns)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    ref = d["hfq_close"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- Leg 1: low_turn60 (direction +1 => low turnover ranks high) ---
    turn60 = d["turn"].rolling(60, min_periods=20).mean()
    lt_rank = _xs_rank(-turn60.where(active))

    # --- Leg 2: PIT quality tilt ---
    # Each fundamental is already pub_date-aligned (PIT). Rank cross-sectionally
    # on each date, average available legs, then smooth with a trailing mean so
    # quarterly publication jumps do not create turnover spikes.
    q_parts = [_xs_rank(d[col].where(active)) for col in ("roe", "gross_margin", "cfo_per_share")]
    q_sum = q_parts[0].fillna(0.0) + q_parts[1].fillna(0.0) + q_parts[2].fillna(0.0)
    q_cnt = q_parts[0].notna().astype(float) + q_parts[1].notna().astype(float) + q_parts[2].notna().astype(float)
    q_mean = q_sum / q_cnt.where(q_cnt > 0)  # mean of available ranks, NaN if none

    q_smooth = q_mean.rolling(SMOOTH, min_periods=15).mean()

    # --- Composite: lowturn rank + bounded quality tilt; NaN quality -> pure lowturn ---
    tilt = (q_smooth - 0.5).fillna(0.0) * W_QUALITY
    factor = (lt_rank + tilt).where(active)

    return factor.reindex_like(ref)
