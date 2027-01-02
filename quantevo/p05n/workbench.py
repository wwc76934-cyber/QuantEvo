"""Two signal expressions, one population and a report compiled from signed records."""
import ast
import json
from quantevo.p05i import control
from quantevo.p05i.audit import require
from quantevo.p05m.contract import FIELDS,required
from .facts import SECTIONS,render
from . import fingerprint,read

PAIR=('N','T')


def instructions(question,budget,arm,*,preview=False):
    guide="""
Synthetic preflight isolates method failures before the first measurement. Write only raw time-series signals, no membership filtering, filling, future filters or extra rolling validity gates. A lag adds to the required rows. A rolling statistic of daily changes needs one more price than the window. Missing inputs remain NaN. Use shift(1), rolling(w,min_periods=w), explicit ddof, pct_change(fill_method=None). DataFrames align by labels. For cross-sectional transforms define optional transform(a,b) returning both frames, after the common mask, preserving missingness. Inspect the first actual failure before editing. Do not change registered choices to make a test pass.""" if arm=='N' else ''
    text=question+f"""
You are the autonomous researcher. Choose the economic hypothesis, direction, window, mathematical formulas and substantive matched challenge. Historical screen only, no search. Work in /workspace via Pi. No external access. {budget:.2f} yuan, 24 requests, 1200s, 16 heavy calls. Read /data/schema.json.
1. Write notes.md once, plain JSON in English. Required keys ONLY:
fields (array of exact raw keys used in formula strings, excluding membership and controls), history ("current" active at t or "continuous" active on all lookback rows), lookback (int 1..252 first possible observation count incl t), min_names (int 30..60), target (literal "open(t+6)/open(t+1)-1", adjusted tradable endpoints handled solely by evaluator).
Ten other keys are descriptive strings: hypothesis (mechanism, predicted sign and rival), signal (signed equation), challenge (different signed equation and what it tests), timing (exact t endpoints), sample, missing, order, controls, degenerate, decision (all seven tests and ex ante selection of main). Specify finite complete windows, lags, ddof, zero cases, no ambiguity. Valid notes seal immediately.
Fixed decision: ALL required. Main mean daily Rank IC >= 0.01, NW t(10) >= 2, all three period IC positive, partial IC positive with t >=2, full IC positive with t >=2, main portfolio annual excess positive at BOTH 1x and 2x costs, challenge mean IC positive with t >=2. Else reject joint screen. No post hoc choices. IC 2010–25, periods 2010–16/2017–21/2022–25. Partial regress signal on size industry beta, full on size industry low_turn60 vol10 ret5 WITHOUT beta, intercept then residual Rank IC, no portfolio neutralization.
2. Write signals.py with imports numpy as np and pandas as pd only. def signals(d): return a,b (two signed float64 date by security DataFrames, main then challenge). Literal d['field'] selects a float64 DataFrame, axis=0 time. Allowed keys {','.join(FIELDS)}. amount=成交额, volume=成交股数, turn=换手率. No rolling.apply. Framework applies current or continuous active (in_csi500 and tradable), joint finite mask and min_names to BOTH outputs. Never write factor.py or variant.py. Both methods freeze together on main success.{guide}
3. Use bash timeout 230 one command per turn. Run in order, only after prior success, replace ID by actual main ID:
python3 /tools/research.py eval --role main --hypothesis 'your hypothesis'
python3 /tools/research.py eval --role challenge --hypothesis 'your discriminating test'
python3 /tools/research.py select ID --reason 'your ex ante rationale and selection limitations'
python3 /tools/research.py bt ID --label primary
4. After bt write discussion.json only. Chinese professional analysis, JSON keys {','.join(SECTIONS)}. Each value is a pair [array of one or more relevant signed keys like "main.mean_ic", Chinese paragraph of 30+ characters]. At least 500 Chinese characters total. All references must be available on the board, using main, challenge, bt. Reference favorable and adverse evidence separately. Include precise formulas, sign, sample, competing mechanism, counterevidence, controls, period stability, costs, turnover, exposure, selection, limits and a discriminating next test. TS-CSNet V2 biweekly Top50 2017–25. State uncertainty. No unsupported causal, attribution or period difference claims. Empirical numbers, signs, gate verdict and source tables are rendered from your references automatically. Do NOT transcribe metrics, numeric decimals, percentages or repeat signs in prose. Explain economic meaning and trade-offs. No manual report.md or claims.json. Independent readers check reasoning. If rejected revise discussion.json only and wait for automatic submission."""
    if not preview:return text
    return (text.replace('Write notes.md once','Draft notes.md')
        .replace('Valid notes seal immediately.', 'Plan and code freeze together after paired synthetic checks, BEFORE any real evaluation. Until then fix mismatches in both files. Write raw keys as standalone words with bracketed time indices.')
        .replace('Seal notes','Draft notes')
        .replace('All references must be available on the board','Use the exact references listed on the board. Method may also cite plan.signal, plan.challenge and plan.target. All references must be available on the board'))


