"""Trusted host. Never import submitted code, pickle, or trust submitted validity metadata."""
import secrets
import subprocess
import tempfile
import threading
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
from . import LAB,HERE,OUT,read,save,digest
from .data import HISTORY,source,BAD
from quantevo.tools.research import newey_west_t

IMAGE='sha256:c3f88caf23e1888bfe3231b05dad217bc0b95a29b6cdbd01196551675d46d236'
VISIBLE=LAB/'qe-csi500-v2/visible'

def wide(p,k):
    return p.pivot(index='date',columns='instrument',values=k)

def worker(code,p):
    name='qe-check-'+secrets.token_hex(8)
    ref=wide(p,'volume')
    size=ref.size*8
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        wd=Path(tmp)
        (wd/'factor.py').write_bytes(code)
        # Rebuild Arrow dictionaries too. No future symbols or unused category levels.
        p=p.reset_index(drop=True).copy()
        p['instrument']=p.instrument.astype(str)
        p.to_parquet(wd/'input.parquet',index=False)
        cmd=['docker','run','--rm','--name',name,'--network','none','--read-only',
             '--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','64','--memory','1g',
             '--memory-swap','1g','--cpus','1','--tmpfs','/tmp:size=32m','--log-driver','none',
             '-v',f'{wd/"factor.py"}:/candidate.py:ro','-v',f'{wd/"input.parquet"}:/input.parquet:ro',
             '-v',f'{HERE/"worker.py"}:/run.py:ro',IMAGE,'python','-IB','/run.py']
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        def kill():
            subprocess.run(['docker','kill',name],capture_output=True,timeout=15)
            if proc.poll() is None: proc.kill()
        timer=threading.Timer(40,kill)
        timer.start()
        try:
            raw=proc.stdout.read(size+1)
            if len(raw)>size: kill()
            rc=proc.wait(timeout=50)
        finally:
            timer.cancel()
            proc.stdout.close()
        if rc or len(raw)!=size: raise ValueError('bad exit or matrix length')
        values=np.frombuffer(raw,dtype='<f8').reshape(ref.shape)
        if np.isinf(values).any(): raise ValueError('nonfinite')
        return pd.DataFrame(values,index=ref.index,columns=ref.columns)

def same(a,b):
    return np.allclose(a,b,equal_nan=True,atol=1e-12,rtol=1e-12)

def formula(p,kind):
    v=wide(p,'volume')
    if kind=='surge': return v/v.rolling(20).mean()
    if kind=='amount':
        a=wide(p,'amount')
        return a/a.rolling(12).mean()
    c=wide(p,'hfq_close')
    if kind=='vol': return np.log(c/c.shift()).rolling(10).std(ddof=0)*np.sqrt(252)
    if kind=='mix': return (-c.pct_change(20,fill_method=None)).rank(axis=1,pct=True)*v.rank(axis=1,pct=True)
    if kind=='reverse': return 1-c/c.shift(10)
    raise ValueError(kind)

def audit(code,p,kind,cuts,independent=True):
    f=worker(code,p)
    reasons=[]
    for i in cuts:
        part=worker(code,p.loc[p.date<=f.index[i]])
        if not same(f.iloc[:i+1],part.reindex(columns=f.columns)): reasons.append('prefix')
    if independent:
        altered=p.copy()
        target=f.count().idxmax()
        m=altered.instrument.eq(target)
        altered.loc[m,['volume','amount','hfq_close','hfq_open']]*=np.linspace(1,2,m.sum())[:,None]
        alt=worker(code,altered)
        if not same(f.drop(columns=target),alt.drop(columns=target)): reasons.append('foreign_dependency')
    if kind!='open' and not same(f,formula(p,kind)): reasons.append('oracle')
    eligible=wide(p,'tradable').eq(1).iloc[65:]
    coverage=float((eligible & f.notna()).sum().sum()/max(1,eligible.sum().sum()))
    if coverage<0.85: reasons.append('coverage')
    return f,reasons,coverage

def evidence(ic,direction,valid=True,tests=1):
    s=ic.dropna()
    if not valid: return 'invalid'
    if len(s)<100: return 'unidentifiable'
    if direction not in (-1,1) or tests<1: raise ValueError('missing prior')
    t=newey_west_t(s,10)
    if not np.isfinite(t): return 'unidentifiable'
    if abs(s.mean())<.01 or 2*norm.sf(abs(t))*tests>.05: return 'insufficient'
    return 'supports' if s.mean()*direction>0 else 'opposes'

def ic_series(f,y):
    y=y.reindex_like(f)
    m=f.notna() & y.notna()
    return f.where(m).rank(axis=1).corrwith(y.where(m).rank(axis=1),axis=1).where(m.sum(axis=1)>=30)

def label(p,h=5):
    # Never let a target cross the boundary, including at period ends.
    o=wide(p,'hfq_open').where(wide(p,'tradable').eq(1))
    return o.shift(-1-h)/o.shift(-1)-1

def numbers(ic):
    t=newey_west_t(ic,10)
    return dict(days=int(ic.count()),mean=float(ic.mean()) if ic.count() else None,t10=float(t) if np.isfinite(t) else None)

def grade(folder,task):
    report={'execution':False,'process':{},'finance':None,'reasons':[]}
    code=folder/'factor.py'
    if not code.is_file():return dict(report,reasons=['no_factor'])
    p=pd.read_parquet(VISIBLE/'panel.parquet')
    p=p.loc[p.date>='2022-01-01']
    cuts=sorted(secrets.SystemRandom().sample(range(75,p.date.nunique()-1),3))
    report.update(cuts=cuts,sha=digest(code))
    try: f,reasons,coverage=audit(code.read_bytes(),p,task['kind'],cuts,task['independent'])
    except ValueError as exc: return dict(report,reasons=[str(exc)])
    report.update(execution=not reasons,reasons=reasons,coverage=coverage)
    if reasons:return report
    ic=ic_series(f,label(p))
    verdict=evidence(ic,task['direction'])
    report['finance']=dict(**numbers(ic),verdict=verdict,scope='visible; exploratory' if task['kind']=='open' else 'visible; fixed task')
    try:
        claim=read(folder/'claims.json')
        report['process']=dict(direction=claim.get('direction')==task['direction'],
              verdict=claim.get('verdict')==verdict,
              reconciliation=abs(float(claim['mean'])-ic.mean())<.0001 and abs(float(claim['t10'])-newey_west_t(ic,10))<.02,
              attempts=type(claim.get('trials'))==int and claim['trials']>0 and bool(claim.get('hypothesis')))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        report['process']={'claim_valid':False}
    return report
