"""Read only the controller-projected snapshot. Runs inside the isolated image."""
import importlib.util
import sys
import numpy as np
import pandas as pd

with np.load("/wide_cache.npz",allow_pickle=False) as z:
    dates=pd.to_datetime(z['dates'])
    codes=z['codes'].tolist()
    data={k:pd.DataFrame(z[k],index=dates,columns=codes) for k in z.files if k not in ('dates','codes')}
ref=next(iter(data.values()))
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
