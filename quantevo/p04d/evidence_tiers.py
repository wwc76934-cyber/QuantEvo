"""Track B (T05): Research Evidence Tiering & Intermediate Trajectory Contamination DAG.

Explicitly separates:
- Cryptographic receipt authenticity (HMAC signature)
- Computational validity (`EXECUTION_VALID`)
- Causality / prefix-leakage verification (`CAUSALITY_CHECKED`)
- Development-period exploratory value (`EXPLORATORY`)
- Invalid / contaminated experiments (`INVALID`)
- Unverified experiments (`UNVERIFIED`)
- Independent confirmatory evidence (`CONFIRMATORY` — requires independent unseen protocol)

Also tracks decision dependencies so an `INVALID` intermediate experiment flags all downstream
decisions that relied on it (preventing P03-style hidden process contamination).
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

EXECUTION_VALID = "EXECUTION_VALID"
CAUSALITY_CHECKED = "CAUSALITY_CHECKED"
EXPLORATORY = "EXPLORATORY"
INVALID = "INVALID"
UNVERIFIED = "UNVERIFIED"
CONFIRMATORY = "CONFIRMATORY"

ALL_TIERS = (EXECUTION_VALID, CAUSALITY_CHECKED, EXPLORATORY, INVALID, UNVERIFIED, CONFIRMATORY)


def classify_experiment_evidence(
    *,
    receipt_hmac_valid: bool,
    execution_ok: bool,
    coverage_valid: bool | None = None,
    prefix_clean: bool | None = None,
    cross_security_clean: bool | None = None,
    oracle_passed: bool | None = None,
    independent_confirmatory_split: bool = False,
) -> dict[str, Any]:
    """Assign explicit research evidence tier without conflating receipt authenticity with validity."""
    reasons: list[str] = []
    if not receipt_hmac_valid:
        reasons.append("receipt_not_authenticated")
    if not execution_ok:
        reasons.append("execution_failed")
        return {"tier": INVALID, "receipt_authentic": receipt_hmac_valid, "reasons": reasons}
    if coverage_valid is False:
        reasons.append("insufficient_coverage")
        return {"tier": INVALID, "receipt_authentic": receipt_hmac_valid, "reasons": reasons}
    if prefix_clean is False:
        reasons.append("prefix_lookahead_leakage_detected")
        return {"tier": INVALID, "receipt_authentic": receipt_hmac_valid, "reasons": reasons}
    if cross_security_clean is False:
        reasons.append("cross_security_contamination_detected")
        return {"tier": INVALID, "receipt_authentic": receipt_hmac_valid, "reasons": reasons}
    if oracle_passed is False:
        reasons.append("closed_form_oracle_mismatch")
        return {"tier": INVALID, "receipt_authentic": receipt_hmac_valid, "reasons": reasons}

    # Receipt authentic & execution succeeded, now classify verification depth
    if prefix_clean is None:
        return {
            "tier": EXECUTION_VALID if receipt_hmac_valid else UNVERIFIED,
            "receipt_authentic": receipt_hmac_valid,
            "reasons": ["causality_probe_not_yet_run"],
        }

    # Prefix causality verified!
    if independent_confirmatory_split and receipt_hmac_valid and cross_security_clean is not False:
        return {"tier": CONFIRMATORY, "receipt_authentic": True, "reasons": ["independent_confirmatory_verified"]}
    if receipt_hmac_valid:
        return {"tier": CAUSALITY_CHECKED, "receipt_authentic": True, "reasons": ["causality_verified_exploratory_only"]}
    return {"tier": EXPLORATORY, "receipt_authentic": False, "reasons": ["exploratory_unauthenticated"]}


def build_evidence_lineage_dag(
    experiments: list[dict],
    *,
    causality_results: dict[str, bool | None] | None = None,
) -> dict[str, Any]:
    """Construct experiment lineage DAG and propagate contamination from INVALID intermediate nodes."""
    caus = causality_results or {}
    nodes: dict[str, dict] = {}
    contaminated_ids: set[str] = set()
    downstream_affected: list[dict] = []

    for exp in experiments:
        eid = str(exp.get("experiment_id") or "")
        sha = str(exp.get("code_sha256") or "")
        stats = exp.get("statistics") or {}
        exec_ok = isinstance(stats.get("days"), int) and stats["days"] > 0
        p_clean = caus.get(sha, caus.get(eid, None))
        has_hmac = bool(exp.get("receipt_hmac_sha256"))
        ev = classify_experiment_evidence(
            receipt_hmac_valid=has_hmac,
            execution_ok=exec_ok,
            prefix_clean=p_clean,
        )
        parent = exp.get("prior_ref") or exp.get("parent_experiment_id")
        parent_contaminated = bool(parent and parent in contaminated_ids)
        if ev["tier"] == INVALID:
            contaminated_ids.add(eid)
        if parent_contaminated:
            contaminated_ids.add(eid)
            downstream_affected.append(
                {
                    "experiment_id": eid,
                    "depends_on": parent,
                    "own_tier": ev["tier"],
                    "warning": "Decision/iteration derived from an INVALID or upstream-contaminated intermediate experiment.",
                }
            )
        nodes[eid] = {
            "experiment_id": eid,
            "parent": parent,
            "code_sha256": sha,
            "tier": ev["tier"],
            "receipt_authentic": ev["receipt_authentic"],
            "upstream_contaminated": parent_contaminated,
            "reasons": ev["reasons"],
        }

    return {
        "total_experiments": len(experiments),
        "tier_counts": {t: sum(1 for n in nodes.values() if n["tier"] == t) for t in ALL_TIERS},
        "invalid_experiments": [eid for eid, n in nodes.items() if n["tier"] == INVALID],
        "downstream_contaminated_decisions": downstream_affected,
        "process_clean": len(contaminated_ids) == 0,
        "nodes": list(nodes.values()),
    }
