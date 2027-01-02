"""Fixed synthetic examples only. Independent scalar oracles never execute model code."""
import json
import numpy as np
import pandas as pd
import pytest
from quantevo.p05o.graph import compile_graph
from quantevo.p05o.native import define,equivalent,interpret
from quantevo.p05n.workbench import compile_pair


def panel():
    rng=np.random.default_rng(95815)
    d={k:pd.DataFrame(rng.uniform(2,9,(83,48))) for k in ['hfq_close','volume','amount','turn']}
    for k in ['tradable','in_csi500']:d[k]=pd.DataFrame(np.ones((83,48)))
    d['industry_id']=pd.DataFrame(np.tile(np.arange(48)%4,(83,1)))
    return d


def pair(d,expr,other='turn',history='current'):
    code,meta=compile_graph(expr,other)
    result=[]
    for src in compile_pair(code,dict(meta,history=history,min_names=40),native=True):
        env={}
        exec(src,env)  # Only hardcoded local algebra in this test module.
        result.append(env['compute'](d).values)
    return result


@pytest.mark.parametrize('expr,n,calc',[
    ('ret(hfq_close,3)',4,lambda x,y:x[-1]/x[0]-1),
    ('delta(log(hfq_close),1)',2,lambda x,y:np.log(x[1]/x[0])),
    ('mean(sum(hfq_close,3),4)',6,lambda x,y:np.mean([sum(x[i:i+3]) for i in range(4)])),
    ('lag(std(ret(hfq_close,1),20),5)',26,lambda x,y:np.std(np.diff(x[:21])/x[:20],ddof=1)),
    ('corr(delta(hfq_close,1),volume,8)',9,lambda x,y:np.corrcoef(np.diff(x),y[1:])[0,1]),
    ('mean(volume,4)/hfq_close',4,lambda x,y:np.mean(y)/x[-1]),
    ('std(delta(log(volume),1),60)',61,lambda x,y:np.std(np.log(y[1:]/y[:-1]),ddof=1)),
    ('abs(sign(delta(hfq_close,4))-sign(delta(volume,4)))',5,
        lambda x,y:abs(np.sign(x[-1]-x[0])-np.sign(y[-1]-y[0]))),
    ('max(hfq_close,7)-min(volume,4)',7,lambda x,y:max(x)-min(y[-4:])),
    ('sqrt(positive(hfq_close-volume))',1,lambda x,y:max(x[0]-y[0],0)**.5),
])
def test_scalar(expr,n,calc):
    d=panel()
    x,y=(d[k].values for k in ['hfq_close','volume'])
    a,b=pair(d,expr)
    assert compile_graph(expr,'turn')[1]['lookback']==n
    expected=np.full_like(x,np.nan)
    for i in range(n-1,len(x)):
        for j in range(x.shape[1]):expected[i,j]=calc(x[i-n+1:i+1,j],y[i-n+1:i+1,j])
    np.testing.assert_allclose(a,expected,atol=1e-10,rtol=1e-10)
    np.testing.assert_array_equal(np.isfinite(a),np.isfinite(b))


@pytest.mark.parametrize('why',['missing','zero','halt','exit','continuous','current','floor','common','constant','log'])
def test_eligibility(why):
    d=panel()
    if why=='missing':d['volume'].iloc[-2,0]=np.nan
    if why=='zero':d['amount'].iloc[-1,0]=0
    if why=='halt':d['tradable'].iloc[-1,0]=0
    if why=='exit':d['in_csi500'].iloc[-1,0]=0
    if why in ['continuous','current']:d['in_csi500'].iloc[-2,0]=0
    if why=='floor':d['tradable'].iloc[-1,:9]=0
    if why=='common':d['turn'].iloc[-1,0]=np.nan
    if why=='constant':d['volume'].iloc[-4:,0]=3
    if why=='log':d['volume'].iloc[-1,0]=-2
    expr={'constant':'corr(volume,hfq_close,4)','log':'log(volume)'}.get(why,'mean(volume,4)/amount')
    a,b=pair(d,expr,history='continuous' if why=='continuous' else 'current')
    for z in a,b:
        assert np.isfinite(z[-1]).sum()==dict(current=48,floor=0).get(why,47)
        assert np.isfinite(z[-1,0])==(why=='current')


