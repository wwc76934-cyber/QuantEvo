"""Opt-in I controller. Stop on validated submission, never on file existence alone."""
import hashlib,json,re
import numpy as np
from quantevo.p05b.egress_b import scan_json_for_egress
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence,structural_code_fingerprint
from quantevo.p05c.workspace_v2 import snapshot_digest
from quantevo.p05h import controller as h
from . import digest,save,read,fingerprint
from .binding import bind,metrics
from .precheck import QUESTIONS,consistency,inference_errors


def required(s):
    return ('legA','legB','add','interaction') if s['mechanism'] else ('main','challenge')


def getfile(path):
    if path.is_symlink() or not path.is_file() or not 0<path.stat().st_size<=60000:return ''
    return path.read_text(encoding='utf8',errors='replace')


def roles(s):
    return {t['role'] if t['name']=='eval' else 'bt':t['experiment'] for t in s['tools']
            if t['eligible'] and not t.get('duplicate_of') and not t.get('different_sample') and not t['reuse']}


def sample_fp(mat,active):
    return hashlib.sha256(np.packbits(np.isfinite(mat.to_numpy()) & active.to_numpy())).hexdigest()


def signal_fp(df,mask):
    # Functional equivalence of order on the tradable universe, including missingness.
    a=df.where(mask).rank(axis=1,method='average').fillna(-1).to_numpy(dtype='<f4')
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


def dispatch(root,s,cfg,b,svc,elapsed):
    def deny(msg):
        s.setdefault('denials',[]).append([s['calls'],msg])
        return {'error':msg},svc
    if not isinstance(b,dict) or s.get('submitted'):return deny('closed or invalid')
    a=b.get('action')
    role=b.get('role')
    ids=b.get('ids')
    got=roles(s)
    ws=root/'workspace'
    if a in ('get','list'):return {'roles':got,'metrics':'see persistent controller board'},svc
    if a not in ('eval','bt','select'):return deny('invalid action')
    if not s['preregistration']['preregistered_before_first_eval']:return deny('write notes.md before evaluation')
    if digest(ws/'notes.md')!=s['preregistration']['first_notes_sha256']:return deny('notes.md is sealed, restore original')
    plan=h.budget(s,elapsed)
    if a=='eval':
        if s.get('strict_sample') and sum(bool(t.get('duplicate_of')) for t in s['tools'])>=2:
            return deny('repeated equivalent factors; no further evaluation')
        if not plan['allow_eval']:return deny('reserve for complete delivery')
        if role not in required(s) or role in got:return deny('use each required role once')
        code=getfile(ws/'factor.py')
        if not code:return deny('write factor.py first')
        info=inspect_factor_ast_evidence(code)
        if not info['parse_ok'] or info['lookahead_smells']:return deny('static causal or syntax violation')
        if any(t['code']==digest(ws/'factor.py') for t in s['tools']):return deny('identical source, change compute itself')
    elif not set(required(s))<=set(got):return deny('complete genuine matched challenge first')
    elif ids!=[got['add' if s['mechanism'] else 'main']]:return deny('use preregistered target ID only')
    elif a=='select' and (not isinstance(b.get('reason'),str) or len(b['reason'].strip())<15):
        return deny('state selection reason and potential bias')
    elif a=='bt' and (not s.get('selected') or 'bt' in got):return deny('select first, backtest only once')
    before=len(s['tools'])
    ans,svc=h.dispatch(root,s,cfg,b,svc,elapsed)
    if len(s['tools'])>before and a=='eval':
        t=s['tools'][-1]
        if t['eligible']:
            mat=svc._last_factor_cache[(s['run'],t['code'])]
            t['mask']=sample_fp(mat,svc.active_mask)
            first=next((p for p in s['tools'][:-1] if p['experiment'] in got.values()),None)
            if first and first['mask']!=t['mask']:
                t['different_sample']=True
                ans={'error':'valid sample differs from primary; respect sealed joint availability mask'}
            t['signal_fp']=signal_fp(mat,svc.active_mask)
            t['ast_fp']=structural_code_fingerprint(getfile(ws/'factor.py'))
            for prev in s['tools'][:-1]:
                if prev.get('signal_fp')==t['signal_fp'] or prev.get('ast_fp')==t['ast_fp']:
                    t['duplicate_of']=prev['experiment']
                    ans={'error':'duplicate factor rankings or implementation; replace rejected role', 'registered':t['experiment']}
                    break
    return ans,svc


def evidence(root,s,archive=False):
    return {t['experiment']:h.verified(root,s,t,archive) for t in s['tools']}


