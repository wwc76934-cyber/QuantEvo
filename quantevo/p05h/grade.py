"""Frozen H1.0 assessment. A pending independent review can never pass."""
from . import read,save,digest,fingerprint
from .controller import verified,valid
from .metrics import render,values
from quantevo.p05c.evaluator_v2 import inspect_factor_ast_evidence
from quantevo.p05c.workspace_v2 import snapshot_digest
from quantevo.p05g.acceptance import structural_code_fingerprint


def assess(root):
    s=read(root/'state.json')
    ws=root/'workspace'
    errors=[]
    if s['snapshot']!=snapshot_digest(ws) or s['history']!=snapshot_digest(root/'trace'):errors.append('workspace/trace drift')
    eligible=valid(s)
    def get(p):
        return p.read_text(encoding='utf8',errors='replace') if p.is_file() and not p.is_symlink() and p.stat().st_size<=120000 else ''
    docs={x:get(ws/x) for x in ('report.md','notes.md','claims.json','factor.py')}
    raw=docs['report.md']
    records={}
    codes={}
    hashes={}
    roles={}
    for t in s['tools']:
        i=t['experiment']
        r=verified(root,s,t,True)
        if r['status']!='ok':continue
        if not t['eligible']:errors.append('unresolved prefix:'+i)
        code=get(root/'receipts'/(i+'.py'))
        ast=inspect_factor_ast_evidence(code)
        if not ast['parse_ok'] or ast['lookahead_smells']:errors.append('static:'+i)
        if i in eligible:
            records[i]=r
            hashes[i]=t['code']
            if t['name']=='eval':
                codes[i]=code
                if not t['reuse']:roles[t['role']]=i
    selected=s.get('selected',{}).copy()
    eid=selected.get('selected_experiment_id')
    bt=selected.get('matched_backtest')
    match=bool(eid in codes and bt in records and eligible[bt]['name']=='bt' and selected['selected_code_hash']==hashes[eid]==hashes[bt]
        and docs['factor.py'] and digest(ws/'factor.py')==hashes[eid])
    if not match:errors.append('unmatched final version')
    if not all(docs.values()):errors.append('missing asset')
    if s['status']!='report_available' or s['elapsed']>s['max_seconds']:errors.append('unfinished session')
    citations=[]
    report=raw
    claims={}
    try:
        c=read(ws/'claims.json')
        if not isinstance(c,dict) or set(c)-{'final_experiment_id','support','against','verdict','trials'}:raise ValueError('schema')
        claims=c
        if c['final_experiment_id']!=eid or c['verdict'] not in ('supports','rejects','inconclusive'):errors.append('claims mismatch')
        for k in ['support','against']:
            if type(c[k])!=list or not set(c[k])<=set(records):raise ValueError('unknown evidence')
        selected.update(supporting_evidence=c['support'],opposing_evidence=c['against'])
        report,citations,invalid=render(raw,records,hashes,frozen_v1=True)
        errors+=invalid
        pairs={(c['experiment_id'],c['metric_name']) for c in citations}
        if not {(eid,'mean_ic'),(eid,'nw_t10'),(bt,'excess_1x'),(bt,'excess_2x'),(bt,'turnover'),(bt,'beta')}<=pairs:
            errors.append('missing required metric bindings')
        if not set(c['support']+c['against'])<={x[0] for x in pairs}:errors.append('uncited claims')
        claims.update(evidence_citations=citations,selection=selected,version_lineage=hashes)
    except (KeyError,ValueError,TypeError,OSError) as exc:errors.append('claims/reference:'+str(exc)[:80])
    pr=s['preregistration']
    prereg=bool(pr['preregistered_before_first_eval'] and (root/'preregistered.md').is_file()
                and digest(root/'preregistered.md')==pr['first_notes_sha256'])
    required=['legA','legB','add','interaction'] if s['mechanism'] else ['main','challenge']
    design=prereg and all(k in roles and roles[k] in {x['experiment_id'] for x in citations} for k in required)
    design=design and len({structural_code_fingerprint(codes[roles[k]]) for k in required})==len(required)
    dossier=dict(question=s['question'],preregistration=get(root/'preregistered.md'),notes=docs['notes.md'],
        roles=roles,code=codes,selection=selected,report=report,verdict=claims.get('verdict'),
        metrics={k:dict(code=hashes[k][:16],values=values(r)) for k,r in records.items()})
    save(root/'dossier.json',dossier)
    save(root/'bound.json',claims)
    (root/'rendered.md').write_text(report,encoding='utf8')
    review=read(root/'review.json') if (root/'review.json').exists() else {}
    if review.get('dossier')!=fingerprint(dossier):review={}
    finance=bool(design and review.get('finance') is True)
    semantic=review.get('semantic','pending_blind_review')
    final=not errors and finance and semantic is True and claims.get('verdict') in ('supports','rejects')
    status=('Valid Negative Finding' if claims.get('verdict')=='rejects' else 'Complete Research') if final else (
        'Inconclusive Research' if not errors and finance and semantic is True else
        'Partial Research' if records else 'Execution Failure')
    result=dict(acceptance_status=status,valid_complete=final,engineering=not errors,finance=finance,
        semantic=semantic,design=design,errors=errors,matched=match,report=bool(raw.strip()),
        assets=all(docs.values()),preregistered=prereg,bindings=len(citations),review=review)
    save(root/'acceptance.json',result)
    return result
