"""Development set only. Verify the archived study, never regrade it."""
from quantevo.p05k import OUT as K, RUNS, LAB as OLD
from quantevo.p05k.finalize import database, research
from quantevo.p05k.preflight import probe
from quantevo.p05i.audit import require
from quantevo.p05i.control import evidence
from . import OUT, ROOT, read, save, digest


def run():
    docs = {p.name:digest(p) for p in sorted((ROOT/'docs/p05k').glob('*.md'))}
    cases = {}
    with database() as db:
        states = list(db.execute('select state,count(*),sum(charged_micro) from tickets group by state'))
        require(sum(x[2] for x in states)==read(K/'results.json')['micro']==6938352,'old ledger')
        for path in sorted((K/'runs').glob('*/audit.json')):
            a = read(path)
            name = path.parent.name
            root = RUNS/('k-'+name)
            s = read(root/'state.json')
            for x in a['attempts']:
                for kind in ('request','answer'):
                    require(x[kind]==digest(root/f"{kind}s/{x['call']}.json"),'packet')
            rec = evidence(root,s,True)
            for t in a['experiments']:
                require(t['experiment'] in rec and digest(path.parent/(t['experiment']+'.py'))==t['code'],'receipt')
            require(research(db,root,s)==a['summary']['research_micro'],'cost')
            cases[name]=dict(audit=digest(path),calls=s['calls'],receipts=len(rec),
                approved=a['summary']['valid_complete'],checks=a['summary']['checks'])
    repairs = {}
    for path in sorted((K/'synthetic').glob('*.json')):
        row = read(path)
        repairs[path.stem]=dict(origin=digest(path),probe=probe(row['repair']),passed_then=row['verified'])
    save(OUT/'history.json',dict(docs=docs,cases=cases,ledger=states,old_repairs=repairs,
        source_audit=digest(K/'source_audit.json')))
    print(len(cases),len(repairs),states)


if __name__=='__main__':run()
