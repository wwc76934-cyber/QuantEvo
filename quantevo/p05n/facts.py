"""Typed numeric comparisons over signed roles. Free prose never supplies metric values."""
import json
import math
import operator
from quantevo.p05i.binding import metrics,FRACTION
from quantevo.p05i.control import tests
from quantevo.p05j.facts import periods
from quantevo.p05m.contract import unique
from . import fingerprint

OPS=dict(lt=operator.lt,le=operator.le,gt=operator.gt,ge=operator.ge,eq=operator.eq)
GATES=[
    ('主项平均秩相关','main.mean_ic ge 0.01'),
    ('主项均值检验','main.nw_t10 ge 2'),
    ('分期方向','main.early_ic gt 0;main.mid_ic gt 0;main.late_ic gt 0'),
    ('部分控制','main.partial_ic gt 0;main.partial_t ge 2'),
    ('完整控制','main.full_ic gt 0;main.full_ctrl_t10 ge 2'),
    ('交易成本','bt.excess_1x gt 0;bt.excess_2x gt 0'),
    ('同样本反证','challenge.mean_ic gt 0;challenge.nw_t10 ge 2')]
SECTIONS={'mechanism':('经济逻辑','hypothesis'),'method':('方法与样本','method'),
          'support':('有利证据','inference'),'against':('不利证据与权衡','inference'),
          'alternative':('竞争解释与反证','hypothesis'),'stability':('稳定性与暴露','inference'),
          'implementation':('组合与成本','inference'),'limits':('局限与风险','conjecture'),
          'next':('下一步检验','proposal')}
SIGNS={1:'正',-1:'负',0:'零'}
YEARS=dict(early='2010–16',mid='2017–21',late='2022–25')


def resolve(term,roles,values):
    if '.' not in term or term[0].isdigit() or term[0]=='-':
        x=float(term)
    else:
        role,key=term.split('.')
        v=values[roles[role]]
        x=-v['corr_low_turn60'] if key=='raw_turn' else v[key]
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('missing '+term)
    return x


def compare(expr,r,v):
    outcomes=[]
    for part in expr.split(';'):
        a,op,b=part.split()
        if a=='joint' and op=='eq':
            if b not in ('supports','rejects'):raise ValueError('bad verdict')
            yes=all(tests(dict(mechanism=False),r,v).values())==(b=='supports')
        elif op=='scope':
            role,key=a.split('.')
            if key not in ('causal_high_vol_ic','causal_low_vol_ic'):raise ValueError('no scope')
            resolve(a,r,v)
            yes=b=='dates'
        else:
            yes=OPS[op.removeprefix('not_')](resolve(a,r,v),resolve(b,r,v))
            if op.startswith('not_'):yes=not yes
        outcomes.append(yes)
    return all(outcomes)


def unit(k):
    if k in FRACTION:return 'decimal annual return'
    if k in ('turnover','implied_turnover'):return 'annual one-way multiple'
    if k=='days':return 'sessions'
    if k=='prefix_na_mismatch_cells':return 'cells'
    if k=='coverage':return 'fraction'
    if k.startswith('corr_') or k.endswith('_ic'):return 'rank correlation'
    return 'dimensionless'


def ledger(r,records,hashes):
    v={e:metrics(records[e]) for e in r.values()}
    rows={}
    for role,e in r.items():
        rec=records[e]
        origin=dict(role=role,experiment=e,source=hashes[e],receipt=fingerprint(rec),panel=rec['data_snapshot_sha256'])
        def fact(k,x,period):
            if type(x) in (int,float) and math.isfinite(x):
                rows[role+'.'+k]=dict(**origin,metric=k,value=x,unit=unit(k.split('.')[-1]),time=period,
                    sign=SIGNS[int(x>0)-int(x<0)],kind='verified',
                    test='Newey-West(10) daily rank IC mean' if k.endswith(('nw_t10','partial_t','ctrl_t10')) else None)
        for k,x in v[e].items():
            fact(k,x,'2017–25' if role=='bt' else YEARS.get(k.split('_')[0],'2010–25'))
        if role!='bt':
            for label,stats in periods(rec).items():
                for k,x in stats.items():fact(label+'.'+k,x,YEARS[label])
            low=rows[role+'.corr_low_turn60']
            low['higher_score_turnover']={'正':'较低','负':'较高','零':'无方向'}[low['sign']]
    gates=[dict(label=k,comparison=x,passed=compare(x,r,v)) for k,x in GATES]
    verdict='supports' if all(g['passed'] for g in gates) else 'rejects'
    if not compare('joint eq '+verdict,r,v):raise ValueError('gate mismatch')
    return dict(facts=rows,gates=gates,verdict=verdict)


