"""Deterministic checks on verified data. No use of draft-provided numbers as evidence."""
import math
import re
from quantevo.p05i.precheck import consistency
from quantevo.p05i.binding import metrics
from quantevo.p05i.audit import require

PERIODS=(('early','early_2010_2016'),('mid','mid_2017_2021'),('late','late_2022_2025'))


def periods(record):
    groups=record['statistics']['period_mean_rank_ic']
    values=metrics(record)
    result={}
    for k,name in PERIODS:
        row=groups[name]
        t=row['nw_t10']
        require(type(t) in (float,int) and math.isfinite(t) and row['days']>0
                and row['mean_ic']==values[k+'_ic'],'period fields missing or inconsistent')
        result[k]=dict(ic=row['mean_ic'],nw_t10=t,days=row['days'])
    require(sum(p['days'] for p in result.values())==values['days'],'date coverage mismatch')
    return result


def add_periods(package,records):
    rows=['## 分期统计','每个 t 值只检验对应时期内的日度 Rank IC 均值。期间差异未检验。','',
          '|实验|时期|天数|Rank IC|NW t(10)|','|---|---|---:|---:|---:|']
    package['periods']={}
    for role in ('main','challenge'):
        i=package['roles'][role]
        package['periods'][i]=periods(records[i])
        for k,name in PERIODS:
            p=package['periods'][i][k]
            rows.append(f"|{role} · {i}|{name}|{p['days']}|{p['ic']}|{p['nw_t10']}|")
    package['report']=package['report'].rstrip()+'\n\n'+'\n'.join(rows)+'\n'


def market_context(line):
    return re.search('市场|大盘|指数|状态|分期|日期|时段|时期|regime',line,re.I)


def issues(raw,main,challenge,*,negation=False,stock_volatility=False,proposal=''):
    # Keep a stated requirement distinct from a reported observation.
    assertions=re.sub(r'[^。\n：:]*[：:]\s*\**(?:失败|未通过)','',raw)
    errors=consistency(assertions,metrics(main),negation=negation)
    plain=re.sub(r'[*_` ]','',raw)
    for line in re.split('[。！？；\n]',plain):
        if re.search('(?:不能|无法|不足以|不能据此|并不|不可|未能|不意味着|不代表|不等于|不支持).{0,20}(?:断言|归因|证明|排除|驱动|解释|独立|表明|导致|依赖|显著|说明)',line):
            continue
        if re.search('(?:几乎|基本|完全|全部|大部分|主要).{0,12}(?:来自|解释|驱动|归因|所致)|(?:不依赖|独立于|排除了|并非仅?由).{0,18}(?:反转|ret5|暴露|所致)|(?:证明|表明).{0,15}(?:独立性|完全消失|毫无预测力)',line,re.I):
            from quantevo.p05p.reason import proposed
            if not (proposal and line in re.sub('[*_\x60 ]','',proposal) and proposed(line)):
                errors.append('Residual comparisons cannot establish dependence, drivers or attribution shares.')
        if re.search('高波动(?:率)?(?:的)?(?:股票|个股|证券)',line) and (not stock_volatility or market_context(line)):
            errors.append('Market volatility regimes partition dates, not individual stocks.')
        if re.search('(?:残差|挑战|剥离).{0,40}(?:不再具有预测力|预测力消失|没有预测力|完全无效)',line):
            errors.append('A missed threshold or small t does not establish a zero effect.')
        if re.search('(?:三期|分期|三个子期|区间).{0,55}(?:均|都|全都)不显著',line):
            subset=challenge if re.search('挑战|残差|exp2',line) else main
            if any(abs(v['nw_t10'])>=2 for v in periods(subset).values()):
                errors.append('Universal period insignificance contradicts a signed within-period NW t.')
        if re.search('(?:唯一|仅有).{0,8}有利证据',line):
            errors.append('Weigh all opposing evidence. Avoid unsupported uniqueness.')
        if re.search('(?:lowturn60|低换手).{0,15}负相关.{0,21}(?:偏向|暴露于).{0,10}低换手',line,re.I):
            errors.append('Negative correlation to negative turnover points toward higher turnover.')
    return sorted(set(errors))


def method_errors(text):
    out=[]
    if re.search(r'(?:coefficient t|t.stat(?:istic)? of (?:the )?signal coefficient|回归系数的?\s*t\s*检验)',text,re.I):
        out.append('Recheck definition: residual Rank IC t is not a forward-return coefficient t.')
    if re.search('(?:共同掩码|共同样本|common finite mask|common mask).{0,340}(?:finite forward target|未来收益可用)',text,re.I|re.S):
        out.append('Future labels cannot be used in a signal mask.')
    return out


def prefix_claims(text):
    """A single prefix match cannot prove absence of every kind of leakage."""
    errors=[]
    for line in re.split(r'[。！？;；\n]',text.replace('**','')):
        if not re.search(r'前缀|截断|prefix',line,re.I):
            continue
        for clause in re.split('[，,]',line):
            if re.search('不能|无法|不足以|并非|未能|不代表|不等同|不意味着',clause):
                continue
            if re.search('(?:说明|证明|确保|证实|保证|排除).{0,25}(?:无前视|没有前视|无泄漏|不存在泄漏|所有前视|完全因果)',clause):
                errors.append('A prefix match only establishes consistency at the tested cut; avoid a universal guarantee.')
    return sorted(set(errors))


def gate_audit(package):
    """Independently recompute all seven financial decisions from bound fields."""
    r,v=package['roles'],package['metrics']
    a,c,p=(v[r[k]] for k in ('main','challenge','bt'))
    def paired(x,key,t):
        return x[key]>0 and x[t]>=2
    rules=dict(mean_ic=a['mean_ic']>=.01,nw_t10=a['nw_t10']>=2,
               stability=min(a['early_ic'],a['mid_ic'],a['late_ic'])>0,
               risk=paired(a,'partial_ic','partial_t'),
               incremental=paired(a,'full_ic','full_ctrl_t10'),
               portfolio=min(p['excess_1x'],p['excess_2x'])>0,
               countertest=paired(c,'mean_ic','nw_t10'))
    combined={k:v for k,v in rules.items() if k not in ('mean_ic','nw_t10')}
    combined['positive_primary']=rules['mean_ic'] and rules['nw_t10']
    require(combined==package['checks'],'inconsistent economic decision')
    verdict='supports' if all(rules.values()) else 'rejects'
    require(package['claims']['verdict']==verdict,'verdict drift')
    return rules
