import numpy as np
import pandas as pd


def _xrank(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile rank per date (uses only same-date info)."""
    return df.rank(axis=1, pct=True)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    H1 composite low-turnover factor (direction=1: higher value -> higher fwd return).

    Components (all strictly backward-looking, per-stock rolling windows):
      (a) low 60d mean log-turnover level        -> weight 0.35
      (b) low 60d turnover volatility (stability) -> weight 0.40
      (c) cooling turnover: low turn_5d/turn_60d  -> weight 0.25
    Each component is cross-sectionally ranked per date among active stocks,
    inverted (low raw value -> high score), weighted, and re-ranked.
    Output is NaN outside the active universe (in_csi500==1 & tradable==1).
    """
    turn = d["turn"].astype(float)
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # rolling stats computed on raw past turnover (per-stock history, causal);
    # final output masked to the active universe.
    lt = np.log1p(turn.clip(lower=0))

    lvl60 = lt.rolling(60, min_periods=20).mean()          # (a) level
    tvol60 = lt.rolling(60, min_periods=20).std()          # (b) stability
    m5 = turn.rolling(5, min_periods=3).mean()
    m60 = turn.rolling(60, min_periods=20).mean()
    ratio = m5 / m60                                        # (c) cooling

    score = (
        0.35 * (1.0 - _xrank(lvl60))
        + 0.40 * (1.0 - _xrank(tvol60))
        + 0.25 * (1.0 - _xrank(ratio))
    )
    score = score.where(active)
    f = _xrank(score)
    return f.where(active)
