
import pandas as pd
def compute(data):
    return data["hfq_close"].pct_change(5)
