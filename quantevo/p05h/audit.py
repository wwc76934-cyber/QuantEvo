"""Read only published G development runs. Match model payloads to SQLite tickets."""
import json, sqlite3, re
from collections import Counter
from quantevo.p04c.receipts import verify_receipt
from . import OLD,G,OUT,DEMO,read,save,digest,fingerprint


def sessions():
    for prefix, table, key in [('pilot_runs','pilot_results','per_run'),('b2_validation_runs','b2_validation_results','runs')]:
        for row in read(G/(table+'.json'))[key]:
            yield OLD/prefix/row['run_id']
    yield DEMO


def trace(root,db):
    s=read(root/'state.json')
    key=(root/'key').read_bytes()
    events=[json.loads(x) for x in (root/'trace/events.jsonl').read_text('utf8').splitlines()]
    tools={}
    windows={}
    for e in events:
        if e['type']=='tool_execution_start':
            tools[e['toolCallId']]=[e.get('args',{}).get('command',''),'']
        if e['type']=='message_end' and e['message']['role']=='toolResult':
            m=e['message']
            end=m.get('timestamp',0)/1000
            windows[m['toolCallId']]=(end-m.get('durationMs',0)/1000,end)
            tools.setdefault(m['toolCallId'],['',''])[1]='\n'.join(c.get('text','') for c in m['content'])
    reqs=[]
    for d in s['delivery']:
        n=d['call']
        path=root/'requests'/f'{n}.json'
        if not path.exists():continue
        raw=read(path)
        payload=dict(model=s['model'],messages=raw['messages'],temperature=.4,max_tokens=min(raw.get('max_tokens') or 4096,4096),
                     stream=True,stream_options={'include_usage':True},enable_thinking=False)
        if raw.get('tools'):payload['tools']=raw['tools']
        row=db.execute('select request_fp,state from tickets where run_id=? and attempt_index=?',(s['run'],n)).fetchone()
        if row and row[0]!=fingerprint(payload):raise ValueError((root.name,n,'payload mismatch'))
        answer=root/'answers'/f'{n}.json'
        reqs.append((n,raw['messages'],bool(row),json.dumps(read(answer) if answer.exists() else {})))
    details=[]
    for t in s['tools']:
        eid=t['experiment']
        r=read(root/'receipts'/(eid+'.json'))
        ok,why=verify_receipt(r,key,expected_run_id=s['run'],expected_task_id=s['task_id'],now=r['issued_at']+1)
        assert ok and fingerprint(r)==t['source'] and t['code']==digest(root/'receipts'/(eid+'.py')),why
        if t['status']!='ok':continue
        matches=[(k,c,v) for k,(c,v) in tools.items() if r['nonce'] in v or r['hmac_sha256'] in v]
        if not matches:
            matches=[(k,c,v) for k,(c,v) in tools.items() if re.search(r'(?<!\w)'+eid+r'(?!\w)',v) and 'receipt_version' in v]
        content_hits=[k for k,_,_ in matches]
        join='content'
        if not matches or matches[0][0] not in windows or windows[matches[0][0]][0]>r['issued_at']+1:
            join='unique_elapsed_window'
            matches=[(k,c,v) for k,(c,v) in tools.items() if k in windows and
                     windows[k][0]-.5<=r['issued_at']<=windows[k][1]+.5 and windows[k][1]-windows[k][0]>1]
            if len(matches)>1:matches=[]
        ident,cmd,text=matches[0] if matches else ('','','')
        relevant=[n for n,m,sent,a in reqs if sent and ident and any(x.get('tool_call_id')==ident for x in m)]
        avail=[n for n,m,sent,a in reqs if sent and any(r['nonce'] in str(x['content']) for x in m if x['role']=='tool')]
        summary=[n for n,m,sent,a in reqs if sent and any(t['source'] in str(x['content']) and 'verified_summary' in str(x['content']) for x in m if x['role']=='tool')]
        referenced=[n for n,m,sent,a in reqs if n in relevant and re.search(r'\b'+eid+r'\b',a)]
        if summary:reason='delivered'
        elif not ident:reason='no_exact_tool_join'
        elif not relevant:reason='no_following_tool_context'
        elif "KeyError: 'receipt'" in text:reason='parser_expects_wrapper'
        elif "startswith('{')" in cmd and '(no output)' in text:reason='parser_skips_prefixed_json'
        elif 'urllib' in cmd or '8199' in cmd:reason='direct_api'
        elif text.count('QE_TRUSTED_RECEIPT_JSON:')>1:reason='multiple_in_bash'
        elif 'QE_TRUSTED_RECEIPT_JSON:' not in text or 'head ' in cmd or 'tail ' in cmd:reason='filtered_output'
        elif not s['arm'] in ('B1','B2','S'):reason='digest_disabled'
        else:reason='inspect'
        details.append(dict(experiment=eid,source=t['source'],code=t['code'],authenticated_at_issue=True,
             pi_tool=ident,markers=text.count('QE_TRUSTED_RECEIPT_JSON:'),direct='urllib' in cmd or '8199' in cmd,
             join=join,content_hits=content_hits,projected=relevant,raw_nonce=avail,summary=summary,explicit_reference=referenced,reason=reason))
    counts=Counter(o['pi_tool'] for o in details if o['pi_tool'])
    for o in details:o['same_tool_successes']=counts[o['pi_tool']]
    return dict(arm=s['arm'],issued=len(s['tools']),authenticated=len(s['tools']),success=len(details),
        tickets_checked=sum(x[2] for x in reqs),available=sum(bool(x['raw_nonce']) for x in details),
        summaries=sum(bool(x['summary']) for x in details),referenced=sum(bool(x['explicit_reference']) for x in details),
        reasons=Counter(x['reason'] for x in details),observations=details)


if __name__=='__main__':
    db=sqlite3.connect((OLD/'ledger/p05g_shared.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
    out={}
    for p in sessions():
        x=trace(p,db)
        out[p.name]=x
        print(p.name,x['success'],x['summaries'],x['available'],x['reasons'])
    save(OUT/'delivery.json',out)
