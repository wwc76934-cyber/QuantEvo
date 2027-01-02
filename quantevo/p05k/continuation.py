"""Verify the continuation and publish paired results, never blend them with the main study."""
from . import OUT,RUNS,read,digest,fingerprint
from .analysis import statistics
from .pilot import prompt
from .rsi import patch,material
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish

REPEATS=('c1-b0-r','c1-k-r')
PAIRS=(('h1-j','h1-e1'),('h2-j','h2-e1'))


def lineage(root,state):
    """Publish action hashes and timing, never shell arguments or raw traces."""
    items=[]
    for i in range(1,state['calls']+1):
        ans=read(root/f'answers/{i}.json')
        action=[x['function'] for x in ans.get('tool_calls',[])]
        tools=[t for t in state['tools'] if t['at_call']==i]
        items.append(dict(call=i,tools=[a['name'] for a in action],digest=fingerprint(action) if action else None,
              experiments=[t['experiment'] for t in tools],sources=[t['code'] for t in tools],
              incidents=[e['kind'] for e in state.get('failures',[]) if e['after']==i],
              micro=ans['settlement']['charged_micro'],fault=ans.get('fault')))
    return items


def compare(rows):
    def group(tasks):return statistics([rows[k] for k in tasks])
    parent,candidate=zip(*PAIRS)
    j,e=group(parent),group(candidate)
    wins=[a[:2] for a,b in PAIRS if rows[b]['valid_complete'] and not rows[a]['valid_complete']]
    losses=[a[:2] for a,b in PAIRS if rows[a]['valid_complete'] and not rows[b]['valid_complete']]
    return dict(repeats=group(REPEATS),J=j,E1=e,valid_wins=wins,valid_losses=losses,
                strict_gain_without_loss=bool(wins and not losses))


def run():
    snapshot=OUT/'before_resume'
    old=read(snapshot/'results.json')
    now=read(OUT/'results.json')
    rows={r['task']:r for r in now['attempts']}
    base={r['task']:r for r in old['attempts'] if r['task']!=REPEATS[0]}
    new=REPEATS+sum(PAIRS,())
    require(len(base)==16 and len(rows)==len(now['attempts']) and set(rows)==set(base)|set(new),'wrong cohort')
    require(all(rows[t]==v for t,v in base.items()),'main study changed')
    previous=read(snapshot/'runs/c1-b0-r/audit.json')
    resumed=read(OUT/'runs/c1-b0-r/audit.json')
    require(previous['attempts']==resumed['attempts'][:1] and previous['attempts'][0]['fault']==402
            and previous['config']==resumed['config'],'restart replaced original attempt')
    tasks=read(OUT/'tasks.json')
    suffix=patch()
    require(all(tasks[t][1] not in str(material())+suffix for t in ('c1','h1','h2')),'question leakage')
    logs={}
    for slug in new:
        root=RUNS/('k-'+slug)
        state=read(root/'state.json')
        mode,question=tasks[slug[:2]]
        arm=slug.split('-')[1].upper()
        text=prompt(question,arm,mode,1.5)
        require(state['chain_id']==root.name and state['arm']==arm and state['mode']==mode and
                state['question']==question and not state.get('workbench') and state['chain_cap']==1.5
                and state['limit']==24 and state['max_seconds']==1200,'trial configuration')
        if arm=='E1':require(text==prompt(question,'J',mode,1.5)+'\n'+suffix,'unexpected change')
        n=2 if slug==REPEATS[0] else 1
        messages=read(root/f'requests/{n}.json')['messages']
        copies=sum(isinstance(m['content'],list) and any(part.get('text','').strip()==text.strip()
                   for part in m['content']) for m in messages if m['role']=='user')
        require(copies>=1 and all(m['role'] in ('system','user') for m in messages),'prompt delivery')
        require(state['calls']>=n and any(read(root/f'answers/{i}.json').get('tool_calls')
                    for i in range(n,state['calls']+1)),'no Pi actions')
        row=rows[slug]
        actions=lineage(root,state)
        require(sum(a['micro'] for a in actions)==row['research_micro'],'research spend')
        require(all(a['name'] in ('read','write','bash','edit') for i in range(n,state['calls']+1)
                    for a in (tc['function'] for tc in read(root/f'answers/{i}.json').get('tool_calls',[]))),'out of scope')
        if row['checks']['engineering']:
            require('formula' in row['checks'] and 'semantic' in row['checks'] and
                    slug in read(OUT/'source_audit.json'),'incomplete audit')
        logs[slug]=dict(delivered_at=n,prompt_copies=copies,chain=state['chain_id'],prompt=fingerprint(text),
            evidence=digest(OUT/'runs'/slug/'audit.json'),first_request=digest(root/f'requests/{n}.json'),actions=actions)
    probes=[a for a in now['ledger'] if a['role']=='availability']
    delta=now['micro']-old['micro']
    carried=previous['summary']['total_micro']
    require(delta==sum(rows[k]['total_micro'] for k in new)-carried+sum(p['micro'] for p in probes),'cost duplication')
    summary=dict(compare(rows),initial_micro=old['micro'],additional_micro=delta,total_micro=now['micro'],
                 carried_micro=carried,extra_tickets=now['tickets']-old['tickets'],runs=logs)
    publish(OUT/'continuation.json',summary)
    print(summary['strict_gain_without_loss'],delta,now['micro'])


if __name__=='__main__':run()
