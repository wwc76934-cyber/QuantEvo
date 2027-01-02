"""Bind the requested observable, signed hypotheses and shared clock before any measurement."""
import ast
import json
import re

FIELDS = ('hfq_open','hfq_close','hfq_high','hfq_low','volume','amount','turn','float_mv','industry_id')
ACTIVE = {'in_csi500','tradable'}
TEXT = ('hypothesis','signal','timing','sample','missing','order','controls','degenerate','challenge','decision')
KEYS = set(TEXT) | {'fields','lookback','min_names','history','target'}
BINDINGS = {
    'amount': r'成交额|成交金额|\btrading value\b|\bamount\b',
    'volume': r'成交股数|成交量|\bvolume\b',
    'turn': r'换手率|\bturnover rate\b',
}
CLOCK = 'open(t+6)/open(t+1)-1'
RULES = """
Fixed evaluation contract: target open(t+6)/open(t+1)-1 uses adjusted opens on tradable endpoints. The evaluator handles labels independently after signal construction. No forward availability mask inside signals. Partial includes size, industry, beta. Full includes size, industry, low_turn60, vol10 and ret5 without beta. ret5 is trailing 5-session adjusted close return, low_turn60 is NEGATIVE mean turnover rate, vol10 is SD of ten daily log returns. Controls only residualize signal. The fundamental question is the seven joint historical hurdles, not whether a causal mechanism was proven.
The sealed notes are one JSON object. fields is the exact union of raw financial input keys for the signed primary and its matched alternative (excluding trading and membership flags, labels and the evaluator's controls). lookback is the minimum number of rows including t needed before either signal may appear. history=current means unrestricted raw history, membership and tradability only at t. history=continuous means require both flags on EVERY session in lookback. Apply a joint finite mask including active at t and both signals' required fields before any cross-sectional operation. min_names is the minimum size of this common cross section; mask both outputs on smaller days. Preserve NaN. Never silently fill, rescale, add controls or change the active rule. Both outputs are signed as registered.
"""


def required(question):
    # An exclusion or an explicit contrast is not a demand for both input fields.
    terms=set()
    for field,pattern in BINDINGS.items():
        for m in re.finditer(pattern,question,re.I):
            left=question[:m.start()].rstrip()
            if not re.search(r'(?:不用|不要用|不使用|排除|而非|不是|不得用|不考虑|不含|without|not)$',left,re.I):
                terms.add(field)
    return terms


def instructions(question,budget):
    from quantevo.p05k.pilot import COMMON,FLEX,METHOD
    base=COMMON.replace('1.50 yuan',f'{budget:.2f} yuan').replace(
        'Replace factor.py with truly different implementation before each next role.',
        'For challenge write ONLY variant.py with imports and def challenge(d, primary): returning the signed challenge frame. Controller combines it with the exact frozen main.')
    return question+'\n'+base+FLEX+METHOD+RULES+"""
Use free Python. d is dict[str,pandas.DataFrame]. Each d['field'] is already float64 date rows x security columns, identical labels. axis=0 down time, axis=1 across securities. Compute only as of t. Use literal d['field'] access. amount=成交额, volume=成交股数, turn=换手率. Do not substitute. Mandatory inputs for this question: """+json.dumps(sorted(required(question)))+"""
First write notes.md as plain JSON with EXACTLY these keys. Use English, no markdown. Choose your formula, sign, window and meaningful challenge. Use unambiguous algebra, short and implementable. Specify any ddof, intercept, tie method, thresholds and sign of the challenge.
fields: exact union of actual financial input field names, no membership flags. Each must be named in signal or challenge and affect a value or eligibility. Do not list competing explanations or evaluator controls.
history: "current" or "continuous"
lookback: integer 1..252 including all lags, count rows, first possible output at row lookback-1
min_names: integer 30..60
target: "open(t+6)/open(t+1)-1"
The other ten keys are strings:
hypothesis: mechanism, predicted economic direction and competing explanation
signal: signed formula including exact raw field names
timing: precise t endpoints, lags, minimum observations for both
sample: membership, shared eligibility and minimum cross section
missing: complete-case rules for both signals
order: filter before cross section, transform sequence
controls: evaluator partial and full sets, other controls if chosen
degenerate: exact undefined and denominator behavior
challenge: distinct signed mathematical formula on identical sample, rationale and interpretation of both outcomes
decision: enumerate all fixed joint hurdles above, selection and failure interpretation
Your notes are sealed once valid. Derive both roles from them exactly. Keep one simple discriminating alternative. Never negate or just rescale the primary. Preflight tests run automatically. Diagnose errors with comments. Once accepted, do not repeat a role. If impossible, explain in partial.md.
In report.md use three table tokens exactly as specified. Discuss exposure directions for each experiment separately. Positive corr_low_turn60 means LOWER turnover for higher signed scores. Negative means HIGHER turnover. Portfolio beta alone does not measure correlation. Avoid attribution shares and claims of independence. An adverse period t is not an extra hurdle. The controller, not a reviewer, supplies the signed evidence. Recheck the full text after edits. No claims of peer approval."""


