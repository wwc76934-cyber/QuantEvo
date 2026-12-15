"""Post-run corroboration from host-side tool events and independent offline replays."""
import hashlib
import json
import re
from collections import Counter
from pathlib import PurePosixPath
from quantevo.p04.judge import load_visible_slice,worker_p04,four_quadrant_check
from . import LAB,OUT,read,save,digest
from .projection import evidence


def trace(d):
    raw=LAB/'runs'/d.name/'events.jsonl'
    if digest(raw)!=read(d/'controller.json')['stdout_sha256']:
        raise ValueError('edited stdout')
    actions={}
    matched=[]
    gaps=0
    for line in raw.read_text('utf8',errors='replace').splitlines():
        try:
            e=json.loads(line)
        except ValueError:
            gaps+=1
            continue
        k=e.get('toolCallId')
        if e.get('type')=='tool_execution_start':
            if not k or k in actions:
                gaps+=1
                continue
            a=e['args']
            cmd=a.get('command','')
            p=PurePosixPath(str(a.get('path',''))).name
            target=p if re.fullmatch('[a-zA-Z0-9_-]{1,30}[.](py|md|json)',p) else 'other'
            if cmd:
                target=('evaluate' if '/evaluate.py' in cmd else 'python' if 'python' in cmd else
                        'list' if cmd.strip().startswith('ls') else 'shell')
            actions[k]=dict(order=len(actions)+1,tool=e['toolName'],target=target,
                 args_hash=hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest(),ok=None)
        elif e.get('type')=='tool_execution_end':
            if k not in actions or actions[k]['ok'] is not None:
                gaps+=1
                continue
            a=actions[k]
            res=json.dumps(e.get('result',{}),sort_keys=True)
            ids=re.findall(r'exp-\d{3}-[a-f0-9]{8}',res) if a['target']=='evaluate' else []
            a.update(ok=not e.get('isError'),result_hash=hashlib.sha256(res.encode()).hexdigest(),archive_refs=ids,
                     errors=re.findall(r'\b\w{1,30}Error\b',res)[:3])
            if a['ok']:
                matched.extend(ids)
    return list(actions.values()),Counter(matched),gaps+sum(x['ok'] is None for x in actions.values())


def review(d,panel):
    v=evidence(d)
    a=read(d/'archive.json')
    acts,refs,gaps=trace(d)
    chain=[]
    previous=None
    frames={}
    last=None
    for rec in a['tracked_experiments']:
        h=rec['code_sha256']
        if not re.fullmatch(r'[0-9a-f]{64}',h):
            raise ValueError('unsafe hash')
        f=d/(h+'.txt')
        fp=None
        if f.is_file() and not f.is_symlink() and digest(f)==h:
            if h not in frames:
                try:
                    frames[h]=worker_p04(f.read_bytes(),panel)
                except (ValueError,OSError):
                    frames[h]=None
            last=frames[h]
            if last is not None:
                fp=hashlib.sha256(last.to_numpy(dtype='<f8').tobytes()).hexdigest()[:24]
        eid=rec['experiment_id']
        chain.append(dict(id=eid,code=h,linked=rec.get('parent_experiment_id')==previous,
           observed_at_tool=refs[eid]>0,replay=fp,exact_match=bool(fp and fp==rec.get('result_fingerprint'))))
        previous=eid
    final=v['artifacts'].get('factor.py')
    quadrant=None
    if v['task']=='open_pv_dev' and frames.get(final) is not None:
        quadrant=four_quadrant_check(frames[final],panel)
    return dict(termination=v['termination'],states=v['status'],metered=v['metered'],actions=acts,gaps=gaps,
        snapshots=chain,final_archived=bool(final and final in frames),quadrants_5d=quadrant,
        corroborated=bool(chain and not gaps and final in frames and
            all(x['linked'] and x['observed_at_tool'] and x['exact_match'] for x in chain)),
        repeated_outputs=len(chain)-len({r['replay'] for r in chain}),
        limitations='Hash equality checks output bytes, not every internal attempt or the economic interpretation.')


if __name__=='__main__':
    p=load_visible_slice()
    for d in sorted((OUT/'runs').iterdir()):
        f=OUT/'corroboration'/(d.name+'.json')
        if not f.exists() and (d/'grade.json').exists():
            r=review(d,p)
            save(f,r)
            print(d.name[-8:],len(r['actions']),r['gaps'],len(r['snapshots']),r['corroborated'],flush=True)
