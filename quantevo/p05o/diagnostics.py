"""Same one-shot synthetic tool question in three modes, after the research cohort."""
import json
from . import LAB,OUT,DESIGN,activate,save,read
from quantevo.p05i.finalize import publish

KEYS='hypothesis main challenge rows rationale repair interpretation'.split()
QUESTION="""只调用 submit 一次，不输出其他文字。虚构面板，近期成交股数变化是否有延迟的定价效应？
给出经济假设，主项与有区分度的同样本反证表达式，解释选择。字段 volume, amount, hfq_close。
允许四则运算及 lag(x,n), ret(x,n), delta(x,n), mean(x,n), std(x,n), log(x)。ret 为简单收益。
rows 另求 lag(std(ret(hfq_close,1),20),5) 最短原始价格行数。repair 说明只声明 amount 却计算 volume 时如何处理。
interpretation 解读另一虚构双周 Top50 多头组合，零成本超额负、一倍成本超额更低、Beta 为零点九七，未跑反向组合。
各段简明中文，表达式只写公式。"""


def request():
    props={k:dict(type='integer' if k=='rows' else 'string') for k in KEYS}
    return dict(max_tokens=4096,messages=[dict(role='user',content=QUESTION)],tools=[
        dict(type='function',function=dict(name='submit',description='Submit one synthetic study design',
             parameters=dict(type='object',properties=props,required=KEYS,additionalProperties=False)))])


def summarize(uid,a):
    usage=a.get('usage',{})
    reason=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
    calls=a.get('tool_calls',[])
    answer={}
    try:
        if len(calls)==1 and calls[0]['function']['name']=='submit':
            data=json.loads(calls[0]['function']['arguments'])
            if set(data)==set(KEYS) and all(type(data[k])==(int if k=='rows' else str) for k in KEYS):
                answer=data
    except (KeyError,TypeError,ValueError):pass
    return dict(id=uid,observed=a.get('observed_models'),fault=a.get('fault'),calls=len(calls),
        visible_chars=len(a.get('content','')),argument_chars=sum(len(t['function']['arguments']) for t in calls),
        input_tokens=usage.get('prompt_tokens'),completion_tokens=usage.get('completion_tokens'),
        reasoning_tokens=reason,seconds=a['model_wait_s'],charged_micro=a['settlement']['charged_micro'],answer=answer)


def run():
    activate()
    from quantevo.p05k.pilot import driver,safe
    from quantevo.p05k.finalize import database
    from quantevo.p05g.billing import query_siliconflow_catalog_free
    if not all((LAB/'runs'/('k-'+t)/'engineering.json').exists() for pair in DESIGN['sequence'] for t in pair):
        raise RuntimeError('finish core comparison first')
    cat=query_siliconflow_catalog_free()
    if not cat.get('primary_model_live'):raise RuntimeError('catalog unavailable')
    publish(OUT/'catalog.json',cat)
    results=[]
    for mode in ('flash','thinking','pro'):
        uid='o-short-'+mode
        path=LAB/'readers'/(uid+'.json')
        req=safe(request())
        if not path.exists():
            with database() as db:
                if db.execute('select 1 from tickets where run_id=?',(uid,)).fetchone():raise RuntimeError('already attempted')
            d=driver('n_design',strong=mode=='pro')
            if mode=='thinking':d.cfg['p05o_diagnostic_thinking']=True
            if d.ledger.summary()['remaining_cny']<(.35 if mode=='pro' else .1):break
            ans=d.complete(run_id=uid,chain_id=uid,attempt_index=1,sanitized_request=req)
            save(path,dict(request=req,answer=ans))
        rec=read(path)
        if rec['request']!=req:raise ValueError('question drift')
        row=summarize(uid,rec['answer'])
        safe(row['answer'])
        results.append(row)
        publish(OUT/'diagnostics.json',results)
        print(uid,row['calls'],row['charged_micro'],flush=True)


if __name__=='__main__':run()
