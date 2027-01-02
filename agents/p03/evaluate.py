"""Optional visible statistics only, running entirely in the untrusted workspace."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from factor import compute
from quantevo.tools import research as qe
from scipy.stats import norm

data={k:qe.wide(k) for k in ['hfq_open','hfq_close','volume','amount','tradable','in_csi500']}
f=compute(data)
ic=qe.evaluate(f,horizon=5)['series']['rank_ic']
t=qe.newey_west_t(ic,10)
print(dict(days=int(ic.count()),mean=float(ic.mean()),t10=float(t),p=float(2*norm.sf(abs(t)))))
print('annual mean IC',ic.groupby(ic.index.year).mean().to_dict())
