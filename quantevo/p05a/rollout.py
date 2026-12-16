"""Paired local development run. No policy optimizer."""
import argparse
import json
import os
import subprocess
from pathlib import Path
from . import OUT,ROOT,LAB,save,read
from .bindings import fingerprint,sha
from .episode import Environment,PLAN


def run(py,dest):
    dest.mkdir(parents=True,exist_ok=True)
    script=ROOT/'scripts/p05a_policy.py'
    env={k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','USERPROFILE','TEMP','TMP','PATH','WINDIR','LOCALAPPDATA','APPDATA'}}
    proc=subprocess.Popen([py,'-I','-X','utf8',str(script)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          text=True,encoding='utf8',env=env)
    try:
        config=json.loads(proc.stdout.readline())
        if config['weights']!=PLAN['weights']:
            raise ValueError('model drift')
        files=[script,OUT/'plan.json',*(Path(__file__).parent/x for x in ['episode.py','tasks.py','rollout.py','slices.py','bindings.py']),
               ROOT/'quantevo/p04d/worker_long.py',ROOT/'quantevo/p04d/runner_d.py']
        config['assets']={x.relative_to(ROOT).as_posix():sha(x) for x in files}
        cfg=dest/'frozen.json'
        if cfg.exists() and read(cfg)!=config:
            raise ValueError('use new run directory')
        save(cfg,config)
        def sample(task,seed,arm,scripted=''):
            actor='control' if scripted else 'model'
            eid=f'{task}-{seed}-{arm}-{scripted or "policy"}'
            e=Environment()
            obs=e.reset(task,seed,arm,actor,actor if scripted else PLAN['policy'],fingerprint([config,arm]),eid)
            path=dest/(eid+'.json')
            if path.exists():
                raise ValueError('do not overwrite')
            while obs:
                if scripted:
                    reply=dict(action=scripted[len(e.steps)],inputs=0,seconds=0)
                else:
                    proc.stdin.write(json.dumps(obs)+'\n')
                    proc.stdin.flush()
                    reply=json.loads(proc.stdout.readline())
                try:
                    obs=e.step(reply)
                except (OSError,subprocess.SubprocessError) as failure:
                    e.reason='infrastructure'
                    save(path,e.finish())
                    raise RuntimeError('pair incomplete, preserve and retry in separate directory') from failure
            result=e.finish()
            save(path,result)
            print(eid,''.join(s['assistant_action'] for s in e.steps),result['reward_components']['state'],flush=True)
        for i,row in enumerate(PLAN['order']):
            task,arms=row.split(':')
            for arm in arms.split(','):
                sample(task,5101+i,arm)
        for task,seed,actions in [('A',1101,['5Y','3Y','35Y','55Y','3S']),
              ('B',5102,['1Y','2Y','12Y']),('C',5103,['1N','1Y','1U','2Y']),('D',5104,['1U','2U','21U','4X'])]:
            for script_actions in actions:
                sample(task,seed,'ref',script_actions)
    finally:
        proc.stdin.close()
        proc.wait(timeout=30)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('python')
    parser.add_argument('--out',type=Path,default=LAB/'replication')
    args=parser.parse_args()
    run(args.python,args.out)
