import pandas as pd
import numpy as np
import pytest
from quantevo.p03.controls import sample
from quantevo.p03.data import clean, BAD
from quantevo.p03.judge import evidence, formula, same, label
from scripts.p03_compare import paired
from scripts.p03_statistics import signs, synthetic


def test_remove_before_rank_and_no_fill():
    p=sample()
    p.loc[p.index[0],'date']=BAD
    p.loc[p.instrument=='B','in_csi500']=0
    p.loc[41,'tradable']=0
    q=clean(p)
    assert BAD not in set(q.date) and 'B' not in set(q.instrument)
    assert q.loc[q.tradable==0,'amount'].isna().all()
    for kind in ['vol','mix','amount','surge','reverse']:
        full=formula(q,kind)
        stop=full.index[79]
        prefix=formula(q.loc[q.date<=stop],kind)
        assert same(full.loc[:stop],prefix.reindex(columns=full.columns))


def test_purge_end():
    p=sample()
    y=label(p)
    shorter=label(p.loc[p.date<=y.index[79]])
    assert shorter.tail(6).isna().all().all()
    assert same(shorter.iloc[:-6],y.iloc[:74].reindex(columns=shorter.columns))


def test_negative_and_multiplicity():
    s=pd.Series(np.random.default_rng(77).normal(size=200))
    s=s-s.mean()+.18
    assert evidence(s,1)=='supports'
    assert evidence(s,1,tests=35)=='insufficient'
    with pytest.raises(ValueError):
        evidence(s,0)
    result=synthetic()
    assert result['null']['verdict']=='insufficient' and result['opposite']['verdict']=='opposes'
    assert result['leaked']['verdict']=='invalid' and result['short']=='unidentifiable'
    assert signs()['old'][0]==[-1.5,-4.5,-6.]


def test_paired_by_block():
    rows=[dict(q=q,arm=arm,valid=value) for q,arm,value in
          [(0,'H3',1),(1,'H0',1),(0,'H0',0),(1,'H3',0)]]
    assert paired(rows,'H3')==dict(deltas=[1,-1],delta=0,exact_p=1.)
