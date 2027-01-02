"""Read-only TS-CSNet strategy replay. No evaluation of 2026 returns."""
from collections import Counter
import numpy as np
import pandas as pd
from quantevo.p04d.strategy_bridge import load_v2_extended_panel,run_minimal_strategy_backtest
from quantevo.p04d import TSCS_ROOT
from . import OUT,LAB,save,read
from .slices import sha


def calendar():
    ext=TSCS_ROOT/'outputs/v2_research'
    hist=ext/'b_extended/panel_extended_2009_2025.npz'
    path=ext/'holdout_2026/panel_holdout_2026.npz'
    root=TSCS_ROOT/'data/v2_holdout_2026'
    with np.load(path,allow_pickle=False) as z,np.load(hist,allow_pickle=False) as old:
        d=pd.DatetimeIndex(z['cal_dates'])
        report=dict(sha=sha(path),calendar_rows=len(d),unique=len(d.unique()),duplicates=int(d.duplicated().sum()),
           weekend=int((d.weekday>=5).sum()),ordered=d.is_monotonic_increasing,
           common_fields=sorted(set(z.files)&set(old.files)),symmetric_difference=sorted(set(z.files)^set(old.files)),
           years={str(y):int((d.year==y).sum()) for y in d.year.unique()},end=str(d.max().date()),
           historic_overlap=len(set(z['cal_dates'])&set(old['cal_dates'])),signals=len(z['signal_dates']),
           execution_after_signal=bool((z['exec_dates']>z['signal_dates']).all()),
           label_after_execution=bool((z['label_end_dates']>z['exec_dates']).all()),checks={})
        for k in ('calendar','000905','H00905'):
            idx=pd.DatetimeIndex(pd.read_parquet(root/(k+'.parquet'),columns=['date']).date)
            report['checks'][k]=dict(duplicates=int(idx.duplicated().sum()),exact=idx.as_unit('ns').equals(d.as_unit('ns')))
        m=z['label_end_cal_idx']>=0
        report.update(censored=z['exec_dates'][~m].tolist(),
                      valid_labels_ordered=bool((z['label_end_dates'][m]>z['exec_dates'][m]).all()))
    report['status']='historically exposed, vendor arrival time unknown; no new observation returns'
    save(OUT/'calendar.json',report)


def backtest(factor,label,grid=False):
    p=load_v2_extended_panel()
    days={str(d):i for i,d in enumerate(p.cal_dates)}
    output={}
    def observe(panel,r):
        events=Counter()
        locked=[]
        for date,weights in zip(r.rebal_dates,r.rebal_weights):
            i=days[date]
            ids=[j for j in weights if not panel.can_sell_open[i,j] and 0<=panel.last_active_cal_idx[j]<i]
            events.update(ids)
            locked.append(sum(weights[j] for j in ids))
        if sum(events.values())!=r.diagnostics['Delisted_Locked_Events']:
            raise RuntimeError('lock events not reconciled')
        output['events']=dict(total=sum(events.values()),unique=len(events),longest=max(events.values(),default=0),
            occurrence_counts=sorted(events.values(),reverse=True)[:20],rebalances=len(locked),
            affected=sum(w>0 for w in locked),peak_post_open_weight=max(locked),last_post_open_weight=locked[-1],
            mean_post_open_weight=float(np.mean(locked)),last_zero_recovery_nav_multiplier=1-locked[-1])
    for k,stride,fees in ([(50,2,1),(50,2,0),(50,2,2)]+([(30,2,1),(100,2,1),(50,1,1),(50,4,1)] if grid else [])):
        a=run_minimal_strategy_backtest(factor,name=label,test_years=list(range(2017,2026)),top_k=k,
            rebalance_stride=stride,buy_fee_rate=.001*fees,sell_fee_before_stamp_cut=.002*fees,
            sell_fee_after_stamp_cut=.0015*fees,panel=p,observer=observe if (k,stride,fees)==(50,2,1) else None)
        output[f'top{k}_weeks{stride}_fees{fees}']=dict(metrics=a['strategy_metrics'],diagnostics=a['strategy_diagnostics'])
        save(OUT/(label+'-backtest.json'),output)
        print(label,k,stride,fees,a['strategy_metrics']['Ann_Excess'],flush=True)


if __name__=='__main__':
    calendar()
    path=LAB/'b25ee50d.parquet'
    if sha(path)!=read(OUT/'long-replay.json')['b25ee50d']['output']:
        raise RuntimeError('unverified replay')
    backtest(pd.read_parquet(path),'momentum',True)
