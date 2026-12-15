import pandas as pd
import numpy as np
from quantevo.tools import research as qe

# Check data availability
print("Data manifest:")
print(qe.manifest())

# Get universe
univ = qe.universe()
print(f"\nUniverse shape: {univ.shape}")
print(f"Date range: {univ.index.min()} to {univ.index.max()}")

# Check some basic fields
close = qe.wide("hfq_close")
volume = qe.wide("volume")
turn = qe.wide("turn")
print(f"\nClose shape: {close.shape}")
print(f"Volume shape: {volume.shape}")
print(f"Turn shape: {turn.shape}")

# Get forward returns
fwd_5d = qe.forward_return(horizon=5)
print(f"\nForward 5-day returns shape: {fwd_5d.shape}")
print(f"Forward returns NaN ratio: {fwd_5d.isna().mean().mean():.2%}")

# Check coverage within universe
univ_mask = univ.astype(bool)
print(f"\nAverage stocks in universe per day: {univ_mask.sum(axis=1).mean():.0f}")