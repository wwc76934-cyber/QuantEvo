"""Reconcile all charged turns and distinguish engineering from validity."""
import json
from . import LAB,OUT,DESIGN,read,require
from quantevo.p05i.finalize import publish
from quantevo.p05i.control import roles
from quantevo.p05o.audit import tool_counts
from quantevo.p05n import archive


def case(row):
    task=row['task']
    root=LAB/'runs'/('k-'+task)
    s=read(root/'state.json')
    dest=OUT/'runs'/task
    theme,kind=task.split('-')
    require(s['question']==DESIGN['questions'][theme] and s['model']==DESIGN['model']
        and s['arm']=='O' and s['protocol_p']==(kind!='o') and s['reasoning']==(kind.upper() if kind in ('b','c') else 'A'),
        'cohort drift')
    turns=[]
    for n,d in enumerate(read(root/'reasoning.json'),1):
        f=root/f'answers/{n}.json'
        if not f.exists():
            if (dest/'interrupted.json').exists() and s['status']=='budget_stopped' and n==1:
                turns.append(read(dest/'interrupted.json'))
                continue
            require((dest/'denied.json').exists(),'lost transport record')
            continue
        ans=read(f)
        usage=ans.get('usage',{})
        rt=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
        total=usage.get('completion_tokens')
        turns.append(dict(**d,call=n,inputs=usage.get('prompt_tokens'),outputs=total,reasoning=rt,
            visible=total-rt if rt is not None and total is not None else None,
            calls=len(ans.get('tool_calls',[])),seconds=ans['model_wait_s'],micro=ans['settlement']['charged_micro']))
    with (root/'trace/events.jsonl').open(encoding='utf8') as f:
        counts=tool_counts(json.loads(line) for line in f if line.strip())
    r=roles(s)
    events=s.get('native_calls',[])
    publish(dest/'native.json',events)
    publish(dest/'reasoning.json',turns)
    drafts=list(s.get('drafts',{}).values())
    failed=any(d['errors'] for d in drafts)
    return dict(**counts,mode=s['reasoning'],main='main' in r,paired='challenge' in r,bt='bt' in r,
        sealed=s['preregistration']['preregistered_before_first_eval'],submitted=row['checks']['engineering'],
        formula=row['checks'].get('formula'),valid=row['valid_complete'],screen=row['verdict'],
        revised=bool(failed and s.get('submitted')),needed_revision=failed,
        thinking=sum(t['thinking'] for t in turns),reasoning=sum(t['reasoning'] or 0 for t in turns),
        seconds=s['elapsed'],micro=row['total_micro'],unavailable=s.get('unidentifiable'))


def run():
    archive.LAB,archive.OUT=LAB,OUT
    archive.run()
    results=read(OUT/'results.json')
    cases={r['task']:case(r) for r in results['attempts']}
    require({p.parent.name[2:] for p in (LAB/'runs').glob('k-*/state.json')}==set(cases),'missing attempts')
    diag=read(OUT/'diagnostics.json')
    require(sum(c['micro'] for c in cases.values())+sum(d['micro'] for d in diag)==results['micro'],'cost drift')
    out=dict(cases=cases,unstarted=[t for pair in DESIGN['order'] for t in pair if t not in cases],
        enhanced_unstarted=[q+'-'+('b' if sum(x['strict'] for x in diag if x['mode']=='on')>
            sum(x['strict'] for x in diag if x['mode']=='off') else 'c') for q in DESIGN['questions']
            if not any(q+'-'+mode in cases for mode in ('b','c'))],
        tickets=results['tickets'],micro=results['micro'],cumulative_micro=DESIGN['prior']+results['micro'])
    publish(OUT/'summary.json',out)
    print(len(cases),results['micro'])


if __name__=='__main__':run()
