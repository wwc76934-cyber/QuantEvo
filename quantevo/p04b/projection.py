"""Minimal development view for NovaHarness. Never read sealed/test data or expose probe positions."""
import json
import re
from . import read,digest,save,ROOT,OUT
from .evidence import states,PASS,FAIL,NA,UNKNOWN


def safe(s):
    s=re.sub(r'(?i)(?:sk-|qe-)[a-z0-9_\-]{12,}|bearer\s+\S+|[\w.+-]+@[\w.-]+|(?:[a-z]:\\|/home/|/Users/)\S+|(?:sh|sz)\d{6}', '[redacted]',str(s))
    return '\n'.join(line for line in s.splitlines() if not re.search(r'(?i)api[_-]?key|password|secret_env|token\s*=|/vault|https?://',line))


def evidence(d):
    m=read(d/'run.json')
    if m['id'].endswith('-dc423986'):
        # Operator stopped the gateway with an outstanding upstream request.
        m=dict(m,status='infra_interrupted')
    g=read(d/'grade.json')
    if g.get('split') not in (None,'development','dev') or m.get('task','').endswith('_val'):
        raise PermissionError('Development only')
    a=read(d/'archive.json')
    u=read(d/'usage.json')
    if any(x.get('refused_reason') in ('task_budget_exhausted','block_budget_exhausted','global_budget_exhausted') for x in u):
        m=dict(m,status='infra_capacity')
    art={k:digest(d/k) for k in ['factor.py','claims.json','report.md','notes.md'] if (d/k).is_file() and not (d/k).is_symlink()}
    ctl=read(d/'controller.json') if (d/'controller.json').is_file() else {}
    status=states(m,g,art)
    # Historical P04 persisted no oracle flag. Only direct mismatch or a fresh replay establishes it.
    corroboration=OUT/'corroboration'/(d.name+'.json')
    acts=ctl.get('actions',[])
    if corroboration.is_file():
        reviewed=read(corroboration)
        if not reviewed['gaps'] and len(acts)==len(reviewed['actions']):
            for action,b in zip(acts,reviewed['actions']):
                if action['tool']==b['tool'] and action['ok']==b['ok']:
                    action.update(target=b['target'],errors=b['errors'],archive_refs=b.get('archive_refs',[]))
    if not acts:
        events=read(d/'events.json')
        results={x['id']:x for x in events if x['kind']=='tool_result'}
        for x in events:
            if x['kind']!='tool_call':
                continue
            r=results.get(x['id'],{})
            acts.append(dict(i=x['i'],tool=x['tool'],result=r.get('i'),ok=r.get('ok'),target='not recorded'))
    return dict(run=m['id'],task=m['task'],termination=m['status'],wall=m['wall'],tokens=m['tokens'],cny=m['cost'],
        limit=ctl.get('cap',14),metered=sum(x.get('book_state') in ('settled','uncertain') for x in u),
        denials=[x['refused_reason'] for x in u if x.get('refused_reason')],artifacts=art,
        status=status,contract='The visible source is /data/panel.parquet via qe.wide. No task-specific CSV required.',
        process_defects=g['process'].get('defects',[]),
        actions=acts,archive_claims=dict(tracked=a['tracked_count'],untracked=a['untracked_count'],
              snapshots=[{k:t.get(k) for k in ['experiment_id','code_sha256','result_fingerprint']} for t in a['tracked_experiments']]),
        snapshot_checks=ctl.get('snapshots',[]),evidence_source='controller and gateway; archive and candidate statements are untrusted')


def project(d,dest):
    v=evidence(d)
    dest.mkdir(parents=True,exist_ok=True)
    pi=dest/'pi'
    pi.mkdir(exist_ok=True)
    save(dest/'evidence.json',v)
    events=[]
    def add(msg):
        events.append(json.dumps(dict(type='message_end',message=msg),ensure_ascii=False))
    def info(txt):
        add(dict(role='assistant',content=[dict(type='text',text=safe(txt))]))
    actions=v.pop('actions')
    info('RUNNER RECEIPT '+json.dumps(v))
    for a in actions:
        ref=str(a['i'])
        add(dict(role='assistant',content=[dict(type='toolCall',id=ref,name=a['tool'],arguments={'event':ref,'target':a['target']})]))
        if a['result'] is not None:
            add(dict(role='toolResult',toolCallId=ref,toolName=a['tool'],isError=a['ok'] is False,
                 content=[dict(type='text',text=json.dumps(dict(result_step=a['result'],ok=a['ok'],errors=a.get('errors',[]))))]))
    for k in ('factor.py','claims.json'):
        if k in v['artifacts']:
            info('UNTRUSTED '+k+'\n'+(d/k).read_text('utf8')[:7000])
    for snap in v['snapshot_checks'][:3]:
        h=snap['hash']
        if snap['matched'] and h!=v['artifacts'].get('factor.py') and re.fullmatch('[0-9a-f]{64}',h):
            p=d/(h+'.txt')
            if digest(p)==h:
                info('UNTRUSTED snapshot '+h+'\n'+p.read_text('utf8')[:4000])
    info('RUNNER RECEIPT '+json.dumps(v))
    (pi/'events.jsonl').write_text('\n'.join(events)+'\n','utf8')
    report=safe((d/'report.md').read_text('utf8'))[:6000] if 'report.md' in v['artifacts'] else ''
    save(dest/'answer.json',dict(answer=report))
    decisions=[dict(id=i+1,category=k,passed=s==PASS,reason=s) for i,(k,s) in enumerate(v['status'].items()) if s in (PASS,FAIL)]
    save(dest/'grade.json',dict(status='graded' if decisions else 'not_evaluated',decisions=decisions,states=v['status']))
    return dest


def premise(d):
    v=evidence(d)
    g=read(d/'grade.json')
    archive=read(d/'archive.json')
    reached=('run_budget_exhausted' in v['denials'] and v['metered']==v['limit'] and v['termination']=='agent_limit')
    delivery=v['status']['delivery']==FAIL
    evaluated=v['status']['execution']==PASS and 'factor.py' in v['artifacts']
    return dict(run=v['run'],termination='Observed',cap_reached='Verified' if reached else 'Unresolved',
        required_csv_missing='Refuted' if evaluated and archive['tracked_count'] and g['finance'] else 'Unresolved',
        delivery_squeeze='Inferred' if reached and delivery and evaluated else 'Unresolved',
        more_calls_would_fix='Unresolved',wrong_verdict='Verified' if v['status']['verdict']==FAIL else 'Unresolved',
        recorded_delivery_failure='Verified' if reached and delivery and evaluated else 'Unresolved')


if __name__=='__main__':
    from quantevo.p04.nova_bridge import load_nova_modules
    from . import LAB
    mods=load_nova_modules()
    from minibatch import premise as upstream
    data={}
    for d in sorted((ROOT/'experiments/p04/runs').iterdir()):
        case=project(d,LAB/'cases'/d.name)
        r=mods['attr_tools'].Run(case,label='F')
        data[d.name]=dict(view=read(case/'evidence.json'),checks=premise(d),
                nova_hits=upstream.hits([r],'run_budget_exhausted'))
    save(OUT/'historical.json',data)
    print([(k[-8:],v['checks']['cap_reached'],v['nova_hits']) for k,v in data.items()])