def tests(s,r,v):
    # The central proposition is joint historical screening AND investability.
    b=v[r['bt']]
    target=v[r['add' if s['mechanism'] else 'main']]
    out={'positive_primary':target['mean_ic']>=.01 and target['nw_t10']>=2,
         'stability':all(target[x]>0 for x in ('early_ic','mid_ic','late_ic')),
         'risk':target['partial_ic']>0 and target['partial_t']>=2,
         'incremental':target['full_ic']>0 and target['full_ctrl_t10']>=2,
         'portfolio':b['excess_1x']>0 and b['excess_2x']>0}
    if s['mechanism']:
        out['legs']=target['mean_ic']>max(v[r[k]]['mean_ic'] for k in ('legA','legB'))
    else:
        z=v[r['challenge']]
        out['countertest']=z['mean_ic']>0 and z['nw_t10']>=2
    return out


def inspect(root,s,archive=False):
    ws=root/'workspace'
    rec=evidence(root,s,archive)
    r=roles(s)
    records={i:rec[i] for i in r.values()}
    hashes={t['experiment']:t['code'] for t in s['tools']}
    selected=s.get('selected',{})
    eid=selected.get('selected_experiment_id')
    errors=[]
    if set(r)!=set(required(s))|{'bt'}:errors.append('missing role')
    if not eid or selected.get('matched_backtest')!=r.get('bt') or eid!=r.get('add' if s['mechanism'] else 'main'):
        errors.append('wrong target')
    if errors:return errors,{}
    if s.get('strict_sample'):
        evaluated=[t for t in s['tools'] if t['name']=='eval' and t['experiment'] in records]
        if [t['role'] for t in evaluated]!=list(required(s)) or len({t.get('mask') for t in evaluated if t.get('mask')})!=1 or any(not t.get('mask') for t in evaluated):
            errors.append('unmatched roles or masks')
    if hashes[eid]!=hashes[r['bt']] or selected['selected_code_hash']!=hashes[eid] or not getfile(ws/'factor.py') or digest(ws/'factor.py')!=hashes[eid]:
        errors.append('final code drift')
    pr=s['preregistration']
    for p in (ws/'notes.md',root/'preregistered.md'):
        if not pr['preregistered_before_first_eval'] or not getfile(p) or digest(p)!=pr['first_notes_sha256']:errors.append('preregistration drift')
    if any(t['status']=='ok' and not t['eligible'] for t in s['tools']):errors.append('failed prefix remains')
    raw=getfile(ws/'report.md')
    from .pilot import UNIT_TASKS,SCOPE_TASKS
    report,cites,bad=bind(raw,records,hashes,r,extended=s.get('j') or s['task_id'] in UNIT_TASKS)
    if s['arm'] in ('N','T','O'):
        from quantevo.p05n.workbench import verify
        errors+=verify(root,s,records)
    stock_volatility=False
    regime_input=raw
    if s.get('method_scope_v2'):
        from quantevo.p05m.metric_signs import stock_scope
        from quantevo.p05j.facts import market_context
        stock_volatility=stock_scope(s['question'],getfile(root/'preregistered.md'))
        if stock_volatility:
            regime_input='。'.join(line for line in re.split('[。！？；\n]',raw) if market_context(line))
    if (s.get('j') or s['task_id'] in SCOPE_TASKS) and re.search(r'[高低]波动(?:率)?(?:的)?(?:股票|个股|证券)',regime_input):
        errors.append('market regimes are dates, not a security sort')
    errors+=bad
    try:
        c=json.loads(getfile(ws/'claims.json'))
        if not isinstance(c,dict) or set(c)!={'final_experiment_id','support','against','verdict'}:raise ValueError()
        if c['final_experiment_id']!=eid:errors.append('wrong final_experiment_id')
        for k in ('support','against'):
            if type(c[k])!=list or not set(c[k])<=set(records):raise ValueError()
    except (TypeError,ValueError):
        c={}
        errors.append('write claims.json per schema using exp IDs')
    v={i:metrics(t) for i,t in records.items()}
    if s['task_id'] in QUESTIONS:errors+=consistency(raw,v[eid])
    if s.get('inference_checks') and 'challenge' in r:
        errors+=inference_errors(raw,records[r['challenge']])
    try:checks=tests(s,r,v)
    except KeyError:return errors+['incomplete signed evidence'],{}
    if c.get('verdict')!=('supports' if all(checks.values()) else 'rejects'):errors.append('verdict inconsistent with joint gates')
    if c and not c['support']+c['against']:errors.append('explain evidence direction')
    if c and not all(checks.values()) and not c['against']:errors.append('cite adverse evidence')
    package=dict(report=report,roles=r,claims=c,checks=checks,citations=cites,metrics=v,hashes=hashes)
    if s.get('j'):
        from quantevo.p05j.facts import add_periods,issues,method_errors,prefix_claims
        try:
            add_periods(package,records)
            errors+=issues(raw,records[eid],records[r['challenge']],negation=s.get('arm') in ('L','M','N','T','O'),
                           stock_volatility=stock_volatility,proposal=s.get('parts',{}).get('next','') if s.get('protocol_p') else '')
            if s.get('protocol_p'):
                from quantevo.p05p.native import inspect as inspect_p
                errors+=inspect_p(s,r)
            if s.get('arm') in ('L','M','N','T','O'):
                from quantevo.p05l.design import meaning,validate
                exposure_input=raw
                if s.get('metric_sign_guard'):
                    from quantevo.p05m.metric_signs import exposure_text
                    exposure_input=exposure_text(raw,package['roles'])
                errors+=meaning(exposure_input,package)
                notes=getfile(root/'preregistered.md')
                if s['arm'] in ('M','N','T','O'):
                    from quantevo.p05m.review import issues as review_issues
                    errors+=review_issues(raw,package,notes,s['question'])
                    if s.get('metric_sign_guard'):
                        from quantevo.p05m.metric_signs import check as metric_signs
                        errors+=metric_signs(raw,package,beta=s.get('method_scope_v2',False))
                else:
                    problem=validate(notes)
                    if problem:errors.append(problem)
            errors+=method_errors(getfile(root/'preregistered.md'))
            if s.get('prefix_claim_check'):
                errors+=prefix_claims(raw)
        except (TypeError,ValueError,KeyError):
            errors.append('missing or inconsistent period evidence')
    return sorted(set(errors)),package


