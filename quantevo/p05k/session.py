"""Product-only outer guard. Pi may call other tools without visiting /research."""
from . import read,save,fingerprint
from quantevo.p05c.workspace_v2 import snapshot_digest


def observe(root,s):
    i=s['calls']
    path=root/f'answers/{i}.json'
    if i<1 or not path.exists():return
    ans=read(path)
    calls=ans.get('tool_calls') or []
    if not calls:return
    actions=[x['function'] for x in calls]
    key=fingerprint(dict(actions=actions,workspace=snapshot_digest(root/'workspace'),queries=len(s['tools'])))
    prev=s.get('activity',{})
    if prev.get('call')==i:return
    n=prev['count']+1 if prev.get('key')==key else 1
    s['activity']=dict(call=i,key=key,count=n)
    if n==2:
        s['outer_notice']=dict(after=i,tool=actions[-1].get('name'),observation='same request and no workspace or evidence change',
            allowed='Inspect actual last tool response. Change approach now or document partial.md. One more unchanged request stops the session.')
    elif n>2:
        s.update(draft_stop=True,stop_reason='repeated tool without progress')
        save(root/'partial.json',dict(activity=s['activity'],status='insufficient',reason=s['stop_reason']))
    else:s.pop('outer_notice',None)
