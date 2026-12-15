"""Offline integrity checks for the published P03 evidence. Needs the Git history."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from quantevo.p03 import ROOT, LAB, OUT, digest, read, save

BASE='026ef276fce70debb1bec4702fcf29ba4a67a859'
HISTORY={'freeze-smoke.json':'6bec2f4','freeze-r1.json':'251c4a1','freeze.json':'9604049'}


def git(*args):
    return subprocess.check_output(['git','-C',ROOT,*args])


def check(local=False):
    assert not git('diff','--name-only',BASE,'--','experiments/p02','docs/p02','tasks','research')
    assert len(list((ROOT/'experiments/p02/runs').iterdir()))==19
    for filename,rev in HISTORY.items():
        for key,h in read(OUT/filename)['files'].items():
            if key.startswith('.lab/'):
                if local:
                    assert digest(ROOT/key)==h,key
            else:
                assert hashlib.sha256(git('show',rev+':'+key)).hexdigest()==h,(filename,key)
                if filename=='freeze.json':
                    assert digest(ROOT/key)==h,key
    cfg=read(ROOT/'configs/p03.json')['strict']
    book=read(OUT/'accounting.json')
    rows=[]
    r2=[]
    tasks={}
    for d in sorted((OUT/'runs').iterdir()):
        m=read(d/'run.json')
        g=read(d/'grade.json')
        revision='freeze.json' if d.name.startswith('r2-') else 'freeze-smoke.json' if m['block']=='smoke' else 'freeze-r1.json'
        assert digest(OUT/revision)==m['freeze']
        assert m['status']!='starting' and m['id']==d.name
        if 'sha' in g:
            assert digest(d/'factor.py')==g['sha']
        if (d/'auxiliary.json').exists():
            for name,entry in read(d/'auxiliary.json').items():
                path=d/'auxiliary'/(name+'.txt')
                assert path.exists()==entry['published']
                if path.exists():
                    assert digest(path)==entry['sha256']
        if revision=='freeze.json':
            r2.append((m['block'],m['task'],m['arm']))
        if not g['execution']:
            assert g['finance'] is None
        events=read(d/'events.json')
        assert [x['i'] for x in events if x['kind']=='tool_call']==[x['i'] for x in read(d/'actions.json')]
        items=read(d/'usage.json')
        assert len(items)==m['calls'] and abs(sum(x['cost_cny'] for x in items)-m['cost'])<1e-7
        for x in items:
            assert x['run']==d.name
            if x.get('refused'):
                assert x['cost_cny']==0 and 'ticket' not in x
                continue
            if x['book_state']=='uncertain':
                receipt=read(OUT/f"charge-{x['ticket']}.json")
                assert receipt['before']==receipt['after'] and receipt['original']==x
                assert x['cost_cny']==0.611328 and x['reserved_or_used_tokens']==134144
            else:
                assert x['book_state']=='settled' and x['status']==200
                assert x['cost_cny']==math.ceil(x['prompt_tokens']*4.5+x['completion_tokens']*7)/1e6
            rows.append(x)
        tasks[d.name]=m['task']
    assert Counter(r2)==Counter(map(tuple,read(OUT/'freeze.json')['schedule'][1:]))
    assert len(tasks)==25
    assert read(OUT/'comparison.json')['design']==dict(rank=6,columns=6,counts=dict(H2=6,H3=6,interaction=3))
    assert all(x['decision']=='retain_H0' for x in read(OUT/'experience.json'))
    cf=read(OUT/'counterfactual.json')
    assert len(cf)==5 and all(x['patched_matches'] and not x['original_matches'] for x in cf.values())
    assert digest(next((OUT/'runs').glob('r2-discovery*/trial1.py.txt')))==read(OUT/'open-review.json')['first']['sha']
    assert sorted(x['ticket'] for x in rows)==list(range(1,len(rows)+1))
    for scope,key in [('global',lambda x:1),('task',lambda x:tasks[x['run']]),('run',lambda x:x['run'])]:
        for k in {key(x) for x in rows}:
            xs=[x for x in rows if key(x)==k]
            assert len(xs)<=cfg[scope]['calls']
            assert sum(x['reserved_or_used_tokens'] for x in xs)<=cfg[scope]['tokens']
            assert sum(x['cost_cny'] for x in xs)<=cfg[scope]['cny']
    total=round(sum(x['cost_cny'] for x in rows),6)
    assert total==book['p03'] and total+book['p02']<=40 and total<=20
    assert all(x['accepted']==x['expected'] for x in read(OUT/'controls.json')['tests'].values())
    for f in (ROOT/'docs/p03').glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            if not link.startswith('https://'):
                assert (f.parent/link.split('#')[0]).exists(),(f,link)
    for f in OUT.rglob('*'):
        if not f.is_file():
            continue
        assert f.suffix in ('.json','.py','.md','.txt') and f.stat().st_size<500000,f
        assert not re.search(r'(?i)qe-[0-9a-f]{32}|sk-[a-z0-9]{16}|bearer\s+[a-z0-9._-]{12}|LLM_API_KEY=',
                             f.read_text('utf8')),f
    print('PASS',len(tasks),'sessions',len(rows),'forwarded',total,'CNY accounted')


def reconcile():
    prior=round(sum(json.loads(line)['cost_cny'] for line in (ROOT/'.lab/ledger/ledger.jsonl').read_text().splitlines()),6)
    rows=list(map(json.loads,(LAB/'ledger/ledger.jsonl').read_text().splitlines()))
    db=sqlite3.connect((LAB/'ledger/p03.db').as_uri()+'?mode=ro',uri=True)
    data=db.execute('select id,run,cost,tokens,state from calls order by id').fetchall()
    db.close()
    tickets={x['ticket']:x for x in rows if 'ticket' in x}
    assert len(tickets)==len(data)
    for i,run,cost,tokens,state in data:
        x=tickets[i]
        assert state in ('settled','charged_max') and x['run']==run and x['cost_cny']==cost/1e6
        assert x['reserved_or_used_tokens']==tokens
    paid=sum(x[2] for x in data)/1e6
    archived=[x for d in (OUT/'runs').iterdir() for x in read(d/'usage.json')]
    assert Counter(json.dumps(x,sort_keys=True) for x in rows)==Counter(json.dumps(x,sort_keys=True) for x in archived)
    save(OUT/'accounting.json',dict(p02=prior,p03=paid,combined=round(prior+paid,6),
          forwarded=len(data),states=dict(Counter(x[-1] for x in data)),
          refused=len(rows)-len(data),statuses=dict(Counter(x['status'] for x in rows)),
          measured_tokens=sum(x['total_tokens'] for x in rows),bounded_tokens=sum(x[3] for x in data),
          measured_cost_bound=sum(x[2] for x in data if x[-1]=='settled')/1e6,
          disconnect_bound=sum(x[2] for x in data if x[-1]=='charged_max')/1e6))


if __name__=='__main__':
    local='--local' in sys.argv
    if local:
        reconcile()
    check(local)
