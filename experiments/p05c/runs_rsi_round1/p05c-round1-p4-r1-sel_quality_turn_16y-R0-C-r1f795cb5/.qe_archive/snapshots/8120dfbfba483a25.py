import numpy as np
import pandas as pd


def _ind_demean(rk: pd.DataFrame, ind: pd.DataFrame) -> pd.DataFrame:
    """Per-date industry mean of rk, subtracted from rk (same-date XS only => causal)."""
    s = rk.stack()
    if s.empty:
        return rk * np.nan
    i_s = ind.stack().reindex(s.index)
    dates = s.index.get_level_values(0)
    key = pd.Series(dates.astype(str).values + "|" + i_s.astype(str).values, index=s.index)
    dm = s.groupby(key).transform("mean")
    return dm.unstack().reindex_like(rk)


def _cs_rank_z(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile rank -> centered to [-1, 1], per date.

    Strictly causal: uses only same-date cross-sectional information.
    """
    r = df.rank(axis=1, pct=True)
    return r.sub(0.5).mul(2.0)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Composite v1: 0.7 * low_turn60 (+1) + 0.3 * PIT quality index (+1).

    low_turn60: negative of 60d rolling mean daily turnover (low turnover => high score).
    quality_index: equal-weight mean of cross-sectional rank-z of PIT roe, gross_margin,
    cfo_per_share (pub_date-aligned => point-in-time), industry-demeaned.
    Cells outside the active universe (in_csi500 != 1 or tradable != 1) are NaN.
    Before 2014 (PIT fundamentals missing) the score degrades to pure low_turn60.
    """
    turn = d["turn"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1) & turn.notna()

    # --- low turnover leg (direction +1) ---
    turn_masked = turn.where(active)
    low_turn60 = -turn_masked.rolling(60, min_periods=20).mean()
    lt_z = _cs_rank_z(low_turn60)

    # --- PIT quality leg ---
    ind = d["industry_id"].where(active)
    q_sum = None
    q_cnt = None
    for col in ("roe", "gross_margin", "cfo_per_share"):
        x = d[col].where(active)
        if not bool(x.notna().any().any()):
            continue
        rk = _cs_rank_z(x)
        rk = rk.sub(_ind_demean(rk, ind))
        q_sum = rk if q_sum is None else q_sum.add(rk)
        cnt = rk.notna().astype(float)
        q_cnt = cnt if q_cnt is None else q_cnt.add(cnt)
    if q_cnt is not None and bool((q_cnt > 0).any().any()):
        q_idx = q_sum.div(q_cnt.where(q_cnt > 0))
        w_q = 0.3
        score = 0.7 * lt_z + w_q * q_idx
        score = score.where(q_idx.notna(), lt_z)  # graceful fallback
    else:
        score = lt_z

    score = score.where(active)
    return score
