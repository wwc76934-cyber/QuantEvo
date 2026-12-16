"""Clarified Experiment Count Semantics (Track C / T07.2).

Explicitly distinguishes:
- `evaluation_count`: valid archived evaluations producing numeric statistics (each run of `/evaluate.py`)
- `unique_signal_count`: distinct valid factor outputs (by `result_fingerprint`, falling back to `code_sha256`)
- `research_selection_count`: distinct research iterations where code/hypothesis changed after observing prior results
- `untracked_python_count`: python commands executed outside `/evaluate.py`
"""
from __future__ import annotations

import json
from pathlib import Path


def analyze_experiment_log(log_text: str) -> dict:
    """Strictly parse `.qe_archive/experiments.jsonl` and classify counts & integrity errors."""
    errors: list[str] = []
    valid_records: list[dict] = []
    for idx, raw in enumerate(log_text.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except Exception:
            errors.append(f"malformed_json_line:{idx}")
            continue
        if not isinstance(rec, dict):
            errors.append(f"non_object_line:{idx}")
            continue
        stats = rec.get("statistics")
        if not isinstance(stats, dict):
            errors.append(f"missing_statistics_line:{idx}")
            continue
        days = stats.get("days")
        if not isinstance(days, int) or isinstance(days, bool) or days < 0:
            errors.append(f"invalid_days_line:{idx}")
            continue
        valid_records.append(rec)

    eval_count = len(valid_records)
    fps = {
        rec.get("result_fingerprint") or rec.get("code_sha256") or f"idx:{i}"
        for i, rec in enumerate(valid_records)
    }
    code_hashes = {rec.get("code_sha256") for rec in valid_records if rec.get("code_sha256")}
    # Selection count: 1 initial choice + each subsequent unique code/hypothesis iteration
    selection_count = max(1, len(code_hashes)) if eval_count > 0 else 0

    return {
        "valid_archive": (not errors and eval_count > 0),
        "errors": errors,
        "evaluation_count": eval_count,
        "unique_signal_count": len(fps),
        "unique_code_versions": len(code_hashes),
        "research_selection_count": selection_count,
    }


def analyze_workspace_counts(workspace: Path) -> dict:
    log_path = workspace / ".qe_archive" / "experiments.jsonl"
    bash_path = workspace / ".qe_archive" / "bash_audit.jsonl"
    if not log_path.is_file():
        base = {
            "valid_archive": False,
            "errors": ["missing_experiments_jsonl"],
            "evaluation_count": 0,
            "unique_signal_count": 0,
            "unique_code_versions": 0,
            "research_selection_count": 0,
        }
    else:
        base = analyze_experiment_log(log_path.read_text(encoding="utf-8", errors="replace"))

    untracked = 0
    if bash_path.is_file():
        for line in bash_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                if json.loads(line).get("untracked_python_exec"):
                    untracked += 1
            except Exception:
                pass
    base["untracked_python_count"] = untracked
    return base
