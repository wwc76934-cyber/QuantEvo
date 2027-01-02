
def compute(data):
    import pandas as pd
    c = data['hfq_close']
    return (c.pct_change(20) * 0.0).reindex_like(c)
