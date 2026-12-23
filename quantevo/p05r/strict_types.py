"""P05-R Strict Numeric & Boolean Type Validation and AST Complexity Telemetry.

Fixes P05-Q critical defects:
1. Eliminates `value or -1.0` truthiness traps where legitimate `0.0` was treated as missing (`-1.0`).
2. Eliminates `bool("false") == True` coercion bugs on LLM JSON fields (`pass_finance`,
   `pass_semantics`, `stop`).
3. Provides deterministic AST structural complexity telemetry (depth, operator count,
   conditional branches, free numeric parameters, nested rolling depth) for Task 2 & Task 5.
"""
from __future__ import annotations

import ast
import math
from typing import Any

from quantevo.p05q.grammar import (
    ELEMENTWISE_BINARY,
    ELEMENTWISE_TERNARY,
    ELEMENTWISE_UNARY,
    LAG_OPS,
    OUTER_CROSS_OPS,
    ROLLING_BINARY,
    ROLLING_UNARY,
)


def is_valid_finite_number(val: Any) -> bool:
    """Return True ONLY for real finite int/float (explicitly rejects bool, None, NaN, ±inf)."""
    if isinstance(val, bool):
        return False
    if not isinstance(val, (int, float)):
        return False
    return math.isfinite(float(val))


def safe_finite_float(val: Any, default: float) -> float:
    """Safely convert finite numeric value to float, strictly preserving 0.0.

    Explicitly distinguishes:
    - `0` / `0.0` -> returns `0.0` (NEVER falls back to `default`!)
    - `None`, `bool`, `NaN`, `+inf`, `-inf`, non-numeric -> returns `default`.
    """
    if is_valid_finite_number(val):
        return float(val)
    return float(default)


def classify_numeric_value(val: Any) -> str:
    """Explicitly classify a scalar for auditability (`zero | finite_nonzero | none | nan | inf | invalid_type`)."""
    if val is None:
        return "none"
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return "invalid_type"
    f = float(val)
    if math.isnan(f):
        return "nan"
    if math.isinf(f):
        return "inf"
    if f == 0.0:
        return "zero"
    return "finite_nonzero"


def parse_strict_bool(val: Any, field_name: str) -> bool:
    """Accept ONLY genuine Python/JSON boolean (`True` or `False`).

    Explicitly rejects `"false"`, `"true"`, `"0"`, `0`, `1`, `None`, lists, dicts
    so malformed LLM outputs NEVER silently coerce `bool("false") -> True`!
    """
    if type(val) is not bool:
        raise TypeError(
            f"Field '{field_name}' requires strict JSON boolean (true/false); got {type(val).__name__} ({val!r})."
        )
    return val


def validate_reviewer_payload(obj: Any) -> dict[str, Any]:
    """Strictly validate independent LLM reviewer JSON output (no silent coercion)."""
    if not isinstance(obj, dict):
        raise TypeError(f"Reviewer payload must be a JSON object; got {type(obj).__name__}.")
    for req in ("pass_finance", "pass_semantics"):
        if req not in obj:
            raise ValueError(f"Reviewer payload missing required boolean field '{req}'.")
    pf = parse_strict_bool(obj["pass_finance"], "pass_finance")
    ps = parse_strict_bool(obj["pass_semantics"], "pass_semantics")
    issues = obj.get("issues")
    if not isinstance(issues, list) or not all(isinstance(x, str) for x in issues):
        raise TypeError("Reviewer field 'issues' must be a list of strings.")
    summary = obj.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise TypeError("Reviewer field 'summary' must be a non-empty string.")
    return {
        "pass_finance": pf,
        "pass_semantics": ps,
        "passed": pf and ps,
        "issues": issues,
        "summary": summary.strip()[:600],
    }


def validate_proposal_payload(obj: Any) -> dict[str, Any]:
    """Strictly validate AutoResearch proposal JSON (strict bool for `stop`, strict strings for formulas)."""
    if not isinstance(obj, dict):
        raise TypeError(f"Proposal payload must be a JSON object; got {type(obj).__name__}.")
    stop_val = parse_strict_bool(obj["stop"], "stop") if "stop" in obj else False
    stop_reason = obj.get("stop_reason", "")
    if stop_reason is None:
        stop_reason = ""
    if not isinstance(stop_reason, str):
        raise TypeError("Field 'stop_reason' must be a string.")
    if stop_val:
        if len(stop_reason.strip()) < 6:
            raise ValueError("Early stop requires a non-empty 'stop_reason' (>= 6 chars).")
        return {
            "stop": True,
            "stop_reason": stop_reason.strip(),
            "parent_id": obj.get("parent_id"),
            "action_kind": "stop",
        }

    for req in ("hypothesis", "formula_main", "formula_challenge"):
        if not isinstance(obj.get(req), str) or not obj[req].strip():
            raise ValueError(f"Proposal missing non-empty string field '{req}'.")

    purpose = obj.get("countertest_purpose", "competition")
    expected_sign = obj.get("countertest_expected", "positive")
    if not isinstance(purpose, str) or not isinstance(expected_sign, str):
        raise TypeError("countertest_purpose and countertest_expected must be strings.")

    return {
        "stop": False,
        "stop_reason": "",
        "parent_id": obj.get("parent_id") if isinstance(obj.get("parent_id"), str) and obj.get("parent_id").strip() else None,
        "action_kind": str(obj.get("action_kind") or "mechanism_refinement").strip(),
        "evidence_trigger": str(obj.get("evidence_trigger") or "").strip(),
        "diff_from_parent": str(obj.get("diff_from_parent") or "").strip(),
        "hypothesis": obj["hypothesis"].strip(),
        "method": str(obj.get("method") or "").strip(),
        "formula_main": obj["formula_main"].strip(),
        "formula_challenge": obj["formula_challenge"].strip(),
        "countertest_purpose": purpose.strip(),
        "countertest_expected": expected_sign.strip(),
        "complexity_justification": str(obj.get("complexity_justification") or "").strip(),
        "reflection": obj.get("reflection") if isinstance(obj.get("reflection"), dict) else None,
    }


