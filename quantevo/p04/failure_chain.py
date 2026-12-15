"""Quantitative Research Failure Chain Schema & Validation (Track B / T06).

Strictly distinguishes:
- observed_failure
- earliest_locatable_event
- root_cause_hypothesis (may be `unattributable`, `multi_causal`, or `insufficient_evidence`)
- remediable_lever (whether suitable for Harness improvement vs infra/env fix vs model limit)
"""
from __future__ import annotations

FAILURE_LAYERS = (
    "data",
    "implementation",
    "experiment",
    "statistics",
    "interpretation",
    "research_decision",
    "delivery_governance",
    "environment_eval",
    "unattributable",
)

CONFIDENCE_LEVELS = ("high", "medium", "low", "insufficient_evidence")


def validate_diagnosis_record(rec: dict) -> list[str]:
    """Validate that an automated or hybrid diagnosis output meets P04 T05/T06 schema rules."""
    errs: list[str] = []
    required = [
        "failure_id",
        "task_id",
        "run_id",
        "observed_failure",
        "earliest_locatable_event",
        "failure_layers",
        "root_cause_hypothesis",
        "supporting_evidence",
        "counter_evidence",
        "alternative_explanations",
        "verifiable_condition",
        "confidence",
        "harness_improvable",
    ]
    for k in required:
        if k not in rec:
            errs.append(f"missing:{k}")
    layers = rec.get("failure_layers")
    if not isinstance(layers, list) or not layers:
        errs.append("failure_layers_must_be_nonempty_list")
    else:
        bad = [x for x in layers if x not in FAILURE_LAYERS]
        if bad:
            errs.append(f"invalid_layers:{bad}")
    if rec.get("confidence") not in CONFIDENCE_LEVELS:
        errs.append(f"invalid_confidence:{rec.get('confidence')}")
    if not isinstance(rec.get("harness_improvable"), bool):
        errs.append("harness_improvable_must_be_bool")
    if not isinstance(rec.get("supporting_evidence"), list):
        errs.append("supporting_evidence_must_be_list")
    if not isinstance(rec.get("alternative_explanations"), list):
        errs.append("alternative_explanations_must_be_list")
    return errs
