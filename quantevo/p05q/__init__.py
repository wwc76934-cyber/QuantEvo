"""P05-Q — Bounded AutoResearch & Reliable Research Evaluation.

Isolated namespace for P05-Q:
- Never inherits P05-P authorization or resets P05-P's tripped circuit breaker.
- Strictly separates offline/local deterministic validation (0 CNY) from explicitly
  authorized live paid LLM runs.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from quantevo.p05i import LAB as PREV_LAB, OUT as PREV_OUT, PANEL, ROOT, digest, fingerprint, read, save

LAB = PREV_LAB.parent / "p05q"
OUT = PREV_OUT.parent / "p05q"
RUNS = LAB / "runs"
SLICES = LAB / "slices"
DB = LAB / "ledger" / "shared.sqlite3"

PRIOR_K_TO_P_MICRO = 19_093_098  # Frozen reconciled K..P cumulative client spend (CNY 19.093098)
PRIMARY_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
DISALLOWED_MODELS = ("DeepSeek-V3.2", "Qwen2")


def canonical_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
