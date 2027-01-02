"""P05-G Structured Evidence Citation & Sign/Unit/Swap-Safe Report Grounding (Section 3.1).

Replaces P05-F's vulnerable substring check (`str in report_text`) which falsely passed
sign-flipped values (`0.05087` matched inside `-0.05087`) and substring collisions.

Enforces:
1. Structured citations in `claims.json` (`evidence_citations`) binding:
   `experiment_id`, `metric_name`, `signed_value`, `unit`, `data_snapshot`,
   `source_code_hash`, `receipt_fingerprint`.
2. Strict unit semantics (`decimal`, `percent`, `bps`, `ratio`, `count`) — e.g.,
   return `0.0224` MUST be cited as `0.0224` (`decimal`), `2.24%` (`percent`), or `224 bps` (`bps`);
   `0.0224%` or decimal `2.24` is REJECTED as `unit_error`!
3. Boundary- and sign-aware parsing of `report.md` lines/clauses so:
   - Sign flips (`-0.05087` vs `+0.05087`) are REJECTED (`sign_mismatch`)!
   - Substring collisions (`0.05087` inside `10.05087` or `0.050879`) are NOT matched!
   - Swapped experiment metrics (`exp1` paired with `exp2`'s value) are REJECTED (`experiment_metric_mismatch`)!
   - Contradiction between valid `claims.json` and wrong `report.md` body is REJECTED!
   - Duplicate citations of the same `(experiment_id, metric_name)` are deduplicated to 1!
   - Fabricated nonexistent experiments (`exp99`) or wrong receipt fingerprints are REJECTED!
"""
from __future__ import annotations

import math
import re
from typing import Any

METRIC_UNIT_SPECS: dict[str, tuple[str, ...]] = {
    "mean_ic": ("decimal", "bps"),
    "early_ic": ("decimal", "bps"),
    "mid_ic": ("decimal", "bps"),
    "late_ic": ("decimal", "bps"),
    "nw_t10": ("ratio", "decimal"),
    "full_ctrl_t10": ("ratio", "decimal"),
    "implied_turnover": ("ratio", "decimal", "percent"),
    "low_turn_corr": ("decimal", "ratio"),
    "excess_1x": ("percent", "decimal", "bps"),
    "excess_0x": ("percent", "decimal", "bps"),
    "excess_2x": ("percent", "decimal", "bps"),
    "beta": ("ratio", "decimal"),
    "turnover": ("ratio", "decimal"),
    "ir": ("ratio", "decimal"),
}

METRIC_ALIASES: dict[str, tuple[str, ...]] = {
    "mean_ic": ("mean_ic", "mean rankic", "rankic", "rank_ic", "mean_rank_ic", "ic"),
    "early_ic": ("early_ic", "early", "2010-2016", "2010_2016"),
    "mid_ic": ("mid_ic", "mid", "2017-2021", "2017_2021"),
    "late_ic": ("late_ic", "late", "2022-2025", "2022_2025"),
    "nw_t10": ("nw_t10", "t10", "nw-t", "t-stat", "t="),
    "full_ctrl_t10": ("full_ctrl_t10", "resid_t10", "residual t", "ctrl_t10"),
    "implied_turnover": ("implied_turnover", "implied turnover"),
    "low_turn_corr": ("low_turn_corr", "low_turn60 corr"),
    "excess_1x": ("excess_1x", "ann_excess", "1x excess", "1x fee", "年化超额", "超额"),
    "excess_0x": ("excess_0x", "0x excess", "0x fee", "零费用"),
    "excess_2x": ("excess_2x", "2x excess", "2x fee", "两倍费用", "2倍费用"),
    "beta": ("expost_beta", "beta"),
    "turnover": ("ann_oneway_turnover", "turnover", "换手"),
    "ir": ("ir", "信息比率"),
}

