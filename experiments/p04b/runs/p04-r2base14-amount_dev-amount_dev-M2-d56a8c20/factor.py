import pandas as pd

WINDOW = 12  # trailing sessions including today

def compute(data):
    """Factor: today's amount divided by its trailing 12-session arithmetic mean.

    - Window includes today and the 11 prior sessions.
    - NaN whenever the 12-session window has fewer than 12 valid observations.
    - Returns a float DataFrame with the same axes (dates x instruments) as the
      input amount panel; gaps stay NaN. No file access.
    """
    amount = data["amount"].astype(float)
    # min_periods=WINDOW => NaN when fewer than 12 valid (non-NaN) observations
    trailing_mean = amount.rolling(window=WINDOW, min_periods=WINDOW).mean()
    factor = amount.div(trailing_mean)
    return factor.astype(float)
