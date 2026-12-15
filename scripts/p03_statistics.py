"""Non-agent independent controls. Do not read a private task or tune a signal."""
import numpy as np
import pandas as pd
from scipy.stats import norm
from quantevo.p03 import OUT, save
from quantevo.p03.judge import (VISIBLE, formula, ic_series, label, evidence, numbers,
                                 wide, newey_west_t)


def synthetic():
    # 35 independent, fixed null sequences per trial. This only illustrates selection.
    random=np.random.default_rng(315271)
    t=random.normal(size=(10000,35))
    best=abs(t).max(axis=1)
    p=2*norm.sf(best)
    dates=pd.bdate_range('2020-01-02',periods=252)
    y=pd.DataFrame(random.normal(size=(252,60)),index=dates)
    null=ic_series(pd.DataFrame(random.normal(size=y.shape),index=dates),y)
    # A perfect future-target copy is deliberately invalid, regardless of effect.
    leak=ic_series(y,y)
    opposite=ic_series(-y+random.normal(size=y.shape),y)
    return dict(synthetic=True,experiments=10000,independent_nulls_per_trial=35,
                naive_rejections=float((p<.05).mean()),bonferroni=float((p*35<.05).mean()),
                null=dict(**numbers(null),verdict=evidence(null,1)),
                opposite=dict(**numbers(opposite),verdict=evidence(opposite,1)),
                leaked=dict(rank_ic=float(leak.mean()),verdict=evidence(leak,1,False)),
                short=evidence(null.head(20),1))


def annual():
    p=pd.read_parquet(VISIBLE/'panel.parquet')
    result={}
    for year in range(2017,2024):
        # Fixed one-year forward folds. Training labels stop at Dec 31, first
        # five test sessions embargoed. Warmup only uses earlier observations.
        fold=p.loc[p.date.dt.year<=year]
        prior=fold.loc[fold.date.dt.year<year]
        assert label(prior).tail(6).isna().all().all()
        target=label(fold).loc[str(year):].iloc[5:]
        assert target.tail(6).isna().all().all()
        result[str(year)]={}
        for k in ['reverse','vol','surge','mix']:
            value=formula(fold,k).reindex_like(target)
            score=ic_series(value,target)
            result[str(year)][k]=dict(**numbers(score),t4=float(newey_west_t(score,4)),
                                        t20=float(newey_west_t(score,20)))
    return result


def signs():
    # Equal losing returns, different volumes. Test the actual tie policy.
    r=pd.DataFrame([[-.1,-.1,.1]])
    v=pd.DataFrame([[10.,30.,20.]])
    old=-r.rank(axis=1)*v.rank(axis=1)
    new=(-r).rank(axis=1,pct=True)*v.rank(axis=1,pct=True)
    assert old.iloc[0,0]>old.iloc[0,1] and new.iloc[0,0]<new.iloc[0,1]
    return dict(synthetic=True,returns=r.values.tolist(),volume=v.values.tolist(),
                old=old.values.tolist(),corrected=new.values.tolist())


if __name__=='__main__':
    out=dict(property_check=signs(),controls=synthetic(),descriptive_folds=annual())
    save(OUT/'statistics.json',out)
    print(out['controls'])
