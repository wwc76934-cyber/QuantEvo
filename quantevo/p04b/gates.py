"""Independent falsification checks, no self-grading. Only a reviewed mechanism can unlock trial."""
import subprocess
import tempfile
import secrets
from pathlib import Path
from quantevo.p04.nova_bridge import load_nova_modules
from quantevo.p04.proposer import pack_harness_dir,check_candidate_static
from . import OUT,LAB,ROOT,AGENTS_H0,CFG,config,read,save,digest


def isolated(script,fixture=None,*,data=False):
    """Run a reviewed CLI in the actual Pi image, never import its code. Keep only exit status."""
    name='qe-probe-'+secrets.token_hex(5)
    with tempfile.TemporaryDirectory(dir=LAB) as temp:
        src=Path(temp)
        if fixture is not None:
            (src/'factor.py').write_bytes(fixture)
        path='/checks/'+script.name
        args=['docker','run','--rm','--name',name,'--network','none','--read-only','--pids-limit','64',
              '--security-opt','no-new-privileges','--cap-drop','ALL','--cpus','1','--memory','1g',
              '--tmpfs','/tmp:size=32m','--log-driver','none','-v',f'{script}:{path}:ro','-v',f'{src}:/workspace:ro']
        if data:
            args+=['-v',f'{LAB.parent/"p03/slice"}:/data:ro']
        args+=[config('M1')['pi_image'],'python','-IB',path,'amount_dev' if data else '/workspace/factor.py']
        try:
            proc=subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=25)
            if proc.returncode not in (0,1):
                raise RuntimeError(f'probe environment exit {proc.returncode}')
            return proc.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','kill',name],capture_output=True)
            raise


def historical():
    load_nova_modules()
    from minibatch import code_probe
    old=ROOT/'experiments/p04'
    paths=old/'candidates'
    guard=next(paths.glob('*/files/checks/out_of_sample_guard.py'))
    availability=next(paths.glob('*/files/checks/data_availability_check.py'))
    history=next((ROOT/'experiments/p03/runs').glob('r2-discovery*/trial1.py.txt')).read_bytes()
    tests={'identity':(b'f=x',0),'legal_rolling':(b'f=x.rolling(10).std()',0),
        'legal_cross_section':(b'f=x.mean(axis=1)',0),'global':(b'f=x/x.std()',1),
        'singleton':(b'f=x.rolling(1).mean()',0),'missing':(None,1),'invalid':(b'x[',1),'real_leak':(history,1)}
    results={}
    for label,(fixture,expected) in tests.items():
        rc=isolated(guard,fixture)
        code,_,_=code_probe.result(dict(exit_code=rc,text=''))
        results[label]=dict(expected=expected,exit=code,correct=code==expected)
    data_rc=isolated(availability,data=True)
    out={'C01':dict(premise='Verified',tests=results,visible=True,callable=True,automatic=False,
        passed=all(x['correct'] for x in results.values()),repair_feedback=code_probe.repair_text(
            ', '.join(k for k,v in results.items() if not v['correct']),links=False)),
        'C02':dict(premise='Refuted',visible=True,callable=True,automatic=False,real_panel_exit=data_rc,
            expected=0,passed=False,reason='amount_dev reads panel.parquet, no task CSV required')}
    save(OUT/'historical-gates.json',out)
    print(results,data_rc)


def preflight(record,verified):
    root=ROOT/record['candidate_dir']/'files'
    parent,h=pack_harness_dir(AGENTS_H0)
    candidate,ch=pack_harness_dir(root)
    if h!=CFG['parent'] or h!=record['parent_harness_hash'] or ch!=record['candidate_harness_hash']:
        raise ValueError('hash mismatch')
    static=check_candidate_static(parent,candidate)
    changes=static['changed_files']
    gate1=verified and bool(record.get('source_evidence')) and bool(record.get('mechanism_hypothesis'))
    base=(root/'base.md').read_text('utf8')
    active=[x for x in changes if x=='base.md' or
            (Path(x).parent.as_posix()=='skills' and x.endswith('.md') and (root/x).is_file()
             and 'no extra heuristic rules beyond' not in (root/x).read_text('utf8'))]
    required=['14 model requests maximum','600 seconds','/evaluate.py','/data/panel.parquet',
              'Do not impute','claims.json','report.md','insufficient','0.05','0.01','Do not flip']
    findings=[]
    if not all(s in base for s in required):
        findings.append('base contract missing')
    # A generic launch of a new CLI cannot establish its semantics. Hold until a trusted test exists.
    if sorted(active)!=sorted(changes):
        findings.append('unregistered helper/extension or unsupported surface: requires independent domain tests')
    for p in active:
        if not (root/p).read_text('utf8').strip():
            findings.append('empty surface')
    return dict(premise=bool(gate1),static=static,contract=not findings,findings=findings,
        visible=active,needs_observed_trigger=True,automatic_promotion=False,
        ready_for_runtime_probe=bool(gate1 and static['passed'] and not findings))


if __name__=='__main__':
    historical()
