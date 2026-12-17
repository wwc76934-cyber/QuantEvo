"""Frozen, offline, retrospective turnover study. No export to any model."""
import numpy as np
import pandas as pd
from . import OUT,save,read,digest
from quantevo.p05a import PANEL, LAB, OUT as A
from quantevo.p05a.finance import summary,fit
from quantevo.p04d.long_panel import load_long_wide
from quantevo.p04d.strategy_bridge import run_minimal_strategy_backtest,load_v2_extended_panel


def run():
    plan=read(OUT/'quant-plan.json')
    src=LAB/'b25ee50d.parquet'
    if digest(src)!=read(A/'long-replay.json')['b25ee50d']['output'] or digest(PANEL)!=read(A/'finance-plan.json')['snapshot']:
        raise ValueError('input drift')
    w=load_long_wide(['turn','hfq_open','hfq_close','float_mv','industry_id'],member_only_mask=False)
    member=w['in_csi500'].eq(1)
    trad=w['tradable'].eq(1)
    combo=pd.read_parquet(src).reindex_like(member)
    quiet=(1.5-w['turn'].rolling(60,min_periods=40).mean().rank(axis=1,pct=True)).rolling(20).mean()
    r=w['hfq_close'].pct_change(fill_method=None)
    m=r.where(member).mean(axis=1)
    beta=r.rolling(60,min_periods=40).cov(m).div(m.rolling(60,min_periods=40).var(),axis=0)
    size=np.log(w['float_mv'].where(w['float_mv']>0))
    ind=w['industry_id']
    mask=member&trad&np.isfinite(quiet)&np.isfinite(combo)&np.isfinite(size)&np.isfinite(beta)&(ind>0)
    quiet,combo=quiet.where(mask),combo.where(mask)
    op=w['hfq_open'].where(trad)
    label=op.shift(-6)/op.shift(-1)-1
    result=dict(plan=digest(OUT/'quant-plan.json'),source=digest(src),panel=digest(PANEL),backtests={})
    for name,sig,other in [('quiet',quiet,combo),('combo',combo,quiet)]:
        result[name]=dict(raw=summary(sig,label),partial=summary(fit(sig,[other,size,beta],industry_df=ind),label))
        print(name,result[name]['partial']['full'],flush=True)
    save(OUT/'quant.json',result)
    del w,mask,op,r,member,trad,ind,beta,size,label
    panel=load_v2_extended_panel()
    for stride in plan['stride']:
        for fees in plan['fees']:
            for name,sig in [('quiet',quiet),('combo',combo)]:
                test=run_minimal_strategy_backtest(sig,name=name,test_years=list(range(2017,2026)),top_k=50,
                    rebalance_stride=stride,buy_fee_rate=.001*fees,sell_fee_before_stamp_cut=.002*fees,
                    sell_fee_after_stamp_cut=.0015*fees,panel=panel)
                key=f'{name}_{stride}_{fees}'
                result['backtests'][key]=dict(metrics=test['strategy_metrics'],diagnostics=test['strategy_diagnostics'])
                save(OUT/'quant.json',result)
                print(key,test['strategy_metrics']['Ann_Excess'],flush=True)


if __name__=='__main__':
    run()
