"""R3 selection: one shared gateway per model, independent grants, workspaces and case folders."""
import concurrent.futures as cf
import sys
from . import AGENTS_H0,config
from .research import launch,freeze,gateway
from .roles import run


def study(key):
    freeze()
    with gateway(config(key,14)) as shared, cf.ThreadPoolExecutor(3) as pool:
        tasks=[('r3base14-'+t,t,key,AGENTS_H0) for t in ['amount_dev','open_pv_dev']]
        research=pool.submit(launch,key,14,tasks,shared)
        cases=['63f12468','e8330229','drill','902d846d']
        diag=[pool.submit(run,key+':'+s,shared) for s in cases]
        for f in [research,*diag]:
            f.result()


if __name__=='__main__':
    for key in sys.argv[1:]:
        study(key)
