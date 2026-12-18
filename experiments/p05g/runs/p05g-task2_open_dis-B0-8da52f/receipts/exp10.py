
def compute(data):
    import pandas as pd, numpy as np
    c = data['hfq_close']
    r = c.pct_change(20)
    out = r.where(np.isfinite(r), np.nan)
    return out.reindex_like(c)
