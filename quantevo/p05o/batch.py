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
        '--study-o','--harness','O' if arm=='c' else 'N','--mode','semi-open','--id',task]
    if arm=='b':command.append('--preflight-plan')
    if (LAB/'runs'/('k-'+task)).exists():raise FileExistsError(task)
    path=LAB/'launch'/(task+'.txt')
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as capture:
        return subprocess.run(command,stdout=capture,stderr=subprocess.STDOUT).returncode


def run():
    if os.getenv('P05O_AUTHORIZED')!='5.97':raise PermissionError('stage O requires authorization')
    for pair in DESIGN['sequence']:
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
        if stuck or used+1850000>DESIGN['cap']:
            print('stop before',pair,used,flush=True)
            break
        print('start',pair,used,flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(launch,pair))
        print('done',pair,codes,flush=True)
        if any(codes):raise RuntimeError('inspect launch outputs without resampling')


if __name__=='__main__':run()
