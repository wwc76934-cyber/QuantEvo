import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Smoothed liquidity-conditioned short-term reversal.
    Smooths -ret3 with a 3-day MA, then combines
    0.40 * rank(smoothed -ret3) + 0.60 * rank(low_turn60), where low_turn60 = -avg_turn(60d).
    Direction +1.
    """
    close = d["hfq_close"]
    turn = d["turn"]
    tradable = d["tradable"]
    universe = d["in_csi500"]

    mask = (universe == 1) & (tradable == 1)

    # Past 3-day return reversal component, smoothed to reduce turnover
    ret3 = close / close.shift(3) - 1.0
    rev = -ret3
    rev_smooth = rev.rolling(window=3, min_periods=3).mean()

    # Low turnover liquidity component: negative of 60-day average turnover
    low_turn60 = -turn.rolling(window=60, min_periods=40).mean()

    # Cross-sectional ranks within active universe
    def rank_masked(x):
        return x.where(mask).rank(axis=1, pct=True)

    rank_rev = rank_masked(rev_smooth)
    rank_lowturn = rank_masked(low_turn60)

    # Intermediate weighting balancing alpha and turnover
    factor = 0.40 * rank_rev + 0.60 * rank_lowturn

    # Mask to active universe
    factor = factor.where(mask)

    return factor
