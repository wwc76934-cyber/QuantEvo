import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Standalone baseline: low_turn60 (direction +1) = minus 60d mean daily turnover."""
    turn = d["turn"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1) & turn.notna()
    low_turn60 = -turn.where(active).rolling(60, min_periods=20).mean()
    return low_turn60.where(active)
