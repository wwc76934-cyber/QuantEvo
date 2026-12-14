"""Offline component audit. Run via scripts/audit.py. No model calls."""
import sys,os,time,json,importlib.util,platform,importlib.metadata as md
from pathlib import Path
from types import SimpleNamespace
from panel import load,root,cfg,sha,np,pd
start=time.monotonic()
work=Path.cwd()
src=root/'.lab/src'
def mod(name,path):
    p=src/path
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    print(name,sha(p.read_bytes()),flush=True)
    return m
def save(name,d):
    (work/name).write_text(json.dumps(d,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(name,d,flush=True)
def stack(x): return x.stack(future_stack=True)
def main():
    print(platform.python_version(),{i:md.version(i) for i in ('pyqlib','pandas','numpy','scipy','mlflow')})
    c,o,benchmark,data=load(work)
    import qlib
    from qlib.data import D
    from qlib.contrib.eva.alpha import calc_ic
    from qlib.contrib.evaluate import risk_analysis,backtest_daily
    from qlib.contrib.strategy.signal_strategy import TopkDropoutStrategy
    qlib.init(provider_uri=str(data),region='cn',kernels=1,expression_cache=None,dataset_cache=None)
    qa=mod('qa','QuantaAlpha/quantaalpha/factors/coder/function_lib.py')
    vibe=mod('vibe','Vibe-Trading/agent/src/factors/factor_analysis_core.py')
    timing=mod('timing','Vibe-Trading/agent/backtest/signal_timing.py')
    rd=mod('rd','RD-Agent/rdagent/scenarios/qlib/proposal/bandit.py')
    mask=c.rolling(6,min_periods=6).count()==6
    reference=(c/c.shift(5)-1).where(mask)
    label=o.shift(-2)/o.shift(-1)-1
    # Purge labels that cross the development block boundary.
    t=c.index.to_series()
    valid=(t>=cfg['start']) & (t.shift(-2).notna()) & ((t<cfg['split'])==(t.shift(-2)<cfg['split']))
    dates=t.index[valid]
    y=label.loc[dates]
    formula=['$close/Ref($close,5)-1','Ref($open,-2)/Ref($open,-1)-1']
    panel=D.features(list(c),formula,start_time=c.index[0],end_time=c.index[-1],freq='day')
    xq=panel.iloc[:,0].unstack('instrument').reindex_like(c).where(mask)
    yq=panel.iloc[:,1].unstack('instrument').reindex_like(c).loc[dates]
    def factor(df):
        s=stack(df)
        return (s/qa.DELAY(s,5)-1).unstack('instrument').reindex_like(df).where(mask.loc[df.index])
    xa=factor(c)
    for x,w in [(xa,reference),(xq,reference),(yq,y)]:
        np.testing.assert_allclose(x,w,rtol=0,atol=5e-7,equal_nan=True)
    cut=c.loc[:'2023-12-31']
    pd.testing.assert_frame_equal(factor(cut),xa.loc[cut.index])
    prefix=D.features(list(c),formula[:1],start_time=c.index[0],end_time=cut.index[-1],freq='day')
    pd.testing.assert_frame_equal(prefix.iloc[:,0].unstack('instrument').reindex_like(cut).where(mask.loc[cut.index]),xq.loc[cut.index])
    z=stack(c)
    try:
        qa.DELAY(z,-1)
        delay='accepted'
    except Exception as e: delay=type(e).__name__
    delta=qa.DELTA(z,-1).unstack('instrument').reindex_like(c)
    np.testing.assert_allclose(delta,c-c.shift(-1),equal_nan=True)
    source='class SignalEngine:\n    def generate(self, x):\n        return x.shift(1)\n'
    output=sorted(timing.output_delays(source))
    xv=xa.loc[dates]
    from scipy.stats import spearmanr
    def oracle(row):
        r=pd.concat([row,y.loc[row.name]],axis=1).dropna()
        return spearmanr(*r.values.T).statistic if len(r)>=5 else np.nan
    ref_ic=reference.loc[dates].apply(oracle,axis=1)
    vi=vibe.compute_ic_series(xv,y)
    qi,qr=calc_ic(stack(xq.loc[dates]),stack(yq))
    vq=vibe.compute_ic_series(xq.loc[dates],yq)
    series=pd.DataFrame({'oracle':ref_ic,'qa_vibe':vi,'qlib_rank':qr,'vibe_on_qlib':vq,'qlib_pearson':qi,
                         'n':(xv.notna() & y.notna()).sum(axis=1)})
    assert series.index.equals(dates) and series.notna().all().all()
    assert np.allclose(series.oracle,series.qa_vibe,rtol=0,atol=1e-12)
    assert np.allclose(series.qlib_rank,series.vibe_on_qlib,rtol=0,atol=1e-12)
    series.to_csv('daily.csv',float_format='%.16g')
    diff=(series.oracle-series.qlib_rank).abs()
    save('components.json',dict(signal_max_error=float((xq-reference).abs().max().max()),label_max_error=float((yq-y).abs().max().max()),
        qa_delta_negative_matches_lookahead=int(delta.count().sum()),qa_delay_negative=delay,vibe_output_delays=output,
        prefix_pass=True,ic_diff_days=int((diff>1e-12).sum()),ic_max_diff=float(diff.max()),
        blocks={str(yr):dict(days=len(a),pairs=int(a.n.sum()),min_n=int(a.n.min()),max_n=int(a.n.max()),
            rank_ic=float(a.oracle.mean()),qlib_rank_ic=float(a.qlib_rank.mean()),daily_sd=float(a.oracle.std())) for yr,a in series.groupby(series.index.year)},
        seconds=time.monotonic()-start))
    # One execution plumbing check only. No alpha conclusion or optimising on this output.
    np.random.seed(cfg['seed'])
    signal=stack(xq.loc['2023-01-03':'2023-03-31']).dropna().sort_index()
    strategy=TopkDropoutStrategy(signal=signal,topk=10,n_drop=2,only_tradable=True)
    report,_=backtest_daily('2023-01-04','2023-03-31',strategy,account=1000000,benchmark=benchmark,
       exchange_kwargs={'codes':list(c),'deal_price':'open','open_cost':0.0005,'close_cost':0.0015,'min_cost':5,'limit_threshold':None})
    report.to_csv('diagnostic.csv')
    excess=report['return']-report['bench']-report['cost']
    assert excess.notna().all() and report['cost'].sum()>0
    risk=risk_analysis(excess,N=238,freq=None)['risk']
    metrics={'1day.excess_return_with_cost.'+k:float(v) for k,v in risk.items()}
    q1=series.loc[:'2023-03-29']
    for k,col in [('IC',q1.qlib_pearson),('Rank IC',q1.qlib_rank)]:
        metrics[k]=float(col.mean());metrics[k+'IR']=float(col.mean()/col.std())
    # Real native metrics. No edits to upstream keys or evaluation.
    parsed=rd.extract_metrics_from_experiment(SimpleNamespace(result=pd.Series(metrics)))
    ctrl=rd.EnvController()
    ctrl.record(parsed,'factor')
    save('feedback.json',dict(days=len(report),nonzero_cost_days=int((report['cost']>0).sum()),input=metrics,
         parsed=vars(parsed),reward=ctrl.reward(parsed),next_arm=ctrl.decide(parsed),seconds=time.monotonic()-start))
if __name__=='__main__': main()
