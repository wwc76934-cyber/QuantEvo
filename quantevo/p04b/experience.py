"""Retain scope and contrary evidence. Never veto an entire family after a screen."""
from quantevo.p04.experience_ledger import QuantExperienceLedger
from . import OUT,read


def append(key,kind,model,claim,limit,path,tier='verified_experience'):
    ledger=QuantExperienceLedger(OUT/'experience')
    if key in {e['entry_id'] for e in ledger.load_entries()}:
        return
    if not (OUT/path).exists():
        raise FileNotFoundError(path)
    ledger.append(dict(entry_id=key,round_id='P04b',candidate_id=key,model_scope=model,
        failure_case=kind,diagnosis_summary=claim,decision='retain_H0',counter_evidence=limit,
        evidence_file=path,provenance_tier=tier,mechanism_disproven=False))


if __name__=='__main__':
    g=read(OUT/'historical-gates.json')
    if g['C01']['passed'] or g['C02']['premise']!='Refuted':
        raise ValueError('historical evidence changed')
    append('C01','implementation','model-independent','Specific AST helper rejects legal rolling and cross-sectional transforms.',
        'Counterexamples refute this implementation only. Leak detection remains useful.','historical-gates.json')
    append('C02','false premise','model-independent','Specific CSV check failed with a valid mounted panel. P04s first projection lacked a stop receipt.',
        'The parquet contract is confirmed. Availability checks in general remain open.','historical-gates.json')
    append('P04-limits','resource limit','DeepSeek-V3.2','Meter confirmed seven stops at cap in P04. Four runs lacked complete delivery.',
        'Correct deliveries under the same cap exist. No causal claim about adding requests.','historical.json','preliminary_observation')
