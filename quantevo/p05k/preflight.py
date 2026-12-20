"""Tiny deterministic, non-market panel. Never import a candidate on the host."""
import ast,re,tempfile
from pathlib import Path
import pandas as pd
import numpy as np
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence
from quantevo.p05b.research_service import PANEL_FIELDS,run_isolated_factor_worker
from . import LAB


def static(code):
    try:
        tree=ast.parse(code)
    except SyntaxError as exc:return f'SyntaxError line {exc.lineno}'
    if inspect_factor_ast_evidence(code)['lookahead_smells']:return 'causal violation in formula'
    for n in ast.walk(tree):
        line=getattr(n,'lineno',0)
        if isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id in ('d','data'):
            if isinstance(n.slice,ast.Constant) and n.slice.value not in PANEL_FIELDS:
                return f'KeyError schema line {line}'
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute):
            if n.func.attr in ('bfill','backfill') or any(k.arg=='center' and getattr(k.value,'value',False) for k in n.keywords):
                return f'causal violation line {line}'
        if isinstance(n,ast.Assign) and any(getattr(t,'id',None)=='STRATEGY' for t in n.targets):
            try:strategy=ast.literal_eval(n.value)
            except (TypeError,ValueError):return 'invalid STRATEGY literal'
            if strategy!={'top_k':50,'frequency':'biweekly'}:return 'invalid STRATEGY for fixed benchmark'
    return ''


def sample(path):
    rng=np.random.default_rng(4901)
    dates=pd.bdate_range('2014-01-01',periods=320)
    codes=[f'S{i}' for i in range(90)]
    shape=(len(dates),len(codes))
    fields={f:rng.lognormal(1,.35,shape) for f in PANEL_FIELDS}
    c=10*np.exp(rng.normal(0,.02,shape).cumsum(0))
    o=c*rng.uniform(.975,1.025,shape)
    fields.update(hfq_close=c,hfq_open=o,hfq_low=np.minimum(c,o)*rng.uniform(.96,1,shape),
        hfq_high=np.maximum(c,o)*rng.uniform(1,1.04,shape),industry_id=rng.integers(1,8,shape),
        in_csi500=(rng.random(shape)>.06).astype(float),tradable=np.ones(shape))
    for f in ('hfq_open','hfq_low','hfq_high','hfq_close','volume','amount','turn'):
        fields[f][240:248,:4]=np.nan
        fields[f][301,5]=np.nan
    fields['amount'][205,6]=0.
    fields['tradable'][240:248,:4]=0
    fields['tradable'][301,5]=0
    np.savez(path,dates=dates.values,codes=codes,**fields)
    return dates,codes,(fields['tradable']*fields['in_csi500']).astype(bool)


def probe(code,main=None):
    row=dict(warnings=[])
    error=static(code)
    if error:return dict(row,error=error)
    if re.search(r'\.where\([^()\n]+,\s*(?:0|False)\b|\.fillna\(0',code):
        row['warnings'].append('missing values may become zeros; verify counts and min_periods')
    LAB.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        path=Path(td)/'probe.npz'
        dates,codes,active=sample(path)
        def compute(text):
            return run_isolated_factor_worker(text.encode(),path,dates,codes,timeout_s=15,compact_worker=True,diagnose_timeout=True)
        try:
            y=compute(code)
            x=compute(main) if main else None
        except ValueError as exc:
            return dict(row,error=str(exc)[:210])
    good=np.isfinite(y.to_numpy()) & active
    counts=good.sum(axis=1)
    row.update(max_names=int(counts.max()),first_valid=int(np.argmax(counts>0)),sparse_days=int(((counts<30)&(counts>0)).sum()))
    if counts.max()<30:row['warnings'].append('insufficient synthetic history or cross section')
    if np.nanmax(np.abs(y.to_numpy()),initial=0)>1e8:row['warnings'].append('check near-zero denominators and scale')
    if x is not None and np.any(good!=(np.isfinite(x.to_numpy())&active)):
        row['error']='synthetic valid sample differs from primary'
    return row
