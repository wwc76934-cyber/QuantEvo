import sqlite3
import time
import pytest
from quantevo.p05c.session_c5 import build_p05c_gw_cfg
from quantevo.p05c.gateway_c5 import ScopedBook
from quantevo.p05c.workspace_v2 import PersistentWorkspaceManager
from quantevo.p05d import ROOT,OUT,read,fingerprint
from quantevo.p05d.evidence import verify,fields,process
from quantevo.p05d.quota import bind,reconcile
from quantevo.p05d.arena import grade,experiment


def test_quota_shared_gateway_and_resume(tmp_path):
    db=tmp_path/'test.db'
    cfg=build_p05c_gw_cfg(read(ROOT/'configs/p05c.json'),'R_GLM53F',run_calls=26,run_cny=8,stage_cap_cny=15)
    b=ScopedBook(db,cfg['strict'],stage_cap_cny=15,price_input=.8,price_output=2.8)
    def dispatch(n):
        b.reserve_for_request(run=n,task='a',block='b',model='zai-org/GLM-5.3-Flash',deadline=time.time()+60,
            req=dict(messages=[dict(role='user',content='test')]))
    bind(db,'x','a',2,family='same',original=3)
    dispatch('x')
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE calls SET state='transient_error',cost=0")
    dispatch('x')
    with pytest.raises(ValueError,match='task_attempt'):
        dispatch('x')
    bind(db,'y','a',1,family='same',original=3)
    dispatch('y')
    bind(db,'z','a',1,family='same',original=3)
    with pytest.raises(ValueError,match='task_attempt'):
        dispatch('z')
    with pytest.raises(ValueError):
        bind(db,'q','a',4,family='same',original=4)
    assert reconcile(db,'x')['attempts']==2
    assert reconcile(db,'y')['uncertain_or_open']==1


def test_resume_under_four_repeat(tmp_path):
    m=PersistentWorkspaceManager(tmp_path)
    folder,state=m.create('a',call_budget=3)
    for n in range(3):
        r=dict(run_id=str(n),calls_used=1,workspace_dir=str(tmp_path))
        for i in range(2):
            m.snapshot_run_into_state(folder,r,mode='resume')
        if n<2:
            assert m.prepare_execution_plan(state['workspace_id'],mode='resume')['call_budget']==2-n
    with pytest.raises(ValueError,match='no_remaining'):
        m.prepare_execution_plan(state['workspace_id'],mode='resume')


def test_receipt_binding():
    r=dict(experiment_id='a',factor_code_sha256='a'*64,statistics=dict(mean_rank_ic=-.03,nw_t10=-.03))
    c=dict(code='a'*64,metric='mean_ic',direction='negative',source=fingerprint(r),value=-.03,id='a',unit='unitless')
    assert verify(c,r,expected_code='a'*64,authenticated=True)=='verified'
    for patch in [dict(id='b'),dict(code='z'),dict(unit='percent'),dict(source='z'),dict(value=.03),dict(direction='positive')]:
        assert verify({**c,**patch},r,expected_code='a'*64,authenticated=True)!='verified'
    assert verify(c,r,expected_code='a'*64,authenticated=False)=='unknown'
    assert fields(dict(statistics=dict(mean=0,t10=None)))=={'mean_ic':0}
    step=process(dict(time=3,hypothesis='A'),dict(time=2,hypothesis='A',code='b'),None,None,r)
    assert step==dict(prior=False,reuse=False)


def test_resume_rejects_stale_evidence(tmp_path):
    m=PersistentWorkspaceManager(tmp_path/'manager')
    folder,state=m.create('same',call_budget=2)
    (tmp_path/'factor.py').write_text('signal=1')
    m.snapshot_run_into_state(folder,dict(run_id='a',calls_used=1,workspace_dir=str(tmp_path)),mode='initial')
    assert m.create('same',call_budget=2)[0]!=folder
    (folder/'state/factor.py').write_text('signal=2')
    with pytest.raises(ValueError,match='drift'):
        m.prepare_execution_plan(state['workspace_id'],mode='resume')


