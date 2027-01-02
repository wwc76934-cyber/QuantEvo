"""Reauthenticate artifacts against snapshots and wire fingerprints before publishing."""
import sqlite3
from collections import Counter
from .online import RUNS,ledger
from . import *
from .controller import verified
from .grade import assess
from .metrics import values,REF,canonical
from quantevo.p05b.egress_b import scan_json_for_egress
import re,json


def redact(e):
    if e.startswith("claims/reference:") and ('Errno' in e or 'QuantProjects' in e):return 'claims/reference:missing asset'
    return e


def row(root,db):
    s=read(root/'state.json')
    a=assess(root)
    a['errors']=[redact(e) for e in a['errors']]
    a.pop('review',None)
    dest=OUT/'runs'/root.name
    dest.mkdir(exist_ok=True,parents=True)
    sent={}
    queries=[]
    seen={}
    details=[]
    actions=[]
    for d in s['delivery']:
        n=d['call']
        t=db.execute('select request_fp,state,charged_micro from tickets where run_id=? and attempt_index=?',(root.name,n)).fetchone()
        if not t:continue
        req=read(root/'requests'/f'{n}.json')
        payload=dict(model=s['model'],messages=req['messages'],temperature=.4,max_tokens=min(req.get('max_tokens') or 4096,4096),
                     stream=True,stream_options={'include_usage':True},enable_thinking=False)
        if req.get('tools'):payload['tools']=req['tools']
        assert t[0]==fingerprint(payload)
        reply=root/'answers'/f'{n}.json'
        response=read(reply) if reply.exists() else {}
        content=str(response.get('content',''))+json.dumps(response.get('tool_calls',[]),ensure_ascii=False)
        if 'research.py get' in content:queries.append(n)
        delivered=[]
        if t[1]=='settled' and reply.exists() and 'fault' not in response:
            for item in d['summaries']:
                i=item['id']
                assert json.dumps(item,separators=(',',':')) in req['messages'][-1]['content']
                sent.setdefault(i,[]).append(n)
                delivered.append(i)
            for i in sent:
                if re.search(r'\b'+i+r'\b',content):seen.setdefault(i,[]).append(n)
        actions.append(dict(call=n,action=d.get('action'),request_fp=t[0],state=t[1],micro_cny=t[2],summary_ids=delivered))
    claims=read(root/'bound.json')
    refs=claims.get('evidence_citations',[])
    selection=claims.get('selection') or s.get('selected',{})
    used=set((claims.get('support') or [])+(claims.get('against') or [])+[selection.get('selected_experiment_id'),selection.get('matched_backtest')])
    for t in s['tools']:
        i=t['experiment']
        r=verified(root,s,t,True)
        fields=values(r)
        cited=[c for c in refs if c['experiment_id']==i]
        for c in cited:
            assert c['signed_value']==fields[c['metric_name']] and c['source_code_hash']==t['code'] and c['receipt_fingerprint']==t['source']
        details.append(dict(**t,metrics=fields,authenticated=True,prefix=r.get('causality'),delivered=sent.get(i,[]),
            referenced=seen.get(i,[]),decision=i in used,rendered_metrics=[x['metric_name'] for x in cited]))
    ev=[t for t in details if t['status']=='ok']
    v=[t for t in ev if t['eligible']]
    unique=len({t['code'] for t in v if t['name']=='eval'})
    repeats=len(details)-len(set((t['code'],t['name']) for t in details))
    verdict=claims.get('verdict')
    review=read(root/'review.json') if (root/'review.json').exists() else {}
    raw=(root/'workspace/report.md').read_text(encoding='utf8') if a['report'] else ''
    typed=REF.findall(raw)
    eligible_values={t['experiment']:t['metrics'] for t in v}
    unresolved=[i+'.'+k for i,k in typed if canonical(k) not in eligible_values.get(i,{})]
    queryable=sum(any(n>t['at_call'] and action['state']=='settled' for n,action in
                       ((d['call'],d) for d in actions)) for t in ev)
    res=dict(run=root.name,arm=s['arm'],task=s['task_id'],status=s['status'],calls=s['calls'],seconds=s['elapsed'],
        cny=s['cny'],model_seconds=s['model_wait_s'],tool_seconds=round(sum(t['seconds'] for t in details),2),
        exhausted=s['status'] in ('exhausted','budget_stopped') or s['elapsed']>=1200,interventions=0,
        infrastructure_restarts=int(root.name in ('h-1-B0','h-2-B1')),experiments=unique,repeats=repeats,
        cache_hits=sum(t['reuse'] for t in details),issued=len(details),authenticated=len(details),available=len(ev),
        delivered=sum(bool(t['delivered']) for t in ev),referenced=sum(bool(t['referenced']) for t in ev),
        subsequent_request=queryable,get_calls=queries,typed_references=len(typed),
        resolved_references=len(typed)-len(unresolved),unresolved=unresolved,
        explicit_decisions=sum(t['decision'] for t in ev),cited=sum(bool(t['rendered_metrics']) for t in ev),
        negative=verdict=='rejects',correct_negative=a['valid_complete'] and verdict=='rejects',
        blocked=len(s.get('blocked',[])),dynamic_closed=sum(not p['allow_eval'] for p in s['plans']),
        fixed_closed=sum(not p['fixed_last3_allow'] for p in s['plans']),
        policy_disagreements=sum(p['fixed_last3_allow']!=p['allow_eval'] for p in s['plans']),
        selected=selection.get('selected_experiment_id'),matched_bt=selection.get('matched_backtest'),
        bundle=s['harness_loading']['loaded_bundle_sha256'],**a)
    if s['arm']=='B2_new':assert res['bundle']==read(OUT/'precheck.json')['candidate_hash']
    if sum(d['micro_cny'] for d in actions)!=round(s['cny']*1_000_000):
        raise ValueError('cost accounting mismatch '+s['run'])
    public=dict(summary=res,question=s['question'],snapshot=s['panel_sha256'],preregistration=s['preregistration'],
        selection=selection,review=review,actions=actions,experiments=details,plans=s['plans'],blocked=s.get('blocked',[]))
    if scan_json_for_egress(public,'export',allow_synthetic_ids=False):raise ValueError(root.name)
    save(dest/'audit.json',public)
    if not res['report']:
        save(dest/'partial.json',dict(author='system',status=a['acceptance_status'],failed_checks=a['errors'],
            last_state=s['status'],available=[t['experiment'] for t in ev],
            pending_at_last_request=s['plans'][-1]['missing_roles'] if s['plans'] else ['research']))
    return res


def main():
    db=sqlite3.connect((LAB/'ledger/shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    rows=[row(root,db) for root in sorted(RUNS.glob('h-*')) if (root/'acceptance.json').exists()]
    for r in rows:print(r['run'],r['available'],r['delivered'],r['acceptance_status'],r['errors'])
    save(OUT/'comparison.json',rows)
    spend=ledger().summary()
    del spend['db_path']
    spend['by_role']=[dict(role=r,count=n,micro=m) for r,n,m in db.execute('select role,count(*),sum(charged_micro) from tickets group by role')]
    save(OUT/'billing.json',spend)
    print(spend['total_conservative_cny'])


if __name__=='__main__':main()
