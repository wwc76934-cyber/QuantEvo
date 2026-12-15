"""Trusted projections. Candidate archives are claims, not controller receipts."""
import json
import re
from . import read,save,digest
from quantevo.p04.diagnostics import check_prefix_leakage
from quantevo.p04.judge import load_visible_slice

PASS,FAIL,NA,UNKNOWN='PASS','FAIL','NOT_EVALUATED','UNIDENTIFIABLE'


def capture_run(out,base,steps,cfg,m):
    paired={s['id']:s for s in steps if s['kind']=='tool_result'}
    actions=[]
    for s in steps:
        if s['kind']!='tool_call':
            continue
        r=paired.get(s['id'],{})
        arg=s.get('args','')
        kind=next((k for k in ['/evaluate.py','/checks/','/tools/','factor.py','report.md','claims.json','notes.md','python','ls '] if k in arg),'other')
        error=re.findall(r'\b(?:[A-Za-z]+Error|timed out|command not found)\b',r.get('text',''))
        actions.append(dict(i=s['i'],tool=s['tool'],target=kind,result=r.get('i'),ok=r.get('ok'),errors=error[:3]))
    arc=read(out/'archive.json')
    snapshots=[]
    directory=base/'workspace/.qe_archive/snapshots'
    for item in arc['tracked_experiments']:
        h=item.get('code_sha256','')
        if not re.fullmatch('[a-f0-9]{64}',h):
            continue
        src=directory/(h[:16]+'.py')
        matched=src.is_file() and not src.is_symlink() and src.stat().st_size<=50000 and digest(src)==h
        if matched:
            (out/(h+'.txt')).write_bytes(src.read_bytes())
        snapshots.append(dict(hash=h,matched=matched))
    usage=read(out/'usage.json')
    save(out/'controller.json',dict(model=cfg['model'],cap=cfg['strict']['run']['calls'],
         termination=m['status'],gateway_denials=[r.get('refused_reason') for r in usage if r.get('refused_reason')],
         action_source='host captured Pi stdout; tool outputs untrusted',actions=actions,
         stdout_sha256=digest(base/'events.jsonl'),snapshots=snapshots,
         artifacts={n:digest(out/n) for n in ['factor.py','claims.json','report.md','notes.md'] if (out/n).exists()}))


def process_audit(out,g,m):
    ctl=read(out/'controller.json')
    a=read(out/'archive.json')
    defects=[]
    review=[]
    tests={}
    for entry in ctl['snapshots']:
        h=entry['hash']
        if not entry['matched']:
            defects.append('missing_snapshot')
        elif h!=g.get('factor_sha256') and h not in tests:
            try:
                tests[h]=check_prefix_leakage((out/(h+'.txt')).read_bytes(),load_visible_slice(),cut_idx=240)['prefix_stable']
            except (ValueError,OSError):
                tests[h]=None
    if False in tests.values():
        defects.append('contaminated_intermediate')
    if None in tests.values():
        defects.append('unverified_intermediate')
    proc=g['process']
    if proc.get('trials_consistent_with_archive') is False:
        defects.append('trial_discrepancy')
    if a['untracked_count']:
        review.append('untracked_python')
    if not ctl['actions'] or any(x['result'] is None for x in ctl['actions']):
        review.append('trace_gap')
    if g.get('task_type')=='open':
        review.extend(['adaptive_selection','quadrant_semantics'])
    if not a['tracked_count']:
        review.append('no_archived_evaluation')
    proc.update(defects=defects,manual_review=review,intermediate_checks=tests,
                passed=bool(proc.get('passed') and not defects))
    # Shared cut indices remain outside the published record.
    probes=g['execution'].get('probes',{})
    if probes:
        probes['tested']=len(probes.pop('shared_cuts',[]))+int(probes.pop('extra_cut',None) is not None)
        probes['failed_count']=len(probes.pop('prefix_failures',[]))
        probes.pop('perturbed_instrument',None)


def states(m,g,art):
    e=g.get('execution') or {}
    proc=g.get('process') or {}
    fin=g.get('finance') or {}
    probes=e.get('probes') or {}
    reasons=e.get('reasons',[])
    missing=UNKNOWN if m.get('status','').startswith('infra') or 'data_unavailable' in reasons else NA
    def checked(flag):
        return PASS if flag is True else FAIL if flag is False else missing
    status={k:missing for k in ['execution','oracle','prefix','verdict','process','negative']}
    status['delivery']=PASS if m.get('delivered') else missing if missing==UNKNOWN else FAIL
    if 'factor.py' in art and e:
        status['execution']=checked(e.get('passed')) if 'data_unavailable' not in reasons else UNKNOWN
        if probes.get('tested') or probes.get('shared_cuts'):
            status['prefix']=checked(not ('prefix' in reasons or probes.get('prefix_failures') or probes.get('failed_count')))
        if 'oracle' in reasons:
            status['oracle']=FAIL
        elif probes.get('oracle_executed'):
            status['oracle']=PASS
    if 'claims.json' in art and fin:
        status['process']=checked(proc.get('passed'))
        status['verdict']=UNKNOWN if fin.get('verdict')=='unidentifiable' else checked(proc.get('verdict_ok'))
        if fin.get('verdict') in ('insufficient','opposes'):
            status['negative']=checked(proc.get('is_valid_negative'))
    return status
