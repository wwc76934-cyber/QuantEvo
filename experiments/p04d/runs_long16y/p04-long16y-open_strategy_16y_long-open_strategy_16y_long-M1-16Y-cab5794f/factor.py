import numpy as np
import pandas as pd


def _xrank(df):
    """Cross-sectional percentile rank per day."""
    return df.rank(axis=1, pct=True)


def compute(data):
    """Low-turnover composite: value (EP, BP) + low volatility + low/stable turnover.

    All inputs are medium-horizon (60d smoothing or slow-moving fundamentals),
    so the signal rotates slowly -> low annual turnover vs 17-18x/yr liquidity factors.
    Direction +1: higher composite predicts higher 5-day forward returns.
    """
    close = data['hfq_close']

    # --- Value: earnings yield and book yield (sign-preserving 1/PE, 1/PB) ---
    pe = data['pe_ttm'].replace(0, np.nan)
    pb = data['pb_mrq'].replace(0, np.nan)
    ep = 1.0 / pe
    bp = 1.0 / pb
    ep = ep.replace([np.inf, -np.inf], np.nan)
    bp = bp.replace([np.inf, -np.inf], np.nan)

    # --- Low volatility: 60d std of daily returns (lower vol -> higher future ret) ---
    ret = close.pct_change()
    vol60 = ret.rolling(60, min_periods=40).std()

    # --- Low turnover level: 60d mean turnover (quieter names do better) ---
    turn = data['turn'].replace(0, np.nan)
    turn60 = turn.rolling(60, min_periods=40).mean()

    # --- Turnover stability: coefficient of variation of 20d turnover (low = stable) ---
    turn20m = turn.rolling(20, min_periods=12).mean()
    turn20s = turn.rolling(20, min_periods=12).std()
    turn_cv = (turn20s / turn20m).replace([np.inf, -np.inf], np.nan)

    comp = (
        _xrank(ep)
        + _xrank(bp)
        + (1.0 - _xrank(vol60))
        + (1.0 - _xrank(turn60))
        + (1.0 - _xrank(turn_cv))
    ) / 5.0

    # 5d smoothing of the composite to further cut day-to-day rank churn
    comp = comp.rolling(5, min_periods=3).mean()
    return comp
