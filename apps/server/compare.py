"""Multi-Run Version Comparison & Unified Factor Code Diff (`apps/server/compare.py`)."""
from __future__ import annotations

import difflib
from typing import Any


METRIC_SPECS: list[tuple[str, str, str, bool]] = [
    ("mean_ic", "主因子全期 Rank IC", "ic", True),
    ("nw_t10", "Newey-West t(10)", "num", True),
    ("full_ic", "全控制残差 Rank IC", "ic", True),
    ("excess_1x", "1x 费后年化超额", "pct", True),
    ("ir", "信息比率 (IR)", "num", True),
    ("turnover", "年化单边换手", "turn", False),
    ("cost_cny", "研究模型费用", "cny", False),
    ("seconds", "运行耗时", "sec", False),
]


def _extract_primary_code(detail: dict[str, Any]) -> tuple[str, str]:
    files = detail.get("code_files") or []
    for preferred in ("exp1.py", "signals.py", "signals.py.txt", "reference.py"):
        for f in files:
            fname = str(f.get("filename") or f.get("name") or "")
            if fname == preferred:
                return preferred, str(f.get("content") or "")
    if files:
        fname = str(files[0].get("filename") or files[0].get("name") or "code.py")
        return fname, str(files[0].get("content") or "")
    return "无源码", ""


def _checks_map(detail: dict[str, Any]) -> dict[str, tuple[str, bool]]:
    raw = (detail.get("evidence") or {}).get("checks") or []
    out: dict[str, tuple[str, bool]] = {}
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("key"):
                k = str(item["key"])
                out[k] = (str(item.get("label") or k), bool(item.get("passed")))
    elif isinstance(raw, dict):
        for k, v in raw.items():
            out[str(k)] = (str(k), bool(v))
    return out


def _metric_value(detail: dict[str, Any], key: str) -> float | None:
    if key in ("cost_cny", "seconds"):
        v = detail.get(key)
        return float(v) if isinstance(v, (int, float)) else None
    km = detail.get("key_metrics") or {}
    v = km.get(key)
    return float(v) if isinstance(v, (int, float)) else None


def build_comparison(details: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare 2 to 4 research runs across metrics, audit checks, period IC, and code diff."""
    items = []
    check_labels: dict[str, str] = {}
    for d in details:
        cmap = _checks_map(d)
        for k, (lbl, _) in cmap.items():
            check_labels.setdefault(k, lbl)
        passed_checks = sum(1 for _, ok in cmap.values() if ok)
        total_checks = len(cmap)
        items.append({
            "id": d["id"],
            "slug": d["slug"],
            "stage": d["stage"],
            "title": d["title"],
            "question": d["question"],
            "harness": d.get("harness") or d.get("arm"),
            "model": d.get("model"),
            "status_info": d["status_info"],
            "verdict": d.get("verdict"),
            "valid_complete": d.get("valid_complete"),
            "checks_passed": passed_checks,
            "checks_total": total_checks,
            "checks": {k: ok for k, (_, ok) in cmap.items()},
            "gates": (d.get("evidence") or {}).get("gates") or [],
            "key_metrics": d.get("key_metrics") or {},
            "cost_cny": d.get("cost_cny"),
            "seconds": d.get("seconds"),
            "calls": d.get("calls"),
        })

    # Metric comparison rows with delta (Run 2 - Run 1) when >= 2 runs
    metric_rows = []
    for key, label, fmt, higher_better in METRIC_SPECS:
        vals = [_metric_value(d, key) for d in details]
        delta = None
        if len(vals) >= 2 and vals[0] is not None and vals[1] is not None:
            delta = round(vals[1] - vals[0], 5)
        metric_rows.append({
            "key": key,
            "label": label,
            "format": fmt,
            "higher_better": higher_better,
            "values": vals,
            "delta_b_minus_a": delta,
        })

    # Period IC overlay series across all compared runs
    categories = ["全期", "2010–16", "2017–21", "2022–25", "低波市场", "高波市场"]
    period_series = []
    for d in details:
        pic = (d.get("charts") or {}).get("period_ic")
        if pic and pic.get("main"):
            period_series.append({
                "run_id": d["id"],
                "label": f"{d['slug']} ({d['stage'].upper()})",
                "values": pic["main"],
            })

    # Unified audit check key union
    all_check_keys = [{"key": k, "label": lbl} for k, lbl in check_labels.items()]

    # Real line-by-line code diff between Run A (index 0) and Run B (index 1)
    code_diff: dict[str, Any] | None = None
    if len(details) >= 2:
        name_a, code_a = _extract_primary_code(details[0])
        name_b, code_b = _extract_primary_code(details[1])
        diff_lines = list(
            difflib.unified_diff(
                code_a.splitlines(),
                code_b.splitlines(),
                fromfile=f"{details[0]['slug']}/{name_a}",
                tofile=f"{details[1]['slug']}/{name_b}",
                lineterm="",
                n=3,
            )
        )
        added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
        removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
        code_diff = {
            "left_run": details[0]["id"],
            "right_run": details[1]["id"],
            "left_file": f"{details[0]['slug']}/{name_a}",
            "right_file": f"{details[1]['slug']}/{name_b}",
            "identical": code_a.strip() == code_b.strip(),
            "added_lines": added,
            "removed_lines": removed,
            "unified_lines": diff_lines[:600],
            "left_code": code_a,
            "right_code": code_b,
        }

    return {
        "runs": items,
        "metric_rows": metric_rows,
        "period_overlay": {
            "categories": categories,
            "series": period_series,
        },
        "check_keys": all_check_keys,
        "code_diff": code_diff,
    }
