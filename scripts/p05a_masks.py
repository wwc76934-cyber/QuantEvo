"""Audit decoder tokens without loading weights or constructing an optimizer."""
from pathlib import Path
import json
import os
os.environ['HF_HUB_OFFLINE']='1'
from transformers import AutoTokenizer
out=Path(__file__).resolve().parents[1]/'experiments/p05a'
root=out/'episodes'
rev=json.loads((root/'frozen.json').read_text('utf8'))['rev']
t=AutoTokenizer.from_pretrained(Path.home()/'.cache/huggingface/hub/models--Qwen--Qwen2-0.5B/snapshots'/rev,
    local_files_only=True,trust_remote_code=False)
results={}
for p in sorted(root.glob('*-policy.json')):
    rows=[]
    for s in json.loads(p.read_text('utf8'))['steps']:
        obs=t.encode(s['observation']['prompt'])
        action=t.encode(s['assistant_action'],add_special_tokens=False)
        labels=[-100]*len(obs)+action
        assert action==[s['generation']['token']] and len(obs)==s['generation']['inputs']
        assert labels[:-1]==[-100]*len(obs)
        rows.append(dict(masked=len(obs),action_token=labels[-1]))
    results[p.stem]=rows
(out/'mask-audit.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
print(len(results),sum(map(len,results.values())))
