import numpy as np
import pandas as pd


def compute(data):
    """Turnover shock: amount / trailing 12-session arithmetic mean of amount (incl. today).

    Requires a full 12-session window of valid observations; NaN otherwise.
    """
    amount = data["amount"]

    def _roll(col):
        x = col.to_numpy(dtype=float)
        out = np.full(x.shape, np.nan)
        # count of valid observations in trailing window (incl. today)
        valid = ~np.isnan(x)
        for t in range(x.shape[0]):
            if t < 11:
                continue
            w = x[t - 11 : t + 1]
            if np.isfinite(w).sum() == 12:
                m = w.mean()
                if np.isfinite(m) and m != 0:
                    out[t] = x[t] / m
        return out

    vals = np.column_stack([_roll(amount.iloc[:, j]) for j in range(amount.shape[1])])
    return pd.DataFrame(vals, index=amount.index, columns=amount.columns)
