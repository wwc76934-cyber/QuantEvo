import json
import pytest
from quantevo.p05n import DESIGN,OUT
from quantevo.p05n.facts import compare,resolve,unit,SECTIONS
from quantevo.p05n.workbench import instructions,compile_pair,write
from quantevo.p05n.evaluate import structured,summarize
from quantevo.p05k.pilot import safe


def test_no_unknown_or_unavailable_metric_promotes():
    b=dict(roles={'main':'e'},metrics={'e':dict(x=float('nan'),y=None)})
    for expr in ['main.x gt 1','main.y gt 1','main.z lt 0','-','bad','main.x nope 0']:
        assert structured(expr,b)=='unknown'


@pytest.mark.parametrize('x',[-1,0,1])
def test_signed_turn(x):
    r={'main':'a'}
    m={'a':{'corr_low_turn60':x}}
    assert resolve('main.raw_turn',r,m)==-x
    assert compare('main.raw_turn not_ge 0',r,m)==(x>0)
    assert compare('main.raw_turn le 0',r,m)==(x>=0)


def test_relations():
    r={'bt':'q'}
    v={'q':dict(ir=-2,sharpe=1,beta=0)}
    assert not compare('bt.ir lt 0;bt.sharpe lt 0',r,v)
    assert compare('bt.ir lt bt.sharpe;bt.beta eq 0',r,v)
    assert unit('turnover')=='annual one-way multiple'
    assert unit('ann_return')=='decimal annual return'


def test_unknown_is_not_success():
    x=summarize([dict(id=1,ok=False),dict(id=2,ok=True)],['unknown','flag'])
    assert x['recall']==0 and x['worst_miss']==1 and x['fpr']==1 and x['unknown']==.5


def test_bound_interfaces():
    for q in DESIGN['questions'].values():
        for a in ('N','T'):
            s=safe(instructions(q,1.5,a))
            assert q in s and all(k in s for k in SECTIONS)
            assert 'signals.py' in s and 'discussion.json' in s
    assert len(set(sum(DESIGN['sequence'],[])))==14


def test_wrapped():
    src='def signals(d): return d["amount"],d["volume"]'
    for h in ('continuous','current'):
        a,b=compile_pair(src,dict(lookback=15,min_names=35,history=h))
        assert ('active.rolling(15' in a)==(h=='continuous')
        assert a.split('return a.where')[0]==b.split('return b.where')[0]
        compile(a,'fixture','exec')
    with pytest.raises(ValueError):compile_pair('def compute(d): return d',{})


def test_no_write_through_workspace_link(tmp_path):
    import os
    a=tmp_path/'original'
    a.write_bytes(b'preserve')
    os.link(a,tmp_path/'report.md')
    with pytest.raises(ValueError):write(tmp_path,'report.md','bad')
    assert a.read_bytes()==b'preserve'


def test_prior_gate(monkeypatch):
    from quantevo.p05k import pilot
    from quantevo.p05n import LAB
    monkeypatch.setattr(pilot,'LAB',LAB)
    monkeypatch.setenv('P05M_AUTHORIZED','8')
    monkeypatch.delenv('P05N_AUTHORIZED',raising=False)
    with pytest.raises(PermissionError):pilot.driver('research',strong=True)


def test_preview_is_explicit_and_seals_before_data(tmp_path):
    from quantevo.p05g.runtime import _observe_preregistration
    from quantevo.p05l.recovery import normalized
    from quantevo.p05n import digest,fingerprint
    from quantevo.p05n.workbench import seal
    question='成交股数'
    ws=tmp_path/'workspace'
    ws.mkdir()
    state=dict(arm='N',pair_preview=True,method_scope_v2=True,tools=[],question=question)
    notes=(OUT.parent/'p05m/runs/shares-m/notes.md').read_text('utf8')
    write(ws,'notes.md',notes)
    _observe_preregistration(tmp_path,state)
    assert not state['preregistration']['first_notes_utc']
    code='def signals(d): return d["volume"],d["volume"].diff()'
    write(ws,'signals.py',code)
    a,b=compile_pair(code,json.loads(notes))
    write(ws,'factor.py',a)
    key=fingerprint([normalized(a),digest(ws/'notes.md')])
    assert seal(tmp_path,state,'main',a,'changed')
    assert not seal(tmp_path,state,'main',a,key)
    assert state['preregistration']['preregistered_before_first_eval']
    write(ws,'notes.md',notes+' ')
    write(ws,'factor.py',b)
    key=fingerprint([normalized(b),digest(ws/'notes.md')])
    assert seal(tmp_path,state,'challenge',b,key)
    assert 'freeze together' in instructions(question,1.5,'N',preview=True)
    assert 'seal immediately' in instructions(question,1.5,'N')


def test_no_approval_from_partial_results():
    from quantevo.p05n import read
    table=read(OUT/'summary.json')
    assert table['tickets']==181 and table['micro']==3684234
    assert table['cumulative_micro']==14027472
    assert not table['unstarted'] and len(table['cases'])==14
    assert sum(r['level']==2 for r in table['cases'])==3
    assert not any(r['level']>2 or r['submitted'] for r in table['cases'])
    assert sum(r['local_denials'] for r in table['cases'])==1
    assert sum(r['calls'] for r in table['cases'])==163
    assert sum(r['micro'] for r in table['cases'])+table['diagnostic_micro']==table['micro']
