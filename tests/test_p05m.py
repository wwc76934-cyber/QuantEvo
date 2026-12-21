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
