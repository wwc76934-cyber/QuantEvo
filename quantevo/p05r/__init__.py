"""QuantEvo P05-R — Controlled Harness RSI & Generalizable Autonomous Research.

Isolated namespace for P05-R:
- Freezes unified evaluator `E_R` and repaired research baseline `Q0`.
- Preserves H0, P05-P, and P05-Q historical artifacts and ledgers untouched.
- Never auto-inherits P05-Q remaining authorization (`P05Q_AUTHORIZED` is explicitly ignored).
- Strictly separates historical results, offline replays, synthetic diagnostics, and
  explicitly authorized live cloud runs (`NOT_RUN` when unauthorized).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from quantevo.p05i import LAB as PREV_LAB, OUT as PREV_OUT, ROOT

LAB = PREV_LAB.parent / "p05r"
OUT = PREV_OUT.parent / "p05r"
RUNS = LAB / "runs"
DB = LAB / "ledger" / "shared.sqlite3"

PRIOR_K_TO_P_MICRO = 19_093_098   # Reconciled K..P cumulative spend (CNY 19.093098)
P05Q_SPEND_MICRO = 630_658        # Reconciled P05-Q live Plan B spend (82 tickets, CNY 0.630658)
PRIOR_K_TO_Q_MICRO = 19_723_756   # Reconciled K..Q cumulative spend (CNY 19.723756)

PRIMARY_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
DISALLOWED_MODELS = ("DeepSeek-V3.2", "Qwen2")
EVALUATOR_VERSION_R = "E_R-1.0"
FROZEN_BASELINE_ID = "Q0-frozen-1.0"
PARENT_COMMIT_P05Q = "d19bff8452810d9a3d1a11e1851209ea295e5bb7"


def canonical_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
