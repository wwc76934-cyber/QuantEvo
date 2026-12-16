import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """H3: slow low-turnover mechanism (fallback after H1 failed).

    Signal = low_turn60 = -rolling_mean(turn, 60), direction +1
    (prefer stocks with persistently LOW 60-day average turnover).

    Rationale: baseline -ret3 (IC +0.0236, t=1.66) and -ret10 (IC -0.0058,
    t=-0.40) both churn completely at the 10-day rebalance (biweekly rank
    autocorr ~0), producing 16.25x turnover that destroys after-fee excess.
    A 60-day smoothed turnover level is persistent by construction, so the
    Top-K membership should turn over far less.

    Causal: rolling window ends at t; no future data. Masked to active
    universe (in_csi500 == 1 & tradable == 1).
    """
    turn = d["turn"]
    low_turn60 = -turn.rolling(60, min_periods=40).mean()
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return low_turn60.where(mask)