"""Cross-sectional revalidation. All common masks are formed before looking at labels."""
from .portfolio import calendar,backtest
from . import OUT,LAB,read,save,PANEL
from .slices import sha
from quantevo.p04d.long_panel import load_long_wide
from quantevo.p04d.long_horizon_baseline import _xs_z as z,_ols_residualize as fit
from quantevo.p03.judge import ic_series,numbers
from quantevo.tools.research import newey_west_t
import numpy as np
import pandas as pd


def summary(x,y):
    a=ic_series(x,y).dropna()
    early=a.loc['2010':'2016']
    late=a.loc['2022':'2025']
    full=a.loc['2010':'2025']
    rolling=full.rolling(252).mean().dropna()
    diff=late.mean()-early.mean()
    se=[abs(v.mean()/newey_west_t(v,10)) for v in (early,late)]
    return dict(full=numbers(full),early=numbers(early),mid=numbers(a.loc['2017':'2021']),late=numbers(late),
                rolling252_at_year_end={str(i):float(v) for i,v in rolling.groupby(rolling.index.year).last().items()},
                delta=float(diff),delta_t10=float(diff/np.linalg.norm(se)))


def group(xs,y,mv,ind,beta):
    mask=(ind>0)&np.isfinite(mv)&np.isfinite(beta)
    for x in xs.values():
        mask &= np.isfinite(x)
    for k,x in xs.items():
        xs[k]=x.where(mask)
    table={k:summary(v,y) for k,v in xs.items()}
    x=xs['raw']
    industry=fit(x,[],industry_df=ind)
    resid=fit(x,[mv,beta],industry_df=ind)
    table['net_style']=summary(resid,y)
    # Industry-only OLS residual normalised to unit variance. corr^2 = 1-R².
    table['exposure']=dict(size=summary(x,mv)['full'],beta=summary(x,beta)['full'],
        mean_industry_R2=float((1-x.corrwith(industry,axis=1)**2).loc['2010':].mean()),
        pairs=int((mask&y.notna()).loc['2010':].to_numpy().sum()))
    return table


def audit():
    if sha(PANEL)!=read(OUT/'finance-plan.json')['snapshot']:
        raise ValueError('changed panel')
    calendar()
    w=load_long_wide(['hfq_open','hfq_close','amount','turn','float_mv','industry_id'],member_only_mask=False)
    c,o=w['hfq_close'],w['hfq_open']
    mem=w['in_csi500'].eq(1)
    trad=w['tradable'].eq(1)
    m=mem&trad
    ind=w['industry_id'].where(m)
    a=w['amount'].where(mem)
    mv=z(np.log(w['float_mv'].where(m&(w['float_mv']>0))))
    r=np.log(c/c.shift())
    market=r.where(m).mean(axis=1)
    beta=r.rolling(60,min_periods=40).cov(market).div(market.rolling(60,min_periods=40).var(),axis=0)
    vol=z(r.rolling(10).std().where(m))
    ret=z((c/c.shift(5)-1).where(m))
    y=(o.shift(-6)/o.shift(-1)-1).where(m)
    log=z(np.log(a.where(a>0)).rolling(10).std().where(m))
    cv=z((a.rolling(20).std()/a.rolling(20).mean().where(lambda t:t>0)).where(m))
    raw=(log+cv)/2
    full=fit(raw,[vol,ret,mv],industry_df=ind)
    result=dict(legacy_liq=summary(full,y))
    base=raw.where(full.notna()&np.isfinite(beta))
    result['liq']=group(dict(log=log,cv=cv,raw=base,vol=fit(base,[vol]),ret=fit(base,[ret]),
                    both=fit(base,[vol,ret]),controlled=fit(base,[vol,ret,mv],industry_df=ind)),y,mv,ind,beta)
    save(OUT/'finance.json',result)
    print(result['legacy_liq']['full'],flush=True)
    del log,cv,vol,ret,base,raw,a,r
    file=LAB/'b25ee50d.parquet'
    if sha(file)!=read(OUT/'long-replay.json')['b25ee50d']['output']:
        raise ValueError('changed replay')
    f=pd.read_parquet(file).reindex_like(c)
    mom=(c/c.shift(230)-1)-(c/c.shift(20)-1)
    quiet=1.5-w['turn'].rolling(60,min_periods=40).mean().rank(axis=1,pct=True)
    combo=mom.rank(axis=1,pct=True)*quiet
    smooth=combo.rolling(20).mean().where(mem)
    ot=o.where(trad)
    exact=ot.shift(-6)/ot.shift(-1)-1
    result.update(formula_mismatch=int((~np.isclose(f,smooth,equal_nan=True)).sum()),
        legacy_mom=numbers(ic_series(f,exact).dropna()),current_nontradable=int((f.notna()&~trad).to_numpy().sum()),
        outside_membership=int((f.notna()&~mem).to_numpy().sum()))
    result['mom']=group(dict(raw=f.where(m),difference=mom,skip=c.shift(20)/c.shift(230)-1,quiet=quiet,
        unsmoothed=combo,smooth_difference=mom.rank(axis=1,pct=True).rolling(20).mean(),
        smooth_quiet=quiet.rolling(20).mean()),exact,mv,ind,beta)
    save(OUT/'finance.json',result)
    print(result['legacy_mom'],result['formula_mismatch'],flush=True)
    backtest(-full,'liquidity')


if __name__=='__main__':
    audit()
