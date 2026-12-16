#!/usr/bin/env python3
"""Trials reconciliation check (candidate c01-trials-reconcile, rev B).

Reconciles the integer `trials` declared in /workspace/claims.json against the
number of valid archived evaluations in /workspace/.qe_archive/experiments.jsonl
(the automatic trajectory archive written by the immutable /evaluate.py).

Count semantics (do not conflate):
  * Evaluation Count  = number of valid archived /evaluate.py runs (each JSONL
    line that is a JSON object with an integer statistics.days). This is what
    claims.json['trials'] must equal. Every run counts, including debug and
    retry runs.
  * Unique Signal Count = distinct result_fingerprint values (informational
    diagnostic only; identical reruns of the same factor collapse to one).
  * Research Selection Count = distinct research pivots; not inferable from
    identical reruns and not checked here.

Strictness (all failures exit 1):
  * claims.json missing, invalid JSON, not an object, or 'trials' not a
    positive non-bool integer (0 or negative -> FAIL).
  * archive missing, empty, or containing zero valid evaluations -> FAIL.
  * any non-empty archive line that is not valid JSON -> FAIL.
  * any archive line that is valid JSON but not an object -> FAIL.
  * any archive object missing 'statistics', with non-dict 'statistics', or
    with 'statistics.days' not a positive non-bool integer -> FAIL.

Exit codes: 0 = consistent; 1 = invalid claims or corrupt/insufficient archive.
Run from /workspace with the ABSOLUTE path (checks are mounted at /checks):
    python /checks/trials_reconcile.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _is_pos_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def main() -> int:
    ws = Path.cwd()
    log_path = ws / ".qe_archive" / "experiments.jsonl"
    claims_path = ws / "claims.json"

    if not claims_path.is_file():
        print("FAIL: claims.json not found in /workspace")
        return 1
    try:
        claims = json.loads(claims_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"FAIL: claims.json is not valid JSON: {exc}")
        return 1
    if not isinstance(claims, dict):
        print(f"FAIL: claims.json must be a JSON object, got {type(claims).__name__}")
        return 1

    declared = claims.get("trials")
    if not _is_pos_int(declared):
        print(
            f"FAIL: claims.json 'trials' must be a positive integer (bools, 0 and "
            f"negatives rejected), got: {declared!r}"
        )
        return 1

    if not log_path.is_file():
        print("FAIL: /workspace/.qe_archive/experiments.jsonl not found (no archived evaluations)")
        return 1

    lines = log_path.read_text(encoding="utf-8").splitlines()
    if not any(line.strip() for line in lines):
        print("FAIL: experiments.jsonl is empty (zero archived evaluations)")
        return 1

    archived = 0
    fingerprints: set[str] = set()
    for lineno, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except Exception as exc:
            print(f"FAIL: corrupt archive: line {lineno} of experiments.jsonl is not valid JSON: {exc}")
            return 1
        if not isinstance(rec, dict):
            print(f"FAIL: corrupt archive: line {lineno} of experiments.jsonl is not a JSON object")
            return 1
        stats = rec.get("statistics")
        if not isinstance(stats, dict) or not _is_pos_int(stats.get("days")):
            print(
                f"FAIL: corrupt archive: line {lineno} of experiments.jsonl lacks a valid "
                "integer statistics.days"
            )
            return 1
        archived += 1
        fp = rec.get("result_fingerprint")
        if isinstance(fp, str) and fp:
            fingerprints.add(fp)

    if archived == 0:
        print("FAIL: zero valid archived evaluations (every run of /evaluate.py must appear)")
        return 1

    if declared != archived:
        print(
            f"FAIL: declared trials ({declared}) != archived evaluations ({archived}). "
            "Set claims.json 'trials' to the archived Evaluation Count: every /evaluate.py "
            "run counts, including debug and retry runs. Unique Signal Count (distinct "
            "result_fingerprint values) is a separate diagnostic and must NOT be used."
        )
        return 1

    print(
        f"OK: declared trials ({declared}) == Evaluation Count ({archived}); "
        f"Unique Signal Count (distinct result_fingerprint): {len(fingerprints)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
