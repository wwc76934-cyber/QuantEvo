"""Read every archived attempt, keeping private traffic outside the release."""
from collections import Counter
from . import LAB,OUT,read,digest,require
from quantevo.p05i.finalize import publish


def run():
    rows={}
    tasks=[('k','h1-e1'),('m','shares-m'),('n','risk-n')]
    tasks += [('o',p.name) for p in sorted((OUT.parent/'p05o/runs').iterdir()) if p.is_dir()]
    for phase,slug in tasks:
        dest=OUT.parent/('p05'+phase)/'runs'/slug
        root=LAB.parent/('p05'+phase)/'runs'/('k-'+slug)
        audit=read(dest/'audit.json')
        s=read(root/'state.json')
        actions=Counter()
        for a in audit['attempts']:
            n=a['call']
            q,ans=(root/k/(str(n)+'.json') for k in ('requests','answers'))
            require(a['request']==digest(q) and a['answer']==digest(ans),'traffic drift')
            actions.update(t['function']['name'] for t in read(ans).get('tool_calls',[]))
        for t in audit['experiments']:
            require(t['code']==digest(dest/(t['experiment']+'.py')),'source drift')
        require(s['calls']==len(audit['attempts']),'missing turn')
        rows[slug]=dict(source=digest(dest/'audit.json'),calls=s['calls'],actions=dict(actions),
            checks=audit['summary']['checks'],stop=s.get('stop_reason'),
            plan=s.get('plan_error'),discussion=s.get('discussion_error'),
            failures=[dict(call=f['after'],root=f.get('root'),repeat=f['repeat']) for f in s.get('failures',[])],
            previews=[x['error'] for x in s.get('synthetic',[])],drafts=len(s.get('drafts',{})))
    require(len(rows)==15,'missing historical task')
    publish(OUT/'history.json',rows)
    print(len(rows),sum(r['calls'] for r in rows.values()))


if __name__=='__main__':run()
