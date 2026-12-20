"""Offline P05-I regressions. No panel, cloud, ledger or raw traces required."""
import json
import numpy as np
import pandas as pd
import pytest

from quantevo.p05i import OUT,read,digest
from quantevo.p05i import control
from quantevo.p05i.binding import bind
from quantevo.p05i.finalize import REQUIRED,complete
from quantevo.p05i.referee import parse,RUBRICS
from quantevo.p05i.verify import gates,compare
from quantevo.p05i.precheck import consistency,inference_errors


def test_archive():
    frozen=read(OUT/'h_failure_replay.json')
    assert len(frozen)==16
    assert sum(r['projected'] for r in frozen.values())==362
    assert sum(r['authenticated'] for r in frozen.values())==88
    assert sum(r['typed'] for r in frozen.values())==426
    assert frozen['h-3-H1']['binding_only_errors']==['unavailable exp2.full_ctrl_t']
    assert not frozen['h-1-H1R']['binding_only_errors']


def test_disjoint_roles():
    item=dict(name='eval',role='main',experiment='exp1',eligible=True,reuse=False)
    second=dict(item,role='challenge',experiment='exp2')
    for defect in [dict(eligible=False),dict(reuse=True),dict(duplicate_of='exp1'),dict(different_sample=True)]:
        assert control.roles(dict(tools=[item,second|defect]))=={'main':'exp1'}


def test_signal_and_sample():
    x=pd.DataFrame([[.5,0,.5],[3,2,1]])
    a=x.notna()
    assert control.signal_fp(x,a)==control.signal_fp(x*3+1,a)
    y=x.copy()
    y.iloc[0,1]=np.nan
    assert control.sample_fp(y,a)!=control.sample_fp(x,a)
    assert control.signal_fp(y,a)!=control.signal_fp(x,a)
    assert control.sample_fp(-x,a)==control.sample_fp(x,a)
    assert control.signal_fp(-x,a)!=control.signal_fp(x,a)


def test_binding():
    r={'exp1':dict(receipt_kind='strategy_backtest',data_snapshot_sha256='snap',
        backtest={'fee_2x_ann_excess':-.02})}
    def render(text):
        return bind('words '*80+text,r,{'exp1':'code'},{})
    text,cells,errors=render('{{exp1.excess_2x}}')
    assert text.endswith('-2.0000%') and not errors
    assert cells[0]['unit']=='decimal' and cells[0]['source_code_hash']=='code'
    assert not render(' beta 为 60 日滚动估计')[2]
    assert render(' beta 为 60')[2]
    for bad in ('{{exp1.fake}}','{{exp2.excess_2x}}','{{exp1.excess_2x}}%',
                '−{{exp1.excess_2x}}','exp1 excess_2x = 2%', 'exp1 mean_ic=1','0.1234'):
        assert render(bad)[2]


def test_stop_only_on_complete(tmp_path,monkeypatch):
    ws=tmp_path/'workspace'
    ws.mkdir()
    s={'calls':7}
    (ws/'claims.json').write_text('{}')
    control.checkpoint(tmp_path,s,4)
    assert 'submitted' not in s
    (ws/'report.md').write_text('test')
    monkeypatch.setattr(control,'inspect',lambda *_:(['missing gate'],{}))
    control.checkpoint(tmp_path,s,5)
    assert 'submitted' not in s
    monkeypatch.setattr(control,'inspect',lambda *_:([],{'x':1}))
    control.checkpoint(tmp_path,s,6)
    control.checkpoint(tmp_path,s,8)
    assert s['submitted']['seconds']==6 and len(s['submission_checks'])==2


def test_joint_negative_and_missing():
    main=dict(mean_ic=.01,nw_t10=2,early_ic=.02,mid_ic=.01,late_ic=.03,partial_ic=.01,
              partial_t=2,full_ic=.01,full_ctrl_t10=2)
    bt=dict(excess_1x=.1,excess_2x=.01)
    roles=dict(main='a',challenge='b',bt='c')
    def run():
        return control.tests({'mechanism':False},roles,{'a':main,'b':main,'c':bt})
    assert all(run().values())
    bt['excess_2x']=0
    assert not run()['portfolio']
    del main['full_ctrl_t10']
    with pytest.raises(KeyError):run()


