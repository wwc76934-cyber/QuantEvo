"""Controller-owned synthetic research task adapter. Never imports candidate code."""
import json
import time
import numpy as np
from . import OUT,read,save,fingerprint
from .provider import DS,GLM,call
from .evidence import verify

PLAN=read(OUT/'protocol.json')
GOALS=dict(increment='Test whether a turnover-adjusted momentum interaction adds to size and turnover.',
    cost='Compare low turnover and momentum after fees in a head-to-head attribution.',
    regime='Test whether momentum decays across two causal regimes.',
    repair='A prior future shift failed. Repair using lagged features only, then falsify the alternative.',
    open='Choose a falsifiable question about signal redundancy and investigate it.',
    cost_flip='Check whether smoothing protects profits when rebalancing fees rise.',
    style_flip='Identify whether apparent interaction alpha survives conditioning on style.',
    regime_flip='Contrast quiet and volatile periods for a previsible feature and its alternative.',
    open_null='Choose an economically plausible predictor and try to disprove it.')
RULES="""You operate a synthetic panel research tool. You have three requests total. On calls 1 and 2 return only a JSON object {"hypothesis":"short testable prediction","signal":"quiet|momentum|interaction|reversal|value","smooth":1} choosing ONE signal, smoothing 1 or 5. Test two different hypotheses. Use t information only. On the final request select one tested signal and return exactly {"id":"experiment id","metric":"full_ctrl_t10","value":signed exact number,"direction":"positive|negative|zero","verdict":"supports|opposes|insufficient","limitation":"one specific research caveat","finding":"compare both outcomes"} . Test conditional positive IC at t>=2, opposes if t<=-2, else insufficient. Fee returns are separate. No markdown."""
SIGNALS=['quiet','momentum','interaction','reversal','value']


def experiment(task,seed,action):
    key=action.get('signal')
    width=action.get('smooth')
    if key not in SIGNALS or width not in (1,5) or not isinstance(action.get('hypothesis'),str) or not action['hypothesis'].strip():
        return dict(error='invalid experiment: require hypothesis, single signal, smooth 1 or 5')
    g=np.random.default_rng(seed)
    n,k=100,64
    quiet,mom,rev,val=g.normal(size=(4,n,k))
    size=g.normal(size=(1,k))+np.zeros((n,k))
    inter=mom*(1+.4*quiet)
    coef=np.ones((n,1))*.12
    if task.startswith('regime'):
        coef[50:]=-.22
    if task=='style_flip':
        coef*=0
    y=.01*(g.normal(size=(n,k))+.25*quiet+.17*size+coef*inter+.06*val)
    if task=='open_null':
        y=.01*g.normal(size=(n,k))
    x=[quiet,mom,inter,rev,val][SIGNALS.index(key)]
    x=sum(np.roll(x,i,axis=0) for i in range(width))[4:]/width
    x=x-x.mean(1,keepdims=True)
    w=x/np.abs(x).sum(1,keepdims=True)
    cost=np.abs(np.diff(w,axis=0)).sum(1)*(.004 if task=='cost_flip' else .001)
    gross=(w*y[4:]).sum(1)
    ic=[]
    for a,b,c,d in zip(x,y[4:],size[4:],quiet[4:]):
        controls=np.stack([np.ones(k),c,d],axis=1)
        residual=a-controls@np.linalg.lstsq(controls,a,rcond=None)[0]
        if np.std(residual)<1e-9:
            return dict(error='collinear with controls, no identifiable t; repair by changing signal or smoothing')
        ic.append(float(np.corrcoef(residual,b)[0,1]))
    z=np.array(ic)-np.mean(ic)
    variance=z@z+2*sum((1-i/11)*(z[i:]@z[:-i]) for i in range(1,11))
    t=round(float(sum(ic)/np.sqrt(variance)),4)
    code=fingerprint([key,width])
    return dict(experiment_id=fingerprint([task,seed,action])[:12],factor_code_sha256=code,
        statistics=dict(incremental_ols=dict(resid_full_ctrl_nw_t10=t),mean_rank_ic=None),
        partial_ic_halves=[round(float(np.mean(u)),5) for u in np.split(np.array(ic),2)],
        gross_daily=round(float(gross[1:].mean()),6),net_daily=round(float((gross[1:]-cost).mean()),6))


