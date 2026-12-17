"""Match research comparisons on trusted inputs only. Never infer a win from missing evidence."""
from collections import defaultdict
import numpy as np
from quantevo.p05d.supplement import paired_smoothing
from . import OUT, ROOT, read, save, PLAN


def comparison(kind, left, right):
    """For trusted normalized designs, not agent-reported attributes."""
    must_match = {'panel','dates','pool','label','cost','strategy','signal','window','controls'}
    changes = {'smoothing':'window','cost':'cost','increment':'controls','components':'signal'}
    changed = changes[kind]
    if any(not row.get('authenticated') or not row.get('prefix_pass') for row in (left,right)):
        return 'unverified'
    if any(row.get(k) is None for row in (left,right) for k in must_match):
        return 'incomplete'
    diff = {k for k in must_match if left[k]!=right[k]}
    if diff!={changed}:
        return 'confounded_or_duplicate'
    if kind=='increment' and not set(left['controls']) < set(right['controls']):
        return 'not_nested'
    return 'matched'


def power_design():
    from scipy.stats import binom
    # Unconditional power of a two-sided exact sign test on discordant task pairs.
    out=[]
    for win,loss in ((.30,.10),(.25,.10),(.20,.10)):
        m=np.arange(601)
        crit=binom.ppf(.975,m,.5)
        reject=binom.sf(crit,m,win/(win+loss))+binom.cdf(m-crit-1,m,win/(win+loss))
        for n in range(2,len(m)):
            power=float(binom.pmf(m,n,win+loss)@reject)
            if power>=.8:
                out.append(dict(win=win,loss=loss,n=n,power=power))
                break
    return out


def replay():
    old=ROOT/'experiments/p05d'
    book=read(old/'accounting.json')
    assert read(old/'decision.json')['billing_closed'] and book['combined_micro']==35159540
    data=defaultdict(lambda:dict(n=0,excess=0,visible_over=0,reasoning=0,unclassified=0,cost=0))
    for row in book['calls']:
        r=read(old/'online'/row['run']/f"{row['turn']}.json")
        m=data[row['model']]
        m['n']+=1
        m['cost']+=row['cost']
        usage=r['usage']
        completion=usage['completion_tokens']
        m['excess']+=int(completion>r['request']['max_tokens'])
        reasoning=usage.get('completion_tokens_details',{}).get('reasoning_tokens')
        if reasoning is None:
            m['unclassified']+=1
        else:
            m['reasoning']+=reasoning
            m['visible_over']+=int(completion-reasoning>r['request']['max_tokens'])
    pairs={}
    for p in sorted((old/'trials').glob('sel*.json')):
        r=read(p)
        if r['task']=='cost_flip':
            pairs[p.stem]=dict(old=r['decision']['quality'],matched=paired_smoothing(r['actions'],r['results']))
    baseline=[]
    for p in sorted((ROOT/'experiments/p05c/runs_stage1_model_cmp').glob('*/usage.json')):
        rows=[x for x in read(p) if x['model']==PLAN['pilot']['model'] and x.get('ticket')]
        if rows:
            baseline.append(dict(run=p.parent.name,calls=len(rows),cost=sum(r['cost_cny'] for r in rows),
                wait=sum(r['latency_s'] for r in rows),wall=read(p.parent/'run.json')['wall_s']))
    costs=[]
    for name,row in read(old/'regrade.json').items():
        if row['arm'] not in ('R1_CAND','R1_shadow','R0-C','R2B_CAND'):
            continue
        path=next((ROOT/'experiments/p05c').glob('runs_rsi_*/'+name+'/usage.json'))
        usage=[x for x in read(path) if x.get('ticket')]
        if all(x['book_state']=='settled' for x in usage):
            costs.append(sum(x['prompt_tokens']*2+x['completion_tokens']*8 for x in usage)/1e6)
    result=dict(previous=book['combined_micro'],new_paid=0,models=data,old_cost_task=pairs,
                direct=baseline,repriced=dict(n=len(costs),q50_q90_max=np.quantile(costs,[.5,.9,1]).tolist()))
    result['power']=power_design()
    result['dev_failures']=[]
    for p in sorted((ROOT/'experiments/p05c/runs_dev_r0c').glob('*/archive.json')):
        a=read(p)['tracked_experiments']
        b=read(p.parent/'backtests.json')
        row=read(old/'regrade.json')[p.parent.name]
        result['dev_failures'].append(dict(run=p.parent.name,executions=len(a),
           unique_code=len({x['code_sha256'] for x in a}),unique_result=len({x['result_fingerprint'] for x in a}),
           seconds=[x.get('elapsed_s') for x in a],backtests=len(b),timed_out=row['timeout'],valid=row['valid']))
    save(OUT/'audit.json',result)
    return result


if __name__=='__main__':
    print(replay())
