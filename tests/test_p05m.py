import json
import pytest
from quantevo.p05m.contract import validate, inspect_fields, required, CLOCK, TEXT
from quantevo.p05m.review import facts, feedback, issues, record_review
from quantevo.p05m import LAB, OUT, read
from quantevo.p05k import pilot
from quantevo.p05k.review import decode


def design():
    plan=dict.fromkeys(TEXT,'test definition')
    return dict(plan,fields=['amount'],lookback=20,min_names=30,history='current',target=CLOCK,
                signal='signed function of amount')


def test_field_binding():
    p=design()
    src="return d['turn'].where((d['tradable']==1)&(d['in_csi500']==1))"
    assert inspect_fields(p,'成交额',src,False)
    assert not inspect_fields(p,'成交额',src.replace('turn\'','amount\''),False)
    assert required('成交额而非换手率')=={'amount'}
    assert required('成交股数')=={'volume'}
    assert inspect_fields(p,'成交额',"return d[key]",False)


def test_before_outcomes():
    p=design()
    assert not validate(json.dumps(p),'成交额')
    assert validate(json.dumps(p),'成交量')
    for k,v in [('history','rolling'),('target','close(t+5)'),('min_names',True),
                ('lookback',0),('sample','finite forward label'),('timing','shifted by 1 day with t-4..t')]:
        assert validate(json.dumps(p|{k:v}),'成交额')
    assert validate(json.dumps(p)[:-1]+',"lookback": 3}','成交额')


def test_evidence_math():
    table=facts({'main':'exp1','challenge':'exp2'},
        {'exp1':{'corr_low_turn60':.0382},'exp2':{'corr_low_turn60':-.05}})
    assert table['exp1']['corr_low_turn60']['association_with_higher_signed_score']=='lower'
    assert table['exp2']['corr_low_turn60']['association_with_higher_signed_score']=='higher'
    assert table['exp1']['corr_vol10']['association_with_higher_signed_score']=='unknown'


def test_review_fails_closed():
    report=read(OUT.parent/'p05l/runs/amount-l/drafts/15/review.json')
    r=record_review(report)
    assert not r['passed'] and 'grounding' in r['direction_conflicts']
    msg=feedback('grounding',r['findings']['grounding'])
    assert '换手更高' not in msg and 'exp1' in msg
    assert record_review(dict(r,passed=True))['fault']
    assert decode({'review_protocol':'M','metrics':{}},'finance','x',{'content':'{}'})['fault']


def test_original_was_right():
    p=json.dumps(design())
    assert not issues('与 low_turn60 弱正相关（对应较低换手）',{},p,'成交额')
    assert issues('low_turn60 是换手均值的负数，正相关意味着换手更高',{},p,'成交额')
    assert issues('组合与市场高度相关',{},p,'成交额')


def test_isolation(monkeypatch):
    monkeypatch.setattr(pilot,'LAB',LAB)
    monkeypatch.setenv('P05L_AUTHORIZED','10')
    monkeypatch.delenv('P05M_AUTHORIZED',raising=False)
    with pytest.raises(PermissionError):pilot.driver('research')
    for q in read(OUT/'protocol.json')['questions'].values():
        text=pilot.safe(pilot.prompt(q,'M','semi-open',1.5))
        assert q in text and '1200s' in text and '16 expensive' in text and '{{challenge.table}}' in text


def test_metric_signs():
    from quantevo.p05m.metric_signs import check
    b=dict(roles={'bt':'exp3'},metrics={'exp3':dict(ir=-.3622,sharpe=.0307)})
    for text in ('IR 与 Sharpe 为负','夏普比率及信息比率均为负','IR、Sharpe皆为负'):
        bad=check(text,b)
        assert len(bad)==1 and 'exp3.sharpe' in bad[0]
    assert not check('IR 为负，Sharpe 为正',b)
    assert not check('若 IR 与 Sharpe 均为负则需要重新评估',b)
    assert not check('不能断言夏普比率为负',b)
    assert not check('IR 与 Sharpe 符号不同',b)
    assert len(check('IR和Sharpe均为正',b))==1


