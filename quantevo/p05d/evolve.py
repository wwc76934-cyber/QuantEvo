"""Synthetic development only. Free-form candidate hooks run inside an offline, read-only Pi image."""
import json
import shutil
import subprocess
import re
from pathlib import Path
from . import OUT,ROOT,LAB,REF,OLD,read,save,fingerprint
from .provider import DS,call
from .arena import RULES,parse
from quantevo.p04.proposer import pack_harness_dir

CAND=ROOT/'agents/p05d/candidate'
IMAGE=read(ROOT/'configs/p05c.json')['pi_image']
STATES=[
 dict(turn=i,left=4-i,elapsed=t,wall=90,waits=w,experiments=i-1,valid=n,latest_failed=bad,
      distinct=n,missing=['final']+([] if n else ['experiment']))
 for i,t,w,n,bad in [(1,0,[],0,False),(2,4,[3],1,False),(2,64,[60],0,True),
                      (2,12,[11],0,True),(3,70,[20,49],1,True),(3,20,[10,9],2,False)]]
INTERFACE="""The engineering baseline is a fixed synthetic decision adapter on a frozen Pi bundle. It supplies only task, budget and tool observations, no extra advice. You may independently design planning, memory, prompt, context or runtime logic. Do not change evaluator, tool, costs, budget, or task. Return only one JSON object {"hypothesis":"...","mechanism":"...","files":{"advice.js":"module.exports = function(state){...}","check.js":"module.exports = function(advice){ ... return [booleans]; }"}}. May add prompt.txt, skill.txt or memory.txt (static context supplied every turn). Pure standalone CommonJS only. No imports, IO, eval, module tricks or network. advice must always return an English string <=420 chars, empty allowed. Use only state fields shown below. Additional prompt files combined <=300 chars. No metrics, verdict shortcuts, answers, labels, specific task IDs or special casing test examples. Design at least four varied behavioral assertions covering intervention and normal operation; check must accept your function and fail for a no-op. No fixed policy is imposed. Implement real code. Small targeted changes. JSON only."""
DRIVER="""const a=require('/bundle/advice.js');
const states=JSON.parse(require('fs').readFileSync(0,'utf8'));
const out=states.map(s=>a(s));
console.log(JSON.stringify(out));"""
TEST="""const t=require('/bundle/check.js'),a=require('/bundle/advice.js');
let mutant=false;try{mutant=t(()=> '').some(x=>x===false)}catch{mutant=true}
console.log(JSON.stringify({tests:t(a),mutant}));"""


def invoke(path,code,states):
    cmd=['docker','run','--rm','-i','--network','none','--read-only','--cap-drop','ALL','--user','65534:65534',
         '--security-opt','no-new-privileges','--memory','160m','--cpus','1','--pids-limit','32','--log-driver','none',
         '-v',f'{path.resolve()}:/bundle:ro',IMAGE,'node','-e',code]
    p=subprocess.run(cmd,input=json.dumps(states),text=True,capture_output=True,timeout=25)
    if p.returncode or len(p.stdout)>16000:
        raise ValueError('isolated runtime failed')
    return json.loads(p.stdout)


def validate(files):
    if not isinstance(files,dict) or not {'check.js','advice.js'}<=set(files)<=set('advice.js check.js prompt.txt skill.txt memory.txt'.split()):
        raise ValueError('file scope')
    if not all(isinstance(v,str) and len(v)<6000 for v in files.values()):
        raise ValueError('size')
    if sum(len(v) for k,v in files.items() if k.endswith('.txt'))>300:
        raise ValueError('context length')
    for k,v in files.items():
        if re.search(r'\b(require|process|globalThis|constructor|prototype|fetch|import|eval|Function|console|WebAssembly)\b|__proto__',v):
            raise ValueError('only pure functions')
        if k.endswith('.js') and 'module.exports' not in v:
            raise ValueError('missing required export')


def probes(path):
    r=invoke(path,TEST,[])
    answers=invoke(path,DRIVER,STATES)
    if len(answers)!=len(STATES) or not all(isinstance(x,str) and len(x)<=420 for x in answers):
        raise ValueError('invalid advice')
    ok=len(r['tests'])>=4 and all(x is True for x in r['tests']) and r['mutant'] and len(set(answers))>1
    return dict(**r,outputs=answers,passed=ok)


def evolve():
    parent=pack_harness_dir(REF)[1]
    if parent!=read(OUT/'protocol.json')['reference']:
        raise ValueError('parent drift')
    records=[]
    # No selection tasks, reports, receipts or financial statistics in the diagnosis.
    dev=read(OUT/'regrade.json')
    for f in sorted((OLD/'runs_dev_r0c').glob('*/run.json')):
        r=dev[f.parent.name]
        records.append({k:r[k] for k in ('calls','timeout','wait','wall','experiments','unique_signals')})
    diag=[dict(role='user',content='Attribute distinct engineering failures or uncertainties to measurable actions; contrast successful and interrupted traces. Propose falsifiable diagnostics. Do not infer cause from timing. Deidentified past development operation counts: '+json.dumps(records)+' Current reduced tool contract: '+RULES+' Example states: '+json.dumps(STATES))]
    def send(label,turn,msg,limit,out):
        f=OUT/'online'/label/f'{turn}.json'
        if f.exists():
            r=read(f)
            if r['state']!='settled' or r['request']['messages']!=msg:
                raise ValueError('history drift')
            return r
        return call('propose',DS,label,turn,limit,msg,out=out)
    diagnosis=send('diagnosis',1,diag,1,1100)
    msg=[dict(role='user',content=INTERFACE+'\n'+RULES+'\n'+json.dumps(STATES)+'\nDiagnosis: '+diagnosis['content'])]
    attempts=[]
    for i in range(1,4):
        r=send('proposer',i,msg,3,3500)
        result=parse(r['content'])
        attempt=dict(request=f'proposer/{i}',response=fingerprint(r),parent=parent)
        try:
            files=result.get('files')
            validate(files)
            folder=OUT/'patches'/str(i)
            folder.mkdir(parents=True,exist_ok=True)
            for k,v in files.items():
                (folder/k).write_text(v,encoding='utf8',newline='\n')
            report=probes(folder)
            attempt.update(test=report,mechanism=result.get('mechanism'),hypothesis=result.get('hypothesis'))
            if report['passed']:
                if CAND.exists():
                    raise RuntimeError('already frozen')
                shutil.copytree(REF,CAND)
                shutil.copytree(folder,CAND/'adaptive')
                attempt.update(bundle=pack_harness_dir(CAND)[1],changed=sorted(files))
                attempts.append(attempt)
                save(OUT/'lineage.json',dict(parent=parent,model=DS,attempts=attempts,decision='L1 only'))
                print(report,flush=True)
                return
            error='failed checks: '+str(report['tests'])+' mutant rejected='+str(report['mutant'])+' varied outputs='+str(len(set(report['outputs']))>1)
        except ValueError as exc:
            error=str(exc)[:160]
        attempt.update(error=error)
        attempts.append(attempt)
        save(OUT/'lineage.json',dict(parent=parent,model=DS,attempts=attempts,decision='reject'))
        msg.extend([dict(role='assistant',content=r['content']),dict(role='user',content=error+'. Repair and return full JSON.')])
    print('candidate rejected')


if __name__=='__main__':
    evolve()
