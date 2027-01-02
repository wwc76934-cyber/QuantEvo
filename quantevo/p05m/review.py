"""Keep a veto binding, never relay untrusted review prose as a requested correction."""
import json
import re
from quantevo.p05l.review_changes import implications
from .contract import RULES,validate

ADVICE = {
    'grounding':'Recheck each attributed sign, scope, comparator, unit and economic direction for every ID.',
    'balance':'Weigh supportive and adverse evidence including differing subperiods and cost tiers.',
    'limits':'Check sample limitations, alternative explanations and excessive attribution.',
    'report':'Check internal consistency, formula, sample and controls against the sealed plan.',
    'verdict':'Check every joint gate separately against the authenticated numbers.',
}


def facts(roles,metrics):
    ledger={}
    for k in ('main','challenge'):
        if k not in roles:continue
        eid=roles[k]
        row=metrics[eid]
        entry={}
        for field,mult in [('corr_low_turn60',-1),('corr_vol10',1),('corr_ret5',1)]:
            v=row.get(field)
            signed=None if v is None else v*mult
            entry[field]=dict(observed=v,raw_variable={'corr_low_turn60':'turnover rate','corr_vol10':'volatility','corr_ret5':'trailing return'}[field],
                association_with_higher_signed_score='unknown' if not signed else 'higher' if signed>0 else 'lower')
        ledger[eid]=entry
    return ledger


def guidance(data):
    ledger=facts(data['roles'],data['metrics'])
    return RULES+"""
Independently verify signs, formulas and chronology. A positive association with low_turn60 implies LOWER raw turnover rate for higher signed scores. Do not confuse a negated signal with its underlying variable. Beta by itself is not a correlation. Period t does not test differences or impose a new cutoff. The challenge is required to pass its full-period mean IC and NW t gates. Do not replace the author's interpretation in your response. Explicitly test the question's financial field, common lookback, missingness and treatment of historical membership before rolling. Treat the following controller-derived cross-checks as observations only, not a verdict.
"""+json.dumps(ledger,ensure_ascii=False)+'\n'


def feedback(label,finding):
    """Only whitelist criterion names and authenticated IDs, never reviewer quotes."""
    return 'Independent check '+label+' '+','.join(finding['ids'])+'. '+ADVICE[label]+' Use signed evidence_checks. Do not reverse a supported claim just to satisfy a review.'


def issues(raw,b,notes,question):
    errors=[]
    error=validate(notes,question)
    if error:errors.append(error)
    for x in implications(raw):
        if not x['consistent']:
            errors.append('Contradiction: low_turn60 is negated. Use signed exposure cross-checks.')
    plain=re.sub(r'[\x60* _]','',raw.lower())
    for clause in re.split('[。；\n]',plain):
        if re.search('不说明|不代表|不能|无法|并非|不可|不意味着|不足以',clause):continue
        if re.search(r'组合.{0,20}(?:与市场|和市场).{0,3}(?:高度|强|高)相关',clause):
            errors.append('Portfolio beta cannot establish a high market correlation.')
        if re.search(r'full(?:ic|控制|残差).{0,20}(?:含有|包括|包含|加入|、)(?:市场)?beta',clause) and not re.search('不含|不包括|无beta',clause):
            errors.append('Separate partial with beta from full without beta.')
    return sorted(set(errors))


def record_review(result):
    """Never let an approval containing an explicit polarity contradiction certify the study."""
    contradictions=[]
    for k,v in result.get('findings',{}).items():
        if any(not x['consistent'] for x in implications(v['evidence'])):contradictions.append(k)
    if contradictions:
        result['direction_conflicts']=contradictions
        if result['passed']:
            result.update(passed=False,fault='contradictory review')
    return result
