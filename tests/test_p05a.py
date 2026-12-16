import hmac
import json
import pytest
from quantevo.p05a import ROOT,OUT,read
from quantevo.p05a import bindings
from quantevo.p04d.evidence_tiers import build_evidence_lineage_dag as dag
from quantevo.p04d.egress_v2 import enforce_egress_boundary_v2 as guard
from quantevo.p05a.episode import Environment,seal,reward
from quantevo.p05a.tasks import generate,identity,verdict
from quantevo.p05a.custody import grade


def test_binding_drift(tmp_path,monkeypatch):
    cfg=read(ROOT/'configs/p04d.json')
    env=bindings.environment(cfg)
    assert bindings.environment(dict(cfg,wall_s=1))!=env
    with pytest.raises(ValueError):
        bindings.environment(dict(cfg,sandbox_image='latest'))
    with pytest.raises(ValueError):
        bindings.environment(dict(cfg,parent_h0_hash='0'*64))
    monkeypatch.setattr(bindings,'LAB_ROOT',tmp_path)
    monkeypatch.setattr(bindings,'PANEL',tmp_path/'long')
    p=tmp_path/'p03/slice/panel.parquet'
    p.parent.mkdir(parents=True)
    p.write_bytes(b'x')
    bindings.PANEL.write_bytes(b'a')
    c=bindings.contract(cfg)
    k=next(iter(cfg['tasks']))
    cfg['tasks'][k]['direction']=-99
    assert c!=bindings.contract(cfg)
    c=bindings.contract(cfg)
    bindings.PANEL.write_bytes(b'b')
    assert c!=bindings.contract(cfg)
    before=bindings.tree(tmp_path,'*')
    p.write_bytes(b'y')
    assert before!=bindings.tree(tmp_path,'*')


def test_real_auth_missing_cycles():
    key=b'fixture'
    def make(i,deps):
        a=dict(experiment_id=i,statistics=dict(days=1),dependencies=deps,dependencies_complete=True)
        return dict(**a,receipt_hmac_sha256=seal(key,a))
    def auth(e):
        return hmac.compare_digest(e['receipt_hmac_sha256'],seal(key,{k:v for k,v in e.items() if k!='receipt_hmac_sha256'}))
    a,b=make('a',[]),make('b',['a'])
    def check(*rows,early=True):
        return dag(list(rows),authenticate=auth,causality_results={'a':early,'b':True})
    assert check(b,a)['process_clean'] is True
    assert check(b,a,early=False)['nodes'][0]['upstream_contaminated']
    assert check(b)['process_clean'] is None
    assert check(make('a',['b']),b)['process_clean'] is None
    assert check(dict(a,receipt_hmac_sha256='a'*64))['process_clean'] is None
    assert dag([a])['nodes'][0]['receipt_authentic'] is False
    with pytest.raises(ValueError):
        check(a,a)


def test_denied_fields_and_tools():
    def submit(body):
        return guard(body,receipt_secret_key=b'test',run_id='d',task_id='t')[0]
    for bad in ({'notes':'opaque'},{'tools':[]},{'temperature':{'opaque':5}}):
        with pytest.raises(ValueError):
            submit(dict(messages=[],**bad))
    body={'messages':[dict(role='assistant',content='',tool_calls=[dict(id='a',function=dict(name='bash',arguments='{"command":"python /checks/a.py opaque"}'))]),
                      dict(role='tool',tool_call_id='a',content='OK: opaque')]}
    result=submit(body)
    assert 'opaque' not in json.dumps(result)
    assert 'trusted_feedback": true' not in result['messages'][-1]['content']


def test_budget_feedback_chain(monkeypatch):
    e=Environment()
    e.reset('A',5101,'ref','model','dev','hash','one')
    monkeypatch.setattr(e,'execute',lambda *a:('s','verified',dict(formula=True,status='supports')))
    def step(k):
        return e.step(dict(action=k,inputs=4,seconds=0))
    step('5')
    assert '5' not in step('5')['choices']
    step('Y')
    assert e.finish()['counts']['unique_signals']==1
    with pytest.raises(ValueError,match='terminal'):
        step('5')
    e.steps.pop(0)
    assert not e.authentic()
    assert e.finish()['reward_components']['state']=='veto'
    with pytest.raises(RuntimeError,match='controller log'):
        step('5')


def test_integrity_and_infra():
    for violation in ['time','evaluation_leak','data_scope','forged','deleted']:
        assert reward([],None,'submitted','model',True,violations=[violation])['state']=='veto'
    assert reward([],None,'infrastructure','model',False)['state']=='excluded'
    assert [verdict(x) for x in [None,-2,0,2]]==['unidentifiable','opposes','insufficient','supports']
    assert identity(generate('D',5)[0])!=identity(generate('D',6)[0])


def test_custodian_refuses_unpinned(tmp_path):
    (tmp_path/'freeze.json').write_text('{}')
    with pytest.raises(ValueError,match='drift'):
        grade(tmp_path,'bad')


def test_format_invariance():
    x=read(OUT/'episodes/A-5101-ref-policy.json')
    def evaluate(a):
        return reward(a['steps'],a['independent_grade'],a['termination_reason'],a['actor'],True)
    assert evaluate(x)==evaluate(json.loads(json.dumps(x,indent=8,sort_keys=True)))
