"""QuantEvo P05-T — Autonomous Harness Evolution & Cross-Generation RSI.

Strict baseline & budget isolation:
- Parent branch: `codex/p05s-factorial-rsi-generalization` (`e3e98df7ac01e2a5477beba4a07e6f64c4a1f15f`)
- Frozen production baseline `H0` (`0cf4bf78...`), `Q0` (`Q0-frozen-1.0`), and all P05-P/Q/R/S artifacts remain immutable.
- Provisional shadow development parent: `R1_shadow_S` (`A3A_ParsimonyCost` / `S1-cand-A-parsimony-cost`),
  subject to independent re-audit in `quantevo.p05t.audit_p05s`.
- Isolated billing ledger: `.lab/p05t/ledger/shared.sqlite3`; NEVER inherits remaining P05-R/S authorization!
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

from quantevo.p05q import LAB as _P05Q_LAB

ROOT = Path(__file__).resolve().parents[2]
LAB_ROOT = _P05Q_LAB.parent
LAB = LAB_ROOT / "p05t"
DB = LAB / "ledger" / "shared.sqlite3"
OUT = ROOT / "experiments" / "p05t"

EVALUATOR_VERSION_T = "E_T-1.0"
FROZEN_BASELINE_Q0 = "Q0-frozen-1.0"
PROVISIONAL_PARENT_R1 = "R1_shadow_S"
PRIMARY_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"

# Confirmed cumulative micro-CNY through P05-S (`21,848,598 K..R + 4,054,264 P05-S = 25,902,862`)
PRIOR_K_TO_S_MICRO = 25_902_862

# Planned budget tiers (NOT automatic spend authorization — explicit `P05T_AUTHORIZED` required!)
BUDGET_TIERS_CNY: dict[str, float] = {
    "core": 5.00,
    "standard": 10.00,
    "extended": 20.00,
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
