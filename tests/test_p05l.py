import json
import pytest
import numpy as np
from quantevo.p05l import save,read,OUT
from quantevo.p05l.design import validate,timing_conflict,meaning,FIELDS
from quantevo.p05l.recovery import record,normalized,observe
from quantevo.p05l.isolation import agrees
from quantevo.p05k.review import decode
from quantevo.p05i.precheck import consistency


def test_fields():
    notes='\n'.join(k+': stated definition' for k in FIELDS)
    assert not validate(notes)
    assert 'Signal' in validate(notes.replace('Signal:','Other:'))
    assert validate(notes+'\nMissing: duplicate rule')
    assert timing_conflict('shifted by 1 session for signal using t-4..t')
    assert not timing_conflict('shifted by 1 session for signal using t-5..t-1')


def test_errors_are_individual(tmp_path):
    s={'calls':1}
    record(tmp_path,s,'eval main','factor.py','x','KeyError line 1',2)
    s['calls']=2
    save(tmp_path/'answers/2.json',{})
    record(tmp_path,s,'eval main','factor.py','y','AxisMismatch line 1',5)
    s['calls']=3
    save(tmp_path/'answers/3.json',{'usage':{'total_tokens':30}})
    record(tmp_path,s,'eval main','factor.py','# fixed axis\nz','',10,'exp2')
    a,b=s['incidents'].values()
    assert (a['level'],b['level'])==(1,3)
    assert b['changes'][0]['token']==30 and b['changes'][0]['seconds']==5
    assert b['verification'].startswith('pending')


def test_no_duplicate_root(tmp_path):
    s={'calls':1,'tools':[]}
    for i in range(3):
        s['calls']=i+1
        record(tmp_path,s,'eval main','factor.py','x','KeyError line 1',2+i)
    assert len(s['incidents'])==1 and s['draft_stop']
    assert normalized('x=1')==normalized('# retry\nx = 1')


def test_negation():
    values=dict(early_ic=-1,mid_ic=-1,late_ic=1)
    assert not consistency('三期并非全部为正',values,negation=True)
    assert consistency('三期全部为正',values,negation=True)
    assert consistency('三期并非全部为正',dict(values,early_ic=1,mid_ic=1),negation=True)


def test_signs():
    package=dict(roles=dict(main='exp1',challenge='exp2'),metrics=dict(exp1=dict(corr_low_turn60=.05)))
    assert meaning('主因子与低换手负相关',package)
    assert meaning('主因子与 low_turn60 的秩相关为正意味着与高换手相关',package)
    assert meaning('与vol10负相关，即偏向高波动',package)
    assert not meaning('主信号与low_turn60正相关，即与低换手相关。不能说明结果主要由它驱动。',package)


def test_mask():
    assert not agrees(np.array([np.nan,1]),np.array([0,1]))
    assert not agrees(np.array([1]),np.array([[1]]))


def test_bad_vote():
    assert decode({'metrics':{}},'finance','x',{'content':'{}'})['fault']


def test_fixture():
    lock=read(OUT/'freeze.json')
    assert len(lock['cases'])==8 and lock['controls']==2
    assert lock['rounds']==3 and lock['temperature']==.4
    assert lock['model']=='deepseek-ai/DeepSeek-V4.1-Flash'
