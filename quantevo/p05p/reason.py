"""Preregistered interpretation layer. No change to O joint eligibility."""
import difflib
import json
import math
import re
import numpy as np
from quantevo.p05i.binding import RAW

PURPOSES={'robustness':['positive'],'competition':['positive','negative'],
    'negative_control':['null'],'direction':['positive','negative'],
    'incremental':['positive','negative'],'placebo':['null']}


def decision(purpose,expected,mean,t):
    if expected not in PURPOSES[purpose]:raise ValueError('incompatible preregistered expectation')
    if purpose=='incremental' or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (mean,t)):
        return 'unknown'
    if expected=='null':return 'alert' if abs(t)>=2 else 'unknown'
    sign=1 if expected=='positive' else -1
    if sign*t>=2 and sign*mean>0:return 'aligned'
    if sign*t<=-2 and sign*mean<0:return 'opposed'
    return 'unknown'


def paired(a,b,lag=10):
    """Bartlett HAC for the mean of aligned, complete daily differences."""
    x,y=np.asarray(a,float),np.asarray(b,float)
    if x.shape!=y.shape or x.ndim!=1 or not 0<=lag<len(x)-1 or not np.isfinite([x,y]).all():
        raise ValueError('need complete paired observations on the same ordered dates')
    d=x-y
    z=d-d.mean()
    lrv=z@z+2*sum((1-i/(lag+1))*(z[i:]@z[:-i]) for i in range(1,lag+1))
    return dict(n=len(z),lag=lag,difference=float(d.mean()),
        t=float(d.mean()*len(z)/math.sqrt(lrv)) if lrv>0 and np.ptp(d)>0 else None)


def proposed(text):
    # Used only in the typed next-step section and only for the attribution check.
    return (any(w in text for w in ('后续','未来','拟检验','下一步','计划')) and '是否' in text
            and not any(w in text for w in ('已','证明','表明','证实','确认','说明','因此','结论')))


def locate(parts,roles):
    from quantevo.p05o.native import REFS
    out=[]
    for section,text in parts.items():
        refs=REFS[section].split()
        for sentence in re.finditer('[^。！？；\\n]+',text):
            line=sentence[0]
            issue=None
            hit=RAW.search(line)
            if hit:issue='Unbound literal. Leave measured values to signed tables.'
            elif not (section=='next' and proposed(line)):
                if any(x in line for x in ('证明了唯一','唯一经济机制','必然导致','独立于短期反转')) and not any(
                        x in line for x in ('未能','不能','无法','不代表','尚未','不足以')):
                    issue='Evidence cannot identify a unique mechanism or establish independence.'
            if issue:
                pos=sentence.start()+(hit.start() if hit else 0)
                out.append(dict(section=section,offset=pos,excerpt=text[max(0,pos-10):pos+35],
                    ids=sorted({roles[k.split('.')[0]] for k in refs if k.split('.')[0] in roles}),
                    check=refs,reason=issue))
    return out


def review_locations(parts,result):
    # Return only researcher-owned text, never review prose or gold labels.
    out=[]
    for label,finding in result.get('findings',{}).items():
        if finding.get('pass'):continue
        matches=[]
        for k,text in parts.items():
            m=difflib.SequenceMatcher(None,text,finding['evidence'],autojunk=False).find_longest_match()
            if m.size>=7:matches.append((m.size,k,m.a))
        if not matches:
            out.append(dict(section='unknown',constraint=label,reason='no attributable quotation',ids=finding['ids']))
        for n,k,pos in sorted(matches,reverse=True)[:2]:
            out.append(dict(section=k,offset=pos,excerpt=parts[k][pos:pos+min(n,65)],
                            constraint=label,ids=finding['ids']))
    return out


def digest_board(r,v,definition):
    a,b,c=(v[r[k]] for k in ('main','challenge','bt'))
    def series(x):
        return {k:x.get(k) for k in ('mean_ic','nw_t10','early_ic','mid_ic','late_ic',
                'partial_ic','partial_t','full_ic','full_ctrl_t10','corr_low_turn60','corr_vol10','corr_rolling_beta60')}
    return dict(primary=series(a),alternative=series(b),portfolio='biweekly Top50 long only',
        implementation={k:c.get(k) for k in ('excess_0x','excess_1x','excess_2x','beta','ir','sharpe','turnover')},
        expected=definition['expected'],purpose=definition['purpose'],
        p1=decision(definition['purpose'],definition['expected'],b['mean_ic'],b['nw_t10']),
        not_identified=['difference between ICs','causal attribution','untested reverse portfolio',
                        'incremental information beyond the alternative','absence of an effect'])


def amend(plan,result):
    raw,claims,book=result
    contract=json.loads(plan['decision'].split(' P1=')[-1])
    facts=book['facts']
    outcome=decision(**contract,mean=facts['challenge.mean_ic']['value'],t=facts['challenge.nw_t10']['value'])
    book['P1']=dict(**contract,outcome=outcome,paired_difference='unknown')
    kinds={'mechanism':'竞争假设','method':'有限解释','support':'有限解释','against':'有限解释',
           'alternative':'竞争假设','stability':'有限解释','implementation':'有限解释','limits':'未验证推测','next':'后续建议'}
    for item in book['arguments']:item['scope']=kinds[item['section']]
    raw+='\n## 独立的 P1 反证判读\n\n'+contract['purpose']+' / '+contract['expected']+' / '+outcome
    raw+='。仅判读封存方向。未检验两项差异或相互增量，不能确认因果机制。七项历史筛选单独计分。\n'
    return raw,claims,book
