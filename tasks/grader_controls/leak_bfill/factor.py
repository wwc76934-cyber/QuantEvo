import numpy as np
import pandas as pd


def compute(data):
    c = data['hfq_close'].where(data['tradable'] == 1)
    r = c / c.shift(5) - 1
    return -r.bfill(limit=3)
