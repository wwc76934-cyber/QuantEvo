import numpy as np
import pandas as pd


def compute(data):
    c = data['hfq_close'].where(data['tradable'] == 1)
    return c.shift(5) / c.shift(60) - 1
