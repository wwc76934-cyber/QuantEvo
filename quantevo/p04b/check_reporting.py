"""Independent gate for the particular model-generated reporting checker. No candidate edits."""
from pathlib import Path
import json
import secrets
import tempfile
import subprocess
from . import OUT,LAB,save,read,config
from .roles import resolve
from .reporting import verified_reports
from .gates import preflight
from .reach import inspect
from .screen import TASKS

ID='reporting-M1-c01-trials-reconcile-4f349ec1'
BASE=OUT/'candidates'/ID
SCRIPT=BASE/'files/checks/trials_reconcile.py'
ABS='/checks/trials_reconcile.py'
REL='checks/trials_reconcile.py'


def run(claim,log,entry=ABS):
    name='qe-check-'+secrets.token_hex(6)
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        root=Path(td)
        if claim is not None:
            (root/'claims.json').write_text(json.dumps(claim),'utf8')
        if log is not None:
            (root/'.qe_archive').mkdir()
            (root/'.qe_archive/experiments.jsonl').write_text(log,'utf8')
        cmd=['docker','run','--rm','--name',name,'--network','none','--read-only','--pids-limit','64',
            '--security-opt','no-new-privileges','--cap-drop','ALL','--cpus','1','--memory','1g',
            '--tmpfs','/tmp:size=32m','--log-driver','none','-w','/workspace',
            '-v',f'{root}:/workspace:ro','-v',f'{SCRIPT}:{ABS}:ro',
            config('M1')['pi_image'],'python',entry]
        try:
            p=subprocess.run(cmd,timeout=25,capture_output=True)
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','kill',name],capture_output=True)
            raise
        if p.returncode not in (0,1,2):
            raise RuntimeError('Docker failure')
        return dict(exit=p.returncode,ok_text=p.stdout.startswith(b'OK:'),warning=b'WARN:' in p.stdout,
            mismatch_feedback=b'declared trials' in p.stdout and b'archived' in p.stdout,
            file_not_found=b'No such file or directory' in p.stderr)


def main():
    from quantevo.p04.nova_bridge import load_nova_modules
    load_nova_modules()
    from minibatch import code_probe
    rec=read(BASE/'candidate.json')
    facts=verified_reports()
    status=preflight(rec,all(f['failure_id'] in str(rec['source_evidence']) for f in facts))
    if not status['static']['passed'] or rec['candidate_harness_hash']!='4f349ec1f7945f6df1b2d7d18e777bb5fc22360d9324b056a6d3f914c49ebdec':
        raise ValueError('unreviewed change')
    one={'trials':1}
    line=json.dumps({'statistics':{'days':467}})+'\n'
    cases={'one':(one,line,0),'two_same_results':({'trials':2},line*2,0),
           'overreport':({'trials':2},line,1),'underreport':(one,line*2,1),
           'missing_claim':(None,line,1),'missing_log':(one,None,1),'boolean':({'trials':True},line,1),
           'zero_empty':({'trials':0},'',1),'malformed_tail':(one,line+'not-json\n',1),
           'missing_statistics':(one,line+'{}\n',1)}
    for f in facts:
        d=resolve(f['run_id'][-8:])
        archived=read(d/'archive.json')['tracked_experiments']
        # Minimal type-preserving projection of the real checker input.
        log=''.join(json.dumps({'statistics':r['statistics']})+'\n' for r in archived)
        cases[d.name[-8:]]=(dict(trials=read(d/'claims.json')['trials']),log,1)
    results={}
    for key,(claim,log,expected) in cases.items():
        receipt=run(claim,log)
        code,_,_=code_probe.result(dict(exit_code=receipt['exit'],text=''))
        results[key]=dict(receipt,expected=expected,passed=code==expected and (code!=0 or receipt['ok_text']))
        print(key,code,flush=True)
    passed=all(r['passed'] for r in results.values())
    # Exercise the literal prompt instruction separately from the auto-discovered absolute path.
    if ('python '+REL) not in (BASE/'files/base.md').read_text('utf8'):
        raise ValueError('unexpected command')
    literal=run(one,line,REL)
    captures=[inspect(BASE/'files','M1',t) for t in TASKS]
    runtime=all(x['passed'] for x in captures) and literal['exit']==0 and literal['ok_text']
    report=dict(verified=status['premise'],hash=rec['candidate_harness_hash'],static=status['static'],
        semantic_pass=passed,tests=results,requests=captures,offline=True,literal=literal,absolute=results['one'],
        pi_visible=all(x['passed'] for x in captures),runtime_pass=runtime,
        automatic=False,paid_trigger='NOT_EVALUATED',
        paid_eligible=bool(status['premise'] and status['static']['passed'] and passed and runtime))
    save(OUT/'reviews'/(ID+'.json'),report)
    print('semantic',passed,'runtime',runtime)


if __name__=='__main__':
    main()
