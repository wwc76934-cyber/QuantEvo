"""Untrusted side. stdout is an untrusted raw score matrix, never an assessment."""
import contextlib
import importlib.util
import sys
import numpy as np
import pandas as pd

with contextlib.redirect_stdout(sys.stderr):
    rows=pd.read_parquet('/input.parquet').set_index(['date','instrument'])
    data={k:rows[k].unstack('instrument') for k in rows}
    spec=importlib.util.spec_from_file_location('candidate','/candidate.py')
    candidate=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    f=candidate.compute(data)
    ref=data['volume']
    if not isinstance(f,pd.DataFrame) or not ref.index.equals(f.index) or not ref.columns.equals(f.columns):
        raise ValueError("axes differ")
    raw=f.to_numpy(dtype='<f8').tobytes()
sys.stdout.buffer.write(raw)
