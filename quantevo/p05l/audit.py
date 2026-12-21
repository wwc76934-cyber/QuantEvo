"""No new valid reports without the original K requirements and a signed-off source check."""
from quantevo.p05i.finalize import publish
from quantevo.p05i.audit import require
from . import read, OUT, fingerprint


def extend(root,s,row,dest):
    flags=row['checks']
    package=s.get('submitted',{}).get('package')
    checks=read(OUT/'source_audit.json').get(s['task_id'],{}) if (OUT/'source_audit.json').exists() else {}
    row['source_status']=('pending' if flags.get('source_audit') is None else
        'passed' if flags['source_audit'] else 'vetoed') if package else 'not_submitted'
    row['research_status']='validated' if row['valid_complete'] else 'not_validated'
    row['revision']=s.get('revision')
    if checks:publish(dest/'source.json',checks)
    history=s.get('incidents',{})
    for key,incident in history.items():
        for sha in {incident['first'],incident['last']}|{c[t] for c in incident['changes'] for t in ('before','after')}:
            body=read(root/'versions'/(sha+'.json'))['source']
            require(fingerprint(body)==sha,'lost failure source')
            publish(dest/'versions'/(sha+'.txt'),body)
        if (incident['level']==3 and flags.get('formula') and flags.get('source_audit') and
                checks.get('package')==package and checks.get('verified_repairs',{}).get(key)):
            incident.update(level=5 if row['valid_complete'] else 4,verification=checks['verified_repairs'][key])
    publish(dest/'recovery.json',dict(roots=history,activity=s.get('activity_log',[]),stop=s.get('stop_reason')))
    actions=[]
    for n in range(1,s['calls']+1):
        a=read(root/f'answers/{n}.json')
        actions.append(dict(call=n,tools=[t['function']['name'] for t in a.get('tool_calls',[])],
            seconds=a.get('model_wait_s'),tokens=(a.get('usage') or {}).get('total_tokens'),
            micro=a['settlement']['charged_micro'],fault=a.get('fault')))
    publish(dest/'timeline.json',actions)
