import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Standalone value leg: book-to-price BP = 1/pb_mrq (direction +1).

    Causal: same-date cross-sectional transform only. Negative/zero book
    values are guarded (pb<=0 -> NaN) to avoid sign explosions near zero.
    Masked to the active CSI500 tradable universe.
    """
    pb = d["pb_mrq"]
    bp = 1.0 / pb.where(pb > 0)
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    bp = bp.where(uni)
    # Cross-sectional rank per date (same-date info only, no lookahead).
    bp = bp.rank(axis=1)
    return bp.where(uni)
