"""Replay observed K failures with independent L invariants, never change K grades."""
import numpy as np
from . import OUT, read, save
from .isolation import panel,execute,probes
from .design import meaning,timing_conflict
from quantevo.p05i.precheck import consistency


def run():
    cases=OUT.parent/'p05k/runs'
    log={}
    for case,i in [('b2-b0',1),('c2-k',2),('b1-k',2)]:
        path=cases/case
        row=probes((path/f'exp{i}.py').read_text('utf8'),(path/'exp1.py').read_text('utf8') if i>1 else None)
        log[case]=row
        print(case,row,flush=True)
    for case,i in [('a1-k',2),('a2-k',3)]:
        data=panel()
        data['hfq_close'][-6,:20]=np.nan
        x=execute((cases/case/f'exp{i}.py').read_text('utf8'),data)
        log[case]=dict(finite_without_required_ret5=int(np.isfinite(x[-1,:20]).sum()))
    log['h1-j']=dict(conflict=timing_conflict((cases/'h1-j/notes.md').read_text('utf8')))
    for case in ('h2-e1','a1-j','h2-j','c1-b0-r'):
        a=read(cases/case/'audit.json')
        raw=(cases/case/'raw.md').read_text('utf8')
        roles={t['role']:t['experiment'] for t in a['experiments'] if t['eligible']}
        data={t['experiment']:t['metrics'] for t in a['experiments']}
        log[case]=dict(semantic=meaning(raw,dict(roles=roles,metrics=data)))
        if case=='h2-e1':
            line='三期并非全部为正'
            log[case].update(K=consistency(line,data[roles['main']]),L=consistency(line,data[roles['main']],negation=True))
    save(OUT/'regression.json',log)
    print(log)


if __name__=='__main__':run()
