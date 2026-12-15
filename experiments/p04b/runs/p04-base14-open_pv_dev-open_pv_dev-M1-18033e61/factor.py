"""Volume-confirmed capitulation-rebound factor (CSI500 daily panel).

signal_t = (-ret5_t) * vr_t
  ret5_t = hfq_close_t / hfq_close_{t-5} - 1     (trailing 5-day return)
  vr_t   = volume_t / mean(volume_{t-5..t-1})    (volume vs prior-week baseline, clipped [0, 10])

Economic story: a sharp weekly decline ending in an abnormal one-day volume surge is a
selling climax (capitulation); the marginal seller is exhausted, so 5-day forward
returns are expected to be HIGHER (assigned direction +1).

Look-ahead safety: all inputs are known at the close of day t; the evaluation's forward
window (open_{t+1} -> open_{t+6}) does not overlap them. NaN inputs propagate (no
imputation). No file access inside compute().
"""

import pandas as pd


def compute(data):
    close = data["hfq_close"]
    vol = data["volume"]
    tradable = data["tradable"]
    member = data["in_csi500"]

    # trailing 5-day return (needs close_t and close_{t-5})
    ret5 = close / close.shift(5) - 1.0

    # today's volume relative to the prior 5-day average (t-5 .. t-1)
    vol_base = vol.shift(1).rolling(window=5, min_periods=5).mean()
    vr = (vol / vol_base).clip(lower=0.0, upper=10.0)

    signal = (-ret5) * vr

    # member/tradable guard (panel is pre-filtered; NaN comparisons -> False -> NaN)
    mask = (member > 0) & (tradable > 0)
    signal = signal.where(mask)

    return signal.astype(float)
