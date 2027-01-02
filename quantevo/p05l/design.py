"""Prospective L requirements. No formulas, challenge targets or investment directions supplied."""
import re
from quantevo.p05i.audit import require
from . import read, digest

FIELDS = ('Hypothesis','Signal','Timing','Sample','Missing','Order','Controls','Degenerate','Challenge','Decision')


def instructions(question,budget):
    from quantevo.p05k.pilot import COMMON,FLEX,METHOD,SCOPE
    from .pairs import API
    text = COMMON.replace('1.50 yuan',f'{budget:.2f} yuan').replace(
        'Replace factor.py with truly different implementation before each next role.',
        'For challenge write ONLY variant.py defining challenge(d, primary), with imports. primary is your signed frozen main DataFrame. Controller composes it with main at eval --role challenge.')
    return question+'\n'+text+FLEX+METHOD+SCOPE.split('Check the actual')[0]+API+"""
First notes.md in English, exactly one line per label (Label: specific details), no Markdown headings:
Hypothesis: economic mechanism and opposite explanation
Signal: signed formula and predicted direction
Timing: information cutoff and exact inclusive t endpoints, lags, rolling min_periods
Sample: universe, required common finite histories and minimum cross-section count
Missing: handling of missing fields for both roles and any imputation
Order: mask THEN transforms with exact scales and ddof
Controls: exact nuisance formulas, regression intercept and sample if applicable
Degenerate: denominator threshold, insufficient history and constant rows
Challenge: distinct matched discriminating test, rationale and expected outcomes
Decision: all joint rules including challenge, selection, rejection and limitations
No placeholders. Return NaN off the common active sample from compute itself. Use same-day membership before every cross-sectional transform. Do not filter on future targets. Preflight runs automatically. No repeated valid evaluations. Explain repairs with a # cause comment. No change to frozen methods. Use partial.md if impossible.
For the Chinese report use words for fractional constants. Distinguish negative turnover control from turnover. Positive corr_low_turn60 suggests LOWER turnover; negative corr_vol10 suggests LOWER volatility. No inferred attribution shares. Both signs of IC and all evidence against a conclusion matter. Only discuss portfolio results for the selected main. A precise joint rejection is acceptable."""


def revision(a):
    if not a.supersedes and not a.reason:return None
    from quantevo.p05k.pilot import location
    require(a.supersedes and a.supersedes!=a.id and len((a.reason or '').strip())>=10,'new id, parent and rationale required')
    root=location(a.supersedes)
    old=read(root/'state.json')
    require(old['status'] not in ('running','awaiting_model','ready'),'parent not closed')
    return dict(parent=a.supersedes,parent_state=digest(root/'state.json'),
        prior_plan=old['preregistration']['first_notes_sha256'],reason=a.reason)


def timing_conflict(text):
    return bool(re.search(r'shift(?:ed)? (?:by )?1 (?:session|day).{0,160}t\s*[-−]\s*\d+\s*(?:\.\.|to|through)\s*t(?!\s*[-−]\s*\d)',text,re.I))


def validate(text):
    invalid=[]
    for label in FIELDS:
        values=re.findall(r'^'+label+r':[ \t]*(.*)$',text,re.M|re.I)
        if len(values)!=1 or len(values[0].strip())<8 or re.search(r'\b(?:TBD|TODO)\b',values[0],re.I):
            invalid.append(label)
    if invalid:return 'incomplete notes.md labels: '+', '.join(invalid)
    if timing_conflict(text):return 'ambiguous shifted window ending t'
    return ''


def meaning(raw,package):
    errors=[]
    text=re.sub('[*_\x60 ]','',raw).lower()
    for line in re.split('[。；！\n]',text):
        line=line.replace('与低换手','与lowturn60')
        if re.search(r'(?:不能|不应|无法|并非|不足以).{0,10}(?:说明|归因|导致|证明|推断|断言)',line):continue
        if re.search(r'(?:说明|表明|证明).{0,20}(?:部分依赖|主要由|必然导致)|很大程度就是|(?:挑战|反证).{0,6}与主因子高度相关',line):
            errors.append('No dependence, attribution share or causality follows from a residual comparison.')
        for label,field,bias in [('lowturn60','corr_low_turn60','换手'),('vol10','corr_vol10','波动')]:
            m=re.search(label+r'[^，；（）]{0,10}?([正负])(?:相关|向|值|号|，|意味着|$)',line)
            if not m:continue
            positive=m[1]=='正'
            high=positive != (label=='lowturn60')
            if re.search('(?:偏向|偏好|即与|暴露于|意味着|与).{0,4}'+('低' if high else '高')+bias,line[m.end(1):m.end(1)+17]):
                errors.append('Interpret the sign of '+field+' with its actual economic direction.')
            main=bool(re.search('主项|主信号|主因子|'+package['roles']['main']+r'\b',line))
            other=bool(re.search('挑战|反证|'+package['roles']['challenge']+r'\b',line))
            if main==other:continue
            eid=package['roles']['main' if main else 'challenge']
            value=package['metrics'][eid].get(field)
            if value is not None and (value<=0 if positive else value>=0):
                errors.append('Check '+eid+'.'+field+' sign against its signed table.')
    return errors
