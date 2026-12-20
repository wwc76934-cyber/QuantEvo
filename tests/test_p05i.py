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
