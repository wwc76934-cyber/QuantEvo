"""Project actual data before the container is created. No global calendar or symbol dictionary."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from . import LAB


def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def physical(panel, fields, *, snapshot, perturbation, root=None):
    from quantevo.p04d.runner_d import _LONG_WIDE_COLS
    fields=tuple(sorted(fields))
    if not fields or not set(fields)<=set(_LONG_WIDE_COLS) or len(set(fields))!=len(fields):
        raise ValueError('field scope')
    if panel.empty or panel[['date','instrument']].isna().any().any():
        raise ValueError('missing axes')
    frame=panel[['date','instrument',*fields]].copy()
    frame['date']=pd.to_datetime(frame.date).astype('datetime64[ns]')
    frame['instrument']=frame.instrument.astype(str)
    if frame.duplicated(['date','instrument']).any():
        raise ValueError('duplicate cell')
    dates=pd.DatetimeIndex(frame.date.unique()).sort_values()
    codes=sorted(frame.instrument.unique().tolist())
    if any(not c or len(c)>128 for c in codes):
        raise ValueError('instrument')
    worker=Path(__file__).parents[1]/'p04d/worker_long.py'
    meta=dict(snapshot=snapshot,perturbation=perturbation,fields=fields,start=str(dates.min()),end=str(dates.max()),
              transform=sha(__file__),reader=sha(worker),pandas=pd.__version__,numpy=np.__version__)
    h=hashlib.sha256(json.dumps(meta,sort_keys=True).encode())
    i=dates.get_indexer(frame.date)
    j=pd.Index(codes).get_indexer(frame.instrument)
    for a in (dates.asi8,np.asarray(codes,dtype='U'),i,j):
        h.update(a.tobytes())
    for col in fields:
        h.update(str(frame[col].dtype).encode())
        h.update(frame[col].to_numpy(dtype='<f8',na_value=np.nan).tobytes())
    key=h.hexdigest()
    dest=root or LAB/'physical'
    dest.mkdir(exist_ok=True,parents=True)
    path=dest/(key+'.npz')
    manifest=path.with_suffix('.json')
    if manifest.exists():
        m=json.loads(manifest.read_text('utf8'))
        if m['key']!=key or path.is_symlink() or sha(path)!=m['sha256']:
            raise ValueError('corrupt cache')
        return path,dates,codes
    # Write matrices sequentially, without constructing all dense columns at once.
    import zipfile
    with tempfile.NamedTemporaryFile(dir=dest,delete=False) as f:
        with zipfile.ZipFile(f,'w') as z:
            for col in ('dates','codes',*fields):
                if col=='dates':
                    a=dates.asi8
                elif col=='codes':
                    a=np.asarray(codes,dtype='U')
                else:
                    a=np.full((len(dates),len(codes)),np.nan,dtype='<f8' if col=='float_mv' else '<f4')
                    a[i,j]=frame[col].to_numpy(dtype=a.dtype,na_value=np.nan)
                with z.open(col+'.npy','w',force_zip64=True) as fp:
                    np.lib.format.write_array(fp,a,allow_pickle=False)
    os.replace(f.name,path)
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=dest,delete=False) as m:
        json.dump(dict(meta,key=key,sha256=sha(path),shape=[len(dates),len(codes)]),m)
    os.replace(m.name,manifest)
    return path,dates,codes