def render(raw,r,records,hashes,*,plan=None):
    book=ledger(r,records,hashes)
    f=book['facts']
    if plan is not None:
        book['sealed_plan']={k:dict(kind='preregistered',value=plan[k],source=fingerprint(plan))
                             for k in ('signal','challenge','target')}
    doc=json.loads(raw,object_pairs_hook=unique)
    if type(doc)!=dict or set(doc)!=set(SECTIONS):raise ValueError('need all discussion keys '+','.join(SECTIONS))
    body=[]
    arguments=[]
    for key,(heading,kind) in SECTIONS.items():
        item=doc[key]
        if not isinstance(item,list) or len(item)!=2:raise ValueError(key+' needs [refs,text]')
        refs,text=item
        if plan is not None:
            if not isinstance(refs,list):raise ValueError(key+' expects [[role.metric,...],paragraph], use a list even for one reference')
            allowed=set(f)
            if key=='method':allowed.update('plan.'+k for k in book['sealed_plan'])
            invalid=[x for x in refs if type(x)!=str or x not in allowed]
            if invalid:raise ValueError(key+' unknown reference '+str(invalid)[:90]+'; use exact board keys')
            if key=='method' and refs and isinstance(text,str) and len(text.strip())>=30 and '{{' not in text and '}}' not in text:
                arguments.append(dict(section=key,kind=kind,refs=refs,prose=text))
                body.extend(['## '+heading,text,'依据　'+' · '.join(refs)])
                continue
        if (not isinstance(refs,list) or not refs or any(type(t)!=str or t not in f for t in refs)
                or not isinstance(text,str) or len(text.strip())<30 or '{{' in text or '}}' in text):
            raise ValueError(key+' needs verified role.metric references and original discussion')
        arguments.append(dict(section=key,kind=kind,refs=refs,prose=text))
        body.extend(['## '+heading,text,'依据　'+' · '.join(f[t]['experiment']+' '+t for t in refs)])
    if sum(len(x['prose']) for x in arguments)<500:raise ValueError('Expand substantive discussion to at least 500 characters')
    book['arguments']=arguments
    decision='支持' if book['verdict']=='supports' else '拒绝'
    top=['# 截面预测与组合实施检验','**历史联合命题的判定为'+decision+'。** 这是对事前筛选条件的核对，不是总体零假设检验。',
         '主项 '+r['main']+'，同样本反证 '+r['challenge']+'，主项回测 '+r['bt']+'。','## 七项事前条件']
    for g in book['gates']:
        label='通过' if g['passed'] else '未通过'
        rule=g['comparison'].replace(' ge 0.01',' ≥ 百分之一').replace(' ge 2',' ≥ 2').replace(' gt 0',' > 0').replace(';','，')
        top.append('- '+g['label']+'　'+label+'　'+rule)
    top.append('## 可核对的方向与量纲')
    for role,label in [('main','主项'),('challenge','反证')]:
        low=f[role+'.corr_low_turn60']
        top.append(label+'与负换手指标的相关为'+low['sign']+'，高分对应原始换手倾向为'+low['higher_score_turnover']+'。')
    top.append('组合指标方向　'+'，'.join(k+'（'+f['bt.'+k]['sign']+'）' for k in
        ('beta','ir','sharpe','ann_return','excess_0x','excess_1x','excess_2x'))+'。')
    top.append('信号评价期为 2010–25，回测为 2017–25 双周 Top50。部分控制包含规模、行业和 beta。完整控制包含规模、行业、负换手、波动与五日收益，不含 beta。两者只对信号取残差。')
    tail=['## 签名回执摘要','{{main.table}}','{{challenge.table}}','{{bt.table}}']
    claims=dict(final_experiment_id=r['main'],verdict=book['verdict'])
    for key in ('support','against'):
        claims[key]=sorted({f[t]['experiment'] for t in doc[key][0]})
    return '\n\n'.join(top+body+tail)+'\n',claims,book
