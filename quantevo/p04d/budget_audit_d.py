"""Track B (T06.2): Empirical Safety Audit of BookV3 Per-Request Reservation Estimator.

Audits all 240 P04-c settled tickets in `.lab/p04c/ledger/p04c.db` to quantify the actual
margin of `cl100k_base * 1.40` and explicitly documents that it is an empirical safety estimate
(NOT a mathematical upper bound), along with overrun accounting & termination rules.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

import numpy as np

from quantevo.p04 import LAB_ROOT, save

from . import OUT


def audit_book_v3_empirical_margin() -> dict:
    db = LAB_ROOT / "p04c" / "ledger" / "p04c.db"
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("SELECT * FROM calls WHERE state = 'settled'").fetchall()]
    con.close()

    by_model: dict[str, list[float]] = {}
    all_ratios: list[float] = []
    overruns = 0
    for r in rows:
        upper = int(r["reserved_input_upper"] or 0) + int(r["reserved_output_upper"] or 0)
        act = int(r["tokens"] or 0)
        if upper > 0:
            ratio = act / upper
            all_ratios.append(ratio)
            by_model.setdefault(r["model"], []).append(ratio)
            if act > upper:
                overruns += 1

    def _stats(arr: list[float]) -> dict:
        if not arr:
            return {"n": 0}
        a = np.asarray(arr, dtype=float)
        return {
            "n": int(len(a)),
            "median_actual_to_reserved": round(float(np.median(a)), 4),
            "p95_actual_to_reserved": round(float(np.quantile(a, 0.95)), 4),
            "max_actual_to_reserved": round(float(np.max(a)), 4),
        }

    out = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stage": "P04d",
        "source_ledger": str(db),
        "settled_tickets_audited": len(rows),
        "observed_overruns": overruns,
        "overall_margin": _stats(all_ratios),
        "by_model_margin": {m: _stats(v) for m, v in sorted(by_model.items())},
        "estimator_epistemic_classification": "empirical_safety_estimate_NOT_mathematical_upper_bound",
        "reasoning_token_contract": (
            "SiliconFlow bills reasoning tokens at the output-token rate and does not guarantee "
            "a strict hard cap below `thinking_budget` on all endpoints; BookV3 therefore reserves "
            "`visible_output_cap + reasoning_upper_cap` explicitly."
        ),
        "overrun_policy": (
            "If actual provider usage ever exceeds the reserved micro-CNY for a settled ticket, "
            "BookV3 records the full actual cost (never caps ledger accounting at reserved), "
            "triggers a hard run/stage budget breach flag if remaining balance < 0, and halts further dispatch."
        ),
        "historical_uncertain_charges_policy": (
            "Historical uncertain conservative reservations (P04-b 10.239591 CNY, P04-c 0.312152 CNY) "
            "remain conservatively booked and are NEVER released without verified provider billing statements."
        ),
    }
    save(OUT / "book_v3_empirical_audit.json", out)
    return out


if __name__ == "__main__":
    print(json.dumps(audit_book_v3_empirical_margin(), indent=2, ensure_ascii=False))
