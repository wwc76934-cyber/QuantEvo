"""Local-only audit of K/L/M documentation, traffic, answers and failure evidence."""
import json
import sqlite3
from collections import Counter
from pathlib import Path
from . import LAB,OUT,digest,read,fingerprint
from quantevo.p05i.finalize import publish

# Manual classifications based on source, replay and trajectories. Multiple labels allowed.
LABELS="""k a1-b0 AC - B
k a1-j G A F
k a1-k D G BF
k a2-b0 CD - B
k a2-j F - B
k a2-k D - BF
k b1-b0 F - E
k b1-j A - E
k b1-k C - A
k b2-b0 D - BF
k b2-j F - B
k b2-k B - AE
k c1-b0 H - -
k c1-b0-r AD - F
k c1-k A - E
k c1-k-r C - B
k c2-b0 CD - F
k c2-k D H BF
k h1-j C A F
k h1-e1 - - -
k h2-j A - E
k h2-e1 AF - E
l amount-k D - BF
l amount-l FG D B
l range-k D - F
l range-l D - B
m candle-m C - A
m cash-l CD - B
m cash-m D C B
m gap-m AF - E
m risk-m F DG BE
m shares-l D - B
m shares-m G - F"""


def traffic(root):
    s=read(root/'state.json')
    turns=[]
    fixed=0
    for n in range(1,s['calls']+1):
        if n==s['calls'] and s['status']=='budget_stopped' and not (root/f'answers/{n}.json').exists():break
        q=read(root/f'requests/{n}.json')
        a=read(root/f'answers/{n}.json')
        msgs=q['messages']
        if n==1:base=msgs[:2]
        def size(obj):return len(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
        fixed=sum(size(x) for x in base if x in msgs)
        actions=[t['function'] for t in a.get('tool_calls',[])]
        files=sum(x['name'] in ('read','edit','write') or
                  any(t in str(x['arguments']) for t in ('cat ','ls ','head ','sed ','tail ')) for x in actions)
        turns.append(dict(call=n,inputs=a.get('usage',{}).get('prompt_tokens'),
            outputs=a.get('usage',{}).get('completion_tokens'),feedback_chars=size(msgs[-1]['content']),
            input_chars=size(q),tools_chars=size(q.get('tools',[])),repeated_chars=fixed if n>1 else 0,
            files=files,actions=len(actions),request=digest(root/f'requests/{n}.json'),answer=digest(root/f'answers/{n}.json')))
    return turns


def run():
    rows=[]
    docs={}
    for stage in 'klm':
        base='p05'+stage
        folder=OUT.parent/base
        for d in [Path('docs')/base,Path('quantevo')/base,folder]:
            for p in d.glob('*'):
                if p.suffix in ('.md','.py','.json'):
                    docs[p.resolve().relative_to(OUT.parents[1]).as_posix()]=dict(sha=digest(p),chars=len(p.read_text('utf8')))
        attempts=read(folder/'results.json')['attempts']
        db=LAB.parent/base/'ledger/shared.sqlite3'
        with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as c:
            tickets=c.execute('select run_id,role,state,charged_micro,prompt_tokens,completion_tokens from tickets order by rowid').fetchall()
        docs[base]=dict(tickets=len(tickets),hash=fingerprint(tickets),micro=sum(x[3] for x in tickets))
        for a in attempts:
            task=a['task']
            root=LAB.parent/base/'runs'/('k-'+task)
            t=traffic(root)
            audit=read(folder/'runs'/task/'audit.json')
            assert len(t)==a['calls']==len(audit['attempts'])
            for x,y in zip(t,audit['attempts']):
                assert x['request']==y['request'] and x['answer']==y['answer']
            key=stage+' '+task+' '
            direct,latent,secondary=next(l for l in LABELS.splitlines() if l.startswith(key))[len(key):].split()
            files={p.relative_to(root).as_posix():digest(p) for name in ('workspace','receipts','drafts','trace')
                for p in (root/name).rglob('*') if p.is_file() and not p.is_symlink()}
            rows.append(dict(stage=stage,task=task,direct=direct,latent=latent,secondary=secondary,
                valid=a['valid_complete'],micro=a['total_micro'],turns=t,archives=fingerprint(files),
                events=len(audit.get('failures',[])),errors=a.get('errors',[])[:3]))
    assert len(rows)==len(LABELS.splitlines())
    totals={k:dict(sorted(Counter(c for row in rows for c in row[k] if c!='-').items()))
            for k in ('direct','latent','secondary')}
    totals['any']={c:sum(any(c in x[k] for k in ('direct','latent','secondary')) for x in rows) for c in 'ABCDEFGH'}
    publish(OUT/'history.json',dict(sources=docs,totals=totals,runs=rows))
    print(totals)
    for arm in 'klm':
        sub=[x for x in rows if x['stage']==arm]
        ts=[t for x in sub for t in x['turns']]
        mean=lambda k:round(sum(t[k] for t in ts)/len(ts))
        print(arm,len(ts),round(sum(x['turns'][0]['inputs'] or 0 for x in sub)/len(sub)),mean('feedback_chars'),
            max(t['feedback_chars'] for t in ts),mean('tools_chars'),sum(t['files'] for t in ts),
            sum(t['actions'] for t in ts),round(mean('repeated_chars')/mean('input_chars'),3))


if __name__=='__main__':run()
