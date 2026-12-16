import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Final factor A2: negated 20-day trailing mean intraday range amplitude.

    amp_t = (hfq_high - hfq_low) / hfq_close uses only day-t intraday info
    (known at close of day t -> strictly causal; no shifts, no full-sample stats).
    Factor = -mean(amp over last 20 trading days): LOWER amplitude -> HIGHER
    factor value -> predicts HIGHER 5-day forward return (assigned direction +1).

    Evidence (signed receipts):
    - Raw 10d variant: IC +0.05083 (NW t=8.596), full-ctrl residual IC +0.02041
      (t=8.546) -> incremental beyond vol10/low_turn60/log_mv/industry.
    - This 20d variant (exp-002-deae4b6d): IC +0.05045 (t=8.181), full-ctrl
      residual IC +0.02117 (t=8.163), turnover 8.04x vs 12.3x for 10d.
    - An in-factor residualized variant was tested and rejected: coverage fell
      to 66% (late 2022-2025 empty), IC 0.0136, turnover 18x. Host-side
      controlled OLS on this factor is the authoritative incremental test.
    """
    high = d["hfq_high"]
    low = d["hfq_low"]
    close = d["hfq_close"]

    amp = (high - low) / close.replace(0, np.nan)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    amp = amp.where(mask)

    f = -amp.rolling(20, min_periods=10).mean()
    return f.where(mask)
