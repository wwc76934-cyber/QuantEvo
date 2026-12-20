"""Read-only verified evidence views. No paid calls for status, export, follow-up or offline replay."""
import json,re,shutil,tempfile
from pathlib import Path
from . import read,save,OUT,LAB,RUNS,digest,fingerprint
from .pilot import location
from quantevo.p05i.audit import require
from quantevo.p05i.control import evidence,roles,getfile
from quantevo.p05i.binding import metrics
from quantevo.p05j.facts import add_periods,gate_audit,periods


def view(root):
    s=read(root/'state.json')
    records=evidence(root,s,True)
    board={t['experiment']:dict(role=t['role'],hypothesis=t['hypothesis'],state=t['status'],
        accepted=t['experiment'] in roles(s).values(),source=t['code'],metrics=metrics(records[t['experiment']]))
        for t in s['tools']}
    return dict(run=s['run'],question=s['question'],mode=s['mode'],arm=s['arm'],status=s['status'],
        calls=s['calls'],remaining_calls=s['limit']-s['calls'],remaining_tools=16-len(s['tools']),
        reserved_or_spent=s['cny'],remaining_chain_cny=s['remaining_cny'],last_budget=s.get('plans',[{}])[-1],
        plan=getfile(root/'preregistered.md') or getfile(root/'workspace/notes.md'),experiments=board,
        repairs=s.get('failures',[]),corrections=s.get('corrections',[]),stop=s.get('stop_reason'),
        engineering=read(root/'engineering.json') if (root/'engineering.json').is_file() else None)


GROUPS=[
 (r'费用|成本|回测|组合|收益|交易|换手|cost|turnover|excess','bt'),
 (r'挑战|反证|challenge','challenge'),
 (r'主项|主因子|主信号|main','main')]


def ask(root,question):
    from quantevo.p05i.replicate import check
    s,b,errors=check(root)
    require(not errors,'no immutable submitted dossier')
    records=evidence(root,s,True)
    ids=b['roles']
    selected=set(re.findall(r'\bexp\d+\b',question,re.I))
    if not selected:selected={ids[k] for pattern,k in GROUPS if re.search(pattern,question,re.I)}
    if not selected:selected=set(ids.values())
    require(selected<=set(ids.values()),'no accepted experiment with that ID')
    answer={}
    for i in sorted(selected):
        m=metrics(records[i])
        require(m==b['metrics'][i],'evidence drift')
        answer[i]=dict(fields=m,receipt=fingerprint(records[i]),source=b['hashes'][i])
        if i!=ids['bt']:answer[i]['periods']=periods(records[i])
    return dict(question=question,evidence=answer,conditions=gate_audit(b),verdict=b['claims']['verdict'],
        scope='仅检索已提交研究的签名证据。收益为小数，换手为年单边倍数。经济判断与研究验收分开。')


def export(root,dest):
    from .finalize import grade,database
    target=Path(dest).resolve()
    require(not target.exists(),'choose a new directory')
    slug=root.name[2:]
    with tempfile.TemporaryDirectory(dir=LAB) as tmp,database() as db:
        summary=grade(db,slug,Path(tmp))
        source=Path(tmp)/'runs'/slug
        save(source/'manifest.json',{p.relative_to(source).as_posix():digest(p) for p in source.rglob('*') if p.is_file()})
        shutil.copytree(source,target)
        return summary


def offline(job):
    from quantevo.p05i.case import reproduce
    from .reference import reconstruct
    path=Path(job)
    if path.is_dir():
        files=read(path/'manifest.json')
        require(files=={p.relative_to(path).as_posix():digest(p) for p in path.rglob('*') if p.is_file()
                     and p!=path/'manifest.json'},'asset drift')
        task=read(path/'audit.json')['summary']['task']
        location(task)
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            shutil.copytree(path,base/'runs'/task)
            reproduce(task,lab=LAB,out=base,tasks={task},append_periods=add_periods,
                reconstruct=lambda _,svc,m:reconstruct(path,svc,m))
    else:
        location(job)
        reproduce(job,lab=LAB,out=OUT,tasks={job},append_periods=add_periods,
           reconstruct=lambda _,svc,m:reconstruct(OUT/'runs'/job,svc,m))


def dispatch(a):
    if a.cmd=='score':
        from .finalize import run
        return run(sorted(p.parent.name[2:] for p in RUNS.glob('k-*/state.json')))
    if a.cmd in ('replay','reference'):
        from .reference import replay
        for job in a.jobs:(offline if a.cmd=='replay' else replay)(job)
        return
    root=location(a.id)
    if a.cmd=='monitor':result=view(root)
    elif a.cmd=='ask':result=ask(root,a.question)
    elif a.cmd=='export':result=export(root,a.dest)
    elif a.cmd=='assess':
        from .finalize import database,grade
        with tempfile.TemporaryDirectory(dir=LAB) as tmp,database() as db:
            result=grade(db,a.id,Path(tmp))
            result['report']=getfile(Path(tmp)/'runs'/a.id/'report.md')
    print(json.dumps(result,ensure_ascii=False,indent=2))
