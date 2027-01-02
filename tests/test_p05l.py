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


def test_stage_ledger_separation(monkeypatch):
    from quantevo.p05k import pilot
    from quantevo.p05l import LAB
    monkeypatch.setattr(pilot,'LAB',LAB)
    monkeypatch.setattr(pilot,'CAP',10)
    monkeypatch.setenv('P05K_AUTHORIZED','20')
    monkeypatch.delenv('P05L_AUTHORIZED',raising=False)
    with pytest.raises(PermissionError,match='p05l authorization'):
        pilot.driver('research')


def test_egress_and_bindings():
    from quantevo.p05k.pilot import prompt,safe
    from quantevo.p05l.pairs import QUESTIONS
    for question in QUESTIONS:
        for arm in ('K','L'):
            message=safe(prompt(question,arm,'semi-open',1.5))
            assert message.startswith(question)
            assert '24 calls, 1200s, 16 expensive tools, 1.50 yuan' in message
            assert ('Timing: information' in message)==(arm=='L')
            assert '{{challenge.table}}' in message


def test_revision_keeps_prior_manifest(tmp_path,monkeypatch):
    from argparse import Namespace
    from quantevo.p05k import pilot
    from quantevo.p05l.design import revision
    monkeypatch.setattr(pilot,'RUNS',tmp_path)
    prior=tmp_path/'k-prior/state.json'
    save(prior,dict(status='exhausted',preregistration=dict(first_notes_sha256='sealed')))
    args=Namespace(id='fresh',supersedes='prior',reason='use a new window and isolate the question')
    before=prior.read_bytes()
    assert revision(args)['prior_plan']=='sealed' and prior.read_bytes()==before
    args.id='prior'
    with pytest.raises(ValueError):revision(args)


def test_export_newline_and_real_path(tmp_path):
    from quantevo.p05i.finalize import publish
    path=tmp_path/'code.json'
    data={'steps':[{'source':'else:\n    return x\n'}]}
    publish(path,data)
    assert read(path)==data
    for raw in (r'C:\new\file',{'source':r'D:\test'},[{'k':[r'Z:\name']}]):
        with pytest.raises(PermissionError):publish(path,raw)


def test_poststudy_direction_and_fields():
    from quantevo.p05l.review_changes import implications,field_alert
    assert implications('与 low_turn60 呈弱正相关（对应较低换手）')[0]['consistent']
    assert not implications('low_turn60 是换手均值的负数，正相关意味着换手更高')[0]['consistent']
    assert implications('low_turn60 负相关意味着换手更高')[0]['consistent']
    assert not implications('与 low_turn60 相关性弱')
    assert field_alert('成交额的方向',"return d['turn']")
    assert not field_alert('换手率的方向',"return d['turn']")
    assert not field_alert('成交额的方向',"return d['amount']")


def test_published_outcomes():
    from quantevo.p05l import digest
    summary=read(OUT/'summary.json')
    pairs=read(OUT/'pair_audit.json')
    result=read(OUT/'results.json')
    assert pairs['reexecuted'] and len(pairs['rows'])==16
    for x in pairs['rows']:
        assert x['record']==digest(OUT/'pairs'/(x['case']+'-'+x['arm']+'.json'))
    assert sum(x['micro'] for x in summary['billing'])==result['micro']==summary['live_micro']
    assert result['micro']==pairs['micro']+sum(x['total_micro'] for x in result['attempts'])
    assert summary['live_micro']<=10000000 and summary['cumulative_micro']<=20000000
    for row in result['attempts']:
        d=OUT/'runs'/row['task']
        assert digest(d/'audit.json')==summary['studies'][row['task']]['record']
        audit=read(d/'audit.json')
        assert row==audit['summary']
        for t in audit['experiments']:
            assert digest(d/(t['experiment']+'.py'))==t['code']
        if row['checks']['engineering']:
            assert read(d/'source.json')['package']==audit['package']['package']
            assert row['checks']['source_audit'] is False
        assert not row['valid_complete']
    assert read(OUT/'review_changes.json')['cases']['amount-l']['possible_review_regression']
