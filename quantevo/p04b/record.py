"""Append scoped observations after paid sessions. Do not contaminate the proposal inputs."""
from . import OUT,read,save
from .experience import append


def record():
    tentative='preliminary_observation'
    items=[
      ('E01','environment','independent','R2 Pi tool observations included visible identifiers and market data examples.',
       'R3 output minimization limits debugging. Verify with trusted aggregate channels.','egress.json'),
      ('E02','evaluator','independent','VOL10 prefix control compared 597 and 729 columns without reindexing.',
       'Aligned independent replay preserves the original error and restores the M1 check.','drills/drill-M1.json'),
      ('E03','diagnostic evidence','independent','Receipt-free D0 lost stop status. D1 exposes the limit but reading it is optional.',
       'Deterministic verification still required.','d2-replay.json'),
      ('E04','model capability','M0','On 63f12468 M0 inferred absent input despite a valid factor.',
       'M0 identified the cap on e8330229. No model-wide veto.','roles/63f12468-M0.json'),
      ('E05','implementation and reachability','M1','The delivery skill write was refused by path policy, then an uncommitted final action.',
       'Never loaded by Pi. No effect measured.','feedback/repair-M1.json'),
      ('E06','implementation and reachability','M0','Twice described a skill without applying a patch.',
       'No effect measured.','feedback/repair-M0.json'),
      ('E07','late delivery','M0','R3 liquidity agent hit cap before final claims.',
       'R3 fixed task delivered but counts differed. More requests untested for M0.','comparison.json'),
      ('E08','sample size','M1','14 and 24 both complete liquidity analyses but share one historical panel.',
       'Small development sample lacks independent market replication.','comparison.json'),
      ('E09','model capability','M1','Flagged legal rolling statistics as leakage.',
       'Correctly repaired a volatility implementation on a separate part of this drill.','roles/drill-M1.json'),
      ('E10','cross-model transfer','unresolved','No matched candidate interaction estimate.',
       'Transfer failure untested. Do not relabel a missing cell as a failure.','admission.json'),
      ('E11','mechanism efficacy','unresolved','Delivery governance did not produce an eligible implementation.',
       'No evidence of inefficacy from an empty diff.','selection.json'),
      ('E12','reporting','M0 and M1','Repeated calls with identical outputs counted as one by both agents.',
       'Separate executions, unique signals and adaptive choices.','replication-plan.json')]
    for key,kind,model,claim,limit,path in items:
        append(key,kind,model,claim,limit,path,tentative if key in ('E04','E07','E08','E09','E10','E11','E12') else 'verified_experience')
    a=read(OUT/'admission.json')
    append('E13','screen decision','M1',a['admission_status'],a['reason'],'admission.json',tentative)
    groups={}
    for x in read(OUT/'comparison.json')['rows']:
        key=('excluded_infrastructure' if x['status'].startswith('infra') else
             'review_process' if not x['valid_complete'] else
             'valid_negative' if x['states']['negative']=='PASS' else 'valid_exploratory')
        groups.setdefault(key,[]).append(x['run_id'])
    save(OUT/'experience/readiness.json',dict(training_allowed=False,axes=groups,
         paired_evidence=['roles/63f12468-M0.json vs d2-replay.json','drills/drill-M1.json vs roles/drill-M1.json',
                          'feedback/propose-M1.json vs feedback/repair-M1.json','comparison.json: 14 vs 24'],
         gaps=['provider rights','market data lineage and training rights','independent test custody','semantic review','panel diversity']))


if __name__=='__main__':
    record()
