import numpy as np
import pandas as pd


def compute(data):
    pe = data['pe_ttm']
    return (1 / pe).where(pe > 0)
