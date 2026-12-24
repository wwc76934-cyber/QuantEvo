"""QuantEvo P05-S — Verified Engineering Fixes, 2x2 Factorial Harness RSI & N=12 Unseen Generalization.

Isolated namespace for P05-S:
- Freezes repaired evaluator `E_S-1.0` fixing the 2 P0 infrastructure bugs uncovered in P05-R:
  (1) Control-clause-aware observable preflight (`required_primary_observables_s` / `check_semantics_s`);
  (2) Exact two-pass float64 `rolling_std` in Engine 1 (eliminating pandas one-pass cancellation on flat/halted windows).
- Freezes repaired baseline `Q0-S-frozen-1.0` (engineering fixes NEVER credited to RSI!).
- Evaluates a clean 2x2 factorial Harness RSI suite (`A2: Q0_S`, `A3_A: parsimony_cost`,
  `A3_B: structured_recovery`, `A3_AB: parsimony + recovery`, plus `A1: IndependentMultistart`)
  across N=12 brand-new truly unseen tasks (`FROZEN_EVAL_TASKS_S`).
- Preserves H0, P05-P, P05-Q, and P05-R historical files and SQLite ledgers 100% untouched.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from quantevo.p05i import LAB as PREV_LAB, OUT as PREV_OUT, ROOT

LAB = PREV_LAB.parent / "p05s"
OUT = PREV_OUT.parent / "p05s"
RUNS = LAB / "runs"
DB = LAB / "ledger" / "shared.sqlite3"

PRIOR_K_TO_Q_MICRO = 19_723_756   # Reconciled K..Q cumulative spend (¥19.723756)
P05R_SPEND_MICRO = 2_124_842      # Reconciled P05-R Extended live spend (216 tickets, ¥2.124842)
PRIOR_K_TO_R_MICRO = 21_848_598   # Reconciled K..R cumulative spend (¥21.848598)

EXTENDED_AUTH_TOTAL_CNY = 9.50    # Owner-authorized P05-R/S Extended ceiling
P05S_DEFAULT_CAP_CNY = 6.50       # Strict cap <= remaining ¥7.375158 (total R+S <= ¥8.625 < ¥9.50)

PRIMARY_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
EVALUATOR_VERSION_S = "E_S-1.0"
FROZEN_BASELINE_S = "Q0-S-frozen-1.0"
PARENT_COMMIT_P05R = "de874294a28725c8dd91b8f9b9e827f3710e7b3c"


def canonical_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
