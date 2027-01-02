import concurrent.futures as cf
import time,sqlite3
import numpy as np
import pandas as pd
import pytest
from quantevo.gateway.reserve import Book
from quantevo.p03.judge import evidence, label, same
from quantevo.p03 import ROOT,read
from quantevo.p03.controls import sample

def test_direction():
    s=pd.Series(np.random.default_rng(42).normal(-.06,.1,230))
    assert evidence(s,1)=='opposes' and evidence(s,-1)=='supports'
    assert evidence(s*.01,1)=='insufficient'
    assert evidence(s.head(),1)=='unidentifiable'
    assert evidence(s,-1,False)=='invalid'
    assert evidence(s-s.mean(),1)=='insufficient'

def test_calendar():
    p=sample()
    p.loc[15,'tradable']=0
    y=label(p)
    assert y.tail(6).isna().all().all() and pd.isna(y.iloc[2,0])
    assert not same(y,y.fillna(0))
    assert not same(y.fillna(0),y)

def test_budget(tmp_path):
    cfg=read(ROOT/'configs/p03.json')['strict']
    db=tmp_path/'book.db'
    b=Book(db,cfg,39.2)
    def book(i):
        try:return b.reserve(str(i),'task',time.time()+60)
        except ValueError:return None
    with cf.ThreadPoolExecutor(8) as pool:
        tickets=[t for t in pool.map(book,range(16)) if t]
    assert len(tickets)==1
    assert not book(20)
    x=b.settle(tickets[0],200,dict(prompt_tokens=100,completion_tokens=100,total_tokens=200))
    assert x==(1150,200,'settled')
    with pytest.raises(ValueError): b.settle(tickets[0],200,{})
    b=Book(db,cfg,39.2)
    assert b.settle(book(21),402,{})[-1]=='blocked'
    assert not book(22)

@pytest.mark.parametrize('scope',['task','run','global'])
@pytest.mark.parametrize('field',['cny','tokens','calls'])
def test_limit(tmp_path,scope,field):
    cfg=read(ROOT/'configs/p03.json')['strict']
    cfg[scope][field]=0
    with pytest.raises(ValueError): Book(tmp_path/'a.db',cfg,17.39).reserve('a','b',time.time()+1)

def test_timeout(tmp_path):
    cfg=read(ROOT/'configs/p03.json')['strict']
    b=Book(tmp_path/'a.db',cfg,17.39)
    t=b.reserve('a','b',time.time()+1)
    assert b.settle(t,599,{})[-1]=='uncertain'
    with pytest.raises(ValueError):b.reserve('a','b',time.time()+60)
