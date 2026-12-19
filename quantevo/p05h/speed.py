"""P05-H optional backend for the B trusted service. Cache lives in one isolated session."""
import hashlib, json, time, zlib, secrets, re
from pathlib import Path
import numpy as np
import pandas as pd
from pandas._libs.algos import rank_1d
from quantevo.p03.judge import IMAGE
from quantevo.p05b.research_service import TrustedResearchServiceB, run_isolated_factor_worker, MIN_CS
from quantevo.p05g.runtime import _init_trusted_service_g
from . import digest, fingerprint, ROOT

HINTS={'KeyError':'check /data/schema.json keys; input maps names to dates x stocks DataFrames',
       'AttributeError':'check API and DataFrame vs ndarray methods',
       'NameError':'define the local variable and import required libraries',
       'TypeError':'check function arguments, numeric dtype and DataFrame vs Series',
       'ValueError':'check shapes, axis alignment, broadcasting and rolling min_periods',
       'IndexError':'check date and security axes',
       'SyntaxError':'check syntax and indentation','MemoryError':'reduce dense intermediate arrays',
       'ModuleNotFoundError':'use numpy and pandas only',
       'ZeroDivisionError':'guard zero denominators',
       'UnboundLocalError':'initialize variables before use'}


def missing_field(code,line):
    """Inspect only submitted source tokens, never exception args from the data container."""
    from quantevo.p05b.research_service import PANEL_FIELDS
    lines=code.decode('utf8',errors='replace').splitlines()
    if type(line)!=int or not 1<=line<=len(lines):return ''
    match=re.search(r"""\b(?:data|d)\s*\[\s*['"]([a-z][a-z_0-9]{0,30})['"]\s*\]""",lines[line-1])
    if not match or match[1] in PANEL_FIELDS:return ''
    return ' (field '+match[1]+' absent from input schema)'


def unpack(rc,raw,err,n,timings,code=b''):
    try:
        info=json.loads(err.splitlines()[-1])
        if type(info)!=dict:info={}
    except (ValueError,IndexError):
        info={}
    if rc:
        special={2:'AxisMismatch: reindex result to input dates and securities',3:'NonFinite: mask infinities',
                 4:'ReturnType: expected DataFrame, not vector or ndarray',137:'Memory or time limit: vectorize rolling operations'}
        kind=str(info.get('kind',''))
        line=info.get('line')
        line=line if type(line)==int and 1<=line<=30000 else 'unknown'
        detail=f'{kind} at factor.py line {line}: {HINTS[kind]}' if kind in HINTS else 'Worker failed: check imports, syntax, timeout and return shape'
        if kind=='KeyError' and code:
            detail=detail.replace(': check',missing_field(code,line)+': check')
        raise ValueError(special.get(rc,detail))
    if timings is not None:
        timings.append({k:round(v,5) for k,v in info.items() if k in ('io','imports','compute','write','peak_mib')
                        and type(v) in (float,int) and 0<=v<5000})
    d=zlib.decompressobj()
    value=d.decompress(raw,n+1)
    if not d.eof or d.unused_data or len(value)!=n:
        raise ValueError('invalid result matrix')
    return value


def ranks(v):
    return rank_1d(np.ascontiguousarray(v,dtype='float64'),ties_method='average')


def ic(factor,fwd,valid):
    f=factor.to_numpy()
    y=fwd.to_numpy()
    mask=valid.to_numpy() & np.isfinite(f) & np.isfinite(y)
    result=np.full(len(f),np.nan)
    for i in np.flatnonzero(mask.sum(axis=1)>=MIN_CS):
        a=ranks(f[i,mask[i]])
        b=ranks(y[i,mask[i]])
        a-=a.mean()
        b-=b.mean()
        scale=np.sqrt((a@a)*(b@b))
        if scale:result[i]=(a@b)/scale
    return pd.Series(result,index=factor.index).dropna()


def ols(target,controls,ind_df,valid_mask):
    y=target.to_numpy(dtype=float)
    cs=[x.to_numpy(dtype=float) for x in controls.values()]
    inds=ind_df.to_numpy() if ind_df is not None else None
    mask=valid_mask.to_numpy() & np.isfinite(y)
    for a in cs:mask &= np.isfinite(a)
    if inds is not None:mask &= np.isfinite(inds)
    out=np.full_like(y,np.nan)
    for i in np.flatnonzero(mask.sum(axis=1)>=max(MIN_CS,len(cs)+15)):
        idx=np.flatnonzero(mask[i])
        z=np.stack([ranks(x[i,idx]) for x in [y,*cs]])
        z=(z-z.mean(1,keepdims=True))/(z.std(1,keepdims=True)+1e-12)
        cols=[np.ones((len(idx),1)),z[1:].T]
        if inds is not None:
            ids=inds[i,idx].astype(np.int64)
            u,counts=np.unique(ids,return_counts=True)
            allowed=u[1:][counts[1:]>=3]
            if len(allowed):cols.append(ids[:,None]==allowed[None,:])
        design=np.column_stack(cols)
        resid=z[0]-design@np.linalg.lstsq(design,z[0],rcond=None)[0]
        if resid.std()>1e-10:out[i,idx]=(resid-resid.mean())/resid.std()
    return pd.DataFrame(out,index=target.index,columns=target.columns)


class Service(TrustedResearchServiceB):
    ic=staticmethod(ic)
    ols=staticmethod(ols)

    def worker(self,*args):
        return run_isolated_factor_worker(*args,compact_worker=True,timings=self.timings,
                                          diagnose_timeout=self.detailed_feedback)

    def control_rank(self,name,df,mask):
        if name not in self.control_ranks:
            self.control_ranks[name]=df.where(mask).rank(axis=1,pct=True)
        return self.control_ranks[name]

    def lookup(self,kind,fn,kw):
        k=fingerprint([self.version,self.panel_sha256,self.panel_kind,kind,kw['run_id'],
            hashlib.sha256(kw['code_bytes']).hexdigest(),{x:v for x,v in kw.items() if x not in ('code_bytes','experiment_id')}])
        if k not in self.results:
            r=fn(**kw)
            if r['status']=='ok':self.results[k]=r
            return r
        old=self.results[k]
        now=time.time()
        payload={a:b for a,b in old.items() if a!='hmac_sha256'}
        payload.update(experiment_id=kw['experiment_id'],reuse=True,reused_from=old['experiment_id'],
            query_index=self._bump_quota(kw['run_id']),issued_at=now,expires_at=now+self.receipt_ttl_s,
            nonce=secrets.token_hex(12))
        return self._sign(payload)

    def evaluate_and_sign(self,**kw):
        return self.lookup('eval',super().evaluate_and_sign,kw)

    def backtest_and_sign(self,**kw):
        return self.lookup('bt',super().backtest_and_sign,kw)


def init(key,root,cfg,state):
    svc=_init_trusted_service_g(key,root,cfg,state)
    svc.__class__=Service
    svc.detailed_feedback=not cfg.get('frozen_feedback_v1',False)
    svc.control_ranks={}
    svc.timings=[]
    svc.results={}
    svc.version=fingerprint([pd.__version__,np.__version__,IMAGE,digest(Path(__file__)),
      digest(Path(__file__).with_name('worker.py')),digest(ROOT/'quantevo/p05b/research_service.py'),
      digest(ROOT/'quantevo/p04d/strategy_bridge.py'),digest(svc.full_npz),digest(svc.cut_npz)])
    return svc
