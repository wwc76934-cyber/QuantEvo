"""Curated Real Research Cases Registry & Offline Historical Replay (`quantevo/v1/cases.py`).

Provides zero-API-key, zero-fabrication access to QuantEvo's 3 flagship real research cases
backed 100% by committed P05-X / P05-Y sealed holdout receipts and real LLM trajectories.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .consolidation import parse_markdown_report_claims_and_facts
from .credibility import build_deterministic_facts_v1, verify_claims_v1

REPO_ROOT = Path(__file__).resolve().parents[2]

CURATED_CASES: tuple[dict[str, Any], ...] = (
    {
        "case_id": "case1-low-volatility-cost",
        "title": "案例一：日内低波动效应、隔夜竞争对比与交易成本侵蚀",
        "category": "指定假设验证 · 波动率与交易成本",
        "is_fault_injected": False,
        "source_runs": ["P05-Y y06 (Y0/Y4)", "P05-X x16 (A2)"],
        "archive_report": "docs/p05y/reports/y06.md",
        "companion_report": "docs/p05x/reports/x16_A2.md",
        "showcase_doc": "docs/cases/CASE_01_LOW_VOLATILITY_AND_COSTS.md",
        "summary": "验证动态中证500中13日日内振幅与未来周收益的显著负向关联（低波动跑赢高波动：原始 RankIC = -0.05541，NW t = -6.24，完整风格控制残差 IC = -0.02631，t = -5.11），并对照24日隔夜低波动竞争信号（RankIC = +0.03321，t = +4.85）及 0x→1x→2x 换手费用侵蚀（-4.74% → -7.46% → -10.08%）。",
    },
    {
        "case_id": "case2-autonomous-self-correction",
        "title": "案例二：Agent 自主识别错误与工具驱动纠错（含受控故障注入与自然预检纠错）",
        "category": "自主纠错 · 窗口修复与方向校验",
        "is_fault_injected": True,
        "fault_injection_disclosure": "主案例 yc1 明确采用受控故障注入（首轮注入缩短的 5 日对照窗口，要求 21 日同窗）；伴随案例 y06 (Y4) 为无注入自然执行前符号纠错。",
        "source_runs": ["P05-Y yc1 (Y3, Controlled Fault Injection)", "P05-Y y06 (Y4, Natural Pre-Execution Fix)"],
        "archive_report": "docs/p05y/reports/yc1.md",
        "companion_report": "docs/p05y/reports/y06.md",
        "showcase_doc": "docs/cases/CASE_02_AUTONOMOUS_SELF_CORRECTION.md",
        "summary": "展示 Agent 在面对错误对照窗口（5日 vs 21日要求）时，先触发停机核查，随后调用 `control_repair` 保持主项 `neutral(rolling_std(turn,21))` 不变、仅将对照从 5 日修复为 21 日均值并完成 711 交易日独立验证（RankIC = -0.04149，t = -7.16，费用仅 ¥0.0677）；并对照无注入的 y06 自然符号纠错。",
    },
    {
        "case_id": "case3-open-ended-factor-research",
        "title": "案例三：开放式自主因子探索、多轮迭代与科学边界反思",
        "category": "开放研究 · 自主假设生成与失败反思",
        "is_fault_injected": False,
        "source_runs": ["P05-X xb2 (A2 Open Exploration)", "P05-Y yb (Y3 Open Exploration Audit Note)"],
        "archive_report": "docs/p05x/reports/xb2_A2.md",
        "companion_report": "docs/p05y/reports/yb.md",
        "showcase_doc": "docs/cases/CASE_03_OPEN_ENDED_FACTOR_RESEARCH.md",
        "summary": "用户仅给出“成交活跃度与尾部风险交互”的开放目标，Agent 在 3 轮内自主完成从量价乘积（探索 full_IC -0.02079、换手 13.12x）到 60 日 Spearman 秩相关（full_IC +0.00443、换手降至 9.16x）再到 15 日平滑与 Pearson 对照（换手 8.51x）的完整演化；诚实报告留出期负超额并公开事后语义审计发现的局限。",
    },
)


def list_curated_cases() -> list[dict[str, Any]]:
    return [dict(c) for c in CURATED_CASES]


def replay_curated_case(case_id: str, repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Replay a curated real case completely offline (zero API key) with V1.0 deterministic verification."""
    meta = next((c for c in CURATED_CASES if c["case_id"] == case_id), None)
    if meta is None:
        raise KeyError(f"Unknown case_id '{case_id}'. Available: {[c['case_id'] for c in CURATED_CASES]}")
    rep_path = repo_root / meta["archive_report"]
    md = rep_path.read_text(encoding="utf-8")
    main_e, chal_e, sf, claims = parse_markdown_report_claims_and_facts(md)
    facts = build_deterministic_facts_v1(
        signed_facts=sf,
        main_expr=main_e,
        challenge_expr=chal_e,
        executed_nodes_count=2 if "yc1" in meta["archive_report"] else 3 if "xb2" in meta["archive_report"] else 1,
        programmatic_verdict="rejects",
        joint_control_executed=False,
    )
    cred = verify_claims_v1(claims=claims, facts_sheet=facts, report_text=md)
    return {
        "mode": "HISTORICAL_REPLAY",
        "case": meta,
        "formula_main": main_e,
        "formula_challenge": chal_e,
        "key_metrics": {
            k: sf.get(k)
            for k in (
                "main.mean_ic", "main.nw_t10", "main.full_ic", "main.full_ctrl_t10",
                "challenge.mean_ic", "challenge.nw_t10", "bt.turnover",
                "bt.excess_0x", "bt.excess_1x", "bt.excess_2x", "bt.sharpe", "bt.beta",
            )
            if k in sf
        },
        "deterministic_comparisons": facts["deterministic_comparisons"],
        "formula_semantics": facts["formula_semantics"],
        "v1_credibility_recheck": cred,
        "claims_count": len(claims),
    }
