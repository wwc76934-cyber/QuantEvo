"""Experiment 2: Amihud illiquidity on CSI500 panel.

signal(t) = 20d mean of |close-to-close return| / amount, windows end at t.
Higher illiquidity -> hypothesized higher 5-day forward return (liquidity premium).
All inputs strictly backward-looking. No forward data touched.
"""
import pandas as pd


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]
    tradable = data["tradable"]

    ret = close / close.shift(1) - 1.0
    daily_amihud = ret.abs() / amount
    illiq = daily_amihud.rolling(20).mean()  # window t-19..t

    active = tradable.notna() & (tradable != 0)

    sig = illiq.rank(axis=1, pct=True)
    sig = sig.where(active)
    return sig.reindex(index=close.index, columns=close.columns).astype(float)
