"""Low-turnover x momentum interaction factor (causal, CSI500 dynamic universe).

Signal construction (all strictly backward-looking):
  low_turn = -zscore( mean(turn, 60d) )                 # high = low turnover
  mom      = zscore( close[t-20] / close[t-250] - 1 )   # 12-1 momentum, skip last month
  factor   = zscore(low_turn) + zscore(mom) + zscore(low_turn * mom)
"""
import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date (causal: uses only that date's row)."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    in_csi = d["in_csi500"]
    tradable = d["tradable"]

    # --- causal universe mask ---
    active = (in_csi == 1) & (tradable == 1)
    active = active.fillna(False)

    # --- low turnover: 60-day mean turnover, negated so high = low turnover ---
    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60

    # --- 12-1 momentum: skip most recent 20 trading days ---
    mom = close.shift(20) / close.shift(250) - 1.0

    # --- cross-sectional standardization (per date, causal) ---
    z_lt = _cs_z(low_turn)
    z_mom = _cs_z(mom)

    # --- interaction: low turnover conditional on momentum ---
    inter = _cs_z(z_lt * z_mom)

    raw = z_lt + z_mom + inter
    raw = raw.where(active)
    return raw
