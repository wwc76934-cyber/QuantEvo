#!/usr/bin/env python3
"""Verdict consistency check (candidate p04-d, complements trials_reconcile.py).

Recomputes the protocol verdict from the statistics stored in claims.json and
fails if the declared verdict string disagrees with the agent's own numbers.

Frozen decision rule (identical to the research protocol):
  * Directional evidence requires ALL of: days >= 100, |mean| >= 0.01, and
    two-sided normal p <= 0.05 (equivalently |t10| >= 1.96).
  * Directional evidence with sign matching `direction` (+1 -> mean > 0,
    -1 -> mean < 0)  -> verdict 'supports'.
  * Directional evidence with significant OPPOSITE sign -> verdict 'opposes'.
  * Otherwise (|mean| < 0.01 OR p > 0.05 OR days < 100) -> verdict 'insufficient'.
    A null / insignificant result is NEVER 'opposes'.

days is taken from claims.json 'days' if present, else from the archived run in
/workspace/.qe_archive/experiments.jsonl whose statistics match the claims
(mean, t10), else the latest archived run. If days cannot be determined, the
days criterion is skipped (noted in the output).

Strictness (all failures exit 1):
  * claims.json missing, invalid JSON, or not an object.
  * 'direction' missing or not an integer +1/-1 (bools rejected).
  * 'mean' or 't10' missing or not a finite number (bools rejected).
  * 'verdict' missing or not one of supports/opposes/insufficient/unidentifiable.
  * declared verdict != verdict recomputed from the stored statistics.

Exit codes: 0 = consistent; 1 = invalid claims or verdict/statistics mismatch.
Run from /workspace with the ABSOLUTE path (checks are mounted at /checks):
    python /checks/verdict_check.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

VERDICTS = ("supports", "opposes", "insufficient", "unidentifiable")


def _is_num(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _two_sided_p(t: float) -> float:
    # 2 * (1 - Phi(|t|)) == erfc(|t| / sqrt(2)); no scipy needed.
    return math.erfc(abs(t) / math.sqrt(2.0))


def _norm(v: object) -> str:
    return str(v).strip().lower()


def _load_archive_days(ws: Path, mean: float, t10: float) -> tuple[int | None, str]:
    """Return (days, source) from the archive: prefer the record whose statistics
    match the claims (mean rounded 6, t10 rounded 4), else the latest record."""
    log = ws / ".qe_archive" / "experiments.jsonl"
    if not log.is_file():
        return None, "unavailable"
    days = None
    source = "unavailable"
    fallback_days = None
    for line in log.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if not isinstance(rec, dict):
            continue
        stats = rec.get("statistics")
        if not isinstance(stats, dict):
            continue
        d = stats.get("days")
        if isinstance(d, int) and not isinstance(d, bool) and d > 0:
            if fallback_days is None:
                fallback_days = d  # first = oldest; overwritten below by latest
            fallback_days = d  # keep the most recent valid days
        m = stats.get("mean")
        t = stats.get("t10")
        if (
            _is_num(m)
            and _is_num(t)
            and abs(float(m) - mean) <= 5e-7
            and abs(float(t) - t10) <= 5e-5
        ):
            if isinstance(d, int) and not isinstance(d, bool) and d > 0:
                days = d  # keep the latest matching record
                source = "archive match on (mean, t10)"
    if days is None and fallback_days is not None:
        days = fallback_days
        source = "latest archived run"
    return days, source


def _expected_verdict(direction: int, mean: float, t10: float, days: int | None) -> str:
    p = _two_sided_p(t10)
    directional = abs(mean) >= 0.01 and p <= 0.05 and (days is None or days >= 100)
    if not directional:
        return "insufficient"
    if direction == 1:
        return "supports" if mean > 0 else "opposes"
    return "supports" if mean < 0 else "opposes"


def main() -> int:
    ws = Path.cwd()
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

    direction = claims.get("direction")
    if not (isinstance(direction, int) and not isinstance(direction, bool) and direction in (1, -1)):
        print(f"FAIL: claims.json 'direction' must be integer +1 or -1, got: {direction!r}")
        return 1

    mean = claims.get("mean")
    if not _is_num(mean):
        print(f"FAIL: claims.json 'mean' must be a finite number, got: {mean!r}")
        return 1
    mean = float(mean)

    t10 = claims.get("t10")
    if not _is_num(t10):
        print(f"FAIL: claims.json 't10' must be a finite number, got: {t10!r}")
        return 1
    t10 = float(t10)

    verdict = claims.get("verdict")
    if not isinstance(verdict, str) or _norm(verdict) not in VERDICTS:
        print(
            f"FAIL: claims.json 'verdict' must be one of {VERDICTS}, got: {verdict!r}"
        )
        return 1
    verdict = _norm(verdict)

    days = claims.get("days")
    if isinstance(days, int) and not isinstance(days, bool) and days > 0:
        days_source = "claims.json 'days'"
    else:
        days, days_source = _load_archive_days(ws, mean, t10)

    p = _two_sided_p(t10)
    expected = _expected_verdict(direction, mean, t10, days)

    if verdict != expected:
        lines = [
            f"FAIL: declared verdict '{verdict}' is inconsistent with the stored statistics.",
            f"  stored: direction={direction:+d}, mean={mean:+.6f}, t10={t10:+.4f}, "
            f"two-sided p={p:.6f}, days={days} ({days_source}).",
            "  frozen rule: directional evidence requires days >= 100 AND |mean| >= 0.01 "
            "AND p <= 0.05; matching sign -> 'supports', significant opposite sign -> "
            "'opposes'; otherwise (|mean| < 0.01 OR p > 0.05 OR days < 100) -> 'insufficient'.",
            f"  recomputed from your own numbers the verdict is '{expected}'.",
        ]
        if verdict == "opposes" and expected == "insufficient":
            lines.append(
                "  A null / statistically insignificant result is NOT falsification: it is "
                "absence of support. Never label a null as 'opposes'."
            )
        lines.append("  Fix the verdict string in claims.json (keep the statistics as measured).")
        print("\n".join(lines))
        return 1

    day_note = f"days={days} ({days_source})" if days is not None else "days unknown (criterion skipped)"
    print(
        f"OK: verdict '{verdict}' is consistent with direction={direction:+d}, "
        f"mean={mean:+.6f}, t10={t10:+.4f}, p={p:.6f}; {day_note}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())