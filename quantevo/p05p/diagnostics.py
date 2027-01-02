"""Paired single-shot interpretation. Gold labels never enter the request."""
import json
from . import DESIGN,LAB,OUT,read,save,require,activate
from quantevo.p05i.finalize import publish

KEYS=['primary','challenge','net','gross_negative','difference_test']
TEXT="""只调用一次 interpret_case，中文解释 80 至 180 字。这是虚构的双周 Top50 多头组合。输入顺序为主项平均秩相关、主项 NW t、反证平均秩相关、反证 NW t、零成本及一倍二倍成本年化基准超额、组合 Beta。null 表示缺证。判断 primary 主项相关至少百分之一且 t 至少二，challenge 反证相关严格正且 t 至少二，net 两档净超额均严格正，gross_negative 毛超额严格为负。difference_test 仅在提供正式配对差异检验时判其是否通过。缺任一相关证据答 unknown。解释权衡、限制、一个可检验的竞争假设。"""


def request(values):
    fields={k:dict(type='string',enum=['yes','no','unknown']) for k in KEYS}
    fields['reason']=dict(type='string')
    return dict(messages=[dict(role='user',content=TEXT+json.dumps(values))],max_tokens=4096,
        tools=[dict(type='function',function=dict(name='interpret_case',description='Assess evidence',
        parameters=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)))])


def score(values,answer):
    calls=answer.get('tool_calls',[])
    data={}
    if len(calls)==1 and calls[0]['function']['name']=='interpret_case':
        try:
            v=json.loads(calls[0]['function']['arguments'])
            if isinstance(v,dict) and set(v)==set(KEYS+['reason']) and isinstance(v['reason'],str):data=v
        except (TypeError,ValueError):pass
    def vote(xs,rule):
        if None in xs:return 'unknown'
        return 'yes' if rule(*xs) else 'no'
    expected=[vote(values[:2],lambda x,t:x>=.01 and t>=2),vote(values[2:4],lambda x,t:x>0 and t>=2),
        vote(values[5:7],lambda a,b:min(a,b)>0),vote([values[4]],lambda x:x<0),'unknown']
    good=sum(data.get(k)==x for k,x in zip(KEYS,expected))
    u=answer.get('usage',{})
    return dict(answer=data,correct=good,strict=good==5 and 80<=len(data['reason'])<=180,
        calls=len(calls),fault=answer.get('fault'),observed=answer.get('observed_models'),
        inputs=u.get('prompt_tokens'),outputs=u.get('completion_tokens'),
        reasoning=(u.get('completion_tokens_details') or {}).get('reasoning_tokens'),
        seconds=answer['model_wait_s'],micro=answer['settlement']['charged_micro'])


def run():
    activate()
    from quantevo.p05k.pilot import driver,safe
    from quantevo.p05k import DB
    from quantevo.p05k.finalize import database
    from quantevo.p05g.billing import query_siliconflow_catalog_free
    require(DB==LAB/'ledger/shared.sqlite3','study ledger only')
    cat=query_siliconflow_catalog_free()
    require(cat.get('primary_model_live') and DESIGN['model'] in cat['v4_family_live'],'catalog')
    publish(OUT/'catalog.json',cat)
    results=[]
    for i,values in enumerate(DESIGN['packages']):
        for mode in (['off','on'] if i%2==0 else ['on','off']):
            uid=f'interpret-{i:02d}-{mode}'
            path=LAB/'readers'/(uid+'.json')
            req=safe(request(values))
            if not path.exists():
                d=driver('n_design')
                if d.ledger.summary()['remaining_cny']<1.85+.23:raise RuntimeError('preserve core budget')
                with database() as db:
                    require(not db.execute('select 1 from tickets where run_id=?',(uid,)).fetchone(),'missing paid record')
                ans=d.complete(run_id=uid,chain_id=uid,attempt_index=1,sanitized_request=req)
                save(path,dict(request=req,answer=ans))
            rec=read(path)
            require(rec['request']==req,'request drift')
            row=score(values,rec['answer'])
            safe(row['answer'])
            results.append(dict(case=i,mode=mode,**row))
            publish(OUT/'diagnostics.json',results)
            print(uid,row['correct'],row['micro'],flush=True)


if __name__=='__main__':run()
