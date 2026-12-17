"""Verify the local, assisted discovery case. Export only aggregate receipts and reviewed actions."""
import json
from quantevo.p04c.receipts import verify_receipt
from quantevo.p05b.egress_b import RECEIPT_PREFIX
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence
from quantevo.p05d.evidence import fields
from .desk import folder
from .delivery import project
from . import OUT, read, save, digest, fingerprint


def audit_case(root):
    state=read(root/'state.json')
    if state['status']!='report_available' or state['cny'] or state['calls']>state['limit']:
        raise ValueError('incomplete session')
    key=(root/'key').read_bytes()
    case=dict(origin='operator-directed Pi, offline replay endpoint',run=root.name,question=state['question'],
              parent=state.get('parent'),calls=state['calls'],elapsed=state['elapsed'],cny=state['cny'],
              tools=state['tools'],delivery=state['delivery'],actions=[],receipts={})
    issued={}
    for item in state['tools']:
        exp=item['experiment']
        rec=read(root/'receipts'/(exp+'.json'))
        code=root/'receipts'/(exp+'.py')
        valid,reason=verify_receipt(rec,key,expected_run_id=root.name,expected_task_id='open')
        if not valid or fingerprint(rec)!=item['source'] or rec['status']!='ok':
            raise ValueError((exp,reason))
        if digest(code)!=item['code'] or not digest(code).startswith(rec['factor_code_sha256']):
            raise ValueError('wrong file')
        ast=inspect_factor_ast_evidence(code.read_text('utf8'))
        if not ast['parse_ok'] or ast['lookahead_smells']:
            raise ValueError('static failure')
        if item['name']=='/evaluate' and rec['causality']['passed'] is not True:
            raise ValueError('prefix failed')
        issued[item['source']]=item['code']
        case['receipts'][exp]=dict(verified_at_export=True,source=fingerprint(rec),metrics=fields(rec,rec),
           ast=ast,projection={k:v for k,v in rec.items() if k not in ('nonce','hmac_sha256')})
    for event in case['delivery']:
        n=event['call']
        req=read(root/'requests'/f'{n}.json')
        if fingerprint(req)!=event['request']:
            raise ValueError('request drift')
        seen=[]
        for msg in req['messages']:
            if msg['role']!='tool':
                continue
            try:
                part=json.loads(msg['content'])
            except ValueError:
                continue
            if not isinstance(part,dict) or 'verified_summary' not in part:
                continue
            compact=part['verified_summary']
            if compact['source']!=fingerprint(part['receipt']) or compact['code']!=issued[compact['source']]:
                raise ValueError('wrong evidence')
            if compact['metrics']!=fields(part['receipt'],part['receipt']):
                raise ValueError('wrong metrics')
            seen.append(compact)
        if seen!=event['summaries']:
            raise ValueError('missing context')
        case['actions'].append(read(root/'answers'/f'{n}.json'))
    return case


def ablate(root,case):
    key=(root/'key').read_bytes()
    issued={x['source']:x['code'] for x in case['tools']}
    rows=[]
    for line in (root/'trace/events.jsonl').read_text('utf8').splitlines():
        event=json.loads(line)
        msg=event.get('message',{})
        if event['type']!='message_end' or msg.get('role')!='toolResult':
            continue
        raw='\n'.join(part.get('text','') for part in msg['content'])
        if RECEIPT_PREFIX not in raw:
            continue
        ident=msg['toolCallId']
        call=int(ident.removeprefix('localcall'))+1
        req=read(root/'requests'/f'{call}.json')
        item=next(m for m in req['messages'] if m.get('tool_call_id')==ident)
        body=dict(model=req['model'],messages=[dict(item,content=raw)])
        on,info=project(body,key,root.name,'open',{},issued)
        off,_=project(body,key,root.name,'open',{},issued,digest=False)
        assert on['messages'][0]==item
        rec=json.loads(off['messages'][0]['content'])
        assert json.loads(item['content'])['receipt']==rec
        rows.append(dict(tool=ident,request=call,source=info[ident]['source'],receipt_equal=True,
                         summary_added='verified_summary' not in rec,
                         extra_bytes=len(item['content'].encode())-len(off['messages'][0]['content'].encode())))
    if len(rows)!=len(issued):
        raise ValueError('missing tool request')
    return rows


def publish(name,child):
    root=folder(name)
    dest=OUT/'case'
    dest.mkdir(exist_ok=True)
    case=audit_case(root)
    case['ablation']=ablate(root,case)
    follow=audit_case(folder(child))
    assert follow['parent']==name and follow['tools']==[]
    assert case['actions'][4]['interrupt']
    before,after=case['delivery'][4:6]
    assert len(before['summaries'])==2 and before['summaries']==after['summaries']
    claims=read(root/'workspace/claims.json')
    for exp,metric,value in claims['claims']:
        assert case['receipts'][exp]['metrics'][metric]==value
    assert digest(root/'workspace/factor.py')==case['tools'][0]['code']==case['tools'][-1]['code']
    assert case['receipts']['exp4']['projection']['direction']==claims['direction']==1
    for item in case['tools']:
        eid=item['experiment']
        (dest/(eid+'.py')).write_bytes((root/'receipts'/(eid+'.py')).read_bytes())
    for asset in ['notes.md','report.md','claims.json']:
        (dest/asset).write_bytes((root/'workspace'/asset).read_bytes())
    (dest/'follow.md').write_bytes((folder(child)/'workspace/report.md').read_bytes())
    save(dest/'follow.json',follow)
    save(dest/'session.json',case)
    log=root/'workspace/.qe_archive/bash_audit.jsonl'
    save(dest/'timing.json',[{k:r.get(k) for k in ('ts','ok','elapsed_ms','uses_trusted_cli')}
         for r in map(json.loads,log.read_text('utf8').splitlines())])
    print(len(case['tools']),len(case['actions']),len(follow['actions']))


if __name__=='__main__':
    import sys
    publish(*sys.argv[1:])
