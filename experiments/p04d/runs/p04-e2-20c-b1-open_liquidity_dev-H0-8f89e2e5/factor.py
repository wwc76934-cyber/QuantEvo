"""LIQ-INST: instability of trading liquidity (Amihud illiquidity), 20-day window.

H1 (raw): higher liquidity instability -> lower 5-day forward returns (direction -1).
Evaluated result (exp-001): mean RankIC -0.02855, NW t -2.3528, p 0.0186 (supports H1).
Incremental test (exp-002, residual vs vol20/ret5/illiquidity-level): mean RankIC -0.00027,
p 0.975 -> no incremental value (valid negative result, reported in report.md).
Output: float DataFrame, index = dates, columns = instruments, NaN where data gaps.
"""
import numpy as np
import pandas as pd

WINDOW = 20
MIN_OBS = 10


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]
    tradable = data["tradable"]
    member = data["in_csi500"]

    # daily close-to-close return (decimal)
    ret = close.pct_change(fill_method=None)

    # Amihud illiquidity: |ret| per unit of traded amount
    amihud = ret.abs() / amount.replace(0, np.nan)

    # instability = time-series std of log Amihud over trailing window
    x = np.log(amihud)
    inst = x.rolling(WINDOW, min_periods=MIN_OBS).std()

    # eligibility mask: tradable today and CSI500 member today (no imputation)
    mask = (tradable.fillna(0) > 0) & (member.fillna(0) > 0)
    inst = inst.where(mask)

    # enforce exact axes/dtype
    inst = inst.astype(float).reindex(index=close.index, columns=close.columns)
    return inst