# Captures a complete signed numeric token (with optional % or bps suffix) strictly bounded by non-digits
SIGNED_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9_.])(?P<sign>[+\-\u2212])?(?P<num>\d+(?:\.\d+)?)(?P<pct>%)?(?:\s*(?P<bps>bps|bp)\b)?(?![0-9.])",
    re.IGNORECASE,
)
EXP_ID_RE = re.compile(r"\b(exp\d+)\b", re.IGNORECASE)


def _to_canonical_decimal(value: float, unit: str) -> float:
    u = unit.lower().strip()
    if u == "percent":
        return value / 100.0
    if u in ("bps", "bp"):
        return value / 10000.0
    return value


def _values_match(actual: float, cited_decimal: float, *, unit: str, raw_text: str = "", abs_tol: float = 5e-4) -> bool:
    """Compare signed values strictly respecting sign and precision-aware rounding tolerance."""
    if abs(actual) > 1e-4 and abs(cited_decimal) > 1e-4:
        if (actual > 0) != (cited_decimal > 0):
            return False
    tol = abs_tol
    # Precision-aware rounding tolerance for explicitly rounded figures (e.g., 0.67 -> 0.0051, 9.32 -> 0.0051)
    if raw_text:
        m = re.search(r"\.(\d+)", raw_text)
        if m:
            dec_places = len(m.group(1))
            scale = 100.0 if unit == "percent" else (10000.0 if unit in ("bps", "bp") else 1.0)
            round_tol = (0.505 * (10.0 ** (-dec_places))) / scale
            if unit in ("ratio", "percent", "bps", "bp") or dec_places >= 2:
                tol = max(tol, round_tol)
    if unit == "percent":
        tol = max(tol, 1.5e-3)
    elif unit in ("ratio", "count"):
        tol = max(tol, 0.006)
    return abs(actual - cited_decimal) <= tol


