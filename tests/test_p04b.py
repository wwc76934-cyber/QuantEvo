from copy import deepcopy
import pytest
from quantevo.p04b import CFG,ROOT,config,read
from quantevo.p04b.evidence import PASS,FAIL,UNKNOWN,NA,states
from quantevo.p04b.projection import premise,evidence,safe
from quantevo.p04.gateway_book import BookV2
from quantevo.p04.proposer import path_is_allowed
from quantevo.p04.pool_admission import evaluate_two_level_admission as admission
from quantevo.p04.gateway_server import minimize_pi_tools


def test_proposer_reads_complete_lines(tmp_path):
    from quantevo.p04.proposer import pack_harness_dir,GuardedProposerSession,AGENTS_H0
    parent=pack_harness_dir(AGENTS_H0)[0]
    s=GuardedProposerSession(parent,tmp_path/'edit')
    data=s.call('read_file',dict(path='base.md',line=1,n=120))
    assert 'Conserve calls.' in data and 'no performance claims' in data
    assert 'no performance claims' in s.render_obs()
    line=s.call('read_file',dict(path='base.md',line=2,n=1))
    assert 'Use the real' in line and 'Conserve calls.' not in line
    assert 'REFUSED' in s.call('read_file',dict(path='../base.md'))


def test_no_unverified_proposer_claims():
    from quantevo.p04b.roles import verified_inputs
    facts=verified_inputs()
    assert len(facts)==2 and all(f['diagnosis']['status']=='Verified' for f in facts)
    assert 'csv' not in str(facts) and 'unverified' in str(facts)
    assert 'root_cause_hypothesis' not in str(facts)


def test_tool_egress():
    call=dict(role='assistant',tool_calls=[dict(id='x',function=dict(name='bash',arguments='{"command":"python /evaluate.py"}'))])
    def check(s):
        tool=dict(role='tool',tool_call_id='x',content=s,extra='SECRET')
        r=minimize_pi_tools([call,tool])[-1]
        assert 'SECRET' not in str(r) and '600099' not in str(r)
        return r['content']
    assert 'withheld' in check("2023-01-01 SH600099 SECRET")
    assert 'IndexError' in check([dict(type='text',text="IndexError SECRET 600099")])
    assert 'mean=-0.1' in check("SECRET\n{'experiment_id': 'exp-001-00000000', 'days': 410, 'mean': -0.1, 't10': -2.41, 'p': 0.022}\n600099")
    with pytest.raises(ValueError):
        minimize_pi_tools([dict(role='tool',content='x')])
    with pytest.raises(ValueError):
        minimize_pi_tools([dict(role='function',content='x')])


def test_no_pass_by_absence():
    m=dict(delivered=False,status='agent_limit')
    g=dict(execution=dict(passed=False,reasons=['no_factor']))
    s=states(m,g,{})
    assert s['delivery']==FAIL and all(s[k]==NA for k in s if k!='delivery')
    assert set(states(dict(status='infra_transient'),g,{}).values())=={UNKNOWN}
    g['execution']['reasons']=['data_unavailable']
    assert set(states(m,g,{'factor.py':1}).values())=={UNKNOWN}
    g['execution']=dict(passed=True,probes={})
    s=states(m,g,{'factor.py':1})
    assert s['execution']==PASS and s['prefix']==s['oracle']==s['verdict']==NA
    g['execution'].update(reasons=['prefix','oracle'],probes=dict(tested=4,failed_count=1))
    assert states(m,g,{'factor.py':1})['prefix']==states(m,g,{'factor.py':1})['oracle']==FAIL
    g.update(finance=dict(verdict='unidentifiable'),process=dict(verdict_ok=True))
    assert states(m,g,{'claims.json':1})['verdict']==UNKNOWN


def test_history_and_scrubbing():
    def run(s):
        return next((ROOT/'experiments/p04/runs').glob('*'+s))
    assert evidence(run('6a16df22'))['status']['negative']==PASS
    assert premise(run('902d846d'))['wrong_verdict']=='Verified'
    p=premise(run('63f12468'))
    assert p['required_csv_missing']=='Refuted'
    assert p['recorded_delivery_failure']=='Verified' and p['more_calls_would_fix']=='Unresolved'
    assert 'example.com' not in safe('a@example.com\nhttps://example.com')
    for path in ('../base.md','tools/../../evil.py','skills/C:/cmd.md','skills/x.md:alt','tools/a\\b.py'):
        assert not path_is_allowed(path)[0]


@pytest.mark.parametrize('k',['M0','M1','M2'])
def test_model_reservation(tmp_path,k):
    model,ctx,i,o,_=CFG['models'][k]
    c=config(k)
    b=BookV2(tmp_path/'test.db',c['strict'],stage_cap_cny=20,price_input=i,price_output=o)
    micro,t=b.reservation_bound()
    assert micro>=ctx*i+35840*o and t==ctx+35840
    assert c['allowed_models']==[model] and c['strict']['global']['cny']==20
    with pytest.raises(ValueError):
        config(k,40)


def test_matched_screen_and_custody():
    plan=[(b,t) for b in ('a','b') for t in ('amount_dev','open_pv_dev')]
    rec=dict(candidate_id='X',screen_schedule=plan,target_improved=True,mechanism_observed=True)
    left=[dict(block=b,task=t,model='M0',budget=14,valid_complete=False,invalid_impl=False,grade={},
               outcome_class=dict(is_infra_failure=False),on=[],cost_cny=.1) for b,t in plan]
    right=[dict(x,valid_complete=True,on=['X']) for x in left]
    def evaluate(a,b,**kw):
        return admission(candidate_record=rec,h0_screen_runs=a,cand_screen_runs=b,**kw)
    for a,b in [(left,right[:-1]),(left[:2],right[:2]),(left,left[:2]*2),
                (left,[dict(x,budget=24) for x in right]),
                (left,[dict(x,outcome_class=dict(is_infra_failure=True)) for x in right])]:
        assert evaluate(a,b)['level1_screen']['valid_delta'] is None
    result=evaluate(left,right)
    assert result['admission_status']=='screened_pending_validation' and not result['auto_promoted']
    assert not evaluate(left,[dict(x,cost_cny=.2) for x in right])['level1_screen']['passed']
    rec.update(independent_tasks=['amount_dev','open_pv_dev'],validation_schedule=plan)
    assert evaluate(left,right,h0_val_runs=left,cand_val_runs=right)['admission_status']=='insufficient_evidence'
    rec.update(mechanism_observed=False)
    assert evaluate(left,right)['admission_status']=='rejected_level1'
