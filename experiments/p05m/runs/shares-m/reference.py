import numpy as np
import pandas as pd


def reference(d):
    volume = d["volume"].astype(np.float64)
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]

    active = (in_csi500 == 1) & (tradable == 1)

    log_volume = np.log(volume.where(volume > 0))

    log_change = log_volume - log_volume.shift(1)

    primary = -log_change.rolling(window=60, min_periods=60).std(ddof=1)

    challenge = -log_volume.rolling(window=60, min_periods=60).std(ddof=1)

    volume_window_finite = (
        volume.where(volume > 0)
        .rolling(window=61, min_periods=61)
        .apply(lambda x: np.isfinite(x).all(), raw=True)
        .astype(bool)
    )

    valid = (
        active
        & volume_window_finite
        & np.isfinite(primary)
        & np.isfinite(challenge)
    )

    primary = primary.where(valid)
    challenge = challenge.where(valid)

    counts = valid.sum(axis=1)
    enough = counts >= 40

    primary = primary.where(enough, axis=0)
    challenge = challenge.where(enough, axis=0)

    return primary.astype(np.float64), challenge.astype(np.float64)