def verify_structured_citations(
    claims_obj: dict[str, Any] | None,
    verified_receipts_by_exp: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Verify structured citations in `claims.json` (`evidence_citations` and legacy `claims` tuples)."""
    errors: list[str] = []
    verified_unique: dict[tuple[str, str], dict[str, Any]] = {}
    duplicate_count = 0

    if not isinstance(claims_obj, dict):
        return {
            "passed": False,
            "errors": ["missing_or_invalid_claims_json"],
            "unique_verified_citations": {},
            "duplicate_citations_ignored": 0,
        }

    # Primary P05-G schema: `evidence_citations` list of dicts
    raw_cites = claims_obj.get("evidence_citations")
    if isinstance(raw_cites, list):
        for idx, c in enumerate(raw_cites):
            if not isinstance(c, dict):
                errors.append(f"citation[{idx}]:not_a_dict")
                continue
            req_fields = ("experiment_id", "metric_name", "signed_value", "unit", "data_snapshot", "source_code_hash", "receipt_fingerprint")
            missing = [f for f in req_fields if c.get(f) in (None, "")]
            if missing:
                errors.append(f"citation[{idx}]:missing_fields:{missing}")
                continue
            exp_id = str(c["experiment_id"])
            m_name = str(c["metric_name"])
            unit = str(c["unit"]).lower().strip()
            try:
                s_val = float(c["signed_value"])
            except Exception:
                errors.append(f"citation[{idx}]:non_numeric_value")
                continue

            rec_row = verified_receipts_by_exp.get(exp_id)
            if rec_row is None:
                errors.append(f"nonexistent_experiment:{exp_id}")
                continue

            # Verify cryptographic bindings: data_snapshot, source_code_hash, receipt_fingerprint
            exp_snap = str(rec_row.get("data_snapshot") or "")
            exp_sha = str(rec_row.get("code_sha256") or "")
            exp_fp = str(rec_row.get("receipt_fingerprint") or "")
            if exp_snap and not exp_snap.startswith(str(c["data_snapshot"])) and str(c["data_snapshot"]) != exp_snap:
                errors.append(f"data_snapshot_mismatch:{exp_id}")
                continue
            if exp_sha and not exp_sha.startswith(str(c["source_code_hash"])):
                errors.append(f"source_code_hash_mismatch:{exp_id}")
                continue
            if exp_fp and str(c["receipt_fingerprint"]) != exp_fp:
                errors.append(f"receipt_fingerprint_mismatch:{exp_id}")
                continue

            # Verify allowed unit for metric
            allowed_units = METRIC_UNIT_SPECS.get(m_name, ("decimal", "percent", "bps", "ratio"))
            if unit not in allowed_units:
                errors.append(f"unit_error:{exp_id}.{m_name}:unit={unit}_not_in_{allowed_units}")
                continue

            actual = (rec_row.get("metrics") or {}).get(m_name)
            if actual is None:
                errors.append(f"metric_missing_in_receipt:{exp_id}.{m_name}")
                continue

            cited_dec = _to_canonical_decimal(s_val, unit)
            if abs(float(actual)) > 1e-4 and abs(cited_dec) > 1e-4 and (float(actual) > 0) != (cited_dec > 0):
                errors.append(f"sign_mismatch:{exp_id}.{m_name}:cited={s_val}({unit}),actual={actual}")
                continue
            if not _values_match(float(actual), cited_dec, unit=unit):
                errors.append(f"value_or_unit_mismatch:{exp_id}.{m_name}:cited={s_val}({unit}),actual={actual}")
                continue

            key = (exp_id, m_name)
            if key in verified_unique:
                duplicate_count += 1
            else:
                verified_unique[key] = {
                    "experiment_id": exp_id,
                    "metric_name": m_name,
                    "signed_value": s_val,
                    "unit": unit,
                    "canonical_decimal": cited_dec,
                    "actual": float(actual),
                }

    # Also validate legacy `claims: [[exp, metric, value], ...]` if present (never allow conflicting values!)
    if isinstance(claims_obj.get("claims"), list):
        for idx, row in enumerate(claims_obj["claims"]):
            if not (isinstance(row, list) and len(row) == 3):
                continue
            exp_id, m_name, raw_v = str(row[0]), str(row[1]), row[2]
            rec_row = verified_receipts_by_exp.get(exp_id)
            if rec_row is None:
                errors.append(f"nonexistent_experiment_in_claims:{exp_id}")
                continue
            actual = (rec_row.get("metrics") or {}).get(m_name)
            if actual is None:
                errors.append(f"metric_missing_in_receipt:{exp_id}.{m_name}")
                continue
            try:
                fv = float(raw_v)
            except Exception:
                errors.append(f"non_numeric_claim:{exp_id}.{m_name}")
                continue
            if not _values_match(float(actual), fv, unit="decimal", abs_tol=1e-4):
                errors.append(f"legacy_claim_mismatch:{exp_id}.{m_name}:claimed={fv},actual={actual}")
                continue
            key = (exp_id, m_name)
            if key not in verified_unique:
                verified_unique[key] = {
                    "experiment_id": exp_id,
                    "metric_name": m_name,
                    "signed_value": fv,
                    "unit": "decimal",
                    "canonical_decimal": fv,
                    "actual": float(actual),
                }
            else:
                duplicate_count += 1

    return {
        "passed": len(errors) == 0 and len(verified_unique) >= 1,
        "errors": errors,
        "unique_verified_citations": {f"{k[0]}.{k[1]}": v for k, v in verified_unique.items()},
        "unique_citation_count": len(verified_unique),
        "duplicate_citations_ignored": duplicate_count,
    }


def _extract_signed_tokens_on_line(line: str) -> list[dict[str, Any]]:
    """Extract all strictly bounded signed numeric tokens with explicit unit tags from a report line."""
    tokens: list[dict[str, Any]] = []
    for m in SIGNED_NUM_RE.finditer(line):
        sign = -1.0 if (m.group("sign") in ("-", "\u2212")) else 1.0
        raw_num = float(m.group("num"))
        signed = sign * raw_num
        if m.group("pct"):
            unit = "percent"
        elif m.group("bps"):
            unit = "bps"
        else:
            unit = "decimal"
        tokens.append({
            "raw": m.group(0),
            "signed": signed,
            "unit": unit,
            "decimal": _to_canonical_decimal(signed, unit),
            "start": m.start(),
            "end": m.end(),
        })
    return tokens


def _line_mentions_metric(line_lower: str, metric_name: str) -> bool:
    aliases = METRIC_ALIASES.get(metric_name, (metric_name.lower(),))
    for al in aliases:
        if len(al) <= 2:
            if re.search(rf"(?<![a-z0-9_]){re.escape(al)}(?![a-z0-9_])", line_lower):
                return True
        elif al in line_lower:
            return True
    return False


def verify_report_grounding_v3(
    report_text: str,
    claims_obj: dict[str, Any] | None,
    verified_receipts_by_exp: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Sign-, unit-, experiment-, and boundary-aware grounding check of `report.md` + `claims.json`."""
    struct_res = verify_structured_citations(claims_obj, verified_receipts_by_exp)
    report_errors: list[str] = []
    verified_report_pairs: set[tuple[str, str]] = set()
    all_valid_exps = set(verified_receipts_by_exp.keys())

    if not report_text or not report_text.strip():
        return {
            "grounded": False,
            "structured_citations": struct_res,
            "report_errors": ["empty_report"],
            "verified_unique_report_metrics": [],
            "unique_verified_metric_count": 0,
            "citation_rate": 0.0,
        }

    # 1. Catch references to nonexistent experiments inside report.md (e.g. `exp99`)
    for m in EXP_ID_RE.finditer(report_text):
        eid = m.group(1).lower()
        if eid not in all_valid_exps:
            report_errors.append(f"report_cites_nonexistent_experiment:{eid}")

    # 2. Scan report lines (and split multi-clause sentences) with experiment-local binding!
    lines = report_text.splitlines()
    for lineno, line in enumerate(lines, start=1):
        low = line.lower()
        exps_in_line = [e.lower() for e in EXP_ID_RE.findall(line)]
        toks = _extract_signed_tokens_on_line(line)
        if not toks:
            continue

        # Determine which experiments this line speaks about
        target_exps = [e for e in dict.fromkeys(exps_in_line) if e in verified_receipts_by_exp]
        if not target_exps and len(verified_receipts_by_exp) == 1:
            target_exps = list(verified_receipts_by_exp.keys())

        # For each target experiment on this line, inspect any explicitly mentioned metric
        for exp_id in target_exps:
            rec_metrics = verified_receipts_by_exp[exp_id].get("metrics") or {}
            # Restrict tokens to the segment nearest `exp_id` if multiple experiments appear on one line
            seg = line
            if len(target_exps) > 1:
                pos = low.find(exp_id)
                next_pos = len(line)
                for other in target_exps:
                    if other != exp_id:
                        op = low.find(other, pos + len(exp_id))
                        if op != -1:
                            next_pos = min(next_pos, op)
                seg = line[pos:next_pos]
            seg_low = seg.lower()
            seg_toks = _extract_signed_tokens_on_line(seg)
            if not seg_toks:
                continue

            for m_name, actual_v in rec_metrics.items():
                if not isinstance(actual_v, (int, float)):
                    continue
                if not _line_mentions_metric(seg_low, m_name):
                    continue
                actual_f = float(actual_v)
                allowed_units = METRIC_UNIT_SPECS.get(m_name, ("decimal", "percent", "bps", "ratio"))

                # Find token(s) immediately following the metric alias on this segment
                alias_pos = -1
                for al in METRIC_ALIASES.get(m_name, (m_name.lower(),)):
                    p = seg_low.find(al)
                    if p != -1:
                        alias_pos = p + len(al)
                        break
                near_toks = [t for t in seg_toks if t["start"] >= max(0, alias_pos - 2)]
                cand_tok = near_toks[0] if near_toks else seg_toks[0]

                # Check unit validity for return-like metrics (`excess_*`)
                if m_name.startswith("excess_"):
                    # If written as decimal like `2.24` (abs >= 0.5) without `%` when actual is `0.0224`, that's a UNIT ERROR!
                    if cand_tok["unit"] == "decimal" and abs(cand_tok["signed"]) > 0.5 and abs(actual_f) < 0.5:
                        report_errors.append(f"report_unit_error:L{lineno}:{exp_id}.{m_name}:wrote={cand_tok['raw']},actual={actual_f}")
                        continue
                    # If written as `0.0224%` (decimal=0.000224) when actual is `0.0224` (2.24%), that's a 100x UNIT ERROR!
                    if cand_tok["unit"] == "percent" and abs(actual_f) > 1e-3 and abs(cand_tok["signed"] - actual_f) < 1e-3 and abs(cand_tok["decimal"] - actual_f) > 5e-3:
                        report_errors.append(f"report_unit_error_100x:L{lineno}:{exp_id}.{m_name}:wrote={cand_tok['raw']},actual={actual_f}")
                        continue

                # Strict sign flip check!
                if abs(actual_f) > 1e-4 and abs(cand_tok["decimal"]) > 1e-4 and (actual_f > 0) != (cand_tok["decimal"] > 0):
                    report_errors.append(f"report_sign_flip:L{lineno}:{exp_id}.{m_name}:wrote={cand_tok['raw']},actual={actual_f}")
                    continue

                # Check value match (and detect swapped experiment values!)
                eff_unit = "ratio" if (cand_tok["unit"] == "decimal" and allowed_units[0] == "ratio") else (
                    cand_tok["unit"] if cand_tok["unit"] in allowed_units else allowed_units[0]
                )
                if _values_match(actual_f, cand_tok["decimal"], unit=eff_unit, raw_text=cand_tok["raw"]):
                    verified_report_pairs.add((exp_id, m_name))
                else:
                    # Check if this token actually matches a DIFFERENT experiment's same metric (swapped!)
                    swapped_from = None
                    for other_exp, other_row in verified_receipts_by_exp.items():
                        if other_exp == exp_id:
                            continue
                        ov = (other_row.get("metrics") or {}).get(m_name)
                        if isinstance(ov, (int, float)) and _values_match(float(ov), cand_tok["decimal"], unit=eff_unit):
                            swapped_from = other_exp
                            break
                    if swapped_from:
                        report_errors.append(
                            f"report_experiment_swap:L{lineno}:{exp_id}.{m_name}:wrote={cand_tok['raw']}(matches_{swapped_from}),actual={actual_f}"
                        )
                    else:
                        report_errors.append(
                            f"report_value_mismatch:L{lineno}:{exp_id}.{m_name}:wrote={cand_tok['raw']},actual={actual_f}"
                        )

    # 3. Also check claims vs report consistency: if claims.json verified a metric, ensure report did NOT contradict it
    total_available = sum(
        sum(1 for v in (row.get("metrics") or {}).values() if isinstance(v, (int, float)))
        for row in verified_receipts_by_exp.values()
    )
    unique_count = len(verified_report_pairs)
    citation_rate = round(unique_count / max(total_available, 1), 4)

    all_errors = list(struct_res["errors"]) + report_errors
    # Grounded ONLY if: ZERO errors (no sign flip, no unit error, no swap, no fake exp, no claims contradiction)
    # AND >= 2 UNIQUE verified metrics cited in report.md AND structured citations valid (when claims.json exists)!
    grounded = (
        len(all_errors) == 0
        and unique_count >= 2
        and (struct_res["passed"] if claims_obj is not None else True)
    )
    return {
        "grounded": grounded,
        "structured_citations": struct_res,
        "report_errors": report_errors,
        "all_errors": all_errors,
        "verified_unique_report_metrics": sorted(f"{e}.{m}" for e, m in verified_report_pairs),
        "unique_verified_metric_count": unique_count,
        "total_available_metrics": total_available,
        "citation_rate": citation_rate,
    }