def compile_pair(code,plan,*,native=False):
    tree=ast.parse(code)
    defs=[x.name for x in tree.body if isinstance(x,ast.FunctionDef)]
    if defs.count('signals')!=1 or 'compute' in defs:raise ValueError('define signals(d) once, no compute')
    n=plan['lookback']
    active=f'active.rolling({n},min_periods={n}).sum()=={n}' if plan['history']=='continuous' else 'active'
    transform='a,b=transform(a,b)' if 'transform' in defs else ''
    if native and any(isinstance(x,ast.FunctionDef) and x.name=='transform' and len(x.args.args)==3 for x in tree.body):
        transform='a,b=transform(a,b,d)'
    prefix=code.strip()+f"""

import numpy as np
def compute(d):
    a,b=signals(d)
    active=(d['in_csi500']==1)&(d['tradable']==1)
    joint=({active}) & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>={plan['min_names']},False,axis=0)
    a,b=a.where(joint),b.where(joint)
    {transform}
    joint=joint & np.isfinite(a) & np.isfinite(b)
    joint=joint.where(joint.sum(axis=1)>={plan['min_names']},False,axis=0)
"""
    return tuple(prefix+'    return '+k+'.where(joint).astype("float64")\n' for k in ('a','b'))


def write(ws,name,text):
    path=ws/name
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink!=1)):
        raise ValueError('unsafe workspace file')
    path.write_bytes(text.encode())


def prepare(root,s,role,main):
    ws=root/'workspace'
    src=control.getfile(ws/'signals.py')
    notes=control.getfile(ws/'notes.md')
    if not src or not notes:raise ValueError('need notes.md and signals.py')
    a,b=compile_pair(src,json.loads(notes),native=s.get('arm')=='O')
    if role=='challenge' and main!=a:raise ValueError('both formulas are frozen with main')
    write(ws,'factor.py',a if role=='main' else b)


def seal(root,s,role,src,key):
    from quantevo.p05g.runtime import _observe_preregistration
    from quantevo.p05l.recovery import normalized
    from . import digest
    ws=root/'workspace'
    pr=s['preregistration']
    if role not in ('main','challenge'):return 'unknown paired role'
    if not pr['first_notes_utc'] and (role!='main' or s['tools']):return 'pre-register main before any measurements'
    if fingerprint([normalized(src),digest(ws/'notes.md')])!=key:return 'plan changed during check'
    prepared=compile_pair(control.getfile(ws/'signals.py'),read(ws/'notes.md'),native=s.get('arm')=='O')
    if src!=prepared[int(role=='challenge')] or src!=control.getfile(ws/'factor.py'):
        return 'expression changed during check'
    package=fingerprint(prepared)
    if s.get('candidate_ready') not in (None,package):return 'registered code changed'
    s['candidate_ready']=package
    _observe_preregistration(root,s)
    if not pr['preregistered_before_first_eval'] or pr['first_notes_sha256']!=digest(ws/'notes.md'):
        return 'registration failed or changed'
    return ''


