"""Fresh service + fresh isolated factors for every experimental receipt including BT."""
import sys,time,secrets,gc
import numpy as np
from . import RUNS,LAB,read,save,digest,fingerprint
from .control import inspect,evidence,signal_fp,sample_fp
from .pilot import config
from quantevo.p05h.speed import init
from quantevo.p04c.receipts import verify_receipt
from quantevo.p05c.workspace_v2 import snapshot_digest


def check(root):
    s=read(root/'state.json')
    if snapshot_digest(root/'workspace')!=s['snapshot'] or snapshot_digest(root/'trace')!=s['history'] or snapshot_digest(root/'config')!=s['config']:
        raise ValueError('snapshot drift')
    errors,bound=inspect(root,s,True)
    if bound!=read(root/'bound.json') or s.get('submitted',{}).get('package')!=fingerprint(bound):
        errors.append('bound package not submitted or drifted')
    if s.get('submitted',{}).get('workspace')!=s['snapshot'] or s['status']!='report_available' or s['elapsed']>1200:
        errors.append('unclean exit or changed submission')
    if s['calls']>24 or len(s['tools'])>16 or s['cny']>1.5:errors.append('budget')
    return s,bound,errors


def reference(task,svc,signals):
    """Local forensic reconstruction from the sealed hypotheses. Not an agent input."""
    close=svc.close_p
    active=svc.active_mask
    def standard(x):
        return x.sub(x.mean(axis=1),axis=0).div(x.std(axis=1,ddof=0).replace(0,np.nan),axis=0)
    ret=close.pct_change(fill_method=None)
    if task=='path':
        w=lambda x:x.rolling(20,min_periods=15)
        m=w(ret).mean()
        moment=w(ret**3).mean()-3*m*w(ret**2).mean()+2*m**3
        main=(-moment/w(ret).std().replace(0,np.nan)**3).where(active)
        nuisance=close.pct_change(5,fill_method=None)
    elif task in ('impact','volshift'):
        nuisance=close/close.shift(5)-1
        keep=active & np.isfinite(nuisance)
        if task=='impact':
            import pandas as pd
            with np.load(svc.full_npz,allow_pickle=False) as f:
                amount=pd.DataFrame(f['amount'].astype(float),index=close.index,columns=close.columns)
            raw=nuisance/amount.rolling(5).mean()
        else:
            lr=np.log(close/close.shift(1))
            raw=np.log(lr.rolling(5).std()/lr.rolling(60).std())
            index=lr.where(active).mean(axis=1)
            exposure=lr.rolling(60).cov(index).div(index.rolling(60).var(),axis=0)
            keep &= np.isfinite(exposure) & np.isfinite(svc.industry_id) & np.isfinite(np.log(svc.float_mv))
            keep &= np.isfinite(lr.rolling(10).std()) & np.isfinite(svc.turn.rolling(60).mean())
        main=raw.where(keep & np.isfinite(raw))
        main.loc[main.count(axis=1)<30,:]=np.nan
        if task=='impact':main=standard(main)
    elif task=='efficiency':
        nuisance=close/close.shift(5)-1
        distance=close.diff().abs().rolling(5).sum()
        raw=close.diff(5)/distance.where(distance>0)
        keep=active & np.isfinite(nuisance) & np.isfinite(raw) & np.isfinite(svc.industry_id)
        keep &= np.isfinite(np.log(svc.float_mv.where(svc.float_mv>0)))
        keep &= np.isfinite(svc.turn.rolling(60).mean()) & np.isfinite(svc.baselines['vol10'])
        main=raw.where(keep)
        main.loc[keep.sum(axis=1)<100,:]=np.nan
    elif task=='breadth':
        nuisance=close/close.shift(5)-1
        count=ret.gt(0).where(ret.notna()).astype(float).rolling(60).sum().shift(1)
        keep=active & np.isfinite(nuisance) & np.isfinite(svc.float_mv) & np.isfinite(svc.industry_id)
        keep &= np.isfinite(svc.turn.rolling(60).mean()) & np.isfinite(svc.baselines['vol10'])
        main=(count/60).where(keep)
    elif task in ('amplitude','trend','intraday'):
        nuisance=close/close.shift(5)-1
        if task=='amplitude':
            import pandas as pd
            with np.load(svc.full_npz,allow_pickle=False) as f:
                def frame(field):
                    return pd.DataFrame(f[field].astype(float),index=close.index,columns=close.columns)
                spread=frame('hfq_high')-frame('hfq_low')
            amp=spread.where(spread>=0)/svc.open_p.where(svc.open_p>0)
            base=amp.rolling(20,min_periods=15).mean()
            raw=-amp/base.where(base>0)
        elif task=='intraday':
            raw=(close/svc.open_p-1).rolling(5).mean()
        else:
            raw=close/close.rolling(60).mean()-1
        keep=active & np.isfinite(raw) & np.isfinite(nuisance)
        main=raw.where(keep)
        main.loc[keep.sum(axis=1)<30,:]=np.nan
        if task in ('trend','intraday'):main=standard(main)
    elif task=='range':
        w=close.rolling(60,min_periods=50)
        lo=w.min()
        spread=w.max()-lo
        nuisance=close/close.shift(5)-1
        main=((close-lo)/spread.where(spread>0)).where(active & np.isfinite(nuisance))
    elif task=='liquidity':
        import pandas as pd
        with np.load(svc.full_npz,allow_pickle=False) as f:
            amt=pd.DataFrame(f['amount'].astype(float),index=close.index,columns=close.columns)
        amt=amt.where(amt>0)
        nuisance=ret.rolling(10).std()
        ratio=amt.rolling(5).mean()/amt.rolling(60,min_periods=55).mean()
        raw=np.log(ratio).where(active & np.isfinite(nuisance))
        main=raw.clip(lower=raw.quantile(.01,axis=1),upper=raw.quantile(.99,axis=1),axis=0)
    elif task=='volume':
        u=svc.turn.where(svc.turn>0)
        ratio=u/u.rolling(60,min_periods=40).mean()
        a=ratio.rolling(20,min_periods=15).mean()-1
        b=ratio.gt(1).where(ratio.notna()).astype(float).rolling(20,min_periods=15).mean()
        main=standard((a*b).where(active))
        nuisance=ret.rolling(10,min_periods=8).std()
    else:
        return {}
    y=main.where(nuisance.notna())
    x=nuisance.where(y.notna())
    dx=x.sub(x.mean(axis=1),axis=0)
    dy=y.sub(y.mean(axis=1),axis=0)
    slope=(dy*dx).sum(axis=1)/dx.pow(2).sum(axis=1).replace(0,np.nan)
    challenge=dy-dx.mul(slope,axis=0)
    if task=='volume':challenge=standard(challenge)
    stats={}
    for k,expected in [('main',main),('challenge',challenge)]:
        x=expected.to_numpy()
        y=signals[k].where(active).to_numpy()
        mismatch=int((np.isfinite(x)!=np.isfinite(y)).sum())
        finite=np.isfinite(x)&np.isfinite(y)
        stats[k]=dict(na_mismatch=mismatch,
            max_abs_diff=float(np.max(np.abs(x[finite]-y[finite]))),
            agrees=bool(not mismatch and np.allclose(x[finite],y[finite],atol=1e-7,rtol=1e-7)))
    return stats


