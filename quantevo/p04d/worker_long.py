"""Fast isolated Docker worker for P04-d 17-year (2009-2025) multi-dimensional panel.

Runs strictly inside `--network none --read-only` sandbox container (zero host exec).
Loads pre-pivoted float32 matrices from `/wide_cache.npz` (read-only) and slices strictly
to `QE_PREFIX_ROWS` so both full evaluations and prefix-causality probes finish in ~1-2s.
"""
import importlib.util
import os
import sys

import numpy as np
import pandas as pd

z = np.load("/wide_cache.npz", allow_pickle=False)
n_rows = int(os.environ.get("QE_PREFIX_ROWS", "0"))
dates = pd.to_datetime(z["dates"])
codes = [str(c) for c in z["codes"].tolist()]
if n_rows > 0:
    dates = dates[:n_rows]

data = {}
for k in z.files:
    if k in ("dates", "codes"):
        continue
    arr = z[k][:n_rows] if n_rows > 0 else z[k]
    # Use float64 only for float_mv (large values), float32 for rest -> fast & <600MB RAM
    dt = np.float64 if k == "float_mv" else np.float32
    data[k] = pd.DataFrame(arr.astype(dt, copy=False), index=dates, columns=codes)

ref = data["hfq_close"]
spec = importlib.util.spec_from_file_location("candidate", "/candidate.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
out = mod.compute(data)
if not isinstance(out, pd.DataFrame) or not out.index.equals(ref.index) or not out.columns.equals(ref.columns):
    sys.exit(2)
arr = out.to_numpy(dtype="<f8", copy=False)
if np.isinf(arr).any():
    sys.exit(3)
sys.stdout.buffer.write(arr.tobytes())
