"""Separate model diagnostic, precommitted after selection. Synthetic fixtures only.

One fresh solution per task, one targeted repair only after failure. No RSI eligibility.
Only JS source from the model runs in a disposable offline container without mounts.
"""
import json
import math
import random
import re
import subprocess
from . import OUT, read, save, fingerprint
from .evolve import IMAGE
from .provider import DS, GLM, PRICES, STAGE, call
from .transfer import EXTRA

ORDER = [DS, GLM, *EXTRA]
INTRO = """Synthetic quant coding lab. Return only plain CommonJS source module.exports = function(input){...} returning an array of numbers or nulls. Pure synchronous JS, no imports, IO, global state, eval or network. No markdown. """
TASKS = {
    'pit': """input is an array of rows {t,asset,active,px}, in arbitrary order, one per asset per integer day t=0..T. px is null or positive. In original input order output the same-day cross-sectional percentile rank of two-day close momentum px(t)/px(t-2)-1. Require active today only and both endpoint prices, not intermediate prices or earlier membership. Rank only eligible names in ascending order, average tied 1-based ranks divided by eligible count. Null if unavailable. No future data.""",
    'fees': """input is a chronological array of rows {target,ret,locked}, all three fields arrays by asset. Start in cash. Each day use prior drifted weights w, and replace weights of unlocked assets by today's target (sum of targets <= 1), except scale ALL unlocked targets down proportionally if they would exceed 1 minus locked weights. Locked weights stay at w. Let x be resulting weights. Charge 0.001 on positive and 0.002 on absolute negative changes from w, including initial buys. Output each day's arithmetic portfolio return sum(x_i * ret_i) minus fees. For next day drift x by multiplying componentwise by (1+ret_i) and dividing by 1+GROSS portfolio return (ignore fees in drift). Remaining cash earns zero. Handle fully locked dates and all zero targets."""
}


def fixtures(task):
    g = random.Random(51931)
    for n in [2, 5, 9]:
        if task == 'pit':
            rows = [dict(t=t,asset=str(i),active=g.random()>.2,px=g.choice([None,2,2,4,8]))
                    for t in range(17) for i in range(n)]
            g.shuffle(rows)
            for stop in (9, 16):
                subset = [r for r in rows if r['t']<=stop]
                prices = {(r['t'],r['asset']):r['px'] for r in subset}
                pairs = {}
                for j,r in enumerate(subset):
                    p = prices.get((r['t']-2,r['asset']))
                    if p and r['active'] and r['px']:
                        pairs[j] = r['px']/p-1
                ans = [None]*len(subset)
                for j,z in pairs.items():
                    cross = [y for k,y in pairs.items() if subset[k]['t']==subset[j]['t']]
                    ans[j] = (sum(v<z for v in cross)+(cross.count(z)+1)/2)/len(cross)
                yield subset, ans
        else:
            w = [0.0]*n
            rows,ans = [],[]
            for t in range(24):
                u = [g.random() if t%7 else 0 for _ in w]
                target = [v/(sum(u) or 1) for v in u]
                ret = [g.uniform(-.11,.11) for _ in w]
                locked = [t%4==1 or g.random()<.25 for _ in w]
                rows.append(dict(target=target,ret=ret,locked=locked))
                free = [j for j in range(n) if not locked[j]]
                budget = 1-sum(v for j,v in enumerate(w) if locked[j])
                scale = min(1, budget/(sum(target[j] for j in free) or 1))
                x = [v if locked[i] else target[i]*scale for i,v in enumerate(w)]
                gross = sum(a*b for a,b in zip(x,ret))
                ans.append(gross-sum(max(.001*(a-b),.002*(b-a)) for a,b in zip(x,w)))
                w = [a*(1+b)/(1+gross) for a,b in zip(x,ret)]
            yield rows,ans


def check(task, code):
    code = re.sub(r'^\x60\x60\x60(?:js|javascript)?\s*|\x60\x60\x60$', '',code.strip())
    if len(code)>10000 or re.search(r'\b(require|process|globalThis|constructor|prototype|fetch|import|eval|Function|console|WebAssembly)\b|__proto__',code):
        return 'invalid source scope'
    cases = list(fixtures(task))
    script = code+"\n;console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(x=>module.exports(x))))"
    cmd = ['docker','run','--rm','--pull=never','-i','--network','none','--read-only','--cap-drop','ALL',
           '--user','65534:65534','--security-opt','no-new-privileges','--memory','160m','--cpus','1',
           '--pids-limit','32','--log-driver','none',IMAGE,'node','-e',script]
    try:
        proc = subprocess.run(cmd,input=json.dumps([x for x,_ in cases]),text=True,capture_output=True,timeout=18)
        if proc.returncode in (125,126,127):
            raise RuntimeError('container unavailable')
        actual = json.loads(proc.stdout) if not proc.returncode and len(proc.stdout)<40000 else None
    except (ValueError, subprocess.TimeoutExpired):
        return 'invalid runtime result or timeout'
    if not isinstance(actual,list) or len(actual)!=len(cases):
        return 'syntax, execution or output format failure'
    for row,(_,ref) in zip(actual,cases):
        if type(row)!=list or len(row)!=len(ref):
            return 'wrong length'
        for a,b in zip(row,ref):
            if b is None:
                if a is not None:
                    return 'expected null for ineligible row'
            elif type(a) not in (int,float) or not math.isclose(a,b,rel_tol=0,abs_tol=1e-10):
                return 'numeric mismatch on eligible row'
    return 'pass'


def run(online=False):
    PRICES.update(EXTRA)
    STAGE.update(coding=6500000,selection=1000000,model=500000,propose=1000000,memory=400000)
    summary = {}
    for task,prompt in TASKS.items():
        for model in (ORDER if task=='pit' else ORDER[::-1]):
            key = 'code-'+task+'-'+str(ORDER.index(model))
            messages = [dict(role='user',content=INTRO+prompt)]
            summary[key] = dict(model=model,task=task,attempts=[])
            for turn in [1,2]:
                path = OUT/'online'/key/f'{turn}.json'
                if path.exists():
                    r = read(path)
                elif online:
                    r = call('coding',model,key,turn,2,messages,out=1800)
                else:
                    summary[key]['status']='not_run_after_circuit_breaker'
                    break
                assert r['model']==model and r['request']['messages']==messages
                assert r['observed']==[model] and r['state'] in ('settled','bound')
                if online and r['state']=='bound':
                    raise RuntimeError('budget circuit open')
                verdict = check(task,r['content'])
                summary[key]['status']=r['state']
                summary[key]['attempts'].append(dict(verdict=verdict,source=fingerprint(r['content']),
                    micro=r['conservative_micro'],seconds=r['wall']))
                print(key,verdict,flush=True)
                if verdict=='pass' or r['state']=='bound':
                    break
                messages += [dict(role='assistant',content=r['content']),dict(role='user',
                    content='Test feedback: '+verdict+'. Repair the function. Return complete plain CommonJS only.')]
            save(OUT/'coding.json',summary)


if __name__=='__main__':
    import sys
    run(sys.argv[1:]==['--online'])
