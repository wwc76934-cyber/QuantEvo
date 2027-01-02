"""Post-cohort isolation of storage precision. Does not evaluate returns or regrade."""
import secrets
import tempfile
from pathlib import Path
import numpy as np
from . import LAB,OUT,read,digest,activate
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05h.speed import init


def promote(code,fields):
    for field in fields:
        key="d["+repr(field)+"]"
        code=code.replace(key,key+'.astype("float64")')
    return code


def compare(x,y,active):
    a=x.where(active).to_numpy()
    b=y.where(active).to_numpy()
    finite=np.isfinite(a)&np.isfinite(b)
    require(finite.any(),'empty comparison')
    delta=np.abs(a[finite]-b[finite])
    return dict(na_mismatch=int((np.isfinite(a)^np.isfinite(b)).sum()),
        max_abs_diff=float(delta.max()),changed=int((delta>0).sum()),
        agrees=bool(np.allclose(a,b,equal_nan=True,atol=1e-7,rtol=1e-7)))


def check(task,config):
    root=LAB/'runs'/('k-'+task)
    s=read(root/'state.json')
    ref=root/'reference.py'
    plan=read(root/'preregistered.md')
    baseline=read(root/'replication.json')
    require(s['arm']=='O' and s['submitted']['package']==baseline['bound'],'submission drift')
    require(digest(ref)==read(root/'reference.json')['source'],'blind code drift')
    results={}
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        svc=init(secrets.token_bytes(32),Path(tmp),config(),s)
        def compute(src):
            return svc.worker(src.encode(),svc.full_npz,svc.dates,svc.codes)
        with np.load(svc.full_npz) as z:
            types={k:str(z[k].dtype) for k in plan['fields']}
        for i,key in enumerate(['main','challenge']):
            t=next(t for t in s['tools'] if t['role']==key and t['eligible'])
            path=root/'receipts'/(t['experiment']+'.py')
            require(digest(path)==t['code'],'source drift')
            code=path.read_bytes().decode()
            independent=compute(ref.read_bytes().decode()+f'\ndef compute(d):\n    return reference(d)[{i}]\n')
            before=compare(compute(code),independent,svc.active_mask)
            require(all(before[k]==v for k,v in baseline['formula_reference'][key].items()),'baseline mismatch')
            after=compare(compute(promote(code,plan['fields'])),independent,svc.active_mask)
            results[key]=dict(original=before,promoted=after,source=t['code'])
            print(task,key,before,after,flush=True)
            del independent
    publish(OUT/'precision'/(task+'.json'),dict(posthoc=True,graded=False,package=s['submitted']['package'],
        independent=digest(ref),input_types=types,comparisons=results))


def run():
    activate()
    from quantevo.p05k.pilot import config
    for task,row in read(OUT/'summary.json')['cohort'].items():
        root=LAB/'runs'/('k-'+task)
        if task.endswith('-c') and not row['formula'] and (root/'replication.json').exists():
            if read(root/'replication.json').get('formula_reference'):check(task,config)


if __name__=='__main__':run()
