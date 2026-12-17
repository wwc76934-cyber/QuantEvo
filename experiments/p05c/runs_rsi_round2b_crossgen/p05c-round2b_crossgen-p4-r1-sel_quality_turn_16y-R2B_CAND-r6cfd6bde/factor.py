import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Final best-evidenced factor: standalone low_turn60 (direction +1).

    Task sel_quality_turn_16y asked whether adding PIT quarterly quality
    (roe, gross_margin, cfo_per_share) to low_turn60 improves predictability or
    TS-CSNet V2 net IR/drawdown. Head-to-head receipts (see notes.md/report.md)
    showed both additive and multiplicative quality composites are redundant at
    the IC level and dilutive at the strategy level, so the best-evidenced
    implementation is the low_turn60 reference itself:

        F = -mean(daily turnover rate over past 60 trading days)

    Strictly causal: rolling 60d mean uses only data at t or earlier; masked to
    the active universe (in_csi500 == 1 & tradable == 1), NaN elsewhere.
    """
    turn = d["turn"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    t60 = turn.rolling(60, min_periods=30).mean()
    f = -t60
    return f.where(univ)
