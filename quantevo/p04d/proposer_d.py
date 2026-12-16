"""Track C (T10): Proposer Completion-Action Consistency Protocol.

Fixes the P04-c GLM-5.3 failure mode (claiming edits in `final` JSON without calling
`write_file`/`edit_file` or `run_public_tests`), while preserving legitimate non-code
outcomes so models are never pressured into making useless edits.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from quantevo.p04.proposer import pack_harness_dir

LEGITIMATE_NON_CODE_OUTCOMES = {
    "no_change_needed",
    "insufficient_evidence_declined",
    "hypothesis_only",
    "needs_verification",
    "budget_exhausted_incomplete",
    "declined",
}


def _normalized_content_digest(files_dir: Path) -> dict[str, str]:
    """Hash each file after normalizing CRLF -> LF and stripping trailing blank lines to reject whitespace-only noise."""
    out: dict[str, str] = {}
    for fp in sorted(files_dir.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(files_dir).as_posix()
        txt = fp.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").rstrip("\n")
        out[rel] = hashlib.sha256(txt.encode("utf-8")).hexdigest()
    return out


def verify_proposer_completion_consistency(
    *,
    outcome: str,
    starting_files_dir: Path | None,
    final_files_dir: Path | None,
    tool_invocation_log: list[dict[str, Any]],
    final_candidate_hash: str | None = None,
    public_test_runs: list[dict[str, Any]] | None = None,
    require_public_tests: bool = True,
) -> dict[str, Any]:
    """Deterministically verify that a Proposer's completion claim matches actual tool actions."""
    if outcome in LEGITIMATE_NON_CODE_OUTCOMES:
        return {
            "consistent": True,
            "outcome": outcome,
            "kind": "legitimate_non_code_outcome",
            "violations": [],
        }

    if outcome != "proposed":
        return {
            "consistent": False,
            "outcome": outcome,
            "kind": "unknown_outcome",
            "violations": [f"unrecognized_outcome:{outcome}"],
        }

    violations: list[str] = []

    # 1. Must have at least one real write/edit tool call recorded in trusted host log
    edit_tools = [t for t in tool_invocation_log if t.get("tool") in ("write_file", "edit_file") and t.get("ok", True)]
    if not edit_tools:
        violations.append("no_write_or_edit_tool_invoked")

    # 2. Must have real non-whitespace content diff against starting bundle
    semantic_diff_files: list[str] = []
    if starting_files_dir and final_files_dir and starting_files_dir.is_dir() and final_files_dir.is_dir():
        d0 = _normalized_content_digest(starting_files_dir)
        d1 = _normalized_content_digest(final_files_dir)
        all_keys = sorted(set(d0) | set(d1))
        for k in all_keys:
            if d0.get(k) != d1.get(k):
                semantic_diff_files.append(k)
        if not semantic_diff_files:
            violations.append("no_semantic_content_diff_vs_starting_bundle")

    # 3. Verify live final bundle hash matches claim
    live_hash = None
    if final_files_dir and final_files_dir.is_dir():
        _, live_hash = pack_harness_dir(final_files_dir)
        if final_candidate_hash and live_hash != final_candidate_hash:
            violations.append(f"final_hash_mismatch:{live_hash[:12]}!={final_candidate_hash[:12]}")

    # 4. If public tests are available/required, at least one test run must match the EXACT final candidate hash
    if require_public_tests:
        runs = public_test_runs or []
        if not runs:
            violations.append("public_tests_never_executed")
        else:
            target_hash = final_candidate_hash or live_hash
            matched_hash_runs = [r for r in runs if target_hash and r.get("tested_bundle_hash") == target_hash]
            if not matched_hash_runs:
                violations.append("public_tests_stale_or_not_matching_final_hash")
            elif not any(r.get("passed") for r in matched_hash_runs):
                violations.append("final_hash_failed_public_tests")

    return {
        "consistent": len(violations) == 0,
        "outcome": outcome,
        "kind": "code_proposal",
        "edit_tool_count": len(edit_tools),
        "semantic_diff_files": semantic_diff_files,
        "final_hash": live_hash or final_candidate_hash,
        "violations": violations,
    }
