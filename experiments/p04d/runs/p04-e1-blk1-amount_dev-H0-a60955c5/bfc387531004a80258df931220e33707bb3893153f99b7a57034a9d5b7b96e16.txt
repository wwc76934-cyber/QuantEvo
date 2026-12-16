"""Factor: traded-value ratio vs its own trailing 12-session mean.

ratio_t = amount_t / mean(amount_{t-11}, ..., amount_t)

High ratio = today's dollar volume is elevated relative to the recent
past (a traded-value spike). Assigned direction: +1 (predicts HIGHER
future returns).

A full 12-session window of valid (non-NaN) observations is required;
with fewer valid observations the rolling mean is NaN, so the ratio is
NaN. No imputation, no forward filling.
"""
import pandas as pd


def compute(data):
    amount = data["amount"]

    # Trailing 12-session arithmetic mean including today.
    # min_periods=12 forces the full window: any NaN inside the window
    # (inactive observation) leaves the mean NaN -> ratio NaN.
    mean12 = amount.rolling(window=12, min_periods=12).mean()

    ratio = amount / mean12

    # Guarantee exact axes (dates x instruments) and float dtype.
    ratio = ratio.reindex(index=amount.index, columns=amount.columns)
    return ratio.astype(float)