@pytest.mark.parametrize('op',['rank','neutral'])
def test_cross(op):
    d=panel()
    d['turn'].iloc[-1,0]=np.nan
    d['amount'].iloc[-1,1:3]=4
    z=pair(d,op+'(amount)')[0][-1]
    x=d['amount'].values[-1]
    assert np.isnan(z[0])
    for j in range(1,48):
        mean=np.mean([x[k] for k in range(1,48) if k%4==j%4])
        rank=(sum(x[1:]<x[j])+(sum(x[1:]==x[j])+1)/2)/47
        assert abs(z[j]-(rank if op=='rank' else x[j]-mean))<1e-12


@pytest.mark.parametrize('mode',['append','future','inactive','permute'])
def test_invariance(mode):
    d=panel()
    expr='rank(mean(ret(volume,2),5))'
    d['tradable'].iloc[-1,0]=0
    base=pair(d,expr)
    if mode=='append':d={k:v.iloc[:60] for k,v in d.items()}
    if mode=='future':d['volume'].iloc[60:]*=100
    if mode=='inactive':d['volume'].iloc[-1,0]=1e6
    if mode=='permute':d={k:v.iloc[:,::-1] for k,v in d.items()}
    for a,b in zip(base,pair(d,expr)):
        if mode=='permute':b=b[:,::-1]
        n=60 if mode in ['append','future'] else 83
        np.testing.assert_allclose(a[:n],b[:n],atol=1e-12,rtol=1e-12)


@pytest.mark.parametrize('other',['volume*3+1','-volume','rank(volume)','log(volume)'])
def test_monotone(other):
    assert equivalent(*pair(panel(),'volume',other))


@pytest.mark.parametrize('expr',['lag(volume,-2)','d.volume','volume[0]','ret(volume,252)','log(0)','volume/0','volume_t'])
def test_bad(expr):
    with pytest.raises(ValueError):compile_graph(expr,'turn')


def test_patch(tmp_path):
    s={}
    text='独立合成数据阶段的接口验证文字，用来确认分段修正会保留其余解释以及预先指定的指标。'
    from quantevo.p05o.native import SECTIONS
    interpret(tmp_path,s,dict.fromkeys(SECTIONS,text))
    interpret(tmp_path,s,{'limits':text+'新'})
    result=json.loads((tmp_path/'discussion.json').read_text('utf8'))
    assert result['limits'][1]==text+'新' and result['method']==[['plan.signal','plan.challenge','plan.target'],text]


def test_dependency_union():
    src,notes,m=define(dict(main='mean(amount,4)',challenge='volume',hypothesis='synthetic only',rival='another hypothesis'),'成交额')
    assert m['fields']==['amount','volume'] and json.loads(notes)['lookback']==4


def test_seal_blocks_replacement(tmp_path):
    from quantevo.p05o.native import dispatch
    s=dict(candidate_ready='frozen',calls=1,tools=[])
    b=dict(action='define_pair',args=dict(main='hfq_close',challenge='volume'))
    event,_=dispatch(tmp_path,s,None,b,None,0)
    assert 'sealed' in event['error'] and not (tmp_path/'workspace').exists()


def test_minimum_and_missing_industry():
    d=panel()
    d['tradable'].iloc[-1,:8]=0
    a,b=pair(d,'neutral(volume)')
    for v in a,b:assert np.isfinite(v[-1]).sum()==40
    d['industry_id']=d['industry_id'].astype(float)
    d['industry_id'].iloc[-1,10]=np.nan
    for v in pair(d,'neutral(volume)'):assert np.isnan(v[-1]).all()


def test_frozen_payload_uses_separate_modes():
    from quantevo.p05o.diagnostics import summarize,request
    from quantevo.p05k.pilot import safe
    assert safe(request())['max_tokens']==4096
    row=summarize('o-short-thinking',dict(usage={'completion_tokens':80,
        'completion_tokens_details':{'reasoning_tokens':49}},settlement={'charged_micro':1},
        model_wait_s=1,tool_calls=[]))
    assert row['reasoning_tokens']==49 and row['calls']==0 and not row['answer']


def test_controller_replay(tmp_path):
    from quantevo.p05o.native import dispatch
    (tmp_path/'workspace').mkdir()
    s=dict(calls=1,question='成交额',tools=[])
    args=dict(main='volume',challenge='turn',hypothesis='synthetic only',rival='another hypothesis')
    def call(a):
        return dispatch(tmp_path,s,None,dict(action='define_pair',args=a),None,0)[0]
    assert 'amount' in call(args)['error']
    args.update(main='lag(mean(amount,5),2)')
    assert call(args)['dependencies']['lookback']==7
    assert s['definition']['fields']==['amount','turn'] and len(s['native_calls'])==2
    assert 'amount' in (tmp_path/'workspace/signals.py').read_text()
    assert not s.get('candidate_ready')