def unique(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):raise ValueError('duplicate key')
    return obj


def validate(raw,question,*,strict=False):
    try:plan=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,TypeError):return 'notes.md needs one JSON object, unique keys, no fences'
    if type(plan)!=dict:return 'notes.md needs a JSON object'
    if set(plan)!=KEYS:return 'correct notes keys '+', '.join(sorted(KEYS^set(plan)))
    for key in TEXT:
        if type(plan[key])!=str or len(plan[key].strip())<8 or re.search(r'\b(TBD|TODO)\b',plan[key],re.I):
            return 'define '+key+' precisely'
    fields=plan['fields']
    if not isinstance(fields,list) or not fields or not all(f in FIELDS for f in fields) or len(set(fields))!=len(fields):
        return 'fields must name financial inputs only: '+', '.join(FIELDS)
    for field in required(question):
        if field not in fields or not re.search(r'\b'+field+r'\b',plan['signal']+' '+plan['challenge']):
            return 'question requires literal field '+field+' in fields and formula'
    if strict:
        terms=set(re.findall(r'\b(?:'+'|'.join(FIELDS)+r')\b',plan['signal']+' '+plan['challenge']))
        if terms!=set(fields):
            return 'align fields with exact raw keys in signal and challenge: '+', '.join(sorted(terms^set(fields)))
    if plan['target']!=CLOCK:return 'use target '+CLOCK+' only, adjusted opens'
    if type(plan['lookback'])!=int or not 1<=plan['lookback']<=252:return 'specify lookback in rows 1..252'
    if type(plan['min_names'])!=int or not 30<=plan['min_names']<=60:return 'min_names integer 30..60'
    if plan['history'] not in ('current','continuous'):return 'choose history current or continuous'
    if re.search(r'finite (?:forward|future)|t\s*\+\s*[1-9]|shift\(\s*-',plan['sample']+' '+plan['signal']+' '+plan['missing'],re.I):
        return 'remove forward target availability from signal and sample'
    from quantevo.p05l.design import timing_conflict
    if timing_conflict(plan['timing']):return 'conflicting timing endpoints'
    return ''


def source_fields(code):
    keys=set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node,ast.Subscript) and getattr(node.value,'id',None)=='d':
            if not isinstance(node.slice,ast.Constant) or not isinstance(node.slice.value,str):
                raise ValueError('use literal d field keys')
            keys.add(node.slice.value)
        if isinstance(node,ast.Attribute) and getattr(node.value,'id',None)=='d':
            raise ValueError('use literal d field keys')
    return keys


def inspect_fields(plan,question,code,challenge):
    try:keys=source_fields(code)
    except SyntaxError as e:return f'SyntaxError line {e.lineno}'
    except ValueError as e:return str(e)
    if not ACTIVE<=keys:return 'use both in_csi500 and tradable'
    declared=set(plan['fields'])
    actual=keys-ACTIVE
    if actual-declared:return 'undeclared fields '+', '.join(sorted(actual-declared))
    missing=(declared if challenge else required(question))-actual
    return 'missing bound fields '+', '.join(sorted(missing)) if missing else ''
