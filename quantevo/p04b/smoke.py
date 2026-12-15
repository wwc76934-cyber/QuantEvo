"""Paid preflight, using P04 accounting before a Pi block is permitted."""
import json
import secrets
import sys
import time
import urllib.request
from quantevo.p04.gateway_server import GatewayRuntime, start_gateway_thread
from quantevo.secrets import load_llm_secret
from . import OUT,BOOK,GRANTS,rows,config,save


def smoke(key):
    c=config(key,3)
    secret=load_llm_secret()
    url=secret['LLM_BASE_URL'].rstrip('/')
    assert url=='https://api.siliconflow.cn/v1'
    rt=GatewayRuntime(upstream_url=url,api_key=secret['LLM_API_KEY'],ledger_dir=BOOK,
        tickets_dir=GRANTS,cfg=c,stage_cap_cny=20)
    srv,port=start_gateway_thread(rt)
    token='qe-'+secrets.token_hex(32)
    run='smoke-'+key+'-'+secrets.token_hex(3)
    rt.issue_grant(token,run=run,task='smoke',block='smoke',deadline=time.time()+210,role='compatibility')
    out=dict(run=run,model=c['model'],function=False,feedback_json=False)
    def call(**kw):
        payload=json.dumps(dict(model=c['model'],messages=messages,max_tokens=384,**kw)).encode()
        req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=payload,
          headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=115) as res:
            return json.load(res)
    try:
        messages=[dict(role='user',content='Call count_days with window 12, then output just JSON with key days equal to its returned integer.')]
        r=call(tools=[dict(type='function',function=dict(name='count_days',description='Fetch daily sample count.',
             parameters=dict(type='object',properties=dict(window=dict(type='integer')),required=['window'])))])
        msg=r['choices'][0]['message']
        t=msg['tool_calls'][0]
        out['served_model']=r.get('model')
        out['function']=t['function']['name']=='count_days' and json.loads(t['function']['arguments'])=={'window':12}
        if out['function']:
            messages.extend([dict(role='assistant',content=msg.get('content') or '',tool_calls=[t]),
                             dict(role='tool',tool_call_id=t['id'],content='467')])
            ans=call(response_format={'type':'json_object'})
            out['feedback_json']=json.loads(ans['choices'][0]['message']['content'])=={'days':467}
    except Exception as e:
        out['failure']=type(e).__name__
    finally:
        rt.revoke_grant(token)
        srv.shutdown()
        srv.server_close()
        out['receipts']=rows(run)
        save(OUT/'smoke'/(run+'.json'),out)
        print(run,out['function'],out['feedback_json'],out.get('failure'),[(x['status'],x['cost_cny']) for x in rows(run)],flush=True)


if __name__=='__main__':
    for key in sys.argv[1:]:
        smoke(key)
        if any(x.get('book_state') in ('uncertain','blocked_fatal') for x in rows()):
            break
