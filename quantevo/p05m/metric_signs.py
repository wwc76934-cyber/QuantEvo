"""Prospective check for explicit single and coordinated portfolio sign assertions."""
import re
import unicodedata

NAME=r'(?<![a-z])(?:ir|sharpe(?:ratio)?|信息比率|夏普(?:比率|率)?)(?![a-z])'
CLAIM=re.compile(r'(?P<names>'+NAME+r'(?:(?:和|、|及|与|以及|/|,|，)'+NAME+r')*)'
                 r'(?:两者|二者)?(?:均|同|都|皆)?(?:为|是|呈|显示为)(?P<sign>非正|非负|正|负)')
COMPARE={'正':lambda x:x>0,'负':lambda x:x<0,'非正':lambda x:x<=0,'非负':lambda x:x>=0}
WITH_BETA=NAME.replace('(?:ir|','(?:组合(?:beta|β)|ir|')
PORTFOLIO_CLAIM=re.compile(CLAIM.pattern.replace(NAME,WITH_BETA))


def stock_scope(question,notes):
    """Require a security-level demand AND a sealed stock-price measure."""
    import json
    if re.search('市场波动|大盘波动|指数波动|波动状态|波动分期',question):return False
    if not re.search('(?:股价|个股|股票).{0,12}波动|波动.{0,8}股票',question):return False
    try:plan=json.loads(notes)
    except (ValueError,TypeError):return False
    return (isinstance(plan,dict) and 'hfq_close' in plan.get('fields',[])
            and 'hfq_close' in plan.get('signal',''))


def exposure_text(raw,roles):
    """Disambiguate a comparison subject and the adjective modifying score, only for sign checks."""
    target=roles['challenge']
    heading=''
    lines=[]
    for line in raw.splitlines():
        if line.lstrip().startswith('#'):
            heading=line
        if target in heading or re.search('对照|挑战|反证|替代信号',heading):
            line=re.sub('其暴露方向与主信号相反[：:]','挑战信号暴露：',line)
        line=re.sub(r'意味着得分越高(波动率?|换手率?)越([高低])',r'偏向\2\1',line)
        lines.append(line)
    return '\n'.join(lines)


def portfolio(values,*,beta=False):
    """Derived from the signed BT record, not a second opinion from a reader."""
    fields=('ir','sharpe','ann_return','excess_0x','excess_1x','excess_2x')
    if beta:fields+=('beta',)
    return {k:('unknown' if values.get(k) is None else 'positive' if values[k]>0
               else 'negative' if values[k]<0 else 'zero') for k in fields}


def check(raw,package,*,beta=False):
    eid=package['roles'].get('bt')
    if not eid:return []
    values=package['metrics'][eid]
    text=re.sub(r'[\x60*\s]','',unicodedata.normalize('NFKC',raw.lower()))
    problems=[]
    if re.search(r'(?:检查|检验)(?:均)?通过[,，](?:无前视|无泄漏)',text):
        problems.append('A prefix check is evidence at that cut only, not proof of no lookahead.')
    for m in (PORTFOLIO_CLAIM if beta else CLAIM).finditer(text):
        if re.search(r'(?:不能断言|不代表|并非|不是|未必|是否|假如|若|如果|不能说)$',text[:m.start()]):continue
        for name in re.findall(WITH_BETA if beta else NAME,m['names']):
            key='beta' if name.startswith('组合') else 'ir' if name in ('ir','信息比率') else 'sharpe'
            value=values.get(key)
            if value is None or not COMPARE[m['sign']](value):
                problems.append('Check '+eid+'.'+key+' sign against the portfolio receipt individually.')
    return sorted(set(problems))