def test_model_grade_false_id_and_wrong_sign():
    a=dict(signal='interaction',smooth=1,hypothesis='test')
    r=experiment('cost',4,a)
    assert grade([a,a,dict(id='other')],[r])['fatal']
    bad=dict(id=r['experiment_id'],metric='full_ctrl_t10',value=-r['statistics']['incremental_ols']['resid_full_ctrl_nw_t10'],direction='negative')
    assert not grade([a,a,bad],[r])['tests']['grounded']


def test_archive_and_schedule():
    b=read(OUT/'behavior.json')
    assert b['n']>1000 and b['wrong']==118
    plan=read(OUT/'protocol.json')
    rank=[s.index('P')<s.index('C') for s in plan['order']]
    assert all(i!=j for i,j in zip(rank[:4],rank[4:]))
    assert all(sorted(x)==list('CPS') for x in plan['order'])


def test_full_file_live_binding(tmp_path):
    import pandas as pd
    from quantevo.p04c.receipts import sign_receipt_payload,RECEIPT_VERSION
    from quantevo.p05d.witness import economic_key,witness
    from quantevo.p05d import digest
    p=tmp_path/'factor.py'
    p.write_bytes(b'x')
    r=sign_receipt_payload(dict(receipt_version=RECEIPT_VERSION,run_id='r',task_id='t',expires_at=time.time()+60,
        nonce='0'*32,status='ok',factor_code_sha256=digest(p)[:16]),b'fixture')
    assert witness(p,r,b'fixture','r','t')['verified']
    assert not witness(p,r,b'wrong','r','t')['verified']
    p.write_bytes(b'y')
    assert not witness(p,r,b'fixture','r','t')['verified']
    x=pd.DataFrame([[1,3,2],[4,4,3]])
    assert economic_key(x)==economic_key(2*x+1)!=economic_key(-x)


def test_delivery_not_activation_or_context_repetition():
    from quantevo.p05d.delivery import exposure
    marker = '[evidence-digest]'
    events = [dict(message=dict(toolCallId=k,content=marker)) for k in ['a','b','c']]
    request = dict(messages=[dict(role='tool',tool_call_id=k,content=s)
                             for k,s in [('a',marker),('b','receipt only')]])
    counts = exposure(events,[request,request])
    assert counts['digest']==3 and counts['digest_forwarded']==1
    assert counts['digest_absent']==counts['digest_unobserved']==1


def test_smoothing_requires_matched_signal():
    from quantevo.p05d.supplement import paired_smoothing
    actions = [dict(signal='momentum',smooth=i) for i in [1,5]]
    evidence = [dict(net_daily=0)]*2
    assert paired_smoothing(actions,evidence)
    assert not paired_smoothing(actions,evidence[:1])
    actions[0]['signal']='reversal'
    assert not paired_smoothing(actions,evidence)


def test_coding_fixtures_keep_prefix():
    from quantevo.p05d.coding import fixtures
    cases=list(fixtures('pit'))
    for (a,b),(c,d) in zip(cases[::2],cases[1::2]):
        assert list(zip(a,b))==[(x,y) for x,y in zip(c,d) if x['t']<=9]
    assert all(len(rows)==len(expected)==24 for rows,expected in fixtures('fees'))


def test_closed_book_and_actual_charge():
    from quantevo.p05d.provider import DS,reserve
    with pytest.raises(PermissionError,match='closed'):
        reserve('model',DS,'x',1,1,{'max_tokens':50})
    ledger=read(OUT/'accounting.json')
    verdict=read(OUT/'decision.json')
    assert sum(x['cost'] for x in ledger['calls'])==verdict['conservative_micro']<15550000
    assert ledger['combined_micro']==verdict['combined_micro']<50000000
    assert ledger['calls'][-1]['state']=='bound'
    assert ledger['calls'][-1]['cost']>ledger['calls'][-1]['upper_bound']
    assert read(OUT/'result.json')['selection']['level2'] is False