def preflight(code,main,notes,s):
    from quantevo.p05m.method import check,dense,execute
    import numpy as np
    plan=json.loads(notes)
    result=check(code,main,notes,s['question'],strict=True)
    if not main and not result['error']:
        # Check both on synthetic data BEFORE locking in either expression.
        alt=code.rsplit('    return a.where(joint)',1)
        if len(alt)!=2:return dict(error='missing paired wrapper')
        second=check('    return b.where(joint)'.join(alt),code,notes,s['question'],strict=True)
        result['challenge_checks']=second
        if s['arm']=='O' and not second['error']:
            from quantevo.p05o.native import equivalent
            if equivalent(execute(code,dense()),execute('    return b.where(joint)'.join(alt),dense())):
                second['error']='rank equivalent: choose a discriminating challenge'
        if second['error']:result['error']='challenge: '+second['error']
    if s['arm']=='N' and result['error']:
        msg=result['error']
        if 'warmup' in msg or 'first_row' in msg or 'no active' in msg:
            try:
                observed=np.flatnonzero(np.isfinite(execute(code,dense())).any(axis=1))
                msg+=f"; first valid row {int(observed[0]) if len(observed) else 'none'}, required {plan['lookback']-1} (zero based). Check nested windows and lag count."
            except ValueError:pass
        if 'used_' in msg:msg+='; input perturbation changed neither values nor eligibility. Check dead reads.'
        if 'rank' in msg or 'distinct' in msg:msg+='; compare orderings. A reversal or rescaling is not a discriminating alternative.'
        result['error']=msg
    return result


def artifacts(root,s,records=None):
    roles=control.roles(s)
    if records is None:records=control.evidence(root,s)
    hashes={t['experiment']:t['code'] for t in s['tools']}
    raw=control.getfile(root/'workspace/discussion.json')
    if s.get('pair_preview'):
        plan=read(root/'preregistered.md')
        result=render(raw,roles,records,hashes,plan=plan)
        if s['arm']=='O':
            from quantevo.p05o.native import enrich
            result=enrich(plan,result)
            if s.get('protocol_p'):
                from quantevo.p05p.reason import amend
                result=amend(plan,result)
            return result
        return result
    return render(raw,roles,records,hashes)


def build(root,s):
    ws=root/'workspace'
    if not control.getfile(ws/'discussion.json') or 'bt' not in control.roles(s):return False
    try:
        raw,c,_=artifacts(root,s)
        write(ws,'report.md',raw)
        write(ws,'claims.json',json.dumps(c,ensure_ascii=False))
        s.pop('discussion_error',None)
        return True
    except (ValueError,KeyError,TypeError) as exc:
        s['discussion_error']=str(exc)[:260]
        return False


def verify(root,s,records):
    try:
        raw,claims,_=artifacts(root,s,records)
        if (control.getfile(root/'workspace/report.md')==raw and
            json.loads(control.getfile(root/'workspace/claims.json'))==claims):return []
    except (ValueError,KeyError,TypeError):pass
    return ['discussion and signed report disagree']


def project(s,board):
    r=board['roles']
    if s.get('plan_error'):step=s['plan_error']
    elif s.get('discussion_error'):step=s['discussion_error']
    elif 'main' not in r:step='Seal notes and write signals.py, then eval --role main.'
    elif 'challenge' not in r:step='eval --role challenge with the existing pair'
    elif not s.get('selected'):step='select '+r['main']+' with rationale'
    elif 'bt' not in r:step='bt '+r['main']
    else:step='Revise discussion.json' if board['corrections'] else 'Write discussion.json'
    if s.get('pair_preview'):
        step=step.replace('Seal notes','Draft notes')
        board['sealed']=s['preregistration']['preregistered_before_first_eval']
        if 'bt' in r:
            board['references']={k:sorted(x for x,v in board['verified_metrics'][i].items()
                if type(v) in (int,float)) for k,i in r.items()}
            board['references']['plan']=['signal','challenge','target']
    board['remaining']['next']=step
    if s.get('notice') and not board['corrections']:board['problem']=s['notice']['error']
    if s.get('outer_notice'):board['warning']=s['outer_notice']
    if s['arm']=='N' and 'bt' in r:
        values=board['verified_metrics']
        board['tests']=control.tests(dict(mechanism=False),r,values)
        board['note']='Use role.metric references, e.g. main.mean_ic. low_turn60 is negative turnover. Raw numbers and signs rendered by controller.'
