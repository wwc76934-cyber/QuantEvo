import json
import numpy as np
import pandas as pd
import pytest
from quantevo.p05p import route,DESIGN
from quantevo.p05p.product import Runtime
from quantevo.p05p.reason import decision,paired,locate,review_locations,proposed
from quantevo.p05p.semantics import feasibility,inspect
from quantevo.p05p.native import define
from quantevo.p05o.native import interpret,SECTIONS
from quantevo.p05n.workbench import compile_pair
from quantevo.p05p.diagnostics import request,score


def fixture():
    return dict(main='rank(mean(delta(log(volume),1),7))',challenge='ret(volume,3)',
                purpose='competition',expected='negative',hypothesis='timing and gradual absorption',
                rival='A temporary shock might reverse')


@pytest.mark.parametrize('expr', ['amount/volume/hfq_close','mean(amount,3)/mean(volume,3)-hfq_open',
    'hfq_high-ret(hfq_close,1)','turn-volume','volume+amount','log(amount/volume)-log(hfq_close)'])
def test_types(expr):
    with pytest.raises(ValueError):inspect(expr)


def test_clock_and_fields():
    for q in ['需要成交额','换手率','隔夜收益','日内收益']:
        with pytest.raises(ValueError):feasibility(q,'volume','amount')
    assert inspect('hfq_open/lag(hfq_close,1)-1')['dimensions']==['0']*4
    assert inspect('hfq_close/hfq_open-1')['dimensions']==['0']*4


def test_seal():
    a=fixture()
    _,n,m=define(a,'成交股数')
    assert m['windows']==[8,4] and json.loads(n)['decision'].endswith('"negative"}')
    with pytest.raises(ValueError):define(dict(a,purpose='negative_control'),'成交股数')


@pytest.mark.parametrize('purpose,sign,ic,t,expect',[
    ('negative_control','null',0.,0.,'unknown'),('placebo','null',-.04,-3.,'alert'),
    ('incremental','negative',-.02,-4,'unknown'),('competition','negative',.02,2,'opposed'),
    ('direction','positive',.02,3,'aligned'),('robustness','positive',.02,None,'unknown')])
def test_scope(purpose,sign,ic,t,expect):
    assert decision(purpose,sign,ic,t)==expect


def test_pair_hac():
    rng=np.random.default_rng(951)
    a,b=rng.normal(size=(2,110))
    d=a-b
    z=d-d.mean()
    w=np.maximum(0,1-abs(np.subtract.outer(np.arange(len(d)),np.arange(len(d))))/11)
    assert paired(a,b)['t']==pytest.approx(d.sum()/np.sqrt(z@w@z))
    with pytest.raises(ValueError):paired(a,b[1:])


def test_near_ties_and_nested():
    from quantevo.p05o.graph import compile_graph
    rng=np.random.default_rng(8101)
    v=rng.normal(25,.0001,(58,68)).astype('float32')
    v[:,2:5]=v[:,1:2]
    v[:,5]=8
    d={k:pd.DataFrame(np.ones_like(v)) for k in ['in_csi500','tradable']}
    d['volume']=pd.DataFrame(v)
    code,m=compile_graph('rank(mean(mean(volume,5),6))','std(volume,8)',ordered=True)
    for i,src in enumerate(compile_pair(code,dict(m,min_names=40,history='current'),native=True)):
        ns={}
        exec(src,ns)
        y=ns['compute'](d)
        for t in range(9,len(v)):
            if not i:
                x=np.array([v[k-4:k+1].astype(float).mean(0) for k in range(t-5,t+1)]).mean(0)
                from scipy.stats import rankdata
                target=rankdata(x)/68
                np.testing.assert_array_equal(y.iloc[t].values,target)
            else:
                np.testing.assert_allclose(y.iloc[t].values,v[t-7:t+1].astype(float).std(0,ddof=1),atol=1e-12,rtol=1e-10)


def test_proposal_and_patch(tmp_path):
    text='此段为合成讨论，分段修复时应保留没有提出修正意见的所有其他段落并且核验全文。'
    s={}
    interpret(tmp_path,s,dict.fromkeys(SECTIONS,text))
    interpret(tmp_path,s,dict(support=text+'统计量为0.123。'))
    issue=locate(s['parts'],dict(main='a',challenge='b'))[0]
    assert issue['section']=='support' and issue['ids']==['a','b']
    interpret(tmp_path,s,dict(support=text+'现象仅为假设。'))
    assert not locate(s['parts'],{}) and s['parts']['method']==text
    assert proposed('后续拟验证是否独立于短期反转')
    assert not proposed('已经证明独立于短期反转，未来检验是否可交易')
    r=review_locations(s['parts'],dict(findings=dict(balance=dict(evidence='private answer',ids=['a']))))
    assert r[0]['section']=='unknown' and 'private' not in str(r)


def test_route():
    def req(**kw):return dict(messages=[dict(content='task. '+json.dumps(dict(roles={},**kw)))])
    assert not route('A',req(),[]) and route('B',req(),[])
    log=[dict(phase='design',thinking=True,blocked=True)]
    assert route('C',req(problem='blocked'),log)
    assert not route('C',req(problem='blocked'),log*2)


def test_product(tmp_path,monkeypatch):
    monkeypatch.setenv('P05P_AUTHORIZED','6.5')
    r=Runtime(tmp_path,tmp_path/'fees.sqlite')
    a,b=(r.create('test') for _ in range(2))
    assert a!=b and r.snapshot(a)['status']=='created'
    assert not r.snapshot(b)['verified']
    with pytest.raises(PermissionError):r.start(a)
    with pytest.raises(ValueError):r.snapshot('../k')
    with pytest.raises(ValueError):Runtime(tmp_path,tmp_path.parent/'foreign.sqlite')


def test_diagnostic():
    assert len(DESIGN['packages'])==12
    v=DESIGN['packages'][0]
    assert 'expected' not in str(request(v))
    assert not score(v,dict(model_wait_s=0,settlement=dict(charged_micro=0)))['strict']
