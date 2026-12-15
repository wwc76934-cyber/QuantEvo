import numpy as np
import pandas as pd


def compute(data):
    t = data['turn'].where(data['tradable'] == 1)
    return -t.rolling(20, min_periods=15).mean()
