import numpy as np
import pandas as pd


def compute(data):
    c = data['hfq_close'].where(data['tradable'] == 1)
    return c.shift(-1) / c - 1