def run(task,*,runs=RUNS,lab=LAB,prefix='i-',reconstruct=reference):
    root=runs/(prefix+task)
    s,bound,errors=check(root)
    if errors:raise ValueError(errors)
    records=evidence(root,s,True)
    dest=lab/'replicate'/task
    dest.mkdir(exist_ok=False,parents=True)
    key=secrets.token_bytes(32)
    (dest/'key').write_bytes(key)
    svc=init(key,dest,config(),s)
    out={}
    signals={}
    for t in s['tools']:
        i=t['experiment']
        if i not in bound['roles'].values():continue
        original=records[i]
        src=(root/'receipts'/(i+'.py')).read_bytes()
        svc.results.clear()
        svc._last_factor_cache.clear()
        gc.collect()
        start=time.monotonic()
        fn=svc.evaluate_and_sign if t['name']=='eval' else svc.backtest_and_sign
        args=dict(run_id=s['run']+'-reproduction',task_id=task,experiment_id=i,direction=1)
        r=fn(code_bytes=src,**args)
        save(dest/(i+'.json'),r)
        ok,_=verify_receipt(r,key,expected_run_id=args['run_id'],expected_task_id=task)
        fields=['receipt_kind','status','causality','statistics','backtest','data_snapshot_sha256','factor_code_sha256']
        exact=all(original.get(k)==r.get(k) for k in fields)
        row=dict(authenticated=ok,exact=exact,seconds=round(time.monotonic()-start,3),source=t['code'],reuse=r.get('reuse',False),
            receipt=fingerprint(r))
        if t['name']=='eval' and r.get('status')=='ok':
            mat=svc._last_factor_cache[(args['run_id'],t['code'])]
            signals[t['role']]=mat
            row['mask']=sample_fp(mat,svc.active_mask)
            if s.get('strict_sample') and row['mask']!=t['mask']:raise ValueError('sample drift')
            row['ranks_match']=signal_fp(mat,svc.active_mask)==t['signal_fp']
        row['passed']=ok and exact and not row['reuse'] and row.get('ranks_match',True)
        out[i]=row
        print(task,i,row['passed'],row['seconds'],flush=True)
        save(dest/'progress.json',out)
    final=dict(bound=fingerprint(bound),outcomes=out,identical_valid_mask=len({v['mask'] for v in out.values() if 'mask' in v})==1,
        passed=set(out)==set(bound['roles'].values()) and all(v['passed'] for v in out.values()))
    if final['passed']:final['formula_reference']=reconstruct(task,svc,signals)
    final['passed'] &= final['identical_valid_mask']
    save(root/'replication.json',final)


if __name__=='__main__':
    for task in sys.argv[1:]:run(task)
