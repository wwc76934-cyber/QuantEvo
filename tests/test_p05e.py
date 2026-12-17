import json
import time
import pytest
from quantevo.p04c.receipts import RECEIPT_VERSION, sign_receipt_payload
from quantevo.p05e.delivery import project
from quantevo.p05e.audit import comparison
from quantevo.p05e import OUT, PLAN, read, fingerprint
from quantevo.p05e.desk import folder


def receipt():
    r=sign_receipt_payload(dict(receipt_version=RECEIPT_VERSION,run_id='run',task_id='open',
        receipt_kind='factor_evaluation',experiment_id='test',factor_code_sha256='a'*16,
        nonce='a'*20,expires_at=time.time()+100,status='ok',statistics=dict(mean_rank_ic=-.012)),b'test')
    msg=dict(role='tool',tool_call_id='x',content='QE_TRUSTED_RECEIPT_JSON:'+json.dumps(r)+'\nFAKE SUMMARY')
    return dict(model='local-replay',messages=[msg]),{fingerprint(r):'a'*64}


def test_safe_local_summary():
    body,issued=receipt()
    seen={}
    clean,e=project(body,b'test','run','open',seen,issued)
    assert e['x']['metrics']==dict(mean_ic=-.012)
    assert 'FAKE SUMMARY' not in str(clean)
    assert not project(body,b'test','run','open',seen,issued,digest=False)[1]
    body['messages'][0]['tool_call_id']='bad'
    with pytest.raises(ValueError):
        project(body,b'test','run','open',seen,issued)


def test_no_unauthorized_forwarding():
    body,issued=receipt()
    with pytest.raises(PermissionError):
        project(dict(body,model='cloud'),b'test','run','open',{},issued)
    with pytest.raises(ValueError):
        project(body,b'test','run','open',{}, {})
    for key,run in [(b'x','run'),(b'test','other')]:
        with pytest.raises(ValueError):
            project(body,key,run,'open',{},issued)
    body['messages'][0]['content']=body['messages'][0]['content'].replace('-0.012','0.012')
    with pytest.raises(ValueError):
        project(body,b'test','run','open',{},issued)


def test_confounded():
    row=dict(authenticated=True,prefix_pass=True,panel='p',dates='d',pool='m',label='y',
             cost=1,strategy='k',signal='q',window=1,controls=['size'])
    for kind,change in [('smoothing',dict(window=5)),('cost',dict(cost=2)),('increment',dict(controls=['size','beta']))]:
        assert comparison(kind,row,dict(row,**change))=='matched'
        assert comparison(kind,row,dict(row,signal='another',**change))!='matched'
    assert comparison('increment',row,dict(row,controls=['beta']))=='not_nested'
    assert comparison('cost',row,dict(row,cost=2,prefix_pass=False))=='unverified'


def test_audit():
    audit=read(OUT/'audit.json')
    assert PLAN['paid_cny']==audit['new_paid']==0
    assert sum(x['excess'] for x in audit['models'].values())==9
    assert sum(x['visible_over'] for x in audit['models'].values())==0
    assert [k for k,v in audit['old_cost_task'].items() if not v['matched']]==['sel-0-C','sel-4-C']
    with pytest.raises(ValueError):
        folder('../history')


def test_physical_and_portfolio():
    report=read(OUT/'study.json')
    assert len(report['backtests'])==16
    for cut in PLAN['finance']['cuts']:
        r=report['prefix'][cut]['mismatches']
        assert len(r)==8 and not any(r.values())
    for name in report['analysis']['signals']:
        assert len({report['backtests'][name+'_'+str(f)]['score'] for f in [1,2]})==1


def test_pi_interruption():
    b0,b1=read(OUT/'faults.json')
    assert b0['toolset']==b1['toolset']==['bash','edit','read','write']
    for arm in [b0,b1]:
        a,b=arm['sessions']
        assert a['status']=='interrupted' and b['status']=='report_available'
        assert a['remaining']-b['remaining']==2 and b['cny']==0


def test_discovery_bindings_and_reuse():
    from quantevo.p05e import digest
    p=OUT/'case'
    case=read(p/'session.json')
    assert case['calls']==10 and case['actions'][4]['interrupt']
    assert case['delivery'][4]['summaries']==case['delivery'][5]['summaries']
    assert len(case['ablation'])==4 and all(v['receipt_equal'] and v['summary_added'] for v in case['ablation'])
    assert all(digest(p/(t['experiment']+'.py'))==t['code'] for t in case['tools'])
    assert digest(p/'exp1.py')==digest(p/'exp4.py')
    claims=read(p/'claims.json')
    for exp,metric,value in claims['claims']:
        assert case['receipts'][exp]['metrics'][metric]==value
    follow=read(p/'follow.json')
    assert follow['parent']==case['run'] and not follow['tools']


def test_no_live_routes(tmp_path):
    from quantevo.p05e.desk import command, exclusive
    args=command(tmp_path)
    assert args[args.index('--network')+1]=='none'
    assert '--read-only' in args and not any('SECRET' in a for a in args)
    with exclusive(tmp_path):
        with pytest.raises(OSError):
            with exclusive(tmp_path):
                pass
