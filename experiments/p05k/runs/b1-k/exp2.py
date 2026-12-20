import numpy as np
import pandas as pd


def compute(d):
    """Overnight gap signal: z-scored gap(t) = open(t)/close(t-1)-1, as-of t.

    Returns one aligned float64 dates x securities DataFrame. NaN preserved.
    """
    open_ = d["hfq_open"].astype("float64")
    close = d["hfq_close"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    # common mask: current active CSI500 cross-section, tradable
    mask = (in500 == 1.0) & (trad == 1.0)

    # overnight gap realised at the open of t, using close of t-1
    prev_close = close.shift(1)
    gap = open_ / prev_close - 1.0
    gap = gap.where(mask & np.isfinite(gap) & (prev_close > 0) & (open_ > 0))

    # cross-sectional winsorise 1/99 then z-score (ddof=0), per date
    def _z(row):
        v = row.dropna()
        if len(v) < 30:
            return pd.Series(np.nan, index=row.index)
        lo, hi = np.percentile(v.values, [1.0, 99.0])
        w = v.clip(lo, hi)
        sd = w.std(ddof=0)
        if not np.isfinite(sd) or sd <= 0:
            return pd.Series(np.nan, index=row.index)
        z = (w - w.mean()) / sd
        return z.reindex(row.index)

    sig = gap.apply(_z, axis=1)
    sig = sig.astype("float64")
    sig.index = d["hfq_open"].index
    sig.columns = d["hfq_open"].columns
    return sig

_k_primary = compute
import numpy as np
import pandas as pd


def challenge(d, primary):
    """Matched sign-flip falsification control: negated primary signal.

    Same dates, same mask, same forward return, same standardisation as the
    frozen main. If the positive-gap under-reaction story is real, the negated
    signal must show negative IC; a positive challenge IC with NW t >= 2 is
    adverse evidence against the primary sign.
    """
    out = (-primary).astype("float64")
    out.index = primary.index
    out.columns = primary.columns
    return out

def compute(d):
    return challenge(d, _k_primary(d))
