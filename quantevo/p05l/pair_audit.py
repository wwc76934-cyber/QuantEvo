"""Independently bind each repair to its previous failure, private commitment and paid answer."""
import runpy
import sqlite3
import sys

from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05k.finalize import ticket
from quantevo.p05k.recovery import diagnose
from . import LAB, OUT, read, fingerprint, digest
from .pairs import BASE, API, PRIVATE, SOURCE, evaluate


def audit(reexecute=False):
    lock=read(OUT/'freeze.json')
    require(lock['oracle']==digest(SOURCE) and lock['harness']==digest(__import__('pathlib').Path(__file__).with_name('pairs.py')),'commitment')
    if reexecute:
        private=runpy.run_path(str(SOURCE))
        fixtures=private['fixtures']()
    ledger=(LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro'
    rows=[]
    seen=set()
    with sqlite3.connect(ledger,uri=True) as db:
        for index,(case,commitment) in enumerate(lock['cases'].items()):
            h=read(PRIVATE/(case+'.json'))
            require(fingerprint(h)==commitment,'case hash')
            if reexecute:
                expected=[private['oracle'](index,d) for d in fixtures]
                require(evaluate(h['source'],fixtures,expected)==h['initial'],'initial outcome drift')
            for arm in 'KL':
                p=OUT/'pairs'/(case+'-'+arm+'.json')
                r=read(p)
                require((r['original'],r['initial'],r['plan'],r['case'],r['arm'],r['commitment'])==
                    (h['source'],h['initial'],h['plan'],case,arm,commitment),'pair mismatch')
                require(1<=len(r['steps'])<=lock['rounds'],'attempt limit')
                src=h['source']
                error=h['initial']['error']
                micro=0
                for i,step in enumerate(r['steps'],1):
                    uid=f'pair-{case}-{arm}-{i}'
                    require(uid==step['ticket'] and uid not in seen,'ticket')
                    seen.add(uid)
                    log=read(LAB/'readers'/(uid+'.json'))
                    ans=log['answer']
                    error=error or 'No runtime error. Inspect conformance.'
                    kind,hint=diagnose(error)
                    prompt=BASE+h['plan']+'\nSource:\n'+src+'\nObserved: '+error
                    prompt+='\nDiagnosis: '+kind+'; '+hint if arm=='K' else '\n'+API
                    require(log['request']==dict(messages=[dict(role='user',content=prompt)]),'prompt drift')
                    amount=ticket(db,uid,'synthetic_repair',1,log['request'],ans)
                    require(step['micro']==amount and step['answer']==fingerprint(ans),'answer drift')
                    micro+=amount
                    raw=(ans.get('content') or '').strip()
                    new=src if raw=='KEEP' else raw.removeprefix('```python').removeprefix('```').removesuffix('```').strip()+'\n'
                    require(step['source']==new and step['changed']==(new.strip()!=src.strip()),'code drift')
                    src=new
                    if reexecute:
                        result=evaluate(src,fixtures,expected)
                        require(all(step[k]==v for k,v in result.items()),'numerical drift')
                    error=step['error']
                    require((i==len(r['steps']))==(step['verified'] or bool(step['fault']) or i==lock['rounds']),'stopping')
                require(r['micro']==micro and r['first']==r['steps'][0]['verified'] and
                        r['last']==r['steps'][-1]['verified'],'outcome')
                rows.append(dict(case=case,arm=arm,control=r['initial']['verified'],record=digest(p),
                    attempts=len(r['steps']),first=r['first'],last=r['last'],
                    changed=any(s['changed'] for s in r['steps']),micro=micro,
                    seconds=round(sum(s['seconds'] for s in r['steps']),3),
                    tokens=sum(s['usage'] or 0 for s in r['steps'])))
        require(seen=={x[0] for x in db.execute("select run_id from tickets where role='synthetic_repair'")},'unmatched charges')
    if reexecute:publish(OUT/'pair_audit.json',dict(rows=rows,reexecuted=True,tickets=len(seen),micro=sum(x['micro'] for x in rows)))
    print('verified',len(rows),len(seen),sum(x['micro'] for x in rows),flush=True)


if __name__=='__main__':audit('--reexecute' in sys.argv)
