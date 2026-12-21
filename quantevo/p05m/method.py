"""Controlled input changes. Independent of the researcher's formula."""
import json
import numpy as np
from quantevo.p05l.isolation import agrees,execute,panel,probes
from .contract import inspect_fields,validate
from . import fingerprint


def dense():
    d=panel()
    # A stable cohort, plus switches and sparse histories elsewhere.
    d['in_csi500'][:,20:]=1
    d['tradable'][:,20:]=1
    return d


def diagnostics(source,plan,required_inputs):
    d=dense()
    n=plan['lookback']
    floor=plan['min_names']
    x=execute(source,d)
    present=np.isfinite(x)
    checks={'first_row':bool(present[n-1].any() and not present[:n-1].any()),
            'minimum_names':not bool(((present.sum(axis=1)>0)&(present.sum(axis=1)<floor)).any())}
    sparse={k:v.copy() for k,v in d.items()}
    sparse['in_csi500'][-1]=0
    sparse['in_csi500'][-1,-(floor-1):]=1
    checks['below_minimum']=not bool(np.isfinite(execute(source,sparse)[-1]).any())
    if n>1:
        change={k:v.copy() for k,v in d.items()}
        change['in_csi500'][-2,20:25]=0
        y=execute(source,change)
        if plan['history']=='current':
            checks['history_current']=agrees(x[-1],y[-1])
        else:
            checks['history_continuous']=bool(np.isfinite(x[-1,20:25]).any() and not np.isfinite(y[-1,20:25]).any())
    for field in sorted(required_inputs):
        edited=dict(d)
        weights=np.random.default_rng(810).uniform(.75,1.25,d[field].shape)
        edited[field]=d[field]*weights
        y=execute(source,edited)
        both=np.isfinite(x)&np.isfinite(y)
        checks['sensitive_'+field]=bool(both.any() and not agrees(x[both],y[both],1e-12))
    return checks


def check(code,main,raw,question):
    from .contract import required
    error=validate(raw,question)
    if error:return dict(error=error)
    plan=json.loads(raw)
    error=inspect_fields(plan,question,code,bool(main))
    if error:return dict(error=error)
    row=probes(code,main,warmup=plan['lookback']-1,fixture=dense())
    row['design']=fingerprint(plan)
    if row['error']:return row
    try:
        extra=diagnostics(code,plan,set() if main else required(question))
    except ValueError as exc:
        row['error']=str(exc)[:220]
        return row
    row['checks'].update(extra)
    bad=[k for k,v in extra.items() if not v]
    if bad:row['error']='sealed method mismatch on '+', '.join(bad)
    return row
