
def compute(d):
    import pandas as pd
    return d["hfq_close"].pct_change(5)