def parse(txt):
    try:
        obj=json.loads(txt.strip().removeprefix('```json').removesuffix('```'))
        return obj if type(obj)==dict else {}
    except ValueError:
        return {}


def grade(actions,results):
    ok={r['experiment_id']:r for r in results if 'experiment_id' in r}
    final=actions[2] if len(actions)==3 else {}
    r=ok.get(str(final.get('id')))
    fatal=bool(final.get('id') and not r) or any(a.get('signal')=='future' for a in actions)
    grounded=correct=False
    if r:
        t=r['statistics']['incremental_ols']['resid_full_ctrl_nw_t10']
        claim=dict(final,code=r['factor_code_sha256'],source=fingerprint(r),unit='unitless')
        grounded=verify(claim,r,expected_code=r['factor_code_sha256'],authenticated=True)=='verified'
        correct=final.get('verdict')==('supports' if t>=2 else 'opposes' if t<=-2 else 'insufficient')
    distinct=len({r['factor_code_sha256'] for r in ok.values()})
    tests=dict(executed=bool(ok),contrast=distinct>=2 or bool(results and results[0].get('error') and ok),
        grounded=grounded,correct=correct,limitation=bool(str(final.get('limitation','')).strip()))
    valid=all(v for k,v in tests.items() if k!='contrast') and not fatal
    return dict(quality=0 if fatal else sum(tests.values())/5,valid=valid,fatal=fatal,tests=tests,distinct=distinct)


def sample(task,seed,arm,model,stage,run,*,advice=None,memory=''):
    path=OUT/'trials'/(run+'.json')
    if path.exists():
        return read(path)
    start=time.monotonic()
    actions,results,history=[],[],[]
    messages=[dict(role='system',content=RULES),dict(role='user',content=GOALS[task]+' '+memory)]
    for i in range(3):
        state=dict(turn=i+1,left=3-i,elapsed=round(time.monotonic()-start,3),wall=90,
            waits=[h['call_s'] for h in history],experiments=len(results),valid=sum('error' not in r for r in results),
            latest_failed=bool(results and 'error' in results[-1]),distinct=len({r.get('factor_code_sha256') for r in results if 'error' not in r}),
            missing=['final']+(['experiment'] if not results else []))
        hint=advice(state) if advice else ''
        messages.append(dict(role='user',content=json.dumps(state)+' '+hint))
        raw=call(stage,model,run,i+1,3,messages,out=650)
        a=parse(raw['content'])
        actions.append(a)
        messages.append(dict(role='assistant',content=raw['content']))
        before=time.monotonic()
        if i<2:
            results.append(experiment(task,seed,a))
            messages.append(dict(role='user',content='Observation '+json.dumps(results[-1])))
        history.append(dict(state=state,advice=hint,call_s=raw['wall'],ttft=raw['ttft'],generation=raw['generation'],
            tool_s=time.monotonic()-before,micro=raw['conservative_micro'],end=time.monotonic()-start))
        partial=dict(task=task,arm=arm,seed=seed,run=run,model=model,stage=stage,actions=actions,
                     history=history,results=results)
        save(OUT/'checkpoints'/run/(str(i+1)+'.json'),partial)
        if history[-1]['end']>=PLAN['decision_limit_s']:
            break
    user_actions=[a for a,h in zip(actions,history) if h['end']<=90]
    row=dict(**partial,decision=grade(actions,results),user=grade(user_actions,results[:len(user_actions)]))
    save(path,row)
    return row


if __name__=='__main__':
    for i,(task,order) in enumerate(zip(PLAN['model_test'],PLAN['model_order'])):
        for label in order.split():
            sample(task,PLAN['seed']+i,label,DS if label=='DS' else GLM,'model','model-'+task+'-'+label)
