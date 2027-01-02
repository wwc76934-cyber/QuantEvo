"""Test the submission factor."""
from quantevo.tools import research as qe
import pandas as pd
import sys
sys.path.insert(0, '/workspace/submission')
from factor import compute

# Get data
data = {
    "volume": qe.wide("volume"),
    "in_csi500": qe.wide("in_csi500")
}

# Compute factor
factor = compute(data)
print(f"Factor shape: {factor.shape}")
print(f"Factor dates: {factor.index[0]} to {factor.index[-1]}")
print(f"Factor sample:\n{factor.iloc[-5:, :5]}")

# Evaluate
result = qe.evaluate(factor, horizon=5)
print(f"\nEvaluation results:")
print(f"RankIC mean: {result['rank_ic']['mean']:.6f}")
print(f"RankIC t (NW): {result['rank_ic_t_nw']:.6f}")
print(f"Long-short mean: {result['long_short_mean']:.6f}")