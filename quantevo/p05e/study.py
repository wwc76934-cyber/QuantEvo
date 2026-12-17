"""Common-pool attribution with physical data prefixes and TS-CSNet execution."""
import os
import sys
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from quantevo.p05a import OUT as A
from quantevo.p05a.finance import fit
from quantevo.p03.judge import ic_series
from quantevo.p04d.strategy_bridge import load_v2_extended_panel, run_minimal_strategy_backtest
from . import ROOT, LAB, OUT, PANEL, PLAN, save, read, digest

SPEC = PLAN['finance']
FIELDS = 'date instrument hfq_close hfq_open in_csi500 tradable turn amount float_mv industry_id'.split()


def signals(data):
    c = data['hfq_close']
    member = data['in_csi500'].eq(1)
    turn = data['turn'].rolling(60,min_periods=40).mean()
    q = 1.5 - turn.rank(axis=1,pct=True)
    m = ((c/c.shift(230)-1.0)-(c/c.shift(20)-1.0)).rank(axis=1,pct=True)
    ret = c.astype('float64').pct_change(fill_method=None)
    # Reduce compact member vectors, independent of all-NaN future columns.
    market = ret.where(member).apply(lambda row: row.dropna().mean(), axis=1)
    beta = ret.rolling(60,min_periods=40).cov(market).div(market.rolling(60,min_periods=40).var(),axis=0)
    amount = data['amount'].rolling(20,min_periods=15).mean()
    mv = data['float_mv']
    industry = data['industry_id']
    controls = [np.log(mv.where(mv>0)),beta,np.log(amount.where(amount>0))]
    raw = dict(quiet=q,momentum=m,additive=(m+q)/2,combo=m*q)
    raw = {k:v.rolling(20).mean() for k,v in raw.items()}
    eligible = member & data['tradable'].eq(1) & (industry>0)
    for x in [*controls,*raw.values()]:
        eligible &= np.isfinite(x)
    raw = {k:v.where(eligible) for k,v in raw.items()}
    adjusted = {k+'_resid':fit(x,controls,industry_df=industry) for k,x in raw.items()}
    return {**raw,**adjusted},controls,industry,market.rolling(60).sum().gt(0)


def sample(path):
    frame = pd.read_parquet(path,columns=FIELDS).set_index(['date','instrument'])
    return {f:frame[f].unstack() for f in FIELDS[2:]}


def prefix_worker(folder):
    # Only a physically truncated table is opened in this worker.
    scores = signals(sample(folder/'input.parquet'))[0]
    for k,v in scores.items():
        v.to_parquet(folder/(k+'.parquet'))


def compare_prefixes(full):
    report = {}
    for cut in SPEC['cuts']:
        folder = LAB/cut
        folder.mkdir(exist_ok=True,parents=True)
        f = folder/'input.parquet'
        before = pd.read_parquet(PANEL,columns=FIELDS,filters=[('date','<=',pd.Timestamp(cut))])
        assert before.date.max()<=pd.Timestamp(cut)
        before.to_parquet(f,index=False)
        del before
        subprocess.run([sys.executable,'-m','quantevo.p05e.study','prefix',str(folder)],check=True)
        errors = {}
        for name,mat in full.items():
            ref = mat.loc[:cut]
            observed = pd.read_parquet(folder/(name+'.parquet')).reindex_like(ref)
            errors[name] = int((~np.isclose(ref,observed,rtol=0,atol=1e-9,equal_nan=True)).sum())
        report[cut] = dict(input=digest(f),mismatches=errors)
        print(cut,errors,flush=True)
        save(OUT/'prefix.json',report)
        if any(errors.values()):
            raise ValueError('prefix mismatch')
    return report


def paired(series):
    z = series.dropna().to_numpy()
    if len(z)<21:
        raise ValueError('insufficient dates')
    rng = np.random.default_rng(51218)
    indices = rng.integers(0,len(z)-20,(2000,(len(z)+20)//21))
    means = z[(indices[:,:,None]+np.arange(21)).reshape(2000,-1)[:,:len(z)]].mean(1)
    return dict(days=len(z),mean=float(z.mean()),ci=np.quantile(means,[.025,.975]).tolist())


def analyze(data, scores, controls, industry, state):
    op = data['hfq_open'].where(data['tradable'].eq(1)).loc['2017':'2025']
    fwd = op.shift(-11)/op.shift(-1)-1
    spread = {}
    results = {}
    for k,s in scores.items():
        s = s.loc['2017':'2025']
        top = s.rank(axis=1,method='first',ascending=False)<=50
        universe = s.notna()
        dif = fwd.where(top).mean(axis=1)-fwd.where(universe).mean(axis=1)
        spread[k] = dif
        exposure = {}
        for label,v in zip(('size','beta','liquidity'),controls):
            v = v.loc[s.index].where(universe)
            exposure[label] = float(((v.where(top).mean(axis=1)-v.mean(axis=1))/v.std(axis=1)).mean())
        ind = industry.loc[s.index]
        sectors = pd.unique(ind.where(universe).stack())
        exposure['industry_half_l1'] = float(sum(
            ((ind.eq(i)&top).sum(axis=1)/top.sum(axis=1) -
             (ind.eq(i)&universe).sum(axis=1)/universe.sum(axis=1)).abs().mean() for i in sectors)/2)
        results[k] = dict(rank_ic=float(ic_series(s,fwd).mean()),head=paired(dif),
            market_up=float(dif[state.loc[s.index]].mean()),other=float(dif[~state.loc[s.index]].mean()),
            missing_return_fraction=float((top & fwd.isna()).sum().sum()/top.sum().sum()),
            exposure=exposure)
    differences = {}
    for suffix in ['','_resid']:
        for alt in ('quiet','momentum','additive'):
            diff = spread['combo'+suffix]-spread[alt+suffix]
            differences[alt+suffix] = paired(diff)
    return dict(signals=results,combo_minus=differences)


def run():
    sha = digest(PANEL)
    if sha!=read(A/'finance-plan.json')['snapshot']:
        raise ValueError('panel drift')
    LAB.mkdir(exist_ok=True,parents=True)
    data = sample(PANEL)
    scores,ctrl,ind,state = signals(data)
    print('signals ready',flush=True)
    out = dict(panel=sha,source=digest(Path(__file__)),plan=digest(ROOT/'configs/p05e.json'),
               prefix=compare_prefixes(scores),analysis=analyze(data,scores,ctrl,ind,state),backtests={})
    save(OUT/'study.json',out)
    del data,ctrl,ind
    panel = load_v2_extended_panel()
    for name,score in scores.items():
        score.to_parquet(LAB/(name+'.parquet'))
        for cost in SPEC['fees']:
            res = run_minimal_strategy_backtest(score,name=name,test_years=list(range(2017,2026)),top_k=50,
                rebalance_stride=2,buy_fee_rate=.001*cost,sell_fee_before_stamp_cut=.002*cost,
                sell_fee_after_stamp_cut=.0015*cost,panel=panel)
            out['backtests'][name+'_'+str(cost)] = dict(metrics=res['strategy_metrics'],
                diagnostics=res['strategy_diagnostics'],score=digest(LAB/(name+'.parquet')))
            save(OUT/'study.json',out)
            print(name,cost,res['strategy_metrics']['Ann_Excess'],flush=True)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='prefix':
        prefix_worker(Path(sys.argv[2]))
    else:
        run()