@pytest.mark.parametrize('role',list(RUBRICS))
def test_review_requires_coverage(role):
    item={'pass':True,'ids':['exp1'],'evidence':'detailed finding on exp1'}
    obj=dict.fromkeys(RUBRICS[role],item)
    assert parse(json.dumps(obj),role,{'exp1'})==obj
    with pytest.raises(ValueError):parse(json.dumps(obj),role,{'exp1','exp2'})
    item['pass']=1
    with pytest.raises(ValueError):parse(json.dumps(obj),role,{'exp1'})


def test_no_promotion_by_single_flags():
    flags=dict.fromkeys(REQUIRED,True)
    assert complete(flags)
    for k in REQUIRED:
        assert not complete(flags|{k:False})
        assert not complete({i:v for i,v in flags.items() if i!=k})
    x={'status':'ok','statistics':{'days':7}}
    assert not compare(x,x|{'reuse':True})
    assert not compare(x,x|{'statistics':{'days':8}})


def test_veto_regressions():
    for task in ['volume','liquidity']:
        p=OUT/'runs'/task
        a=read(p/'audit.json')
        g=gates({'mechanism':False},a['roles'],read(p/'replication.json'))
        assert g['common_sample']==(task=='liquidity')
        assert not a['summary']['valid_complete']
        for t in a['experiments']:
            assert digest(p/(t['experiment']+'.py'))==t['code']


def test_presubmission_check_on_frozen_reports():
    for task in ['impact','breadth','volshift']:
        p=OUT/'runs'/task
        main=read(p/'audit.json')['experiments'][0]['metrics']
        raw=(p/'raw.md').read_text(encoding='utf8')
        assert consistency(raw,main),task
    mixed=dict(early_ic=-.1,mid_ic=.00227,late_ic=-.001)
    assert consistency('主信号三期 IC 均非正',mixed)
    assert not consistency('主信号早期负、中期正、晚期负。',mixed)
    assert not consistency('挑战三期 IC 均非正。',mixed)


def test_study_frozen():
    study=read(OUT/'study11.json')
    assert study['valid']==0 and len(study['attempts'])==11
    assert study['i_micro']==3658464 and study['h_micro']==8880804
    for row in study['attempts']:
        assert read(OUT/'runs'/row['task']/'audit.json')['summary']==row


def test_receipt_origin_and_extended_units():
    p=OUT/'runs'/'intraday'
    a=read(p/'audit.json')
    byid={r['experiment']:r for r in a['experiments']}
    cells=read(p/'bindings.json')
    for c in cells:
        r=byid[c['experiment_id']]
        assert c['source_code_hash']==r['code'] and c['receipt_fingerprint']==r['source']
        assert c['signed_value']==r['metrics'][c['metric_name']]
    assert {'days','coverage','causal_high_vol_ic','turnover','implied_turnover','sharpe'}<={c['metric_name'] for c in cells}
    assert a['summary']['checks']['semantic'] is False


def test_poststudy_detection_and_review_veto():
    p=OUT/'runs'/'efficiency'
    a=read(p/'audit.json')
    challenge=a['experiments'][1]
    raw=(p/'raw.md').read_text('utf8')
    errors=inference_errors(raw,dict(statistics=dict(period_mean_rank_ic=challenge['periods'])))
    assert len(errors)==2
    assert a['summary']['checks']['semantic'] and a['summary']['checks']['finance']
    assert not a['summary']['valid_complete']
    assert not inference_errors('分期点估计不能判断差异显著性。',{})


def test_cost_and_scope():
    study=read(OUT/'study11.json')
    results=read(OUT/'results.json')
    validation=results['validation']
    assert {r['task'] for r in validation}=={'efficiency','location'}
    assert results['validation_micro']==sum(r['research_micro']+r['review_micro'] for r in validation)
    assert results['i_micro']==study['i_micro']+results['validation_micro']<=11110000
    assert results['total_micro']==results['i_micro']+results['h_micro']<=20000000
    assert all(fee>0 for run,n,fee in results['fully_reserved_interruptions'])
