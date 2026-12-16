import pandas as pd


def compute(data):
    """Final submission: classic 5-day short-term reversal (Trial 1, H1).

    signal_t = -(close_t / close_{t-5} - 1)
    Past losers receive a higher signal; under the reversal hypothesis and the
    assigned direction (+1) higher signal should predict higher 5-day forward
    returns (open_{t+6}/open_{t+1} - 1).

    Submitted as the pre-registered core hypothesis after regime-conditional
    refinements (Trials 2-4) failed to add significant incremental value.
    Result: mean RankIC 0.0109, Newey-West t(10) 0.90, p 0.37 over 473 days
    -> insufficient evidence for directional predictability.
    """
    close = data["hfq_close"]
    ret5 = close / close.shift(5) - 1.0
    sig = -ret5

    tradable = data.get("tradable")
    if tradable is not None:
        sig = sig.where(tradable.fillna(0) > 0)

    sig = sig.astype(float)
    assert list(sig.index) == list(close.index)
    assert list(sig.columns) == list(close.columns)
    return sig
