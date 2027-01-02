"""Post-run interventions on unmodified sources. Never projected back into Pi."""
import numpy as np
from quantevo.p05i.finalize import publish
from quantevo.p05i.audit import require
from .isolation import execute,panel
from . import read,LAB,OUT,digest,fingerprint


def run():
    root=LAB/'runs/k-range-l'
    state=read(root/'state.json')
    require(state['status']=='exhausted','closed case only')
    main=(root/'receipts/exp1.py').read_text('utf8')
    variant=(root/'workspace/factor.py').read_text('utf8')
    require(fingerprint(variant)==state['failures'][-1]['source'],'changed failed program')
    data=panel()
    log={'source':digest(root/'workspace/factor.py')}
    for name in ('original','continuous'):
        if name=='continuous':
            data['tradable'][:,15:]=1
            data['in_csi500'][:,15:]=1
        data['in_csi500'][-1,:10]=0
        data['tradable'][-1,10:15]=0
        x,y=[np.isfinite(execute(src,data)) for src in (main,variant)]
        log[name]=dict(main_cells=int(x.sum()),challenge_cells=int(y.sum()),
            main_last=int(x[-1].sum()),challenge_last=int(y[-1].sum()),
            mismatch=int((x^y).sum()))
    k=LAB/'runs/k-range-k/receipts/exp2.py'
    d=panel()
    d['hfq_close'][-6,:20]=np.nan
    k_mat=execute(k.read_text('utf8'),d)
    log['frozen_k']=dict(implementation=digest(k),finite_without_ret5=int(np.isfinite(k_mat[-1,:20]).sum()))
    # A missing close at t-5 also invalidates the first short-window denominator.
    # Stress separate controls without destroying the primary's input history.
    d=panel()
    d['turn'][-30:,:20]=np.nan
    d['hfq_close'][-9,20:40]=np.nan
    x,y=(execute(p.read_text('utf8'),d) for p in (k.with_name('exp1.py'),k))
    for field,sl in [('low_turn60',slice(0,20)),('vol10',slice(20,40))]:
        log['frozen_k'][field]=dict(main=int(np.isfinite(x[-1,sl]).sum()),
                                   residual=int(np.isfinite(y[-1,sl]).sum()))
    publish(OUT/'range_checks.json',log)
    print(log)


if __name__=='__main__':run()