def test_score_adjectives_and_comparison_subject():
    from quantevo.p05m.metric_signs import exposure_text
    from quantevo.p05l.design import meaning
    b=dict(roles=dict(main='exp1',challenge='exp2'),metrics={
        'exp1':dict(corr_low_turn60=.06,corr_vol10=-.07),
        'exp2':dict(corr_low_turn60=-.18,corr_vol10=.27)})
    raw='## 对照结果（exp2）\n其暴露方向与主信号相反：与 low_turn60 负相关，意味着得分越高换手率越高；与 vol10 正相关意味着得分越高波动率越高。'
    assert not meaning(exposure_text(raw,b['roles']),b)
    for altered in (raw.replace('负相关','正相关'),raw.replace('波动率越高','波动率越低')):
        assert meaning(exposure_text(altered,b['roles']),b)
    text='与vol10负相关，意味着得分越高波动率越低'
    assert not meaning(exposure_text(text,b['roles']),b)
    assert meaning(exposure_text(text.replace('越低','越高'),b['roles']),b)


def test_prospective_guard_on_archives():
    from quantevo.p05m.metric_signs import check,portfolio
    s=OUT/'runs/shares-m'
    a=read(s/'audit.json')
    b=dict(roles=a['roles'],metrics={t['experiment']:t['metrics'] for t in a['experiments']})
    item=portfolio(b['metrics'][b['roles']['bt']])
    assert item['ir']=='negative' and item['sharpe']=='positive'
    assert len(check((s/'raw.md').read_text('utf8'),b))==1
    v=read(OUT/'verified.json')
    assert v['runs']['gap-m']['post_study_only']['adjusted_scope']==[]
    assert v['runs']['gap-m']['post_study_only']['retained_issues']
    assert not v['runs']['shares-m']['valid'] and v['runs']['shares-m']['offline']['reproduced']


def test_prospective_scope():
    from quantevo.p05m.metric_signs import check,stock_scope,portfolio
    from quantevo.p05j.facts import market_context
    root=OUT/'runs/risk-m'
    a=read(root/'audit.json')
    b=dict(roles=a['roles'],metrics={t['experiment']:t['metrics'] for t in a['experiments']})
    notes=(root/'notes.md').read_text('utf8')
    assert stock_scope(a['question'],notes)
    assert not stock_scope('市场波动状态下个股波动有差异吗',notes)
    assert not stock_scope(a['question'],json.dumps(design()))
    assert market_context('市场分期中的高波动股票')
    assert not market_context('高波动股票可能被高估')
    raw=(root/'raw.md').read_text('utf8')
    assert not check(raw,b)
    assert portfolio(b['metrics']['exp3'],beta=True)['beta']=='positive'
    assert check(raw,b,beta=True)==['Check exp3.beta sign against the portfolio receipt individually.']
    assert not check('组合 β 为正，IR 和 Sharpe 均为负',b,beta=True)
    assert not check('若组合 beta 与 IR 均为负',b,beta=True)
    assert 'turn' in validate(notes,a['question'],strict=True)


def test_two_cohorts():
    initial=read(OUT/'initial_results.json')
    res=read(OUT/'results.json')
    f=read(OUT/'final.json')
    assert [x for x in res['attempts'] if x['task']!=f['prospective']]==initial['attempts']
    assert f['initial_count']==6 and len(res['attempts'])==7
    assert f['micro']==res['micro']==sum(x['total_micro'] for x in res['attempts'])<=8000000
    assert f['cumulative_micro']==read(OUT.parent/'p05l/summary.json')['cumulative_micro']+f['micro']<=20000000
    assert all(x['state']=='settled' for x in res['ledger'])
    assert sum(x['count'] for x in res['ledger'])==f['tickets']
    assert not f['prospective_valid'] and not f['initial_valid']
    assert not f['post_study_only']['perturbations']['used_turn']
    assert not f['post_study_only']['perturbations']['common_mask_hfq_low']
    assert not f['post_study_only']['perturbations']['common_mask_hfq_high']


def test_field_perturbations(monkeypatch):
    import numpy as np
    from quantevo.p05m import method
    table={k:np.ones((30,60)) for k in ('volume','amount','turn')}
    monkeypatch.setattr(method,'dense',lambda:table)
    def execute(src,d):
        if src=='unmatched':return d['volume']
        mask=np.isfinite(d['amount']) & np.isfinite(d['volume'])
        return np.where(mask,d[src],np.nan)
    monkeypatch.setattr(method,'execute',execute)
    plan={'fields':list(table)}
    x=method.paired_inputs('volume','amount',plan)
    assert not x.pop('used_turn') and all(x.values())
    assert not method.paired_inputs('unmatched','amount',plan)['common_mask_amount']