def checkpoint(root,s,elapsed):
    ws=root/'workspace'
    if s.get('submitted'):return
    if getfile(ws/'report.md') and getfile(ws/'claims.json'):
        errors,package=inspect(root,s)
        s['corrections']=errors
        s.setdefault('submission_checks',[]).append(dict(after=s['calls'],errors=errors))
        if not errors:
            s['submitted']=dict(package=fingerprint(package),workspace=snapshot_digest(ws),seconds=round(elapsed,2),after=s['calls'])


def project(root,s,clean,elapsed):
    r=roles(s)
    rec=evidence(root,s)
    plan=h.budget(s,elapsed)
    missing=[k for k in required(s) if k not in r]
    if missing:action='Evaluate '+missing[0]+' next, after notes.md, with a new compute implementation.'
    elif not s.get('selected'):action='select '+r['add' if s['mechanism'] else 'main']+' with ex ante rationale now'
    elif 'bt' not in r:action='bt '+s['selected']['selected_experiment_id']+' now'
    elif s.get('corrections'):action='Fix only the listed submission errors.'
    else:action='Write remaining files: '+', '.join(k for k in ['claims.json','report.md'] if not getfile(root/'workspace'/k))
    plan.update(next=action,missing_roles=missing)
    s.setdefault('plans',[]).append(plan)
    board={i:metrics(rec[i]) for i in r.values()}
    if s.get('j'):
        from quantevo.p05j.facts import periods
        for role in required(s):
            if role in r:
                i=r[role]
                board[i]['signed_periods']=periods(rec[i])
    packet=dict(roles=r,verified_metrics=board,remaining=plan,corrections=s.get('corrections',[]))
    if s['tools'] and s['tools'][-1]['status']!='ok':packet['last_error']=h.diagnosis(rec[s['tools'][-1]['experiment']])
    if s['tools'] and s['tools'][-1].get('different_sample'):
        packet['last_error']='Rejected: sample mismatch. Keep the original design, check missing values.'
    if s['tools'] and s['tools'][-1].get('duplicate_of'):
        packet['last_error']='Rejected: same implementation or rankings. Verify the actual main and challenge return statements. Do not evade the duplicate check.'
    if s['tools'] and rec[s['tools'][-1]['experiment']].get('statistics',{}).get('days')==0:
        packet['hint']='No valid dates. Check axis alignment: a date Series aligns to columns in ordinary binary operations. Use axis=0 for row operations.'
    if scan_json_for_egress(packet,'controller',allow_synthetic_ids=False):raise PermissionError('blocked projection')
    clean['messages'].append(dict(role='user',content='Verified controller state. Continue the original research task. '+json.dumps(packet,separators=(',',':'))))
    return [dict(id=i,metrics=x) for i,x in board.items()]


def finish(root,s):
    errors,package=inspect(root,s,True)
    sub=s.get('submitted',{})
    if s['status']!='report_available' or s['elapsed']>1200 or sub.get('package')!=fingerprint(package) or sub.get('workspace')!=snapshot_digest(root/'workspace'):
        errors.append('not cleanly submitted')
    save(root/'bound.json',package)
    result=dict(engineering=not errors,errors=errors,valid_complete=False,acceptance_status='pending_independent_checks' if not errors else 'partial')
    save(root/'engineering.json',result)
    return result
