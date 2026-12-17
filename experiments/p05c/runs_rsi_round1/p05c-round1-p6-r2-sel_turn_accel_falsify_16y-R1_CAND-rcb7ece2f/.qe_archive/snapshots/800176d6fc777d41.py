import pandas as pd

UNIVERSE_COLS = ("in_csi500", "tradable")


def _mask(df: pd.DataFrame, d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Restrict to active CSI500 tradable universe; NaN elsewhere."""
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return df.where(mask)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Turnover acceleration ratio (strictly causal):
        turn_accel = mean(turn, last 5 days) / mean(turn, last 20 days)

    Values > 1  => short-term turnover is rising (assigned direction +1).
    Uses only past data (rolling windows ending at t), no shifts, no
    full-sample normalization. Returns NaN outside the active universe.
    """
    turn = d["turn"]

    short = turn.rolling(5, min_periods=3).mean()
    long_ = turn.rolling(20, min_periods=10).mean()

    accel = short / long_

    # Guard against degenerate values (zero/near-zero long-run turnover).
    accel = accel.replace([float("inf"), float("-inf")], pd.NA).astype(float)

    return _mask(accel, d)
