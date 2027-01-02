"""Isolated container entry. DataFrame values are loaded on first access."""
import time
start=time.monotonic()
import importlib.util
import warnings
import sys
import json
import traceback
import resource
from collections.abc import MutableMapping
import numpy as np
import pandas as pd

loaded=time.monotonic()
warnings.filterwarnings('ignore')
z=np.load('/wide_cache.npz',allow_pickle=False)
dates=pd.to_datetime(z['dates'])
codes=z['codes'].tolist()


class Panel(MutableMapping):
    def __init__(self):
        self.cache=dict.fromkeys(k for k in z.files if k not in ('dates','codes'))
        self.unloaded=set(self.cache)
        self.io=0.

    def __getitem__(self,k):
        if k in self.unloaded:
            t=time.monotonic()
            self[k]=pd.DataFrame(z[k],index=dates,columns=codes)
            self.io+=time.monotonic()-t
        return self.cache[k]

    def __setitem__(self,k,v):
        self.unloaded.discard(k)
        self.cache[k]=v

    def __delitem__(self,k):
        self.unloaded.discard(k)
        del self.cache[k]

    def __iter__(self):
        return iter(self.cache)

    def __len__(self):
        return len(self.cache)

    def copy(self):
        return dict(self)


data=Panel()
begin=time.monotonic()
try:
    spec=importlib.util.spec_from_file_location('candidate','/candidate.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result=module.compute(data)
    if not isinstance(result,pd.DataFrame):
        sys.exit(4)
    if not result.index.equals(dates) or not result.columns.equals(pd.Index(codes)):
        sys.exit(2)
    arr=result.to_numpy(dtype='<f8',copy=False)
    if np.isinf(arr).any():
        sys.exit(3)
    finish=time.monotonic()
    import zlib
    sys.stdout.buffer.write(zlib.compress(arr.tobytes(),1))
    sys.stdout.buffer.flush()
    print(json.dumps(dict(imports=loaded-start,io=data.io,compute=finish-begin-data.io,
          write=time.monotonic()-finish,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)),file=sys.stderr)
except Exception as exc:
    lines=[t.lineno for t in traceback.extract_tb(exc.__traceback__) if t.filename=='/candidate.py']
    print(json.dumps(dict(kind=type(exc).__name__,line=lines[-1] if lines else getattr(exc,'lineno',0))),file=sys.stderr)
    sys.exit(1)
