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
    authenticate=None,
    claim_checks=None,
    confirmations=None,
) -> dict[str, Any]:
    """Only the controller supplies the verifier and probe maps. Missing ancestry is unknown."""
    caus = causality_results or {}
    nodes = {}
    for exp in experiments:
        eid = exp.get("experiment_id")
        if not isinstance(eid,str) or not eid or eid in nodes:
            raise ValueError("missing/duplicate experiment id")
        sha = exp.get("code_sha256")
        days = (exp.get("statistics") or {}).get("days")
        ran = type(days) is int and days > 0
        probe = caus.get(eid,caus.get(sha))
        auth = authenticate is not None and authenticate(exp) is True
        claim = (claim_checks or {}).get(eid)
        confirmed = (confirmations or {}).get(eid)
        ev = classify_experiment_evidence(receipt_hmac_valid=auth,execution_ok=ran,
            prefix_clean=probe, independent_confirmatory_split=confirmed is True and claim is True)
        parents = exp.get("dependencies")
        if parents is None:
            parents = [exp[k] for k in ("parent_experiment_id","prior_ref") if exp.get(k)]
        if not isinstance(parents,list) or any(not isinstance(x,str) for x in parents):
            raise ValueError("dependency format")
        declared = any(k in exp for k in ("dependencies","parent_experiment_id","prior_ref"))
        nodes[eid] = dict(**ev,experiment_id=eid,code_sha256=sha,parents=parents,
            execution=ran if auth else None, temporal=probe,claim=claim,confirmation=confirmed,
            complete=declared and exp.get("dependencies_complete") is True)
    done, affected = {}, []
    def visit(eid,path):
        if eid in done:
            return done[eid]
        if eid in path or eid not in nodes:
            return None
        n = nodes[eid]
        upstream = [visit(p,path|{eid}) for p in n["parents"]]
        n["upstream_contaminated"] = False in upstream
        if False in upstream:
            affected.append({"experiment_id":eid,"depends_on":n["parents"]})
        state = None
        if n["tier"]==INVALID or False in upstream:
            state = False
        elif n["complete"] and n["receipt_authentic"] and n["temporal"] is True and all(upstream):
            state = True
        done[eid] = state
        n["usable_for_decision"] = state is True and n["claim"] is True
        return state
    states = [visit(k,set()) for k in nodes]
    return dict(total_experiments=len(nodes),nodes=list(nodes.values()),
        tier_counts={t:sum(n["tier"]==t for n in nodes.values()) for t in ALL_TIERS},
        invalid_experiments=[k for k,v in nodes.items() if v["tier"]==INVALID],
        downstream_contaminated_decisions=affected,
        process_clean=False if False in states else (True if states and all(states) else None))
