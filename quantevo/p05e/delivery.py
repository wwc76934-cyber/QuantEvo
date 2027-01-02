"""Local-only trusted projection after the original Pi egress validator."""
import json
from quantevo.p05b.egress_b import scan_json_for_egress, RECEIPT_PREFIX
from quantevo.p05c.gateway_c5 import enforce_egress_boundary_v31
from quantevo.p05d.evidence import fields
from . import fingerprint


def project(body, key, run, task, seen, issued, *, digest=True):
    if body['model']!='local-replay':
        raise PermissionError('online disabled')
    clean, audit = enforce_egress_boundary_v31(body,receipt_secret_key=key,run_id=run,
                                              task_id=task,seen_nonces=seen)
    evidence = {}
    for original,msg in zip(body['messages'],clean['messages'],strict=True):
        if msg['role']!='tool':
            continue
        text = str(original['content'])
        if RECEIPT_PREFIX not in text:
            continue
        rec = json.loads(msg['content'])
        if rec.get('kind')=='truncated_receipt_withheld':
            continue
        source = fingerprint(rec)
        if source not in issued or not issued[source].startswith(rec['factor_code_sha256']):
            raise ValueError('no local provenance')
        summary = dict(source=source,experiment=rec['experiment_id'],code=issued[source],
                       kind=rec['receipt_kind'],status=rec['status'],
                       metrics=fields(rec,rec) if rec['status']=='ok' else {})
        if digest:
            item = dict(receipt=rec,verified_summary=summary)
            violation = scan_json_for_egress(item,'local_digest',allow_synthetic_ids=False)
            if violation:
                raise ValueError(violation)
            msg['content']=json.dumps(item,separators=(',',':'))
            evidence[msg['tool_call_id']]=summary
    if audit['verified_receipts']!=len(evidence) and digest:
        raise ValueError('unaccounted receipt')
    return clean,evidence
