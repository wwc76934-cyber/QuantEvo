"""Invoke the public research CLI with frozen questions, at most two lanes per block."""
import os
import subprocess
import sys
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from . import OUT,LAB,DESIGN,read


def launch(task):
    theme,arm,*suffix=task.split('-')
    command=[sys.executable,'-X','utf8','-m','quantevo','research',DESIGN['questions'][theme],
        '--study-p','--harness','O' if arm=='o' else 'P','--mode','semi-open','--id',task]
    if arm in ('b','c'):command+=['--reasoning',arm.upper()]
    if (LAB/'runs'/('k-'+task)).exists():raise FileExistsError(task)
    path=LAB/'launch'/(task+'.txt')
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as capture:
        return subprocess.run(command,stdout=capture,stderr=subprocess.STDOUT).returncode


def run():
    from . import MAX
    cap=float(os.getenv('P05P_AUTHORIZED','0'))
    if os.getenv('QE_PERSONAL_ROOT') or not 0<cap<=MAX:raise PermissionError('study approval required')
    results=read(OUT/'diagnostics.json')
    if len(results)!=24:raise RuntimeError('complete diagnostics first')
    count=lambda mode:sum(x['strict'] for x in results if x['mode']==mode)
    enhanced='b' if count('on')>count('off') else 'c'
    additional=[[q+'-'+enhanced] for q in DESIGN['questions']]
    for pair in DESIGN['order']+additional:
        paths=[LAB/'launch'/(t+'.txt') for t in pair]
        if all(p.exists() for p in paths):
            if not all((LAB/'runs'/('k-'+t)/'engineering.json').exists() for t in pair):
                raise RuntimeError('incomplete previous pair')
            continue
        if any(p.exists() for p in paths):raise RuntimeError('partial pair')
        path=LAB/'ledger/shared.sqlite3'
        used=stuck=0
        if path.exists():
            with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
                used,stuck=db.execute("select coalesce(sum(charged_micro),0),sum(state in ('reserved','uncertain_http_402')) from tickets").fetchone()
        if stuck or used+1850000>round(cap*1e6):
            print('stop before',pair,used,flush=True)
            break
        print('start',pair,used,flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(launch,pair))
        print('done',pair,codes,flush=True)
        if any(codes):raise RuntimeError('inspect launch outputs without resampling')


if __name__=='__main__':run()
