"""Offline control and adversarial interpretation tests. No cloud or panel required."""
from copy import deepcopy
import json
import pytest
from quantevo.p05j import facts,review,read,OUT,IOUT,fingerprint
from quantevo.p05i.referee import RUBRICS


def record(i):
    t=read(IOUT/'runs/efficiency/audit.json')['experiments'][i]
    return {'statistics':{'days':t['metrics']['days'],'period_mean_rank_ic':t['periods']}}


def test_period_authentication():
    r=record(1)
    assert facts.periods(r)['early']['nw_t10']==-3.304
    r['statistics']['days']+=1
    with pytest.raises(ValueError):facts.periods(r)
    r=record(0)
    r['statistics']['period_mean_rank_ic']['late_2022_2025']['nw_t10']=float('nan')
    with pytest.raises(ValueError):facts.periods(r)


@pytest.mark.parametrize('text',[
    '挑战因子三个子期均不显著。','高波动股票中结果更负。',
    '主信号的负向预测几乎全部来自 ret5 的线性暴露。',
    '残差化后预测力消失。','三期 IC 均为正。','负向关系不依赖短期反转。'])
def test_adverse(text):
    assert facts.issues(text,record(0),record(1))


@pytest.mark.parametrize('text',[
    '三个子期 IC 均为正：未通过。','主因子三个子期均为负。',
    '残差实验不能证明效应全部来自反转。','高波动日期的点估计较低。',
    '无法排除短期反转解释。','不能从单期的 t 值断言期间差异显著。'])
def test_clean(text):
    assert not facts.issues(text,record(0),record(1))


def test_frozen_replay():
    archive=read(OUT/'historical.json')
    assert len(archive)==9
    for k in ['breadth','efficiency','liquidity','impact','trend']:
        assert archive['i-'+k]['flags']
    assert not archive['i-volume']['flags']


def test_independent_reader():
    obj={k:{'pass':True,'ids':['exp1','exp2'],'evidence':'Each item must mention the actual evidence.'}
         for k in RUBRICS['semantic']}
    data=dict(metrics=dict(exp1={},exp2={}))
    check=lambda:review.decode(data,'draft','j-mock',dict(content=json.dumps(obj)))
    assert check()['passed']
    obj['limits']['pass']=False
    assert not check()['passed']
    obj['limits']['pass']=True
    obj['limits']['ids']=['exp999']
    assert not check()['passed']
    for a in [{'fault':504},{'content':'{}'},{'content':'not JSON'}]:
        assert not review.decode(data,'draft','j-mock',a)['passed']


def test_correction_immutable(monkeypatch):
    # Windows packaged Python may allocate a 190-character pytest temporary path.
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from quantevo.p05j import LAB
    LAB.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=LAB) as short:
        check_correction(Path(short),monkeypatch)


def check_correction(tmp_path,monkeypatch):
    ws=tmp_path/'workspace'
    ws.mkdir()
    (ws/'claims.json').write_text('{}')
    p=ws/'report.md'
    state={'calls':1,'run':'j-mock'}
    monkeypatch.setattr(review,'inspect',lambda *a:([],{'report':p.read_text()}))
    monkeypatch.setattr(review,'dossier',lambda root,s,b:dict(report=b['report'],metrics={'exp1':1}))
    seen=[]
    def evaluate(data,kind,uid):
        seen.append(uid)
        ok=len(seen)>1
        return {'passed':ok,'findings':{'grounding':{'pass':ok,'ids':['exp1'],'evidence':'sign'}}}
    monkeypatch.setattr(review,'evaluate',evaluate)
    p.write_text('first')
    review.checkpoint(tmp_path,state,1)
    assert not state.get('submitted') and state['corrections']
    p.write_text('  first ')
    review.checkpoint(tmp_path,state,2)
    assert len(seen)==1 and not state.get('submitted')
    p.write_text('corrected')
    state['calls']+=1
    review.checkpoint(tmp_path,state,3)
    assert len(set(seen))==2 and state['submitted']['after']==2
    assert state['submitted']['package']==fingerprint({'report':'corrected'})
    old=deepcopy(state)
    review.checkpoint(tmp_path,state,4)
    assert state==old


def test_technical_pass_is_not_investability():
    summary=read(OUT/'results.json')
    assert len(summary['attempts'])==3
    assert summary['j_micro']==summary['repair_micro']+sum(r['total_micro'] for r in summary['attempts'])
    assert summary['j_micro']<=6120000 and summary['total_micro']<=20000000
    assert [r['task'] for r in summary['attempts'] if r['valid_complete']]==['jump']
    for row in summary['attempts']:
        d=OUT/'runs'/row['task']
        a=read(d/'audit.json')
        assert a['summary']==row
        if not row['checks']['engineering']:
            assert not row['valid_complete']
            continue
        pkg=dict(roles=a['roles'],metrics={t['experiment']:t['metrics'] for t in a['experiments']},
                 checks=row['joint'],claims=read(d/'claims.json'))
        gates=facts.gate_audit(pkg)
        assert gates==row['financial_conditions'] and len(gates)==7 and not gates['portfolio']
        if row['task']=='jump':
            assert sum(gates.values())==3 and not gates['mean_ic'] and gates['nw_t10']
            assert all(row['checks'].values()) and row['draft_approved']
        else:
            assert not row['checks']['formula']
        pkg['claims']['verdict']='supports'
        with pytest.raises(ValueError):facts.gate_audit(pkg)


def test_archival_correction_is_separate():
    result=read(OUT/'repair/review.json')
    assert result['diagnostic_only'] and result['corrected']
    assert not result['before']['passed'] and result['after']['passed']
    assert result['before']['ticket']!=result['after']['ticket']
    assert not read(IOUT/'runs/efficiency/audit.json')['summary']['valid_complete']
    assert result['original']==fingerprint((IOUT/'runs/efficiency/raw.md').read_text('utf8'))
    assert result['revised']==fingerprint((OUT/'repair/raw.md').read_text('utf8'))


def test_followup_guard_detects_remaining_overclaim():
    assert facts.prefix_claims((OUT/'repair/raw.md').read_text('utf8'))
    assert not facts.prefix_claims('前缀检查通过，不能证明没有前视。')
    assert not facts.prefix_claims('截至该截断日的因子值与完整历史一致。')
