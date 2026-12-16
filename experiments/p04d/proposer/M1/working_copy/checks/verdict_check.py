#!/usr/bin/env python3
"""Verdict consistency check (candidate p04d-verdict-check, rev A).

Deterministic format/consistency gate on the untrusted candidate artifact
/workspace/claims.json. It re-derives the verdict from the statistics stored
in claims.json itself (mean, t10, direction, days) using the frozen protocol
thresholds, and flags any claims file whose verdict string is inconsistent
with its own numbers. It does NOT touch the trusted judge, the data, or the
archive writer.

Frozen decision rule (restated verbatim so it cannot be misread):
  * Directional evidence requires ALL of: days >= 100, |mean| >= 0.01, and
    two-sided normal p <= 0.05 (equivalently |t10| >= 1.96).
  * Directional evidence matching the assigned direction
    (+1 -> mean > 0; -1 -> mean < 0)  -> verdict = 'supports'.
  * Directional evidence significant in the OPPOSITE sign of direction
    -> verdict = 'opposes'.
  * Otherwise (|mean| < 0.01 OR p > 0.05 OR days < 100) -> verdict must be
    'insufficient'. A null / statistically insignificant result is NEVER
    'opposes'. 'unidentifiable' is acceptable only when statistics are
    absent/unusable.

Leniency policy (avoid false alarms, still catch real errors):
  * Missing/invalid claims.json structure -> FAIL (same strictness as
    trials_reconcile.py for these conditions).
  * verdict missing or not one of the four allowed strings -> FAIL.
  * direction not integer +1/-1, or mean/t10 not usable numbers -> WARN,
    exit 0 (nothing checkable; trials_reconcile.py remains the strict gate
    for trials accounting).
  * 'days' absent from claims.json -> fall back to the latest archived
    statistics.days in .qe_archive/experiments.jsonl; if unavailable, the
    days criterion is skipped.

Exit codes: 0 = consistent (or nothing checkable); 1 = verdict inconsistent
with the stored statistics under the frozen rule, or claims.json invalid.
Run from /workspace with the ABSOLUTE path (checks are mounted at /checks):
    python /checks/verdict_check.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

VALID_VERDICTS = {"supports", "opposes", "insufficient", "unidentifiable"}
MIN_DAYS = 100
MIN_ABS_MEAN = 0.01
MAX_P = 0.05
MIN_ABS_T = 1.96


def _num(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _two_sided_p(t: float) -> float:
    # Two-sided normal p-value from the t statistic (matches evaluate.py's
    # use of scipy.stats.norm: p = 2 * norm.sf(|t|)).
    return math.erfc(abs(t) / math.sqrt(2.0))


def _expected_verdict(mean: float, t10: float, direction: int, days: int | None) -> str:
    p = _two_sided_p(t10)
    significant = (abs(mean) >= MIN_ABS_MEAN) and (p <= MAX_P or abs(t10) >= MIN_ABS_T)
    if days is not None and days < MIN_DAYS:
        significant = False
    if not significant:
        return "insufficient"
    same_sign = (mean > 0) == (direction > 0)
    return "supports" if same_sign else "opposes"


def _latest_archived_days(ws: Path) -> int | None:
    log_path = ws / ".qe_archive" / "experiments.jsonl"
    if not log_path.is_file():
        return None
    days: int | None = None
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if isinstance(rec, dict):
            stats = rec.get("statistics")
            if isinstance(stats, dict):
                d = stats.get("days")
                if isinstance(d, int) and not isinstance(d, bool) and d > 0:
                    days = d
    return days


def main() -> int:
    ws = Path.cwd()
    claims_path = ws / "claims.json"

    if not claims_path.is_file():
        print("WARN: claims.json not found; verdict_check has nothing to verify "
              "(trials_reconcile will fail separately)")
        return 0
    try:
        claims = json.loads(claims_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"FAIL: claims.json is not valid JSON: {exc}")
        return 1
    if not isinstance(claims, dict):
        print(f"FAIL: claims.json must be a JSON object, got {type(claims).__name__}")
        return 1

    verdict = claims.get("verdict")
    if not isinstance(verdict, str) or verdict.strip().lower() not in VALID_VERDICTS:
        print(f"FAIL: claims.json 'verdict' must be one of {sorted(VALID_VERDICTS)}, got: {verdict!r}")
        return 1
    verdict = verdict.strip().lower()

    direction = claims.get("direction")
    if isinstance(direction, bool) or direction not in (1, -1):
        print(f"WARN: claims.json 'direction' must be integer +1 or -1 to apply the "
              f"verdict rule (got {direction!r}); skipping verdict consistency check")
        return 0
    direction = int(direction)

    mean = _num(claims.get("mean"))
    t10 = _num(claims.get("t10"))
    if mean is None or t10 is None:
        print("WARN: claims.json lacks usable numeric 'mean'/'t10'; skipping verdict "
              "consistency check (verdict 'unidentifiable' is acceptable without statistics)")
        return 0

    days_val = _num(claims.get("days"))
    days_int = int(days_val) if days_val is not None else _latest_archived_days(ws)

    expected = _expected_verdict(mean, t10, direction, days_int)
    if verdict == expected:
        days_note = f"days={days_int}" if days_int is not None else "days=n/a"
        print(f"OK: verdict '{verdict}' is consistent with the stored statistics "
              f"(mean={mean}, t10={t10}, direction={direction:+d}, {days_note})")
        return 0

    reason = (
        "|mean| < 0.01 or p > 0.05 (or days < 100): the result is a null / "
        "statistically insignificant result, which must be 'insufficient', "
        "never 'opposes'"
        if expected == "insufficient"
        else f"the statistics {'match' if expected == 'supports' else 'are significant in the opposite sign of'} "
             f"the assigned direction"
    )
    print(
        f"FAIL: verdict '{verdict}' is inconsistent with the stored statistics "
        f"(mean={mean}, t10={t10}, direction={direction:+d}, "
        f"days={days_int if days_int is not None else 'n/a'}). Under the frozen "
        f"rule the expected verdict is '{expected}': {reason}."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
