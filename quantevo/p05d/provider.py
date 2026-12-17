"""Owner-authorized finite experiment only. No URL/model override, hidden or financial inputs."""
import datetime
import json
import sqlite3
import time
import urllib.request
import urllib.error
import math
from contextlib import closing
from . import OUT,LAB,save,read,fingerprint
from quantevo.secrets import load_llm_secret

DS='deepseek-ai/DeepSeek-V4.1-Flash'
GLM='zai-org/GLM-5.3-Flash'
PRICES={DS:(2,8),GLM:(.8,2.8)}
CAP=15550000
STAGE={'compat':300000,'model':3100000,'propose':2900000,'selection':7800000,'memory':1450000}
HOST='https://api.siliconflow.cn/v1'
DB=LAB/'book.sqlite3'


def reserve(stage,model,run,turn,limit,req):
    # The export travels with the repository. A fresh local DB must not reset the breaker.
    if (OUT/'decision.json').is_file():
        raise PermissionError('P05-D closed after billing overrun on one request')
    if not (1<=turn<=limit<=8) or model not in PRICES or stage not in STAGE:
        raise ValueError('invalid scope')
    size=len(json.dumps(req,ensure_ascii=False).encode())+2048
    if size>32000 or req['max_tokens']>4096:
        raise ValueError('context bound')
    a,b=PRICES[model]
    amount=math.ceil(a*size+b*(req['max_tokens']+8192))
    LAB.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DB,timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS attempts(stage,model,run,turn,cap,stamp,request_hash,
        upper_bound,cost,state,tokens,PRIMARY KEY(run,turn))""")
        db.execute('BEGIN IMMEDIATE')
        total,subtotal,breaker=db.execute("""SELECT coalesce(sum(cost),0),coalesce(sum(case when stage=? then cost else 0 end),0),
            count(case when state in ('402','bound','identity','reserved') then 1 end) from attempts""",(stage,)).fetchone()
        run_used=db.execute('select coalesce(sum(cost),0) from attempts where run=?',(run,)).fetchone()[0]
        if stage in ('model','selection','memory') and run_used+amount>300000:
            raise ValueError('run budget exhausted')
        if breaker or total+amount>CAP or subtotal+amount>STAGE[stage]:
            raise ValueError('budget or circuit breaker')
        if db.execute('select count(*) from attempts where run=? and (cap!=? or model!=? or stage!=?)',
                      (run,limit,model,stage)).fetchone()[0]:
            raise ValueError('scope drift')
        db.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?,?,?,?)',
            (stage,model,run,turn,limit,datetime.datetime.now(datetime.timezone.utc).isoformat(),
             fingerprint(req),amount,amount,'reserved',None))
    return amount


def call(stage,model,run,turn,limit,messages,*,tools=None,out=900):
    path=OUT/'online'/run/f'{turn}.json'
    if path.exists():
        raise ValueError('duplicate')
    payload=dict(model=model,messages=messages,max_tokens=out,temperature=.2,enable_thinking=False,stream=True,
                 stream_options={'include_usage':True})
    if tools:
        payload.update(tools=tools)
    secret=load_llm_secret()
    if secret['LLM_BASE_URL'].rstrip('/')!=HOST:
        raise ValueError('provider')
    req=urllib.request.Request(HOST+'/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),
        headers={'Authorization':'Bearer '+secret['LLM_API_KEY'],'Content-Type':'application/json'})
    amount=reserve(stage,model,run,turn,limit,payload)
    start=time.monotonic()
    record=dict(run=run,turn=turn,model=model,stage=stage,request=payload,upper=amount)
    first=last=None
    content=''
    parts={}
    usage={}
    names=set()
    state='uncertain'
    cost=amount
    try:
        opener=urllib.request.build_opener(NoRedirect)
        with opener.open(req,timeout=80) as response:
            for line in response:
                if time.monotonic()-start>110:
                    raise TimeoutError()
                if not line.startswith(b'data:') or b'[DONE]' in line:
                    continue
                chunk=json.loads(line[5:])
                if chunk.get('model'):
                    names.add(chunk['model'])
                usage=chunk.get('usage') or usage
                for item in chunk.get('choices',[]):
                    delta=item.get('delta',{})
                    if delta.get('content') or delta.get('tool_calls'):
                        last=time.monotonic()-start
                        if first is None:
                            first=last
                    content+=delta.get('content') or ''
                    for tc in delta.get('tool_calls',[]):
                        p=parts.setdefault(tc.get('index',0),dict(name='',arguments=''))
                        for k in p:
                            p[k]+=(tc.get('function') or {}).get(k) or ''
        if names!={model}:
            state='identity'
        elif usage.get('prompt_tokens') and usage.get('completion_tokens'):
            a,b=PRICES[model]
            cost=math.ceil(usage['prompt_tokens']*a+usage['completion_tokens']*b)
            state='settled' if cost<=amount else 'bound'
    except urllib.error.HTTPError as ex:
        state=str(ex.code)
    except (TimeoutError,ValueError,OSError) as exc:
        record['fault']=type(exc).__name__
    record.update(ttft=first,generation=last-first if first is not None else None,
        wall=time.monotonic()-start,content=content,tools=list(parts.values()),state=state,usage=usage,
        observed=sorted(names),conservative_micro=cost)
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute('update attempts set cost=?,state=?,tokens=? where run=? and turn=?',
                   (cost,state,usage.get('total_tokens'),run,turn))
    save(path,record)
    print(run,turn,state,cost,round(record['wall'],2),flush=True)
    if state!='settled':
        raise RuntimeError('stop: '+state)
    return record


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


if __name__=='__main__':
    for i,model in enumerate([DS,GLM]):
        tool=dict(type='function',function=dict(name='inspect_signal',description='Inspect a synthetic signal',
            parameters=dict(type='object',properties={'window':{'type':'integer'}},required=['window'])))
        r=call('compat',model,'compat'+str(i),1,1,
            [dict(role='user',content='Use the inspect_signal tool once with window 17. Do not reply in prose.')],tools=[tool],out=256)
        print(r['observed'],r['tools'],flush=True)
