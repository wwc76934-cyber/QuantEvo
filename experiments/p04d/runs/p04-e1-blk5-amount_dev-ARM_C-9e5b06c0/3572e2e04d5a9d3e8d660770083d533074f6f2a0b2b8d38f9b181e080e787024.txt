"""Factor: traded-value ratio = amount / trailing 12-session arithmetic mean of amount (incl. today).

Signal intuition: a stock whose dollar volume today is high relative to its own
recent norm has unusually high traded value. Hypothesis (direction +1): high
traded value predicts HIGHER future returns.

Window rule: require a FULL 12-session window. rolling(12, min_periods=12)
yields NaN whenever fewer than 12 valid (non-NaN) amount observations fall in
the trailing 12-session window including today. No imputation, no filling.
"""

import numpy as np
import pandas as pd

WINDOW = 12


def compute(data):
    amount = data["amount"].astype(float)

    # Trailing 12-session arithmetic mean including today.
    # min_periods=WINDOW enforces a full window: NaN when < 12 valid obs.
    mean12 = amount.rolling(WINDOW, min_periods=WINDOW).mean()

    factor = amount / mean12

    # Guard against degenerate divisions (e.g. zero-mean windows).
    factor = factor.replace([np.inf, -np.inf], np.nan)

    return factor.astype(float)
