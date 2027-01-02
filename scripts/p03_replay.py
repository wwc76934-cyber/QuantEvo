"""Reviewed formula transcriptions. Never import agent code into the host."""
import numpy as np
import pandas as pd
from quantevo.p03 import ROOT, OUT, read, save
from quantevo.p03.data import DATA, HISTORY, KEY, source
from quantevo.p03.judge import wide, label, numbers, evidence, ic_series, VISIBLE


def differences(a, b):
    b = b.reindex_like(a)
    both = a.notna() & b.notna()
    return dict(changed=int(((a-b).abs().gt(1e-10) & both).sum().sum()),
                mask=int((a.isna() != b.isna()).sum().sum()), paired=int(both.sum().sum()))


def vol10(c):
    # Exact two assignments from 0324/64a032fb6c63 vs label alignment only.
    def replay(x, fix):
        z = x.stack().sort_index()
        r = np.log(z / z.groupby(level=1).shift())
        def rolling(s, op):
            result = getattr(s.groupby(level=1).rolling(10), op)()
            if fix:
                return result.droplevel(0).reindex(s.index)
            result.index = s.index
            return result
        return np.sqrt(25.2*rolling((r-rolling(r,'mean'))**2, 'sum')).unstack()
    # Complete histories here isolate permutation from missing-bar policies.
    c = c.tail(180).dropna(axis=1).iloc[:,:30]
    assert c.shape == (180,30)
    oracle = np.log(c/c.shift()).rolling(10).std(ddof=0)*np.sqrt(252)
    out = {}
    for name,fix in [('original',False),('index_only',True)]:
        x = replay(c,fix)
        out[name] = dict(prefix=differences(x.head(120),replay(c.head(120),fix)),
                         oracle=differences(x,oracle))
    # Independent centered-window implementation.
    centered = np.log(c/c.shift()).rolling(10).apply(lambda x: np.sqrt(25.2*((x-x.mean())**2).sum()), raw=True)
    out['centered_vs_oracle'] = differences(oracle,centered)
    return out


def signals(p, restricted=False):
    u = wide(p,'in_csi500').eq(1)
    c,v = wide(p,'hfq_close'),wide(p,'volume')
    r = c/c.shift(20)-1
    if restricted:
        r,v = r.where(u),v.where(u)
    yield '8f58', (-r.rank(axis=1)*v.rank(axis=1)).where(u)
    if restricted:
        return
    yield 'db43', sum(i*(1-c/c.shift(i*5)) for i in range(1,5)).where(u)/10
    yield 'ee90', (v/v.rolling(20).mean()).where(u)
    if 'float_mv' in p:
        mv = wide(p,'float_mv')
        t = v/(mv.where(mv>0)/(c+1e-10)+1e-10)
        yield '4778', (1-t/t.rolling(60,min_periods=20).mean()).where(u)
        x = np.log(mv.where(mv>0)).where(u & r.notna())
        y = -r.where(x.notna())
        assert (x.count(axis=1).loc['2016':]>10).all()
        xc,yc = x.sub(x.mean(axis=1),axis=0),y.sub(y.mean(axis=1),axis=0)
        beta = (xc*yc).sum(axis=1)/(xc*xc).sum(axis=1)
        yield 'dd2f', yc-xc.mul(beta,axis=0)


def main():
    p = source(DATA)
    p['float_mv'] = pd.read_parquet(DATA/'panel.parquet', columns=['float_mv'])['float_mv']
    active = pd.read_parquet(VISIBLE/'panel.parquet')
    old = p.loc[p.instrument.isin(active.instrument)]
    h = source(HISTORY)
    first = h.loc[h.in_csi500.eq(1)].groupby('instrument').date.min()
    late = first.reindex(p.loc[~p.instrument.isin(active.instrument),'instrument'].unique())
    assert len(late)==56 and late.gt('2023-12-31').all()
    del h
    y = label(p).loc['2016':]
    y2 = label(active).loc['2016':]
    result = {'VOL10':vol10(wide(active,'hfq_close')), 'fixed_loser_volume_ranks_1_3':[-1,-3]}
    for k,f in signals(p):
        f = f.loc['2016':]
        g = next(a for j,a in signals(old) if j==k).loc['2016':]
        day = ic_series(f,y)
        report = dict(v1=numbers(day),remove56=numbers(ic_series(g,y)),diff56=differences(f,g))
        if k=='8f58':
            ranks = next(signals(p,True))[1].loc['2016':]
            report.update(mask_before_rank=numbers(ic_series(ranks,y)),diffRank=differences(f,ranks))
        if k in ('dd2f','4778'):
            report['v2']='blocked: float_mv'
        else:
            z = next(a for j,a in signals(active) if j==k).loc['2016':]
            report.update(v2=numbers(ic_series(z,y2)),diffV2=differences(f,z))
        if k=='ee90':
            baseline=read(next((ROOT/'experiments/p02/runs').glob('*ee90/grade.json')))['factor']
            report['grader2']=baseline['process']['verdict_consistent_with_dev_evidence']
            report['signed_replay']=evidence(day,1)
        result[k]=report
        print(k,report,flush=True)
    save(OUT/'replay.json',result)


if __name__=='__main__':
    main()
