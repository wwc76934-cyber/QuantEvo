"""Report every started run, including failures without a heavy receipt."""
import ast
from . import DESIGN,LAB,OUT,read
from quantevo.p05i.finalize import publish
from quantevo.p05m.contract import validate


def observed(task,row):
    root=LAB/'runs'/('k-'+task)
    s=read(root/'state.json')
    from quantevo.p05i.control import roles,getfile
    r=roles(s)
    notes=getfile(root/'workspace/notes.md')
    code=getfile(root/'workspace/signals.py')
    try:generated=any(isinstance(x,ast.FunctionDef) and x.name=='signals' for x in ast.parse(code).body)
    except SyntaxError:generated=False
    plan=bool(s['preregistration']['first_notes_sha256']) or bool(notes and not validate(notes,s['question'],strict=True))
    probes=s.get('synthetic',[])
    preview=any(not p['error'] and p.get('challenge_checks') for p in probes)
    events=s.get('native_calls',[])
    failed={e['after'] for e in s.get('failures',[])}
    failed.update(e['call'] for e in events if e.get('error'))
    failed.update(e['after'] for e in s.get('drafts',{}).values() if e.get('errors'))
    failed.update(t['at_call'] for t in s['tools'] if not t['eligible'] or t.get('duplicate_of') or t.get('different_sample'))
    failed.update(n for n,_ in s.get('denials',[]))
    invalid=[(e['action'],e['error']) for e in events if e.get('error')]
    repeat=max(sum(e['repeat']>0 for e in s.get('failures',[])),len(invalid)-len(set(invalid)))
    dest=OUT/'runs'/task
    if events:publish(dest/'native.json',events)
    timeline=read(dest/'timeline.json')
    return dict(plan=plan,generated=generated,preview=preview,sealed=s['preregistration']['preregistered_before_first_eval'],
        main='main' in r,paired='challenge' in r and 'main' in r,bt='bt' in r,
        formula=row['checks'].get('formula') is True,valid=row['valid_complete'],
        failed_turns=len(failed),repeat=repeat,requests=len(timeline),tokens=sum(t['tokens'] or 0 for t in timeline),
        seconds=row['seconds'],micro=row['total_micro'])


def run():
    from quantevo.p05n import archive
    archive.LAB,archive.OUT=LAB,OUT
    archive.run()
    paths=list((LAB/'runs').glob('k-*/state.json'))
    if not paths and (LAB/'ledger/shared.sqlite3').exists():raise RuntimeError('check ledger before reporting')
    data=read(OUT/'results.json') if paths else dict(attempts=[],micro=0,tickets=0)
    attempts={r['task']:r for r in data['attempts']}
    if set(attempts)!={p.parent.name[2:] for p in paths}:raise RuntimeError('score all starts first')
    all_tasks=[t for pair in DESIGN['sequence'] for t in pair]
    rows={t:observed(t,attempts[t]) for t in all_tasks if t in attempts}
    arms={}
    for name in 'abc':
        group=[r for t,r in rows.items() if t.endswith('-'+name)]
        arms[name]=dict(started=len(group),**{k:sum(r[k] for r in group) for k in group[0]} if group else {})
    result=dict(cohort=rows,arms=arms,unstarted=[t for t in all_tasks if t not in rows],
        noncohort=sorted(set(attempts)-set(rows)),tickets=data['tickets'],micro=data['micro'],
        cumulative_micro=DESIGN['prior']+data['micro'])
    publish(OUT/'summary.json',result)
    print(arms,result['cumulative_micro'])


if __name__=='__main__':run()
