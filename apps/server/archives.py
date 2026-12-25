"""Read-only Unified Research Archive & Signed-Evidence Adapter (`apps/server/archives.py`).

Reads real historical QuantEvo research runs across P05-K, P05-M, P05-N, and P05-O
without modifying, moving, or deleting a single file. Strictly preserves honest audit
statuses (e.g. `h1-e1` validated+rejected, `shares-m` audit-vetoed, `risk-n` computed-only,
`trend-c` review-failed) and NEVER fabricates missing metrics or daily NAV curves.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

STAGE_ORDER = ("p05o", "p05n", "p05m", "p05k")

STAGE_LABELS = {
    "p05o": "原生配对研究框架",
    "p05n": "证据编译与双因子研究",
    "p05m": "契约化研究验证",
    "p05k": "独立复算与审查研究",
}

FEATURED_IDS = ("p05k:h1-e1", "p05m:shares-m", "p05o:trend-c", "p05n:risk-n", "p05n:risk-m", "p05n:activity-t")

HUMAN_TITLES: dict[str, str] = {
    "p05k:h1-e1": "K线实体振幅偏离与短期收益预测检验",
    "p05m:shares-m": "成交股数对数波动率与横截面收益研究",
    "p05o:trend-c": "价格路径效率（趋势平滑度）预测能力研究",
    "p05n:risk-n": "下行波动与收益率风险特征横截面检验（N）",
    "p05n:risk-m": "波动率状态与收益风险溢价检验（M）",
    "p05n:activity-t": "交易活跃度与换手结构预测能力研究",
    "p05o:liquid-a": "流动性冲击与相对收益检验（A）",
    "p05o:liquid-b": "流动性冲击与相对收益检验（B）",
    "p05o:liquid-c": "流动性冲击与相对收益检验（C）",
    "p05o:range-a": "日内振幅结构与短期收益检验（A）",
    "p05o:range-b": "日内振幅结构与短期收益检验（B）",
    "p05o:range-c": "日内振幅结构与短期收益检验（C）",
    "p05o:shock-a": "极端成交冲击与反转效应检验（A）",
    "p05o:shock-b": "极端成交冲击与反转效应检验（B）",
    "p05o:shock-c": "极端成交冲击与反转效应检验（C）",
    "p05o:trend-a": "价格路径效率与趋势延续检验（A）",
    "p05o:trend-b": "价格路径效率与趋势延续检验（B）",
}

TOOL_FRIENDLY_LABELS: dict[str, str] = {
    "define_pair": "正在设计主因子与反证方案",
    "measure_pair": "正在计算主因子与反证实验",
    "portfolio": "正在运行组合回测与交易成本分析",
    "draft_discussion": "正在整理研究证据并撰写分析",
    "eval": "正在计算与检验因子表达式",
    "bt": "正在运行双周 Top-50 组合回测",
    "select": "正在锁定事前选定的主研究版本",
    "bash": "正在执行研究环境与数据处理操作",
    "write": "正在记录研究方案或因子源码",
    "edit": "正在修正代码实现或分析文本",
    "read": "正在检查可用数据字典与上下文",
}


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _read_text(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None


def _safe_float(val: Any) -> float | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    return None


def _derive_title(run_id: str, slug: str, question: str) -> str:
    if run_id in HUMAN_TITLES:
        return HUMAN_TITLES[run_id]
    q = (question or "").strip().splitlines()[0] if question else ""
    q = re.sub(r"^(请研究|请检验|基于.*?，)", "", q).strip()
    if len(q) >= 8:
        return (q[:28] + "…") if len(q) > 28 else q
    return f"历史研究 · {slug}"


def _classify_status(
    summary: dict[str, Any],
    experiments: list[dict[str, Any]],
    source_doc: dict[str, Any] | None,
    has_report: bool,
    has_prereg: bool,
) -> dict[str, str]:
    valid = bool(summary.get("valid_complete"))
    verdict = summary.get("verdict")
    status = str(summary.get("status") or "")
    checks = summary.get("checks") or {}
    ok_roles = {
        ("bt" if e.get("name") == "bt" else e.get("role"))
        for e in experiments
        if e.get("status") == "ok"
    }
    has_full_calc = {"main", "challenge", "bt"} <= ok_roles
    source_failed = (checks.get("source_audit") is False) or (summary.get("source_status") == "vetoed") or (isinstance(source_doc, dict) and source_doc.get("pass") is False)

    if valid and verdict == "supports":
        return {
            "code": "validated_accepted",
            "label": "研究通过 · 支持假设",
            "tone": "success",
            "explanation": "全部工程、复算、公式与独立审查均已通过，联合金融筛选支持原研究假设。",
        }
    if valid and verdict == "rejects":
        return {
            "code": "validated_rejected",
            "label": "研究通过 · 拒绝假设",
            "tone": "info",
            "explanation": "研究方法、复算与独立审查全部通过；依据事前设定的联合筛选标准，该假设被严谨拒绝（有价值的负向发现）。",
        }
    if valid:
        return {
            "code": "validated_other",
            "label": "研究通过",
            "tone": "success",
            "explanation": "研究流程与独立验证均已通过。",
        }
    if has_report and source_failed and checks.get("formula") is True:
        return {
            "code": "audit_vetoed",
            "label": "被审计否决",
            "tone": "danger",
            "explanation": "实验计算完成且独立公式复核一致，但独立源审计发现报告表述与签名证据存在事实偏差，最终被否决。",
        }
    if has_report and (source_failed or checks.get("formula") is False or checks.get("finance") is False or checks.get("semantic") is False):
        return {
            "code": "review_failed",
            "label": "实验完成 · 审查未过",
            "tone": "warning",
            "explanation": "已完成因子计算、回测与报告生成，但独立公式核验或金融/语义审查未通过，不能视为已验证结论。",
        }
    if has_full_calc and status == "exhausted" and verdict:
        return {
            "code": "report_failed_exhausted",
            "label": "报告未通过 · 轮次耗尽",
            "tone": "warning",
            "explanation": "主因子、反证实验与回测计算已完成，但报告核验反复未过并在预算/轮次耗尽时终止。",
        }
    if has_full_calc:
        return {
            "code": "computed_pending_review",
            "label": "计算完成 · 待独立复核",
            "tone": "warning",
            "explanation": "主因子、反证实验与组合回测均已完成计算，但未完成最终报告提交与完整独立研究审查。",
        }
    if has_prereg and not ok_roles:
        return {
            "code": "plan_only",
            "label": "仅生成研究方案",
            "tone": "neutral",
            "explanation": "已完成事前假设登记或方案草拟，但在实证计算完成前中止。",
        }
    if status in ("exhausted", "budget_stopped"):
        return {
            "code": "budget_interrupted",
            "label": "预算或轮次中断",
            "tone": "danger",
            "explanation": "在可用调用次数、时长或预算耗尽前未能完成全部实验与报告提交。",
        }
    return {
        "code": "failed_midway",
        "label": "中途失败",
        "tone": "danger",
        "explanation": "研究在执行中途因预检未通过、实现错误或约束违规而终止。",
    }


def _parse_plan(notes_text: str | None) -> dict[str, Any]:
    if not notes_text:
        return {"format": "empty", "raw": "", "structured": None}
    stripped = notes_text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                return {"format": "json", "raw": notes_text, "structured": obj}
        except Exception:
            pass
    return {"format": "markdown", "raw": notes_text, "structured": None}


def _build_process_events(
    audit: dict[str, Any],
    timeline: list[dict[str, Any]] | None,
    experiments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    prereg = audit.get("preregistration") or {}
    if prereg.get("first_notes_utc"):
        events.append({
            "id": "ev-prereg",
            "step": 0,
            "title": "已完成事前研究假设与方案登记",
            "tool": "preregistration",
            "status": "ok" if prereg.get("preregistered_before_first_eval") else "warning",
            "seconds": None,
            "tokens": None,
            "cost_cny": None,
            "summary": "研究假设与判定标准已在首次实验计算前封存登记。" if prereg.get("preregistered_before_first_eval") else "检测到笔记登记晚于首次实验。",
            "detail": prereg,
        })

    exp_by_call: dict[int, list[dict[str, Any]]] = {}
    for e in experiments:
        c = e.get("at_call")
        if isinstance(c, int):
            exp_by_call.setdefault(c, []).append(e)

    if timeline:
        for idx, item in enumerate(timeline, 1):
            tools = item.get("tools") or []
            primary_tool = str(tools[0]) if tools else "model_turn"
            call_no = int(item.get("call") or idx)
            linked = exp_by_call.get(call_no, [])
            title = TOOL_FRIENDLY_LABELS.get(primary_tool, f"执行研究步骤：{primary_tool}")
            if linked:
                roles = [x.get("role") for x in linked if x.get("role")]
                if "main" in roles and "challenge" in roles:
                    title = "正在计算主因子并执行反证实验"
                elif "main" in roles:
                    title = "正在计算主因子并进行因果检验"
                elif "challenge" in roles:
                    title = "正在执行反证对照实验"
                elif "bt" in roles:
                    title = "正在运行双周 Top-50 组合回测与成本分析"
            fault = item.get("fault")
            micro = _safe_float(item.get("micro"))
            events.append({
                "id": f"ev-call-{call_no}",
                "step": call_no,
                "title": title,
                "tool": ", ".join(tools) if tools else "model_turn",
                "status": "error" if fault else "ok",
                "seconds": _safe_float(item.get("seconds")),
                "tokens": item.get("tokens"),
                "cost_cny": round(micro / 1_000_000.0, 6) if micro is not None else None,
                "summary": f"第 {call_no} 轮调用" + (f" · 关联实验 {', '.join(x.get('experiment', '') for x in linked)}" if linked else "") + (f" · 异常 {fault}" if fault else ""),
                "experiments": [x.get("experiment") for x in linked],
                "detail": {
                    "call": call_no,
                    "tools": tools,
                    "seconds": item.get("seconds"),
                    "tokens": item.get("tokens"),
                    "micro_cny": item.get("micro"),
                    "fault": fault,
                    "linked_experiments": [
                        {
                            "experiment": x.get("experiment"),
                            "role": x.get("role"),
                            "status": x.get("status"),
                            "hypothesis": x.get("hypothesis"),
                            "code_sha": (x.get("code") or "")[:12],
                            "seconds": x.get("seconds"),
                        }
                        for x in linked
                    ],
                },
            })
    else:
        for idx, e in enumerate(experiments, 1):
            role = str(e.get("role") or e.get("name") or "")
            title = (
                "正在计算主因子并进行因果检验" if role == "main"
                else "正在执行反证对照实验" if role == "challenge"
                else "正在运行双周 Top-50 组合回测与成本分析" if role == "bt"
                else TOOL_FRIENDLY_LABELS.get(str(e.get("name") or ""), f"执行实验 {e.get('experiment')}")
            )
            events.append({
                "id": f"ev-exp-{idx}",
                "step": e.get("at_call") or idx,
                "title": title,
                "tool": str(e.get("name") or role),
                "status": "ok" if e.get("status") == "ok" else "error",
                "seconds": _safe_float(e.get("seconds")),
                "tokens": None,
                "cost_cny": None,
                "summary": f"{e.get('experiment')} ({role}) · 状态 {e.get('status')}",
                "experiments": [e.get("experiment")],
                "detail": {
                    "experiment": e.get("experiment"),
                    "role": role,
                    "hypothesis": e.get("hypothesis"),
                    "code_sha": (e.get("code") or "")[:12],
                    "status": e.get("status"),
                    "seconds": e.get("seconds"),
                },
            })

    # Add audit / verification step summary
    checks = (audit.get("summary") or {}).get("checks") or {}
    if checks:
        passed_n = sum(1 for v in checks.values() if v is True)
        total_n = len(checks)
        events.append({
            "id": "ev-audit",
            "step": len(events) + 1,
            "title": "正在核验证据与独立审查结论",
            "tool": "independent_audit",
            "status": "ok" if passed_n == total_n else "warning",
            "seconds": None,
            "tokens": None,
            "cost_cny": None,
            "summary": f"独立核验通过 {passed_n}/{total_n} 项检查",
            "detail": checks,
        })
    return events


def _extract_charts(experiments: list[dict[str, Any]], roles: dict[str, str] | None) -> dict[str, Any]:
    by_id = {e.get("experiment"): e for e in experiments if e.get("experiment")}
    role_map = roles or {}
    main_exp = by_id.get(role_map.get("main")) or next((e for e in experiments if e.get("role") == "main" and e.get("status") == "ok"), None)
    chal_exp = by_id.get(role_map.get("challenge")) or next((e for e in experiments if e.get("role") == "challenge" and e.get("status") == "ok"), None)
    bt_exp = by_id.get(role_map.get("bt")) or next((e for e in experiments if (e.get("role") == "bt" or e.get("name") == "bt") and e.get("status") == "ok"), None)

    mm = (main_exp or {}).get("metrics") or {}
    cm = (chal_exp or {}).get("metrics") or {}
    bm = (bt_exp or {}).get("metrics") or {}

    period_ic = None
    if any(mm.get(k) is not None for k in ("early_ic", "mid_ic", "late_ic", "mean_ic")):
        period_ic = {
            "categories": ["全期", "2010–16", "2017–21", "2022–25", "低波市场", "高波市场"],
            "main": [mm.get("mean_ic"), mm.get("early_ic"), mm.get("mid_ic"), mm.get("late_ic"), mm.get("causal_low_vol_ic"), mm.get("causal_high_vol_ic")],
            "challenge": [cm.get("mean_ic"), cm.get("early_ic"), cm.get("mid_ic"), cm.get("late_ic"), cm.get("causal_low_vol_ic"), cm.get("causal_high_vol_ic")] if cm else None,
        }

    incremental_controls = None
    if any(mm.get(k) is not None for k in ("mean_ic", "partial_ic", "full_ic")):
        incremental_controls = {
            "categories": ["原始因子", "部分控制 (市值/行业/Beta)", "全控制 (含低换手/波动/反转)"],
            "main_ic": [mm.get("mean_ic"), mm.get("partial_ic"), mm.get("full_ic")],
            "main_t": [mm.get("nw_t10"), mm.get("partial_t"), mm.get("full_ctrl_t10")],
            "challenge_ic": [cm.get("mean_ic"), cm.get("partial_ic"), cm.get("full_ic")] if cm else None,
            "challenge_t": [cm.get("nw_t10"), cm.get("partial_t"), cm.get("full_ctrl_t10")] if cm else None,
        }

    risk_exposure = None
    corr_keys = [
        ("corr_ret5", "5日反转"),
        ("corr_vol10", "10日波动率"),
        ("corr_low_turn60", "60日低换手"),
        ("corr_mom_230_20", "12-1动量"),
        ("corr_log_float_mv", "对数流通市值"),
        ("corr_rolling_beta60", "60日Beta"),
    ]
    if any(mm.get(k) is not None for k, _ in corr_keys):
        risk_exposure = {
            "labels": [lbl for _, lbl in corr_keys],
            "main": [mm.get(k) for k, _ in corr_keys],
            "challenge": [cm.get(k) for k, _ in corr_keys] if cm else None,
        }

    cost_scenarios = None
    if any(bm.get(k) is not None for k in ("excess_0x", "excess_1x", "excess_2x")):
        cost_scenarios = {
            "scenarios": ["0x 费率 (毛超额)", "1x 标准费率", "2x 压力费率"],
            "ann_excess": [bm.get("excess_0x"), bm.get("excess_1x"), bm.get("excess_2x")],
            "ann_return": bm.get("ann_return"),
            "ir": bm.get("ir"),
            "sharpe": bm.get("sharpe"),
            "turnover": bm.get("turnover"),
            "beta": bm.get("beta"),
            "sample_period": "2017–2025 双周调仓 Top-50",
        }

    return {
        "period_ic": period_ic,
        "incremental_controls": incremental_controls,
        "risk_exposure": risk_exposure,
        "cost_scenarios": cost_scenarios,
        "has_daily_nav": False,
        "nav_notice": "当前公开脱敏档案仅包含经过签名的聚合统计回执，未包含逐日净值序列；系统严格禁止根据年化收益推算或随机生成净值/回撤曲线。",
    }


def _collect_code_files(run_dir: Path, experiments: list[dict[str, Any]], roles: dict[str, str] | None) -> list[dict[str, Any]]:
    role_by_exp = {v: k for k, v in (roles or {}).items()}
    code_files: list[dict[str, Any]] = []
    candidates = [
        ("signals.py.txt", "配对信号定义 (signals.py)", "pair"),
        ("exp1.py", "实验 1 源码", role_by_exp.get("exp1", "exp1")),
        ("exp2.py", "实验 2 源码", role_by_exp.get("exp2", "exp2")),
        ("exp3.py", "实验 3 源码", role_by_exp.get("exp3", "exp3")),
        ("reference.py", "独立参考复算源码 (reference.py)", "reference"),
        ("last/factor.py.txt", "最终工作区 factor.py", "workspace"),
    ]
    role_cn = {"main": "主因子", "challenge": "反证因子", "bt": "回测主因子", "pair": "双因子定义", "reference": "独立参考实现", "workspace": "末态代码"}
    seen_content: set[tuple[str, str]] = set()
    for rel, default_label, role in candidates:
        p = run_dir / rel
        txt = _read_text(p)
        if not txt or not txt.strip():
            continue
        key = (rel, txt)
        if key in seen_content:
            continue
        seen_content.add(key)
        exp_id = rel.replace(".py", "") if rel.startswith("exp") else None
        exp_meta = next((e for e in experiments if e.get("experiment") == exp_id), None)
        label = f"{exp_id} · {role_cn.get(role, role)}" if exp_id else default_label
        code_files.append({
            "id": rel,
            "filename": rel.replace(".txt", ""),
            "label": label,
            "role": role,
            "language": "python",
            "sha256": (exp_meta or {}).get("code"),
            "content": txt,
        })
    return code_files


class ArchiveRepository:
    """Read-only repository discovering and normalizing all historical QuantEvo runs."""

    def __init__(self, repo_root: Path):
        self.repo_root = Path(repo_root)
        self.experiments_dir = self.repo_root / "experiments"

    def _run_dir(self, run_id: str) -> tuple[str, str, Path] | None:
        if ":" not in run_id:
            return None
        stage, slug = run_id.split(":", 1)
        if stage not in STAGE_ORDER or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", slug):
            return None
        path = self.experiments_dir / stage / "runs" / slug
        return (stage, slug, path) if (path.is_dir() and (path / "audit.json").is_file()) else None

    def list_runs(self, *, stage: str = "", status: str = "", query: str = "") -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        stages = (stage,) if stage in STAGE_ORDER else STAGE_ORDER
        q = query.strip().lower()
        for stg in stages:
            runs_dir = self.experiments_dir / stg / "runs"
            if not runs_dir.is_dir():
                continue
            for rdir in sorted(runs_dir.iterdir()):
                if not rdir.is_dir() or not (rdir / "audit.json").is_file():
                    continue
                item = self._load_summary(stg, rdir.name, rdir)
                if not item:
                    continue
                if status and item["status_info"]["code"] != status:
                    continue
                if q:
                    hay = f"{item['id']} {item['slug']} {item['title']} {item['question']} {item['status_info']['label']}".lower()
                    if q not in hay:
                        continue
                items.append(item)

        featured_rank = {fid: i for i, fid in enumerate(FEATURED_IDS)}
        items.sort(key=lambda x: (0 if x["id"] in featured_rank else 1, featured_rank.get(x["id"], 999), STAGE_ORDER.index(x["stage"]), x["slug"]))
        return items

    def _load_summary(self, stage: str, slug: str, rdir: Path) -> dict[str, Any] | None:
        audit = _read_json(rdir / "audit.json")
        if not isinstance(audit, dict):
            return None
        summary = audit.get("summary") or {}
        experiments = audit.get("experiments") or []
        source_doc = _read_json(rdir / "source.json")
        has_report = (rdir / "report.md").is_file()
        has_prereg = bool((audit.get("preregistration") or {}).get("first_notes_utc")) or (rdir / "sealed.md").is_file() or (rdir / "notes.md").is_file()
        run_id = f"{stage}:{slug}"
        question = str(audit.get("question") or "")
        st_info = _classify_status(summary, experiments, source_doc, has_report, has_prereg)

        roles = audit.get("roles") or {}
        by_id = {e.get("experiment"): e for e in experiments if e.get("experiment")}
        main_m = ((by_id.get(roles.get("main")) or next((e for e in experiments if e.get("role") == "main"), None)) or {}).get("metrics") or {}
        bt_m = ((by_id.get(roles.get("bt")) or next((e for e in experiments if e.get("role") == "bt" or e.get("name") == "bt"), None)) or {}).get("metrics") or {}
        total_micro = _safe_float(summary.get("total_micro")) or _safe_float(summary.get("research_micro")) or 0.0

        return {
            "id": run_id,
            "stage": stage,
            "stage_label": STAGE_LABELS.get(stage, stage.upper()),
            "slug": slug,
            "featured": run_id in FEATURED_IDS,
            "title": _derive_title(run_id, slug, question),
            "question": question,
            "arm": summary.get("arm"),
            "mode": summary.get("mode"),
            "model": audit.get("model"),
            "status_raw": summary.get("status"),
            "status_info": st_info,
            "valid_complete": bool(summary.get("valid_complete")),
            "verdict": summary.get("verdict"),
            "calls": summary.get("calls"),
            "seconds": _safe_float(summary.get("seconds")),
            "cost_cny": round(total_micro / 1_000_000.0, 4),
            "has_report": has_report,
            "experiment_count": len(experiments),
            "checks": summary.get("checks") or {},
            "key_metrics": {
                "mean_ic": _safe_float(main_m.get("mean_ic")),
                "nw_t10": _safe_float(main_m.get("nw_t10")),
                "full_ic": _safe_float(main_m.get("full_ic")),
                "full_ctrl_t10": _safe_float(main_m.get("full_ctrl_t10")),
                "excess_1x": _safe_float(bt_m.get("excess_1x")),
                "excess_0x": _safe_float(bt_m.get("excess_0x")),
                "excess_2x": _safe_float(bt_m.get("excess_2x")),
                "turnover": _safe_float(bt_m.get("turnover")),
                "ir": _safe_float(bt_m.get("ir")),
                "sharpe": _safe_float(bt_m.get("sharpe")),
                "beta": _safe_float(bt_m.get("beta")),
            },
            "errors": (summary.get("errors") or [])[:6],
            "source_reason": source_doc.get("reason") if isinstance(source_doc, dict) else None,
            "origin": "archive",
        }

    def get_run_detail(self, run_id: str) -> dict[str, Any] | None:
        loc = self._run_dir(run_id)
        if not loc:
            return None
        stage, slug, rdir = loc
        base = self._load_summary(stage, slug, rdir)
        if not base:
            return None
        audit = _read_json(rdir / "audit.json") or {}
        summary = audit.get("summary") or {}
        experiments = audit.get("experiments") or []
        roles = audit.get("roles") or {}
        timeline = _read_json(rdir / "timeline.json")
        finance = _read_json(rdir / "finance.json")
        semantic = _read_json(rdir / "semantic.json")
        source_doc = _read_json(rdir / "source.json")
        replication = _read_json(rdir / "replication.json")
        reference = _read_json(rdir / "reference.json")
        evidence_doc = _read_json(rdir / "evidence.json")
        observations = _read_json(rdir / "observations.json")
        recheck = _read_json(rdir / "recheck.json")
        recovery = _read_json(rdir / "recovery.json")
        notes_text = _read_text(rdir / "sealed.md") or _read_text(rdir / "notes.md")
        report_md = _read_text(rdir / "report.md") or _read_text(rdir / "raw.md")
        discussion_raw = _read_text(rdir / "discussion.json.txt") or _read_text(rdir / "last/discussion.json.txt")

        plan = _parse_plan(notes_text)
        events = _build_process_events(audit, timeline if isinstance(timeline, list) else None, experiments)
        charts = _extract_charts(experiments, roles)
        code_files = _collect_code_files(rdir, experiments, roles)

        # Build human-friendly joint gates list
        gates: list[dict[str, Any]] = []
        raw_gates = (evidence_doc or {}).get("gates") or (observations or {}).get("gates")
        if isinstance(raw_gates, list) and raw_gates:
            gates = raw_gates
        elif isinstance(summary.get("financial_conditions"), dict):
            gate_labels = {
                "mean_ic": ("主因子平均 Rank IC ≥ 0.01", "main.mean_ic >= 0.01"),
                "nw_t10": ("主因子 NW t(10) ≥ 2.0", "main.nw_t10 >= 2"),
                "stability": ("三期分期 Rank IC 全部为正", "early/mid/late IC > 0"),
                "risk": ("部分控制残差 IC 显著为正", "partial_ic > 0 & t >= 2"),
                "incremental": ("全控制增量残差 IC 显著为正", "full_ic > 0 & t >= 2"),
                "portfolio": ("1x 与 2x 交易成本下年化超额均为正", "excess_1x > 0 & excess_2x > 0"),
                "countertest": ("反证对照检验结果", "challenge_ic > 0 & t >= 2"),
            }
            for k, passed in summary["financial_conditions"].items():
                lbl, cmp_s = gate_labels.get(k, (k, k))
                gates.append({"label": lbl, "comparison": cmp_s, "passed": bool(passed)})

        # Separate factor signal validity vs strategy profitability clearly (Section 13 #6)
        km = base["key_metrics"]
        signal_positive = (km["mean_ic"] is not None and km["mean_ic"] >= 0.01 and (km["nw_t10"] or 0) >= 2.0)
        strategy_profitable = (km["excess_1x"] is not None and km["excess_1x"] > 0 and (km["excess_2x"] or -1) > 0)

        # Build audit checklist with Chinese explanations
        check_labels = {
            "engineering": "工程与格式校验",
            "reproduction": "独立隔离复算",
            "common_sample": "共同样本一致性",
            "formula": "独立公式复核",
            "finance": "独立金融审查",
            "semantic": "独立语义核查",
            "source_audit": "独立源审计",
        }
        checks_list = [
            {"key": k, "label": check_labels.get(k, k), "passed": bool(v)}
            for k, v in (summary.get("checks") or {}).items()
        ]

        # Collect clear failure / veto reasons
        failure_reasons: list[str] = []
        if isinstance(source_doc, dict) and source_doc.get("pass") is False and source_doc.get("reason"):
            failure_reasons.append(f"源审计否决说明：{source_doc['reason']}")
        for err in (summary.get("errors") or []):
            failure_reasons.append(str(err))
        for fl in (audit.get("failures") or []):
            if isinstance(fl, dict):
                failure_reasons.append(str(fl.get("error") or fl.get("reason") or fl))
            else:
                failure_reasons.append(str(fl))

        return {
            **base,
            "panel_sha256": audit.get("panel_sha256"),
            "roles": roles,
            "preregistration": audit.get("preregistration") or {},
            "cost_breakdown": {
                "research_cny": round((_safe_float(summary.get("research_micro")) or 0) / 1e6, 6),
                "reference_cny": round((_safe_float(summary.get("reference_micro")) or 0) / 1e6, 6),
                "draft_cny": round((_safe_float(summary.get("draft_micro")) or 0) / 1e6, 6),
                "final_cny": round((_safe_float(summary.get("final_micro")) or 0) / 1e6, 6),
                "total_cny": round((_safe_float(summary.get("total_micro")) or _safe_float(summary.get("research_micro")) or 0) / 1e6, 6),
            },
            "validity_separation": {
                "factor_signal_valid": signal_positive,
                "strategy_tradable_profitable": strategy_profitable,
                "research_audit_passed": bool(summary.get("valid_complete")),
                "summary_note": (
                    "因子统计显著性与组合费后盈利性、研究审计通过状态严格区分："
                    + ("主因子原始信号达到显著阈值；" if signal_positive else "主因子原始截面信号未达联合显著阈值；")
                    + ("双周组合在 1x/2x 交易成本下保持正超额。" if strategy_profitable else "双周组合在真实交易成本下未实现正超额收益。")
                ),
            },
            "plan": plan,
            "events": events,
            "experiments": experiments,
            "charts": charts,
            "code_files": code_files,
            "report_md": report_md,
            "report_is_draft": (not (rdir / "report.md").is_file()) and (rdir / "raw.md").is_file(),
            "discussion_raw": discussion_raw,
            "evidence": {
                "checks": checks_list,
                "gates": gates,
                "failure_reasons": failure_reasons,
                "finance_audit": finance,
                "semantic_audit": semantic,
                "source_audit": source_doc,
                "replication": replication,
                "reference": reference,
                "recheck": recheck,
                "recovery": recovery,
                "raw_audit_summary": summary,
            },
        }

    def ask_signed_evidence(self, run_id: str, question: str) -> dict[str, Any] | None:
        """Real signed-evidence retrieval matching `quantevo/p05k/workbench.py` `ask()` semantics (NOT fake LLM chat!)."""
        detail = self.get_run_detail(run_id)
        if not detail:
            return None
        q = question.strip()
        exps = detail.get("experiments") or []
        roles = detail.get("roles") or {}
        by_id = {e.get("experiment"): e for e in exps if e.get("experiment")}

        groups = [
            (r"费用|成本|回测|组合|收益|交易|换手|cost|turnover|excess|ir|sharpe|beta", "bt"),
            (r"挑战|反证|对照|challenge", "challenge"),
            (r"主项|主因子|主信号|分期|显著|残差|暴露|main|ic", "main"),
        ]
        selected = set(re.findall(r"\bexp\d+\b", q, re.I))
        if not selected:
            selected = {roles[k] for pat, k in groups if k in roles and re.search(pat, q, re.I)}
        if not selected:
            selected = {v for v in roles.values() if v in by_id} or set(by_id.keys())

        matched: dict[str, Any] = {}
        for eid in sorted(selected):
            e = by_id.get(eid)
            if not e:
                continue
            matched[eid] = {
                "role": e.get("role"),
                "status": e.get("status"),
                "hypothesis": e.get("hypothesis"),
                "code_sha256": e.get("code"),
                "receipt_fingerprint": e.get("source"),
                "metrics": e.get("metrics") or {},
            }

        # Compose transparent, factual Chinese summary strictly from signed fields
        lines = [f"**签名证据检索结果（`{detail['slug']}`）**"]
        if not matched:
            lines.append("当前档案尚未记录已完成签名的实验指标。")
        else:
            for eid, info in matched.items():
                m = info["metrics"]
                role = str(info["role"] or "")
                is_bt = role == "bt" or role.startswith("bt:") or any(k in m for k in ("excess_1x", "excess_0x", "excess_2x"))
                if is_bt:
                    lines.append(
                        f"- **组合回测 `{eid}`**：0x 年化超额 `{_fmt_pct(m.get('excess_0x'))}`，1x 费后年化超额 `{_fmt_pct(m.get('excess_1x'))}`，"
                        f"2x 压力超额 `{_fmt_pct(m.get('excess_2x'))}`，IR `{_fmt_num(m.get('ir'))}`，Sharpe `{_fmt_num(m.get('sharpe'))}`，"
                        f"年化单边换手 `{_fmt_num(m.get('turnover'))}x`，事后 Beta `{_fmt_num(m.get('beta'))}`。"
                    )
                else:
                    role_name = "主因子" if role == "main" else "反证因子" if role == "challenge" else str(role)
                    lines.append(
                        f"- **{role_name} `{eid}`**：全期 Rank IC `{_fmt_num(m.get('mean_ic'), 5)}`（NW t=`{_fmt_num(m.get('nw_t10'), 2)}`），"
                        f"分期 IC（前/中/后）`{_fmt_num(m.get('early_ic'), 4)}` / `{_fmt_num(m.get('mid_ic'), 4)}` / `{_fmt_num(m.get('late_ic'), 4)}`，"
                        f"部分控制残差 IC `{_fmt_num(m.get('partial_ic'), 5)}`（t=`{_fmt_num(m.get('partial_t'), 2)}`），"
                        f"全控制增量残差 IC `{_fmt_num(m.get('full_ic'), 5)}`（t=`{_fmt_num(m.get('full_ctrl_t10'), 2)}`）。"
                    )
        lines.append(
            f"\n**验收与判定边界**：当前研究状态为「{detail['status_info']['label']}」"
            + (f"（联合筛选结论：`{detail['verdict']}`）" if detail.get("verdict") else "")
            + "。说明：`ask` 仅检索已提交/已计算的签名实验证据，不进行开放式大模型推演，也不代表重新运行回测。"
        )
        return {
            "run_id": run_id,
            "question": q,
            "answer_markdown": "\n".join(lines),
            "evidence": matched,
            "gates": detail["evidence"]["gates"],
            "verdict": detail.get("verdict"),
            "status_info": detail["status_info"],
            "scope": "仅检索已归档研究的签名证据（与 `python -m quantevo ask` 语义一致），非开放式多轮 LLM 对话。",
        }


def _fmt_num(v: Any, nd: int = 3) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{v:.{nd}f}"
    return "—"


def _fmt_pct(v: Any) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{v * 100:+.2f}%"
    return "—"
