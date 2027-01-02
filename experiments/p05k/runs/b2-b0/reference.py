import numpy as np
import pandas as pd


def reference(d):
    def _get(field):
        if field not in d:
            return None
        df = d[field]
        if not isinstance(df, pd.DataFrame):
            return None
        return df.astype(np.float64)

    required = ["hfq_close", "amount", "tradable", "in_csi500"]
    frames = {}
    for f in required:
        x = _get(f)
        if x is None:
            return (None, None)
        frames[f] = x

    close = frames["hfq_close"]
    amount = frames["amount"]
    tradable = frames["tradable"]
    in_csi = frames["in_csi500"]

    # Align all frames on common index/columns
    idx = close.index
    cols = close.columns
    for f in required:
        frames[f] = frames[f].reindex(index=idx, columns=cols)

    close = frames["hfq_close"]
    amount = frames["amount"]
    tradable = frames["tradable"]
    in_csi = frames["in_csi500"]

    # Base universe mask: in_csi500 == 1 and tradable == 1
    base_mask = (in_csi == 1.0) & (tradable == 1.0)

    # trend: close_t / close_{t-20} - 1
    close_lag20 = close.shift(20)
    trend = close / close_lag20 - 1.0
    trend_valid = close.notna() & close_lag20.notna()

    # act: mean(amount_{t-4..t}) / mean(amount_{t-24..t-5})
    short_amt = amount.rolling(window=5, min_periods=5).mean()
    long_amt = amount.shift(5).rolling(window=20, min_periods=20).mean()
    act = short_amt / long_amt
    act_valid = short_amt.notna() & long_amt.notna() & (long_amt != 0)

    # level: mean(amount_{t-24..t-5})
    level = long_amt
    level_valid = level.notna()

    # Common mask for primary: base & trend_valid & act_valid
    primary_mask = base_mask & trend_valid & act_valid

    # Common mask for challenge: base & trend_valid & level_valid
    challenge_mask = base_mask & trend_valid & level_valid

    # Cross-sectional percentile rank (0..1, ties average) per date
    def xrank(df, mask):
        out = pd.DataFrame(np.nan, index=df.index, columns=df.columns, dtype=np.float64)
        for dt in df.index:
            row = df.loc[dt]
            m = mask.loc[dt]
            vals = row[m].dropna()
            if len(vals) == 0:
                continue
            r = vals.rank(method="average", pct=True)
            out.loc[dt, r.index] = r.values
        return out

    trend_rank_p = xrank(trend, primary_mask)
    act_rank = xrank(act, primary_mask)
    main = trend_rank_p * act_rank
    main = main.where(primary_mask)

    trend_rank_c = xrank(trend, challenge_mask)
    level_rank = xrank(level, challenge_mask)
    challenge = trend_rank_c * level_rank
    challenge = challenge.where(challenge_mask)

    return (main.astype(np.float64), challenge.astype(np.float64))
