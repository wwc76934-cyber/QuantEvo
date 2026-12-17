import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Short-term turnover acceleration: ma5(turn) / ma20(turn).

    Causal: both rolling means are trailing (window ends at t, no future data,
    no shifts, no full-sample normalization). Direction +1 hypothesis: rising
    short-term turnover relative to the 20-day norm predicts HIGHER 5-day
    forward open-to-open returns.

    Returns NaN outside the valid active universe (in_csi500 == 1 & tradable == 1).
    """
    turn = d["turn"]

    ma5 = turn.rolling(5, min_periods=3).mean()
    ma20 = turn.rolling(20, min_periods=10).mean()
    accel = ma5 / ma20

    # Replace non-finite values cleanly, then mask to the active universe.
    accel = accel.replace([float("inf"), float("-inf")], float("nan"))
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return accel.where(mask)
