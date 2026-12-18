"""Final factor: low-turnover anchored, momentum-tilted (causal, CSI500 dynamic universe).

  low_turn = -zscore( mean(turn, 60d) )                 # high = low turnover
  mom      = zscore( close[t-20] / close[t-250] - 1 )   # 12-1 momentum, skip last month
  factor   = zscore(low_turn) + 0.5 * zscore(mom)

Rationale (from signed receipts):
  - low-turnover alone: RankIC 0.0424 (t=7.68), full-control residual IC 0.0402 (t=13.25)
  - momentum alone:     RankIC 0.0067 (t=1.11) -> weak standalone
  - interaction term:   RankIC 0.0006 (t=0.22) -> no standalone premium
  - momentum residualized on low-turnover: IC 0.0157 (t=2.73), full-control t=4.69
  -> low-turnover is the primary engine; momentum adds a genuine but secondary
     orthogonal tilt. Weight 0.5 keeps the low-turnover anchor while harvesting
     the residual momentum signal.
"""
import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    active = ((d["in_csi500"] == 1) & (d["tradable"] == 1)).fillna(False)

    low_turn = -turn.rolling(60, min_periods=40).mean()
    mom = close.shift(20) / close.shift(250) - 1.0

    z_lt = _cs_z(low_turn)
    z_mom = _cs_z(mom)

    raw = z_lt + 0.5 * z_mom
    return raw.where(active)
