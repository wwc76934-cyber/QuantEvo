"""Run only in the custodian's separate checkout. Development fixture contains no blind asset."""
import argparse
import json
import os
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import pandas as pd
import numpy as np
from . import ROOT,LAB,read,save,OUT
from .bindings import tree,sha
from .tasks import generate
from quantevo.p04d.runner_d import worker_p04d_long
from quantevo.p03.judge import IMAGE


def binding(d):
    paths=['candidate.py','model.json','contract.json','input.parquet','expected.parquet']
    if any((d/p).is_symlink() for p in paths):
        raise ValueError('linked asset')
    return dict(image=IMAGE,runner=tree(ROOT/'quantevo','*.py'),assets={p:sha(d/p) for p in paths},
                numpy=np.__version__,pandas=pd.__version__)


def grade(d,pin):
    # Private log, never exported. Issue only one result per approved manifest.
    if sha(d/'freeze.json')!=pin or read(d/'freeze.json')!=binding(d):
        raise ValueError('drift')
    contract=read(d/'contract.json')
    model=read(d/'model.json')
    if not model.get('weights') or not model.get('rev') or contract['metric']!='matrix-v1':
        raise ValueError('invalid freeze')
    code=(d/'candidate.py').read_bytes()
    p=pd.read_parquet(d/'input.parquet')
    target=pd.read_parquet(d/'expected.parquet')
    if not np.isfinite(target.to_numpy()).any():
        raise ValueError('empty oracle')
    if binding(d)!=read(d/'freeze.json') or sha(d/'freeze.json')!=pin:
        raise ValueError('drift')
    with (d/'execution.jsonl').open('x',encoding='utf8') as f:
        def log(**event):
            print(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(),**event)),file=f,flush=True)
            os.fsync(f.fileno())
        log(start=pin,image=IMAGE)
        try:
            def run(frame,tag):
                log(start_probe=tag,rows=len(frame))
                x=worker_p04d_long(code,frame,fields=contract['fields'],snapshot=pin,perturbation=tag)
                log(end_probe=tag,shape=x.shape,output=hashlib.sha256(x.to_numpy().tobytes()).hexdigest())
                return x
            full=run(p,'full')
            ok=full.index.equals(target.index) and full.columns.equals(target.columns) and np.allclose(full,target,equal_nan=True,rtol=1e-6,atol=1e-8)
            if not contract['cuts']:
                raise ValueError('missing probe')
            for i in contract['cuts']:
                if not 0<i<len(full):
                    raise ValueError('cut range')
                part=run(p.loc[p.date<full.index[i]],str(i))
                ok &= np.allclose(part,full.loc[part.index,part.columns],equal_nan=True,rtol=1e-6,atol=1e-8)
            if read(d/'freeze.json')!=binding(d):
                raise ValueError('drift')
            log(completed=True,passed=bool(ok))
            return dict(evaluated=1,passed=int(ok))
        except Exception as e:
            log(completed=False,error=type(e).__name__)
            raise


def fixture(d):
    d.mkdir(parents=True,exist_ok=False)
    p,_=generate('A',8205)
    p[['date','instrument','amount']].to_parquet(d/'input.parquet')
    a=p.pivot(index='date',columns='instrument',values='amount').astype(float)
    (sum(a.shift(i) for i in range(5))/5).to_parquet(d/'expected.parquet')
    (d/'candidate.py').write_text("def compute(d):\n    return d['amount'].rolling(5).mean()\n",encoding='utf8')
    save(d/'model.json',read(OUT/'episodes/frozen.json'))
    save(d/'contract.json',dict(metric='matrix-v1',fields=['amount'],cuts=[47,73]))
    save(d/'freeze.json',binding(d))
    result=grade(d,sha(d/'freeze.json'))
    save(OUT/'custody-dev.json',dict(**result,mode='developer fixture, scripted candidate',
         manifest=sha(d/'freeze.json'),log=sha(d/'execution.jsonl')))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['fixture','freeze','grade'])
    parser.add_argument('directory',type=Path)
    parser.add_argument('--pin')
    args=parser.parse_args()
    d=args.directory.resolve()
    if args.mode=='fixture':
        print(json.dumps(fixture(d)))
    elif args.mode=='freeze':
        with (d/'freeze.json').open('x',encoding='utf8') as f:
            json.dump(binding(d),f,sort_keys=True)
        print(sha(d/'freeze.json'))
    else:
        try:
            print(json.dumps(grade(d,args.pin)))
        except Exception:
            raise SystemExit('withheld') from None
