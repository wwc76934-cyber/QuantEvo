"""Short, synthetic, single-shot capability tests. No real data or evaluation labels."""
import json
from . import DESIGN,activate,LAB,OUT,save,read,fingerprint
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish


def failed_ticket(db,uid,role,n,req,ans,model,*,thinking=False):
    payload=dict(model=model,messages=req['messages'],temperature=.4,max_tokens=min(req.get('max_tokens') or 4096,4096),
        stream=True,stream_options={'include_usage':True},enable_thinking=thinking)
    if req.get('tools'):payload['tools']=req['tools']
    row=db.execute('select request_fp,role,model,state,charged_micro,reserved_micro from tickets where run_id=? and attempt_index=?',(uid,n)).fetchone()
    x,y=ans['reservation'],ans['settlement']
    require(set(ans)=={'model_wait_s','reservation','settlement','fault'} and
            row[:3]==(fingerprint(payload),role,model) and row[0]==x['request_fp']
            and row[3]==y['state'] and row[3].startswith('uncertain') and y['run_id']==uid
            and y['attempt_index']==n and row[4]==row[5]==x['reserved_micro']==y['charged_micro'],'fault mismatch')
    return row[4]


def denied_last(db,root,s):
    """A pre-transport budget denial has a request but no response or ticket."""
    thinking=read(root/'reasoning.json')[-1]['thinking'] if (root/'reasoning.json').exists() else False
    from quantevo.p05g.billing import compute_client_conservative_reserve_micro
    n=s['calls']
    if s['status']!='budget_stopped' or (root/f'answers/{n}.json').exists():return None
    req=read(root/f'requests/{n}.json')
    model=s['model']
    payload=dict(model=model,messages=req['messages'],temperature=.4,max_tokens=min(req.get('max_tokens') or 4096,4096),
                 stream=True,stream_options={'include_usage':True},enable_thinking=thinking)
    if req.get('tools'):payload['tools']=req['tools']
    reserve=compute_client_conservative_reserve_micro(model_id=model,payload=payload)['reserved_micro']
    count,used,last=db.execute('select count(*),sum(charged_micro),max(attempt_index) from tickets where chain_id=?',
                               (s['chain_id'],)).fetchone()
    cap=round(s['chain_cap']*1e6)
    require(count==last==n-1 and used+reserve>cap and s['stop_reason'].endswith(
        f"Chain budget exceeded ({s['chain_id']}): used={used} + reserve={reserve} > cap={cap}"),'unexplained missing reply')
    return dict(call=n,request=fingerprint(req),used=used,reserve=reserve,cap=cap,dispatched=False)


def run():
    activate()
    from quantevo.p05k.pilot import driver,safe,prompt
    from quantevo.p05g.billing import query_siliconflow_catalog_free
    cat=query_siliconflow_catalog_free()
    require(cat['reachable'] and cat['primary_model_live'],'catalog')
    publish(OUT/'catalog.json',cat)
    rows=[]
    available=set()
    for i,q in enumerate(['probe']+DESIGN['diagnostics']):
        for kind in (['probe'] if not i else ['M','N']):
            for pro in (False,True):
                model=DESIGN['strong' if pro else 'model']
                if model not in cat['v4_family_live'] or (i and model not in available):continue
                uid=f'diagnostic-{i}-{kind}'+('-pro' if pro else '-flash')
                path=LAB/'readers'/(uid+'.json')
                req=dict(max_tokens=128 if not i else 768)
                if not i:
                    content='Call ping with label ok. Do not output prose.'
                    req['tools']=[dict(type='function',function=dict(name='ping',description='echo',
                        parameters=dict(type='object',properties=dict(label=dict(type='string')),required=['label'])))]
                else:
                    content='Offline synthetic test. The workflow below is context only. Do not operate tools.\n'+prompt(q,kind,'semi-open',1.5)+'\nOnly answer this single diagnostic in Chinese in 300 characters. No tools or files. '+q
                req['messages']=[dict(role='user',content=content)]
                if not path.exists():
                    d=driver('n_design' if i else 'n_probe',strong=pro)
                    ans=d.complete(run_id=uid,chain_id=uid,attempt_index=1,sanitized_request=safe(req))
                    save(path,dict(request=req,answer=ans))
                item=read(path)
                require(item['request']==req,'request drift')
                a=item['answer']
                ok=not a.get('fault') and a.get('observed_models')==[model] and bool(a.get('usage'))
                if not i and ok:
                    fn=(a.get('tool_calls') or [{}])[0].get('function',{})
                    ok=fn.get('name')=='ping' and json.loads(fn.get('arguments','{}'))=={'label':'ok'}
                    if ok:available.add(model)
                rows.append(dict(id=uid,model=model,ok=ok,usage=a.get('usage'),seconds=a['model_wait_s'],
                    fault=a.get('fault'),micro=a['settlement']['charged_micro'],answer=a.get('content') if i else None))
                publish(OUT/'diagnostics.json',rows)
                print(uid,ok,rows[-1]['micro'],flush=True)
                if a.get('fault')==402:return


if __name__=='__main__':run()
