
import pandas as pd, numpy as np
def compute(data):
    return data["hfq_close"].pct_change(5)