def extract_ast_complexity(expr: str) -> dict[str, Any]:
    """Compute objective structural complexity metrics for an expression (Task 5 Direction 2)."""
    if not isinstance(expr, str) or not expr.strip():
        return {
            "valid_syntax": False,
            "ast_depth": 0,
            "ast_nodes": 0,
            "operator_count": 0,
            "conditional_branches": 0,
            "free_numeric_params": 0,
            "nested_rolling_depth": 0,
            "redundant_zero_mult": False,
            "cross_section_ops": 0,
        }
    try:
        tree = ast.parse(expr.strip(), mode="eval").body
    except SyntaxError:
        return {
            "valid_syntax": False,
            "ast_depth": 0,
            "ast_nodes": 0,
            "operator_count": 0,
            "conditional_branches": 0,
            "free_numeric_params": 0,
            "nested_rolling_depth": 0,
            "redundant_zero_mult": False,
            "cross_section_ops": 0,
        }

    all_rolling = ROLLING_UNARY | LAG_OPS | ROLLING_BINARY
    all_fn_ops = ELEMENTWISE_UNARY | ELEMENTWISE_BINARY | ELEMENTWISE_TERNARY | all_rolling | OUTER_CROSS_OPS

    counts = {
        "ast_nodes": 0,
        "operator_count": 0,
        "conditional_branches": 0,
        "free_numeric_params": 0,
        "cross_section_ops": 0,
        "redundant_zero_mult": False,
    }

    def _walk(node: ast.AST, roll_depth: int) -> tuple[int, int]:
        """Return (max_ast_depth, max_rolling_depth)."""
        counts["ast_nodes"] += 1
        cur_roll = roll_depth

        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            # Track free parameters (excluding trivial 0 / 1 identities in return shifts like - 1)
            if node.value not in (0, 1, -1):
                counts["free_numeric_params"] += 1
            return 1, cur_roll

        if isinstance(node, ast.BinOp):
            counts["operator_count"] += 1
            # Detect degenerate `* 0` redundant subexpressions (observed in P05-Q Theme 1 node-01!)
            if isinstance(node.op, ast.Mult):
                for side in (node.left, node.right):
                    if isinstance(side, ast.Constant) and side.value == 0:
                        counts["redundant_zero_mult"] = True
            d1, r1 = _walk(node.left, cur_roll)
            d2, r2 = _walk(node.right, cur_roll)
            return 1 + max(d1, d2), max(r1, r2)

        if isinstance(node, ast.UnaryOp):
            counts["operator_count"] += 1
            d, r = _walk(node.operand, cur_roll)
            return 1 + d, r

        if isinstance(node, ast.Compare):
            counts["operator_count"] += 1
            depths = []
            rolls = []
            d0, r0 = _walk(node.left, cur_roll)
            depths.append(d0)
            rolls.append(r0)
            for comp in node.comparators:
                dc, rc = _walk(comp, cur_roll)
                depths.append(dc)
                rolls.append(rc)
            return 1 + max(depths), max(rolls)

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            if fn in all_fn_ops:
                counts["operator_count"] += 1
            if fn == "where":
                counts["conditional_branches"] += 1
            if fn in OUTER_CROSS_OPS:
                counts["cross_section_ops"] += 1
            next_roll = cur_roll + 1 if fn in all_rolling else cur_roll
            max_d = 0
            max_r = next_roll
            for a in node.args:
                da, ra = _walk(a, next_roll)
                max_d = max(max_d, da)
                max_r = max(max_r, ra)
            return 1 + max_d, max_r

        child_depths = [0]
        child_rolls = [cur_roll]
        for ch in ast.iter_child_nodes(node):
            dc, rc = _walk(ch, cur_roll)
            child_depths.append(dc)
            child_rolls.append(rc)
        return 1 + max(child_depths), max(child_rolls)

    max_depth, max_roll = _walk(tree, 0)
    return {
        "valid_syntax": True,
        "ast_depth": max_depth,
        "ast_nodes": counts["ast_nodes"],
        "operator_count": counts["operator_count"],
        "conditional_branches": counts["conditional_branches"],
        "free_numeric_params": counts["free_numeric_params"],
        "nested_rolling_depth": max_roll,
        "redundant_zero_mult": counts["redundant_zero_mult"],
        "cross_section_ops": counts["cross_section_ops"],
    }
