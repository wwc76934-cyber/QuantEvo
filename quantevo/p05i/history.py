"""Read-only reconciliation. Historical decisions remain immutable."""
import json,sqlite3,re
from collections import Counter
from . import HLAB,HOUT,OUT,read,digest,fingerprint
from .control import evidence
from .binding import bind
from quantevo.p05c.workspace_v2 import snapshot_digest


def run():
    db=sqlite3.connect((HLAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    result={}
    for summary in read(HOUT/'comparison.json'):
        name=summary['run']
        root=HLAB/'runs'/name
        s=read(root/'state.json')
        public=read(HOUT/'runs'/name/'audit.json')
        assert summary==public['summary']
        assert snapshot_digest(root/'workspace')==s['snapshot'] and snapshot_digest(root/'trace')==s['history']
        signed=evidence(root,s,True)
        rec={i:r for i,r in signed.items() if r['status']=='ok'}
        byhash={}
        timeline=[]
        duplicates=[]
        byrole={}
        for t in s['tools']:
            i=t['experiment']
            if i in rec and t['name']=='eval':
                if t['code'] in byhash:duplicates.append([i,byhash[t['code']]])
                byhash[t['code']]=i
                byrole[t['role']]=i
        for d in public['actions']:
            n=d['call']
            row=db.execute('select request_fp,state,charged_micro from tickets where run_id=? and attempt_index=?',(name,n)).fetchone()
            req=read(root/'requests'/f'{n}.json')
            payload=dict(model=s['model'],messages=req['messages'],temperature=.4,max_tokens=min(req.get('max_tokens') or 4096,4096),
                stream=True,stream_options={'include_usage':True},enable_thinking=False)
            if req.get('tools'):payload['tools']=req['tools']
            assert (fingerprint(payload),d['state'],d['micro_cny'])==row
            ans=read(root/'answers'/f'{n}.json')
            actions=[]
            for call in ans.get('tool_calls',[]):
                f=call['function']
                try:args=json.loads(f['arguments'])
                except ValueError:args={}
                text=str(args.get('command',args.get('path','')))
                m=re.search(r'research\.py (eval|bt|select|list|get)',text)
                action=m[1] if m else next((x for x in ['report.md','claims.json','notes.md','factor.py','/trace','/data/schema.json','8199'] if x in text),f['name'])
                actions.append(action)
            timeline.append([n,actions or ['fault' if ans.get('fault') else 'finish'],d['summary_ids']])
        report=root/'workspace/report.md'
        errors=[]
        cells=[]
        if report.exists():
            _,cells,errors=bind(report.read_text('utf8'),rec,{t['experiment']:t['code'] for t in s['tools']},{},False)
        result[name]=dict(original_grade=summary['acceptance_status'],status=s['status'],source_audit=digest(HOUT/'runs'/name/'audit.json'),
            authenticated=len(signed),success=len(rec),projected=len(timeline),duplicate_eval_ids=duplicates,role_ids=byrole,
            prefix_failures=[i for i,v in rec.items() if v.get('causality',{}).get('passed') is False],
            get_calls=summary['get_calls'],closure=s.get('selected',{}).get('selected_experiment_id'),
            matched=summary['matched'],files=sorted(p.name for p in (root/'workspace').glob('*') if p.is_file()),
            typed=len(cells),binding_only_errors=errors,original_errors=summary['errors'],decision_trace=timeline)
    assert len(result)==16 and sum(x['authenticated'] for x in result.values())==88
    print(len(result),sum(x['projected'] for x in result.values()),sum(x['typed'] for x in result.values()))
    for n,v in result.items():
        if v['typed']:print(n,v['typed'],v['binding_only_errors'][:3])
    (OUT/'h_failure_replay.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))


if __name__=='__main__':run()
