import numpy as np
import pandas as pd


def reference(d):
    turn = d["turn"].astype(np.float64)
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]

    active = (in_csi500 == 1) & (tradable == 1)

    turn_finite = np.isfinite(turn)
    turn_valid = turn_finite & turn.notna()

    win = 20

    valid_count = turn_valid.rolling(window=win, min_periods=win).sum()
    sum_turn = turn.where(turn_valid).rolling(window=win, min_periods=win).sum()
    sum_sq = (turn.where(turn_valid) ** 2).rolling(window=win, min_periods=win).sum()

    full_window = (valid_count == win)

    denom = sum_turn.where(full_window)
    numer = sum_sq.where(full_window)

    hhi = numer / denom
    hhi = hhi.where(denom > 0)
    hhi = hhi.where(np.isfinite(hhi))

    common_mask = active & full_window & (denom > 0) & np.isfinite(hhi)

    main = (-hhi).where(common_mask)

    mean_turn = (sum_turn / win).where(common_mask)

    def _zscore_row(row):
        vals = row.values
        mask = np.isfinite(vals)
        n = mask.sum()
        out = np.full(vals.shape, np.nan, dtype=np.float64)
        if n < 2:
            return pd.Series(out, index=row.index)
        v = vals[mask]
        mu = v.mean()
        sd = v.std(ddof=0)
        if not np.isfinite(sd) or sd == 0:
            return pd.Series(out, index=row.index)
        out[mask] = (v - mu) / sd
        return pd.Series(out, index=row.index)

    z = mean_turn.apply(_zscore_row, axis=1)
    challenge = (-z).where(common_mask)

    main = main.astype(np.float64)
    challenge = challenge.astype(np.float64)

    return main, challenge
