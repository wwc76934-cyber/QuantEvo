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
        '--study-n','--harness',arm.upper(),'--mode','semi-open','--id',task]
    if (LAB/'runs'/('k-'+task)).exists():raise FileExistsError(task)
    path=LAB/'launch'/(task+'.txt')
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as capture:
        return subprocess.run(command,stdout=capture,stderr=subprocess.STDOUT).returncode


def run():
    if os.getenv('P05N_AUTHORIZED')!='8':raise PermissionError('stage N requires authorization')
    tested={x['model'] for x in read(OUT/'diagnostics.json') if x['id'].startswith('diagnostic-0-') and x['ok']}
    if DESIGN['model'] not in tested:raise PermissionError('no verified Flash')
    for pair in DESIGN['sequence']:
        paths=[LAB/'launch'/(t+'.txt') for t in pair]
        if all(p.exists() for p in paths):
            if not all((LAB/'runs'/('k-'+t)/'engineering.json').exists() for t in pair):
                raise RuntimeError('incomplete previous pair')
            continue
        if any(p.exists() for p in paths):raise RuntimeError('partial pair')
        with sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:
            used,stuck=db.execute("select sum(charged_micro),sum(state in ('reserved','uncertain_http_402')) from tickets").fetchone()
        pro=pair[0].endswith('-pro')
        if stuck or (pro and DESIGN['strong'] not in tested) or used+(3700000 if pro else 1850000)>DESIGN['cap_micro']:
            print('stop before',pair,used,flush=True)
            break
        print('start',pair,used,flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(launch,pair))
        print('done',pair,codes,flush=True)
        if any(codes):raise RuntimeError('inspect launch outputs without resampling')


if __name__=='__main__':run()
