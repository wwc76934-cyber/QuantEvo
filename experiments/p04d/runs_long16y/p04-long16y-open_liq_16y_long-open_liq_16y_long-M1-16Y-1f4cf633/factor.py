import numpy as np
import pandas as pd


def compute(data):
    amount = data["amount"].astype("float64")
    log_amt = np.log(amount.where(amount > 0))
    vol10 = log_amt.diff().rolling(10, min_periods=6).std()
    m = vol10.mean(axis=1)
    s = vol10.std(axis=1, ddof=0)
    return vol10.sub(m, axis=0).div(s.where(s > 0), axis=0)
