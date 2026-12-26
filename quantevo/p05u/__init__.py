"""QuantEvo P05-U — Behaviorally Verified Harness Evolution & Cross-Generation RSI.

Builds directly on frozen P05-T (`d7f6fdbca92a351a82beaa53c2ad5d3a0145a787`), preserving ALL
historical baselines (`H0`, `Q0`, `R1_shadow_S`, historical single-parent candidates `B3`/`B4`)
and ledgers (`p05p/q/r/s/t`) strictly immutable while solving the core behavioral-causality gaps:
1. Unified typed policy state contract shared by Evolution Agent, Verifier, DSL Engine & Executor.
2. Full wiring of valuable Level 2 knobs and Level 3 hook actions/params + pruning of inert knobs.
3. 5-Stage Candidate Behavioral Verifier with 12-scenario deterministic replay & parent-child diff.
4. Behavioral telemetry & non-trigger root-cause feedback to the Outer Loop.
5. Architecture-fair continuous evaluator `E_U-1.0`, independent refusal/repair/feasibility checks,
   and fail-closed 6-gate promotion with mandatory Dev/Val gate, Holm-Bonferroni gating & own-parent B5.
6. High-discrimination 24-Dev / 12-Val / 16-Frozen stratified task pools & multi-repeat protocol.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments" / "p05u"
DOCS_OUT = ROOT / "docs" / "p05u"
DB = ROOT.parent / "QuantEvo" / ".lab" / "p05u" / "ledger" / "shared.sqlite3"

EVALUATOR_VERSION_U = "E_U-1.1"
PRIMARY_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
P05T_BASE_COMMIT = "d7f6fdbca92a351a82beaa53c2ad5d3a0145a787"

# Historical K..T spend (prior K..S 25,902,862 + P05-T real upper bound 8,617,322 = 34,520,184 micro-CNY;
# confirmed settled K..T = 25,902,862 + 7,667,942 = 33,570,804 micro-CNY).
PRIOR_K_TO_T_CONFIRMED_MICRO = 34_520_184
PRIOR_K_TO_T_SETTLED_MICRO = 33_570_804

# Three planned budget tiers (NOT active authorization until explicitly granted by project owner!)
BUDGET_TIERS_U_CNY: dict[str, dict[str, float]] = {
    "plan_a": {"target_min": 5.0, "target_max": 8.0, "hard_cap": 8.0},
    "plan_b": {"target_min": 10.0, "target_max": 15.0, "hard_cap": 15.0},
    "plan_c": {"target_min": 20.0, "target_max": 30.0, "hard_cap": 30.0},
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
