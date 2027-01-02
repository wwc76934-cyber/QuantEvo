"""Run with python -m scripts.p03_nova. No model requests, no write access from upstream."""
import json
import subprocess
import sys
from pathlib import Path

PIN='86983a3b6a4fea2191ffa719022cbeb767397e4f'


def host():
    from quantevo.p03 import ROOT, OUT, save
    from quantevo.p03.judge import IMAGE
    repo=ROOT/'.lab/src/NovaHarness'
    if subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()!=PIN:
        raise RuntimeError('wrong upstream')
    subprocess.run(['git','-C',repo,'diff','--exit-code','HEAD','--','src/rsi'],check=True)
    command=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL',
             '--security-opt','no-new-privileges','--memory','1g','--tmpfs','/tmp:size=64m',
             '-v',f'{repo/"src/rsi"}:/nova:ro','-v',f'{ROOT/"experiments/p02/runs"}:/runs:ro',
             '-v',f'{Path(__file__).resolve()}:/adapter.py:ro',IMAGE,'python','-IB','/adapter.py','offline']
    result=json.loads(subprocess.check_output(command,timeout=70))
    save(OUT/'nova.json',result)
    print(result)


def offline():
    sys.path.insert(0,'/nova')
    from minibatch import item_contrast as ic, decision, pool
    import grade_rule
    ic.configure({'diagnosis':{'item_contrast':{'on':True}}})
    result={'pin':PIN,'unreachable':sorted(pool.never_on([['H2'],['H3']],{'H2':[],'H3':[]})),
            'runs':{}}
    cases={}
    for suffix in ['5096','dd2f','8f58','4778']:
        src=next(Path('/runs').glob('*'+suffix))
        dest=Path('/tmp')/src.name
        (dest/'pi').mkdir(parents=True)
        steps=(src/'trace/steps.jsonl').read_text()
        (dest/'pi/events.jsonl').write_text(steps)
        trace=list(map(json.loads,steps.splitlines()))
        calls=[dict(name=s['tool'],args=s['args'],i=s['i']) for s in trace if s['kind']=='tool_call']
        def hits(pattern):
            return [c['i'] for c in calls if decision.matches({'args_any':pattern},[c])]
        path=src/'workspace/report.md'
        text=path.read_text() if path.exists() else ''
        (dest/'answer.json').write_text(json.dumps(dict(answer=text)))
        fac=src/'workspace/submission/factor.py'
        tests=[(fac.exists(),'delivery', 'submitted factor.py')]
        if src.name.startswith('C'):
            code=fac.read_text()
            tests.extend([('float_mv' not in code,'data','no unverified float_mv in final signal'),
                          ('-price_rank * volume_rank' not in code,'sign','avoids the negative rank-product defect')])
        decisions=[dict(id=i+1,category=c,passed=v,reason=s) for i,(v,c,s) in enumerate(tests)]
        grade=dict(status='graded',decisions=decisions)
        (dest/'grade.json').write_text(json.dumps(grade))
        view,n=ic.compact(lambda _:trace,dest)
        score=grade_rule.score(grade)
        result['runs'][src.name]=dict(events=n,compact_chars=len(view),decisions=decisions,
           failure=ic.whole_run_failure(dest,score),size_steps=hits('float_mv'),combo_steps=hits('test_combinations'))
        cases[suffix]=('weak',str(dest),all(v for v,_,_ in tests))
    ref={'rubric_items':[dict(id=d['id'],text=d['reason'],category=d['category']) for d in decisions]}
    jobs=ic.plan('C',[cases['8f58'],cases['4778']],ref)
    for job in jobs:
        for field in ['hit_case','miss_case']:
            job[field]=Path(job[field]).name
    assert len(jobs)==2
    result['item_contrasts']=jobs
    print(json.dumps(result))


if __name__=='__main__':
    offline() if sys.argv[1:]==['offline'] else host()
