"""Additional live-side evidence. Never rewrite V2 or re-sign historical outputs."""
from pathlib import Path
import numpy as np
import pandas as pd
from . import fingerprint,digest
from .evidence import fields,verify
from quantevo.p04c.receipts import verify_receipt,sign_receipt_payload


def economic_key(matrix):
    # Invariant to increasing transformations on identical dated universes.
    ranks=matrix.rank(axis=1,method='average',na_option='keep')
    return fingerprint([list(map(str,matrix.index)),list(map(str,matrix.columns)),
                        ranks.fillna(-1).to_numpy().tolist()])


def witness(code,receipt,key,run,task,citations=()):
    ok,why=verify_receipt(receipt,key,expected_run_id=run,expected_task_id=task)
    full=digest(Path(code))
    short=receipt.get('factor_code_sha256')
    if not ok or receipt.get('status')!='ok' or short not in (full,full[:16]):
        return dict(verified=False,reason=why if not ok else 'status_or_hash')
    event=dict(receipt,factor_code_sha256=full)
    # Only the in-process service and the exact file just independently evaluated are eligible.
    return sign_receipt_payload(dict(version='P05D-v3.1',verified=True,source=fingerprint(receipt),
          code=full,metrics=fields(event),grades=[verify(c,event,expected_code=full,authenticated=True)
          if isinstance(c,dict) else 'malformed' for c in citations],prior_hypothesis=None,memory_use=None),key)
