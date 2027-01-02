import numpy as np

def compute(d):
    active=(d["in_csi500"]==1)&(d["tradable"]==1)
    op=d["hfq_open"]
    close=d["hfq_close"]
    overnight=np.log(op/close.shift(1))
    intraday=np.log(close/op)
    pressure=(intraday-overnight).where(active & active.shift(1,fill_value=False))
    score=pressure.rolling(20,min_periods=16).mean()
    return score.where(active)
