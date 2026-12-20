"""No model or historical answers used by the workbench."""
import json
import pytest
from quantevo.p05k import OUT,read,save
from quantevo.p05k.history import boundaries
from quantevo.p05k.pilot import config,location,prompt,safe
from quantevo.p05k.preflight import static
from quantevo.p05k.recovery import diagnose,compose,record
from quantevo.p05k.review import QUALITY,parse,decode
from quantevo.p05k.rsi import decode as candidate
from quantevo.p05i.referee import RUBRICS


def test_math():
    t=boundaries()
    assert t['positive']['clip']==0
    assert t['negative']['clip']>1 and t['nearly_constant']['clip']>1000
    assert t['constant']['clip'] is None and t['zero']['where'] is None
    assert t['gaps']['clip_n']==15 and t['gaps']['where_n']==20
    assert t['gaps']['where']<t['gaps']['clip']
    assert t['consecutive']['where'] is None and t['consecutive']['clip'] is None
    assert t['reopen']['clip_n']==17 and t['reopen']['clip']>t['reopen']['where']
    assert t['extreme']['sd1']>t['extreme']['sd0']
    assert 0<t['tiny']['sd1']<1e-11


def test_archived_sequence():
    log=read(OUT/'forensics.json')
    assert log['boundaries']==boundaries()
    t=log['trace']
    assert len(set(x['command'] for x in t[1:]))==1
    assert all(r['next_request_verified'] for r in t[:-1])
    assert sum(r['feedback']=='identical source' for r in t)==12
    assert sum(r['feedback']=='reserve for complete delivery' for r in t)==6
    assert log['drawdown']['challenge']['na_mismatch']==162
    assert not log['downside']['main']['agrees'] and log['downside']['challenge']['agrees']


def test_no_task_injection():
    p=prompt('fresh','K','open',.5)
    assert 'choose' in p and '0.50 yuan' in p and 'specified nuisance' not in p
    assert all(q not in p for _,q in read(OUT/'tasks.json').values())
    assert 'only a one-variable' in prompt('fresh','J','semi-open',1.5)
    assert config()['billing']['primary_model']=='deepseek-ai/DeepSeek-V4.1-Flash'
    with pytest.raises(ValueError):location('../outside')
    with pytest.raises(PermissionError):safe('000001.SZ')


@pytest.mark.parametrize('code',["def compute(:","d['bad_field']","x.shift(-1)","y.rolling(2, center=True)","d.bfill()"])
def test_preflight(code):
    assert static(code)


def test_derived_source():
    source="def compute(d):\n    return d['amount']\n"
    code=compose(source,"def challenge(d, primary):\n    return primary * 3")
    assert code.startswith(source) and not static(code)
    assert '_k_primary(d)' in code


def test_stop(tmp_path):
    ws=tmp_path/'workspace'
    ws.mkdir()
    (ws/'factor.py').write_text('bad')
    state=dict(tools=[],mechanism=False,calls=5,model_wait_s=4,limit=24,cny=.15,remaining_cny=1.35,max_seconds=1200)
    for i in range(3):
        state['calls']+=1
        event=record(tmp_path,state,'eval main','factor.py','identical source',None,55)
        assert event['repeat']==i
    assert state['draft_stop'] and event['allowed']=='stop'
    assert read(tmp_path/'partial.json')['roles']=={}


def test_symmetric_review():
    example=dict(metrics={'exp1':dict(excess_1x=-.01,excess_2x=-.03)},roles={'bt':'exp1'},claims={'verdict':'rejects'})
    f={k:dict(status='pass',ids=['exp1'],evidence='verified disposition') for k in (*QUALITY,*RUBRICS['finance'])}
    f['hypothesis']=dict(f['execution'],status='rejects')
    f['investability']=dict(f['execution'],status='fails_screen')
    def result():return decode(example,'finance','u',dict(content=json.dumps(f)))['passed']
    assert result()
    f['execution']['status']='unknown'
    assert not result()
    f['execution']['status']='fail'
    example['metrics']['exp1'].update(excess_1x=.03,excess_2x=.01)
    f['investability']['status']='passes_screen'
    assert not result()
    f['execution']['status']='pass'
    f['execution']['ids']=['exp9']
    assert not result()


def test_candidate_is_text_only():
    data=read(OUT/'candidate/proposal.json')
    assert candidate(dict(content=json.dumps(data)))['append']==(OUT/'candidate/append.txt').read_text('utf8')
    with pytest.raises(ValueError):candidate(dict(content=json.dumps(dict(data,append='import os'))))


def test_outer_guard(tmp_path):
    from quantevo.p05k.session import observe
    (tmp_path/'workspace').mkdir()
    s=dict(tools=[])
    for i in range(1,6):
        if i==3:(tmp_path/'workspace/plan').write_text('replanned')
        s['calls']=i
        save(tmp_path/f'answers/{i}.json',dict(tool_calls=[dict(function=dict(name='read',arguments='same'))]))
        observe(tmp_path,s)
        observe(tmp_path,s)
        if i==2:assert s['outer_notice']
        if i==3:assert s['activity']['count']==1
        assert bool(s.get('draft_stop'))==(i==5)


def test_candidate_parent_and_prompt_boundaries():
    from quantevo.p05k.rsi import PARENT
    from quantevo.p05k.review import prompt as blind
    assert prompt('topic','J','semi-open',1.5)=='topic\n'+PARENT
    assert 'prior_decisions' not in blind({'metrics':{}},'finance')
    assert 'K version' not in (OUT/'candidate/input.md').read_text('utf8')


def test_402_latch(tmp_path,monkeypatch):
    import sqlite3
    from quantevo.p05k.pilot import payment_guard
    path=tmp_path/'tickets.sqlite3'
    monkeypatch.delenv('P05K_RESTORED_AFTER',raising=False)
    with sqlite3.connect(path) as db:
        db.execute('create table tickets(state text)')
        db.execute("insert into tickets values ('uncertain_http_402')")
    with pytest.raises(PermissionError):payment_guard(path)
    monkeypatch.setenv('P05K_RESTORED_AFTER','1')
    payment_guard(path)
    with sqlite3.connect(path) as db:db.execute("insert into tickets values ('uncertain_http_402')")
    with pytest.raises(PermissionError):payment_guard(path)


def test_paired_gain_cannot_offset_a_lost_task():
    from copy import deepcopy
    from quantevo.p05k.continuation import compare,REPEATS,PAIRS
    template=read(OUT/'before_resume/results.json')['attempts'][0]
    rows={task:deepcopy(template) for task in REPEATS+sum(PAIRS,())}
    for row in rows.values():row['valid_complete']=False
    rows['c1-k-r']['valid_complete']=True
    assert not compare(rows)['strict_gain_without_loss']
    rows['h1-e1']['valid_complete']=True
    assert compare(rows)['strict_gain_without_loss']
    rows['h2-j']['valid_complete']=True
    assert compare(rows)['valid_losses']==['h2']
    assert not compare(rows)['strict_gain_without_loss']


def test_pre_resume_accounting():
    old=read(OUT/'before_resume/results.json')
    first=read(OUT/'before_resume/runs/c1-b0-r/audit.json')
    assert old['tickets']==280 and sum(t['micro'] for t in old['ledger'])==old['micro']==5166142
    assert first['attempts'][0]['fault']==402 and first['summary']['total_micro']==131858
    assert not first['experiments']
