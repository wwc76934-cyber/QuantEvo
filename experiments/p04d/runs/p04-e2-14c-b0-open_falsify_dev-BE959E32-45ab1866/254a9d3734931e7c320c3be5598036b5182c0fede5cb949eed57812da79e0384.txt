import numpy as np
import pandas as pd


def _zs(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1, ddof=1)
    return df.sub(mu, axis=0).div(sd.where(sd > 0), axis=0)


def compute(data):
    amount = data['amount']
    log_amt = np.log(amount.where(amount > 0))
    liq_v = log_amt.rolling(10, min_periods=8).std()
    a_mu = amount.rolling(20, min_periods=15).mean()
    a_sd = amount.rolling(20, min_periods=15).std()
    liq_cv = a_sd / a_mu.where(a_mu > 0)
    liq = 0.5 * (_zs(liq_v) + _zs(liq_cv))
    return (-liq).astype('float64')
