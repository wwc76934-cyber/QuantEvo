"""Local product boundary. One child interpreter per run. No UI dependencies."""
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import uuid
from . import PREV,OUT,read

VERSION='qe.research.v1'


class Runtime:
    def __init__(self,root,ledger,*,cap=0,consent=False):
        self.root=Path(root).resolve()
        self.db=Path(ledger).resolve()
        if self.root not in self.db.parents or self.root.is_relative_to(PREV.parent.resolve()):
            raise ValueError('personal root and dedicated ledger required')
        if not math.isfinite(cap) or cap<0:raise ValueError('invalid cap')
        self.cap,self.consent=cap,consent
        self.jobs=self.root/'jobs'
        self.jobs.mkdir(parents=True,exist_ok=True)
        if self.db.exists() and not (self.jobs/'ledger.json').exists():raise ValueError('unbound ledger')
        pin=self.jobs/'ledger.json'
        if not pin.exists():
            with pin.open('x',encoding='utf8') as f:json.dump(str(self.db),f)
        if read(pin)!=str(self.db):raise ValueError('ledger binding changed')

    def _path(self,key):
        if not re.fullmatch(r'p-[a-f0-9]{32}',key):raise ValueError('invalid job')
        path=self.jobs/(key+'.json')
        if not path.is_file():raise KeyError(key)
        return self.root/'p05p/runs'/('k-'+key)

    def create(self,question,mode='A',budget=1.5):
        if not question.strip() or mode not in ('A','B','C') or not .01<=budget<=1.5:
            raise ValueError('check question, mode or budget')
        key='p-'+uuid.uuid4().hex
        with (self.jobs/(key+'.json')).open('x',encoding='utf8') as f:
            json.dump(dict(question=question,mode=mode,budget=budget),f,ensure_ascii=False)
        return key

    def start(self,key,*,resume=False):
        root=self._path(key)
        if self.consent is not True or self.cap<=0:raise PermissionError('personal approval required')
        job=read(self.jobs/(key+'.json'))
        if resume:
            if read(root/'state.json')['status'] not in ('interrupted','ready'):raise ValueError('not resumable')
            args=['resume',key]
        else:
            if root.exists():raise FileExistsError(key)
            args=['research',job['question'],'--harness','P','--reasoning',job['mode'],
                  '--budget',str(job['budget']),'--id',key]
        env={k:v for k,v in os.environ.items() if not k.endswith('_AUTHORIZED')}
        env.update(QE_PERSONAL_ROOT=str(self.root),QE_PERSONAL_LEDGER=str(self.db),
                   QE_PERSONAL_CAP=str(self.cap),QE_PERSONAL_CONSENT='explicit')
        with (self.jobs/(key+'.log')).open('ab') as log:
            return subprocess.Popen([sys.executable,'-X','utf8','-m','quantevo',*args,'--study-p'],
                 cwd=OUT.parents[1],env=env,stdout=log,stderr=subprocess.STDOUT,
                 creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

    def pause(self,key):
        root=self._path(key)
        if read(root/'state.json')['status'] not in ('running','awaiting_model'):raise ValueError('not running')
        (root/'pause').touch()

    def snapshot(self,key):
        root=self._path(key)
        get=lambda name:read(root/name) if (root/name).is_file() else {}
        s=get('state.json')
        package=get('bound.json')
        submitted=s.get('submitted',{})
        bills=[]
        uid='k-'+key
        if self.db.exists():
            with sqlite3.connect(self.db.as_uri()+'?mode=ro',uri=True) as conn:
                conn.row_factory=sqlite3.Row
                bills=[dict(r) for r in conn.execute(
                    "select run_id,chain_id,role,attempt_index,state,charged_micro,prompt_tokens,completion_tokens,reasoning_tokens from tickets where run_id=? or run_id like ? order by rowid",
                    (uid,uid+'-%'))]
        report=self.root/'reports/p05p/runs'/key/'audit.json'
        audit=read(report) if report.is_file() else {}
        verified=bool(submitted and audit.get('package')==submitted and audit['summary']['valid_complete'])
        return dict(schema=VERSION,job=key,run_id=uid,chain_id=s.get('chain_id',uid),
            status=s.get('status','launch_pending' if (self.jobs/(key+'.log')).exists() else 'created'),
            pause_requested=(root/'pause').exists(),stop=s.get('stop_reason'),unavailable=s.get('unidentifiable'),
            events=s.get('native_calls',[]),routing=get('reasoning.json') or [],
            submitted=bool(submitted),metrics=package.get('metrics',{}),
            report=package.get('report') if submitted else None,
            reviews={k:get(k+'.json').get('passed') for k in ['finance','semantic']},
            replication=get('replication.json').get('formula_reference'),
            verified=verified,screen=package.get('claims',{}).get('verdict') if submitted else None,
            fees=bills,charged_micro=sum(t['charged_micro'] for t in bills))
