"""Turnover-spike factor: amount relative to its trailing 12-session mean.

ratio_t = amount_t / mean(amount_{t-11}, ..., amount_t)

Requires a full 12-session window of valid observations; NaN otherwise.
Assigned direction: +1 (high relative traded value -> higher future returns).
"""

WINDOW = 12


def compute(data):
    amount = data['amount']
    # min_periods=WINDOW => mean (and hence ratio) is NaN unless all 12
    # sessions in the trailing window (including today) are valid.
    mean12 = amount.rolling(window=WINDOW, min_periods=WINDOW).mean()
    ratio = amount / mean12
    return ratio.astype(float)
