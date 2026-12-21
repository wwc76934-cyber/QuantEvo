"""Blind reference vs researcher on adversarial synthetic histories, after submission only."""
import sys
import numpy as np
from quantevo.p05i.audit import require
from quantevo.p05i.replicate import check
from . import LAB, OUT, read, digest, fingerprint, save
from .isolation import panel,execute,agrees


def stress():
    data=panel()
    for key,x in data.items():
        if key in ('in_csi500','tradable','industry_id'):continue
        x[60:140,:]=4
        x[150:230,:10]=1e-13
        x[270:,:5]=np.nan
    data['hfq_close'][-6,15:25]=np.nan
    data['turn'][-10,25:35]=np.nan
    data['tradable'][-1,35:45]=0
    data['in_csi500'][-1,45:55]=0
    return data


def check_task(task):
    root=LAB/'runs'/('k-'+task)
    s,b,errors=check(root)
    if errors or not (root/'reference.py').exists():return
    ref=root/'reference.py'
    require(digest(ref)==read(root/'reference.json')['source'],'reference drift')
    data=stress()
    log=dict(package=fingerprint(b),reference=digest(ref),checks={})
    active=(data['tradable']==1)&(data['in_csi500']==1)
    for i,role in enumerate(('main','challenge')):
        impl=root/'receipts'/(b['roles'][role]+'.py')
        require(digest(impl)==b['hashes'][b['roles'][role]],'source drift')
        try:
            y=execute(impl.read_text('utf8'),data)
            x=execute(ref.read_text('utf8')+f'\ndef compute(d):\n    return reference(d)[{i}]\n',data)
            ok=bool(np.isfinite(x[active]).any()) and agrees(x[active],y[active],1e-7)
            log['checks'][role]=dict(match=ok,finite_off_universe=int(np.isfinite(y[~active]).sum()),
                missing_differences=int(np.count_nonzero((np.isfinite(x)^np.isfinite(y))&active)))
        except ValueError as exc:log['checks'][role]=dict(match=None,error=str(exc)[:210])
    save(OUT/'stress'/(task+'.json'),log)
    print(task,log,flush=True)


if __name__=='__main__':
    for name in sys.argv[1:]:check_task(name)
