import numpy as np
import pandas as pd


def compute(data):
    c = data['hfq_close'].where(data['tradable'] == 1)
    return c.rolling(5, center=True, min_periods=5).mean() / c - 1
