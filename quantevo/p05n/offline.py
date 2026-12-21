"""Archive-only dry run. Never feed these expressions to a live author."""
import json
from quantevo.p05i.binding import bind
from quantevo.p05i.finalize import publish
from quantevo.p05i.replicate import check
from quantevo.p05k.pilot import safe
from quantevo.p05i.control import evidence
from quantevo.p05l.isolation import execute,agrees
from quantevo.p05m.method import dense
from .workbench import compile_pair,preflight,instructions
from .facts import render,SECTIONS
from . import LAB,OUT,DESIGN,read


def run():
    root=LAB.parent/'p05m/runs/k-shares-m'
    s,b,errors=check(root)
    assert not errors
    source=(root/'receipts/exp2.py').read_text('utf8').replace('def compute(d):\n    v','def original(d):\n    v').replace('_k_primary = compute','_k_primary = original')
    code=source.split('def compute(d):\n    return challenge')[0]+'def signals(d):\n    return _k_primary(d),challenge(d,_k_primary(d))\n'
    notes=(root/'preregistered.md').read_text('utf8')
    a,c=compile_pair(code,json.loads(notes))
    trial=preflight(a,None,notes,dict(s,arm='N'))
    assert not trial['error'],trial
    d=dense()
    for name,src in [('exp1',a),('exp2',c)]:
        assert agrees(execute(src,d),execute((root/f'receipts/{name}.py').read_text('utf8'),d))
    records=evidence(root,s,True)
    doc={k:[['main.mean_ic','challenge.mean_ic','bt.sharpe'],'仅为离线接口测试，检查回执转换是否可重建，不能作为任何真实研究的一部分。'*2] for k in SECTIONS}
    raw,claims,book=render(json.dumps(doc),b['roles'],records,b['hashes'])
    text,cites,bad=bind(raw,records,b['hashes'],b['roles'],extended=True)
    assert not bad,bad
    assert claims['verdict']=='rejects' and book['facts']['bt.sharpe']['sign']=='正'
    checks={a:[len(safe(instructions(q,1.5,a))) for q in DESIGN['questions'].values()] for a in ('N','T')}
    publish(OUT/'offline.json',dict(cohort='archived M expressions only',preflight=trial,
        aligned_on_synthetic=True,gate_count=len(book['gates']),citations=len(cites),prompt_chars=checks))
    print('offline',len(cites),checks)


if __name__=='__main__':run()
