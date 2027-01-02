import numpy as np
import pandas as pd


def _mask(d: pd.DataFrame) -> pd.DataFrame:
    """Valid active universe mask: CSI500 member and tradable."""
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def downside_semivol(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Trailing 60d std of strictly negative daily returns (downside semi-volatility).

    Strictly causal: uses only past close-to-close returns via rolling window.
    Returns the raw downside semivol (NOT negated).
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)
    neg_ret = ret.where(ret < 0.0)
    dsv = neg_ret.rolling(60, min_periods=20).std(ddof=1)
    return dsv


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v1 RAW factor: NEGATIVE 60d downside semi-volatility.

    Lower downside risk => higher factor value => predicted higher 5-day return
    (direction +1). No neutralization.
    """
    dsv = downside_semivol(d)
    raw = -dsv
    valid = _mask(d)
    return raw.where(valid)
