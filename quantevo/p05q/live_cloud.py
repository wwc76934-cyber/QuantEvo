"""P05-Q Live Cloud Experiment Suite (Plan B — Authorized ¥8.00 Hard Cap).

Runs ALL THREE real `deepseek-ai/DeepSeek-V4.1-Flash` cloud experiments on the real
2009–2025 CSI500 panel + TS-CSNet V2 backtest engine with strict per-run checkpointing:

1. Live Experiment 2 (Paired Frozen P05-P vs P05-Q on 4 brand-new frozen topics = 8 studies
   in interleaved order P->Q / Q->P / P->Q / Q->P + independent LLM final semantic review).
2. Live Experiment 3 (Real LLM-driven 3-Arm Bounded AutoResearch on 2 independent themes:
   Single-Round vs Same-Budget Independent Multi-Start vs Multi-Round Evidence-Guided Tree,
   strictly enforcing Exploration 2010–2019 -> Validation 2020–2022 -> One-Shot Sealed Holdout
   2023–2025 with LLM-authored structured claims & independent final review).
3. Live Thinking Spot-Check Comparison (2 hard diagnostic questions: `enable_thinking=True`
   with 32,768 reasoning token conservative reserve vs identical `enable_thinking=False` calls).

All cloud calls flow through `SharedBillingLedgerQ` (`.lab/p05q/ledger/shared.sqlite3`).
Historical P05-P files, scores, and `.lab/p05p/ledger/shared.sqlite3` remain untouched.
"""
from __future__ import annotations

import os
for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
from typing import Any

from quantevo.p05i.binding import RAW as P05P_RAW_LITERAL
from quantevo.p05o.graph import compile_graph as compile_graph_p05p
from quantevo.p05o.native import SECTIONS as P05P_SECTIONS
from quantevo.p05p.reason import PURPOSES as P05P_PURPOSES
from quantevo.p05p.reason import locate as p05p_locate
from quantevo.p05p.semantics import feasibility as p05p_feasibility

from . import OUT, PRIMARY_MODEL, ROOT, canonical_hash
from .autoresearch import diagnose_exploration_receipt
from .claims import (
    ResearchClaim,
    RevisionController,
    compile_structured_report,
    validate_structured_claims,
)
from .experiments_q import AUTORESEARCH_THEMES, FROZEN_NEW_SINGLE_ROUND_TOPICS
from .grammar import check_semantics_q, compile_graph_q, wrap_compiled_pair_as_compute
from .holdout import (
    HISTORICAL_EXPOSURE_AUDIT,
    SPLIT_SPEC,
    CandidateLock,
    SplitResearchEvaluator,
)
from .llm_client import DeepSeekQClient, SharedBillingLedgerQ, extract_json_object
from .metrics_q import evaluate_autoresearch_run
from .oracle import OracleVerdict
from .research_tree import ExperimentNode, ResearchTree


LIVE_OUT = OUT / "live_cloud"

Q_OPERATOR_MANUAL = """可用字段（仅限以下字段，均为日频收盘 t 可得）：
hfq_open, hfq_high, hfq_low, hfq_close, volume, amount, turn, float_mv
可用算子（严格区分四类，严禁混用）：
1. 逐元素算子：+ - * / ()，emin(x, y) / emax(x, y)（两个序列逐元素取小/取大，绝不用 min(open, close)），where(cond, x, y)（cond 支持 > >= < <= == !=），safe_div(x, y)（分母为 0 自动输出 NaN），abs(x), sign(x), log(x), sqrt(x), positive(x), negative(x)。
2. 滚动时间序列算子（窗口 n 为整数，1..252）：rolling_mean(x, n), rolling_sum(x, n), rolling_std(x, n)（样本标准差 ddof=1）, rolling_min(x, n), rolling_max(x, n), lag(x, n), delta(x, n), ret(x, n), corr(x, y, n)（Pearson 相关）, spearman_corr(x, y, n)（滚动 Spearman 秩相关）, ts_rank(x, n)。
3. 最外层横截面/行业分组算子（只能出现在表达式最外层一次，掩码后执行）：rank(x)（横截面百分位排名）, neutral(x)（行业内去均值）, cs_zscore(x)（横截面标准化）。
重要时间与金融口径：
- 隔夜跳空必须写成 hfq_open / lag(hfq_close, 1) - 1（不能用同日 open/close 或 ret(open)-ret(close)）。
- 日内收益必须比较同日 hfq_close 与 hfq_open（如 hfq_close / hfq_open - 1，不能用 ret(hfq_close, 1)）。
- 下影线为 emin(hfq_open, hfq_close) - hfq_low，上影线为 hfq_high - emax(hfq_open, hfq_close)。
- 若问题问“成交量变化/成交股数变化”，必须用 delta(volume, n) / ret(volume, n) / safe_div(volume, rolling_mean(volume, n))，不能直接用原始 volume 水平。
- 若假设宣称秩相关/Spearman，必须用 spearman_corr(x, y, n)，否则如实声明 Pearson。
- 信号方向：更高分数预测未来 5 个交易日更高收益（正向）。"""

P_OPERATOR_MANUAL = """可用字段：hfq_open, hfq_high, hfq_low, hfq_close, volume, amount, turn, float_mv。
可用算子（冻结 P05-P 原版语法）：+ - * / ()，abs(x), log(x), sign(x), sqrt(x), positive(x), lag(x, n), delta(x, n), ret(x, n), mean(x, n), sum(x, n), min(x, n), max(x, n), std(x, n), corr(x, y, n)。
最外层仅支持 rank(x) 或 neutral(x)。
注意：P05-P 要求必须声明反证目的 purpose（robustness/competition/negative_control/direction/incremental/placebo）和 expected（positive/negative/null），且提交报告时必须按 9 个固定段落（mechanism, method, support, against, alternative, stability, implementation, limits, next）分别撰写 70–130 字中文，禁止直接复制数字或跨回归因果归因。"""


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _signed_facts_from_receipt(receipt: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for prefix, block in (
        ("main", receipt.get("main") or {}),
        ("challenge", receipt.get("challenge") or {}),
        ("bt", receipt.get("backtest") or {}),
    ):
        for k, v in block.items():
            if isinstance(v, (int, float)):
                out[f"{prefix}.{k}"] = float(v)
    return out


def _compact_receipt_for_llm(receipt: dict[str, Any]) -> dict[str, Any]:
    """Strictly aggregated signed statistics only — ZERO raw prices or stock IDs."""
    m = receipt.get("main") or {}
    c = receipt.get("challenge") or {}
    bt = receipt.get("backtest") or {}
    return {
        "sample_split": receipt.get("sample_split"),
        "eval_window": receipt.get("eval_window"),
        "oracle_verdict": (receipt.get("oracle") or {}).get("verdict"),
        "prefix_causality_passed": (receipt.get("prefix_causality") or {}).get("passed"),
        "main": {
            k: m.get(k)
            for k in (
                "days", "coverage", "mean_ic", "nw_t10", "partial_ic", "partial_t",
                "full_ic", "full_ctrl_t10", "subperiods", "causal_high_vol_ic", "causal_low_vol_ic",
                "daily_rank_autocorr", "implied_turnover",
                "corr_ret5", "corr_vol10", "corr_low_turn60", "corr_mom_230_20",
                "corr_log_float_mv", "corr_rolling_beta60",
            )
            if k in m
        },
        "challenge": {
            k: c.get(k)
            for k in (
                "days", "coverage", "mean_ic", "nw_t10", "subperiods",
                "causal_high_vol_ic", "causal_low_vol_ic", "daily_rank_autocorr", "implied_turnover",
                "corr_ret5", "corr_vol10", "corr_low_turn60", "corr_mom_230_20",
                "corr_log_float_mv", "corr_rolling_beta60",
            )
            if k in c
        },
        "backtest": {
            k: bt.get(k)
            for k in ("engine", "excess_0x", "excess_1x", "excess_2x", "ann_return", "ir", "sharpe", "turnover", "beta")
            if k in bt
        },
        "gates": receipt.get("gates"),
        "programmatic_verdict": receipt.get("verdict"),
    }


def _check_p05p_9para_issues(parts: dict[str, str], receipt: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    """Faithfully apply frozen P05-P 9-paragraph length, literal, and attribution rules."""
    errors: list[str] = []
    missing = [s for s in P05P_SECTIONS if s not in parts or not isinstance(parts.get(s), str)]
    if missing:
        errors.append(f"Missing required sections: {','.join(missing)}")
    bad_len = []
    for s in P05P_SECTIONS:
        txt = (parts.get(s) or "").strip()
        if txt and not (55 <= len(txt) <= 220):
            bad_len.append(f"{s}({len(txt)}字)")
    if bad_len:
        errors.append(f"Section length out of 70-130 target band: {', '.join(bad_len)}")

    roles = {"main": "exp1", "challenge": "exp2", "bt": "bt1"}
    locs = p05p_locate(parts, roles)
    for loc in locs:
        errors.append(f"{loc['section']}: {loc['reason']}")

    # Frozen P05-P naive regex from quantevo/p05j/facts.py:50 (fires even on conditional hypotheses!)
    raw = "\n".join(parts.get(s, "") for s in P05P_SECTIONS)
    plain = re.sub(r"[*_` ]", "", raw)
    for line in re.split(r"[。！？；\n]", plain):
        if re.search(
            r"(?:不能|无法|不足以|不能据此|并不|不可|未能|不意味着|不代表|不等于|不支持).{0,20}(?:断言|归因|证明|排除|驱动|解释|独立|表明|导致|依赖|显著|说明)",
            line,
        ):
            continue
        if re.search(
            r"(?:几乎|基本|完全|全部|大部分|主要).{0,12}(?:来自|解释|驱动|归因|所致)|(?:不依赖|独立于|排除了|并非仅?由).{0,18}(?:反转|ret5|暴露|所致)|(?:证明|表明).{0,15}(?:独立性|完全消失|毫无预测力)",
            line,
            re.I,
        ):
            errors.append("Residual comparisons cannot establish dependence, drivers or attribution shares.")
            break
        if re.search(r"(?:lowturn60|低换手).{0,15}负相关.{0,21}(?:偏向|暴露于).{0,10}低换手", line, re.I):
            errors.append("Negative correlation to negative turnover points toward higher turnover.")

    # Fact contradiction check (claims all 7 gates passed when verdict == rejects)
    if receipt.get("verdict") == "rejects" and re.search(r"(?:七项|7项|全部).{0,8}(?:门槛|门禁).{0,6}(?:均|全部)?通过", plain):
        errors.append("Contradicts programmatic verdict: 7 gates did not all pass.")

    return sorted(set(errors)), locs


def _independent_llm_review(
    client: DeepSeekQClient,
    *,
    run_id: str,
    chain_id: str,
    attempt_idx: int,
    question: str,
    main_expr: str,
    challenge_expr: str,
    receipt: dict[str, Any],
    report_md: str,
) -> dict[str, Any]:
    """Independent post-submission financial & semantic review (sees ONLY report + signed receipt)."""
    prompt = (
        "你是独立的量化研究金融与语义终审专家。请严格核查以下已提交的研究报告是否与签名实测统计一致。\n"
        "核查重点：\n"
        "1. 因子表达式是否符合研究问题的金融时间/观测量定义（隔夜/日内/上下影线/成交量变化/相关口径）；\n"
        "2. 报告结论是否忠实反映签名指标（尤其正负号、全控制残差是否衰减、1x/2x 费后超额是否转负、换手负担）；\n"
        "3. 是否存在越界因果断言（将相关性或残差差异宣称为唯一因果机制）；\n"
        "4. 是否充分讨论了竞争解释与研究局限。\n"
        "仅输出 JSON 对象，格式：\n"
        '{"pass_finance": true/false, "pass_semantics": true/false, "issues": ["..."], "summary": "简洁中文评审意见"}'
    )
    user_payload = json.dumps(
        {
            "question": question,
            "main_expr": main_expr,
            "challenge_expr": challenge_expr,
            "signed_receipt": _compact_receipt_for_llm(receipt),
            "submitted_report_excerpt": report_md[:4500],
        },
        ensure_ascii=False,
    )
    resp = client.chat(
        run_id=f"{run_id}-review",
        chain_id=chain_id,
        attempt_index=attempt_idx,
        role="independent_reviewer",
        enable_thinking=False,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_payload},
        ],
    )
    try:
        parsed = extract_json_object(resp["content"])
        pf = bool(parsed.get("pass_finance"))
        ps = bool(parsed.get("pass_semantics"))
        return {
            "status": "ok",
            "pass_finance": pf,
            "pass_semantics": ps,
            "passed": pf and ps,
            "issues": parsed.get("issues") or [],
            "summary": str(parsed.get("summary") or "")[:400],
            "cost_cny": resp["settlement"]["charged_cny"],
            "elapsed_s": resp["elapsed_s"],
        }
    except Exception as exc:
        return {
            "status": "parse_error",
            "pass_finance": False,
            "pass_semantics": False,
            "passed": False,
            "issues": [f"reviewer_json_error: {exc}"],
            "summary": resp["content"][:200],
            "cost_cny": resp["settlement"]["charged_cny"],
            "elapsed_s": resp["elapsed_s"],
        }


def _llm_author_structured_claims(
    client: DeepSeekQClient,
    *,
    run_id: str,
    chain_id: str,
    start_attempt: int,
    question: str,
    hypothesis: str,
    main_expr: str,
    challenge_expr: str,
    receipt: dict[str, Any],
    max_revision_rounds: int = 3,
) -> dict[str, Any]:
    """Have DeepSeek-V4.1-Flash author structured ResearchClaims with RevisionController diff guard."""
    signed_facts = _signed_facts_from_receipt(receipt)
    available_refs = sorted(signed_facts.keys())
    ctrl = RevisionController(max_revisions=max_revision_rounds)

    sys_prompt = (
        "你是严谨的量化研究员。所有签名统计表与门禁裁决将由程序自动生成，你只需输出轻量级结构化研究论断 JSON。\n"
        "严格遵守以下规则：\n"
        "1. 输出 JSON 格式：{\"claims\": [{\"claim_id\": \"c1\", \"claim_type\": \"...\", \"statement\": \"...\", \"evidence_refs\": [\"main.mean_ic\"], \"confidence\": \"high|medium|low\", \"scope\": \"...\", \"limitations\": \"...\"}]}\n"
        "2. 必须包含至少 4 条论断，涵盖：hypothesis（核心假设）、empirical_fact（实证观察）、competing_explanation（竞争解释或条件假设 conditional_assumption）、limitation（研究局限）；证据不足可标 unknown。\n"
        "3. evidence_refs 必须严格从给定 available_refs 列表中选取，每条论断至少引用 1 个合法键。\n"
        "4. 禁止在 statement 中手写任意小数（如 0.015 或 3.2%），具体数值由程序表呈现；定性陈述必须与签名指标正负方向、门禁裁决完全一致（若 verdict=rejects 不可声称全部通过；corr_low_turn60>0 为偏向低换手，<0 为偏向高换手）。\n"
        "5. empirical_fact 严禁使用“主要来自/证明唯一机制”等越界因果词；若提出推测性解释请使用 conditional_assumption（如“若……则可能……”）。\n"
        "6. 若收到定向修订反馈，仅修改报错的 claim_id，保持其余已通过条目不变。"
    )
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": sys_prompt},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "question": question,
                    "hypothesis": hypothesis,
                    "main_expr": main_expr,
                    "challenge_expr": challenge_expr,
                    "available_refs": available_refs,
                    "signed_receipt": _compact_receipt_for_llm(receipt),
                },
                ensure_ascii=False,
            ),
        },
    ]

    attempt = max(start_attempt, client.ledger.next_attempt_index(run_id))
    total_cost = 0.0
    interpret_calls = 0
    noop_blocked = 0
    first_pass = False
    current_claims: dict[str, ResearchClaim] = {}
    final_val: dict[str, Any] = {"passed": False, "errors": []}

    for rev_i in range(max_revision_rounds + 1):
        resp = client.chat(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt,
            role="research_claims",
            enable_thinking=False,
            messages=messages,
        )
        attempt += 1
        interpret_calls += 1
        total_cost += resp["settlement"]["charged_cny"]
        if resp["status"] == "http_429":
            time.sleep(3.0)
            continue
        messages.append({"role": "assistant", "content": resp["content"]})

        try:
            obj = extract_json_object(resp["content"])
            raw_claims = obj.get("claims") or []
            parsed_claims = [
                ResearchClaim(
                    claim_id=str(c.get("claim_id") or f"c{idx+1}"),
                    claim_type=str(c.get("claim_type") or "empirical_fact"),
                    statement=str(c.get("statement") or "").strip(),
                    evidence_refs=[str(r) for r in (c.get("evidence_refs") or [])],
                    confidence=str(c.get("confidence") or "medium"),
                    scope=str(c.get("scope") or "本次实证评估范围"),
                    limitations=str(c.get("limitations") or ""),
                )
                for idx, c in enumerate(raw_claims)
                if isinstance(c, dict)
            ]
        except Exception as exc:
            messages.append({
                "role": "user",
                "content": f"JSON 解析失败：{exc}。请仅输出一个合法的 JSON 对象，包含 claims 数组。",
            })
            continue

        step_res = ctrl.submit_patch(
            current_claims,
            parsed_claims,
            available_refs=set(signed_facts),
            signed_facts=signed_facts,
        )
        current_claims = step_res["claims"]
        if step_res["blocked_noop"]:
            noop_blocked += 1
            messages.append({
                "role": "user",
                "content": "检测到与上一稿完全相同、未做任何实质文本修改（本地 diff 拦截）。请针对报错的 claim_id 进行实质性修订，或将不确定项改为 unknown。",
            })
            continue
        final_val = step_res["validation"] or {"passed": False, "errors": []}
        if step_res["accepted"]:
            if rev_i == 0:
                first_pass = True
            break
        if step_res.get("exhausted"):
            break
        err_lines = [f"- [{e['claim_id']}] {e['code']}: {e['message']}" for e in final_val["errors"]]
        esc_note = ""
        if step_res.get("escalations"):
            esc_note = "\n重复错误升级建议：" + "; ".join(f"{x['claim_id']}->{x['action']}" for x in step_res["escalations"])
        messages.append({
            "role": "user",
            "content": (
                "结构化校验拦截了以下条目（请仅修改报错的 claim_id，确保产生实际文本改动，其余条目保持原样）：\n"
                + "\n".join(err_lines)
                + esc_note
            ),
        })

    final_claims = list(current_claims.values())
    report_md = ""
    if final_claims:
        report_md = compile_structured_report(
            title=f"{question[:36]}（P05-Q 结构化报告）",
            question=question,
            method_summary={
                "main_expr": main_expr,
                "challenge_expr": challenge_expr,
                "lookback": receipt.get("lookback"),
                "min_names": 40,
                "history": "current",
            },
            signed_facts=signed_facts,
            gates=receipt.get("gates") or [],
            claims=final_claims,
            oracle_verdict=(receipt.get("oracle") or {}).get("verdict", "UNKNOWN"),
        )

    return {
        "valid": bool(final_val.get("passed")),
        "first_pass": first_pass,
        "interpret_calls": interpret_calls,
        "noop_blocked_locally": noop_blocked,
        "cost_cny": round(total_cost, 6),
        "next_attempt": attempt,
        "errors": final_val.get("errors") or [],
        "claims": [asdict(c) for c in final_claims],
        "report_md": report_md,
    }


def run_exp2_single_p_arm(
    *,
    client: DeepSeekQClient,
    evaluator: SplitResearchEvaluator,
    topic: dict[str, Any],
) -> dict[str, Any]:
    """Run one frozen P05-P single-round study with real DeepSeek-V4.1-Flash (non-thinking)."""
    tid = topic["id"]
    run_id = f"exp2-{tid}-P"
    chain_id = run_id
    t0 = time.monotonic()
    attempt_idx = client.ledger.next_attempt_index(run_id) - 1
    calls = 0
    total_cost = 0.0
    define_attempts = 0
    define_errors: list[str] = []
    interpret_calls = 0
    noop_interpret_calls = 0
    main_expr = ""
    challenge_expr = ""
    hypothesis = ""
    purpose = ""
    expected = ""
    computed = False
    oracle_verdict = OracleVerdict.UNKNOWN.value
    semantics_q_passed = False
    semantics_q_error = ""
    receipt: dict[str, Any] | None = None
    submitted = False
    valid_complete = False
    failure_reason = ""
    review_res: dict[str, Any] | None = None

    # Phase 1: Formula design under FROZEN P05-P grammar (NO emin/emax/where/safe_div/spearman_corr!)
    sys_define = (
        "你是独立量化研究员（P05-P 冻结协议）。请针对给定问题设计主因子表达式与同样本反证表达式。\n"
        + P_OPERATOR_MANUAL
        + '\n仅输出 JSON：{"hypothesis": "中文假设", "rival": "反证逻辑", "purpose": "robustness|competition|negative_control|direction|incremental|placebo", "expected": "positive|negative|null", "main": "主表达式", "challenge": "反证表达式"}'
    )
    def_msgs: list[dict[str, Any]] = [
        {"role": "system", "content": sys_define},
        {"role": "user", "content": f"研究主题：{topic['title']}\n研究问题：{topic['question']}"},
    ]
    last_err_sig = None
    repeat_err = 0

    for _ in range(5):
        calls += 1
        attempt_idx += 1
        define_attempts += 1
        resp = client.chat(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt_idx,
            role="exp2_p_define",
            enable_thinking=False,
            messages=def_msgs,
        )
        total_cost += resp["settlement"]["charged_cny"]
        def_msgs.append({"role": "assistant", "content": resp["content"]})

        try:
            obj = extract_json_object(resp["content"])
            m_e = str(obj.get("main") or "").strip()
            c_e = str(obj.get("challenge") or "").strip()
            hyp = str(obj.get("hypothesis") or "").strip()
            pur = str(obj.get("purpose") or "competition").strip()
            exp_d = str(obj.get("expected") or "positive").strip()
            if pur not in P05P_PURPOSES or exp_d not in P05P_PURPOSES[pur]:
                raise ValueError(f"incompatible purpose={pur} expected={exp_d}")
            # Enforce EXACT frozen P05-P grammar + feasibility check (NO emin/emax/where/safe_div/spearman_corr!)
            p05p_feasibility(topic["question"], m_e, c_e)
            compile_graph_p05p(m_e, c_e, ordered=True)
            main_expr, challenge_expr, hypothesis, purpose, expected = m_e, c_e, hyp, pur, exp_d
            break
        except Exception as exc:
            err_msg = str(exc)[:240]
            define_errors.append(err_msg)
            sig = (resp["content"][:120], err_msg)
            if sig == last_err_sig:
                repeat_err += 1
            else:
                repeat_err = 1
                last_err_sig = sig
            if repeat_err >= 3:
                failure_reason = f"p05p_repeated_define_error: {err_msg}"
                break
            def_msgs.append({"role": "user", "content": f"define_pair 报错：{err_msg}。请修正并仅输出 JSON。"})

    if not main_expr:
        if not failure_reason:
            failure_reason = f"p05p_define_exhausted: {define_errors[-1] if define_errors else 'no_formula'}"
        return {
            "topic_id": tid,
            "arm": "P_frozen",
            "run_id": run_id,
            "calls": calls,
            "cost_cny": round(total_cost, 6),
            "elapsed_s": round(time.monotonic() - t0, 2),
            "define_attempts": define_attempts,
            "define_errors": define_errors,
            "computed": False,
            "oracle_verdict": OracleVerdict.INSUFFICIENT_SPECIFICATION.value,
            "semantics_q_passed": False,
            "semantics_q_error": failure_reason,
            "interpret_calls": 0,
            "noop_interpret_calls": 0,
            "submitted": False,
            "valid_complete": False,
            "failure_reason": failure_reason,
        }

    # Check whether P's formula actually satisfies P05-Q temporal/observable semantics (audited objectively!)
    try:
        check_semantics_q(question=topic["question"], main=main_expr, challenge=challenge_expr, hypothesis=hypothesis)
        semantics_q_passed = True
    except Exception as exc:
        semantics_q_passed = False
        semantics_q_error = str(exc)

    # Evaluate P's formula on real 2010–2019 CSI500 Exploration panel (same panel & engine as Q!)
    receipt = evaluator.evaluate_on_split(
        split_name="exploration",
        question=topic["question"],
        hypothesis=hypothesis,
        main_expr=main_expr,
        challenge_expr=challenge_expr,
        history="current",
        min_names=40,
        run_backtest=True,
        verify_oracle=True,
    )
    computed = True
    oracle_verdict = (receipt.get("oracle") or {}).get("verdict", "UNKNOWN")

    # Phase 2: Frozen P05-P 9-paragraph interpret loop (NO diff guard, strict 70-130 char + naive regex!)
    sys_interp = (
        "请按照 P05-P 冻结协议提交 9 个中文段落（每段 70–130 字），禁止出现任何字面数字/小数/百分比，禁止跨回归因果归因。\n"
        f"必须包含全部 9 个键：{', '.join(P05P_SECTIONS)}。\n"
        '仅输出 JSON 对象：{"mechanism": "...", "method": "...", "support": "...", "against": "...", "alternative": "...", "stability": "...", "implementation": "...", "limits": "...", "next": "..."}'
    )
    interp_msgs: list[dict[str, Any]] = [
        {"role": "system", "content": sys_interp},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "question": topic["question"],
                    "hypothesis": hypothesis,
                    "purpose": purpose,
                    "expected": expected,
                    "main_expr": main_expr,
                    "challenge_expr": challenge_expr,
                    "signed_receipt": _compact_receipt_for_llm(receipt),
                },
                ensure_ascii=False,
            ),
        },
    ]

    prev_parts: dict[str, str] = {}
    parts: dict[str, str] = {}
    p_interp_errors: list[str] = []
    max_interp = 6
    for _ in range(max_interp):
        calls += 1
        attempt_idx += 1
        interpret_calls += 1
        resp = client.chat(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt_idx,
            role="exp2_p_interpret",
            enable_thinking=False,
            messages=interp_msgs,
        )
        total_cost += resp["settlement"]["charged_cny"]
        interp_msgs.append({"role": "assistant", "content": resp["content"]})

        try:
            new_parts = extract_json_object(resp["content"])
            merged = dict(parts)
            changed = False
            for k in P05P_SECTIONS:
                if k in new_parts and isinstance(new_parts[k], str):
                    if merged.get(k) != new_parts[k]:
                        changed = True
                    merged[k] = new_parts[k]
            if prev_parts and not changed:
                noop_interpret_calls += 1
            prev_parts = dict(parts)
            parts = merged
        except Exception as exc:
            p_interp_errors = [f"json_error: {exc}"]
            interp_msgs.append({"role": "user", "content": f"JSON 解析错误：{exc}，请重新输出 9 段 JSON。"})
            continue

        errs, locs = _check_p05p_9para_issues(parts, receipt)
        p_interp_errors = errs
        if not errs:
            submitted = True
            break
        # Frozen P05-P feedback behavior: only returns locate() hits (may be empty on naive regex!)
        interp_msgs.append({
            "role": "user",
            "content": json.dumps(
                {"problem": "; ".join(errs[:4]), "locations": locs[:6], "instruction": "请修订受影响段落并输出 JSON。"},
                ensure_ascii=False,
            ),
        })

    if submitted:
        report_md = "\n\n".join(f"### {k}\n{parts.get(k, '')}" for k in P05P_SECTIONS)
        calls += 1
        review_res = _independent_llm_review(
            client,
            run_id=run_id,
            chain_id=chain_id,
            attempt_idx=client.ledger.next_attempt_index(f"{run_id}-review"),
            question=topic["question"],
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            receipt=receipt,
            report_md=report_md,
        )
        total_cost += review_res["cost_cny"]
        valid_complete = bool(
            oracle_verdict == OracleVerdict.VERIFIED.value
            and semantics_q_passed
            and review_res["passed"]
        )
        if not valid_complete:
            reasons = []
            if oracle_verdict != OracleVerdict.VERIFIED.value:
                reasons.append(f"oracle={oracle_verdict}")
            if not semantics_q_passed:
                reasons.append(f"semantics_violation={semantics_q_error[:120]}")
            if not review_res["passed"]:
                reasons.append(f"review_failed={review_res['issues'][:2]}")
            failure_reason = "; ".join(reasons)
    else:
        failure_reason = f"p05p_interpret_failed: {'; '.join(p_interp_errors[:3])}"

    return {
        "topic_id": tid,
        "arm": "P_frozen",
        "run_id": run_id,
        "calls": calls,
        "cost_cny": round(total_cost, 6),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "define_attempts": define_attempts,
        "define_errors": define_errors,
        "main_expr": main_expr,
        "challenge_expr": challenge_expr,
        "computed": computed,
        "oracle_verdict": oracle_verdict,
        "semantics_q_passed": semantics_q_passed,
        "semantics_q_error": semantics_q_error,
        "interpret_calls": interpret_calls,
        "noop_interpret_calls": noop_interpret_calls,
        "submitted": submitted,
        "independent_review": review_res,
        "valid_complete": valid_complete,
        "failure_reason": failure_reason,
        "exploration_main_ic": (receipt.get("main") or {}).get("mean_ic"),
        "exploration_full_ic": (receipt.get("main") or {}).get("full_ic"),
        "exploration_excess_1x": (receipt.get("backtest") or {}).get("excess_1x"),
    }


def run_exp2_single_q_arm(
    *,
    client: DeepSeekQClient,
    evaluator: SplitResearchEvaluator,
    topic: dict[str, Any],
) -> dict[str, Any]:
    """Run one P05-Q single-round study with real DeepSeek-V4.1-Flash (non-thinking)."""
    tid = topic["id"]
    run_id = f"exp2-{tid}-Q"
    chain_id = run_id
    t0 = time.monotonic()
    attempt_idx = client.ledger.next_attempt_index(run_id) - 1
    calls = 0
    total_cost = 0.0
    define_attempts = 0
    define_errors: list[str] = []
    main_expr = ""
    challenge_expr = ""
    hypothesis = ""

    # Phase 1: Formula design under P05-Q expanded 4-class grammar + active temporal semantics preflight!
    sys_define = (
        "你是独立量化研究员（P05-Q 协议）。请针对给定问题设计主因子表达式与有区分度的同样本反证表达式。\n"
        + Q_OPERATOR_MANUAL
        + '\n仅输出 JSON：{"hypothesis": "简洁可证伪中文经济假设", "rival": "反证逻辑", "main": "主表达式", "challenge": "反证表达式"}'
    )
    def_msgs: list[dict[str, Any]] = [
        {"role": "system", "content": sys_define},
        {"role": "user", "content": f"研究主题：{topic['title']}\n研究问题：{topic['question']}"},
    ]

    for _ in range(5):
        calls += 1
        attempt_idx += 1
        define_attempts += 1
        resp = client.chat(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=attempt_idx,
            role="exp2_q_define",
            enable_thinking=False,
            messages=def_msgs,
        )
        total_cost += resp["settlement"]["charged_cny"]
        def_msgs.append({"role": "assistant", "content": resp["content"]})
        try:
            obj = extract_json_object(resp["content"])
            m_e = str(obj.get("main") or "").strip()
            c_e = str(obj.get("challenge") or "").strip()
            hyp = str(obj.get("hypothesis") or "").strip()
            compile_graph_q(m_e, c_e, ordered=True)
            check_semantics_q(question=topic["question"], main=m_e, challenge=c_e, hypothesis=hyp)
            main_expr, challenge_expr, hypothesis = m_e, c_e, hyp
            break
        except Exception as exc:
            err_msg = str(exc)[:300]
            define_errors.append(err_msg)
            def_msgs.append({"role": "user", "content": f"P05-Q 预检报错：{err_msg}。请据此修正并仅输出 JSON。"})

    if not main_expr:
        return {
            "topic_id": tid,
            "arm": "Q_new",
            "run_id": run_id,
            "calls": calls,
            "cost_cny": round(total_cost, 6),
            "elapsed_s": round(time.monotonic() - t0, 2),
            "define_attempts": define_attempts,
            "define_errors": define_errors,
            "computed": False,
            "oracle_verdict": OracleVerdict.INSUFFICIENT_SPECIFICATION.value,
            "semantics_q_passed": False,
            "interpret_calls": 0,
            "noop_interpret_calls": 0,
            "submitted": False,
            "valid_complete": False,
            "failure_reason": f"q_define_failed: {define_errors[-1] if define_errors else ''}",
        }

    receipt = evaluator.evaluate_on_split(
        split_name="exploration",
        question=topic["question"],
        hypothesis=hypothesis,
        main_expr=main_expr,
        challenge_expr=challenge_expr,
        history="current",
        min_names=40,
        run_backtest=True,
        verify_oracle=True,
    )
    oracle_verdict = (receipt.get("oracle") or {}).get("verdict", "UNKNOWN")

    # Phase 2: Structured ResearchClaims + RevisionController diff guard
    claim_res = _llm_author_structured_claims(
        client,
        run_id=run_id,
        chain_id=chain_id,
        start_attempt=attempt_idx + 1,
        question=topic["question"],
        hypothesis=hypothesis,
        main_expr=main_expr,
        challenge_expr=challenge_expr,
        receipt=receipt,
        max_revision_rounds=3,
    )
    calls += claim_res["interpret_calls"]
    total_cost += claim_res["cost_cny"]
    submitted = bool(claim_res["valid"])

    review_res: dict[str, Any] | None = None
    valid_complete = False
    failure_reason = ""
    if submitted:
        calls += 1
        review_res = _independent_llm_review(
            client,
            run_id=run_id,
            chain_id=chain_id,
            attempt_idx=client.ledger.next_attempt_index(f"{run_id}-review"),
            question=topic["question"],
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            receipt=receipt,
            report_md=claim_res["report_md"],
        )
        total_cost += review_res["cost_cny"]
        valid_complete = bool(oracle_verdict == OracleVerdict.VERIFIED.value and review_res["passed"])
        if not valid_complete:
            failure_reason = f"oracle={oracle_verdict}; review={review_res['issues'][:2]}"
        (LIVE_OUT / "exp2_reports").mkdir(parents=True, exist_ok=True)
        (LIVE_OUT / "exp2_reports" / f"{tid}_Q_report.md").write_text(claim_res["report_md"], encoding="utf-8")
    else:
        failure_reason = f"q_claims_failed: {claim_res['errors'][:2]}"

    return {
        "topic_id": tid,
        "arm": "Q_new",
        "run_id": run_id,
        "calls": calls,
        "cost_cny": round(total_cost, 6),
        "elapsed_s": round(time.monotonic() - t0, 2),
        "define_attempts": define_attempts,
        "define_errors": define_errors,
        "main_expr": main_expr,
        "challenge_expr": challenge_expr,
        "computed": True,
        "oracle_verdict": oracle_verdict,
        "semantics_q_passed": True,
        "interpret_calls": claim_res["interpret_calls"],
        "first_pass_claims": claim_res["first_pass"],
        "noop_interpret_calls": claim_res["noop_blocked_locally"],
        "submitted": submitted,
        "independent_review": review_res,
        "valid_complete": valid_complete,
        "failure_reason": failure_reason,
        "exploration_main_ic": (receipt.get("main") or {}).get("mean_ic"),
        "exploration_full_ic": (receipt.get("main") or {}).get("full_ic"),
        "exploration_excess_1x": (receipt.get("backtest") or {}).get("excess_1x"),
    }


def run_live_exp2_p_vs_q(client: DeepSeekQClient, evaluator: SplitResearchEvaluator) -> dict[str, Any]:
    """Interleaved 4-topic × (Frozen P05-P vs P05-Q) paired live cloud experiment."""
    ckpt_dir = LIVE_OUT / "exp2_runs"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    # Interleaved schedule: P->Q, Q->P, P->Q, Q->P
    schedule = [
        (FROZEN_NEW_SINGLE_ROUND_TOPICS[0], ["P", "Q"]),
        (FROZEN_NEW_SINGLE_ROUND_TOPICS[1], ["Q", "P"]),
        (FROZEN_NEW_SINGLE_ROUND_TOPICS[2], ["P", "Q"]),
        (FROZEN_NEW_SINGLE_ROUND_TOPICS[3], ["Q", "P"]),
    ]
    results: list[dict[str, Any]] = []
    for topic, order in schedule:
        for arm in order:
            cpath = ckpt_dir / f"{topic['id']}_{arm}.json"
            if cpath.is_file():
                rec = json.loads(cpath.read_text(encoding="utf-8"))
                print(f"  [Exp2-Live] Loaded checkpoint {topic['id']}-{arm}: valid={rec['valid_complete']}, cost=¥{rec['cost_cny']:.4f}", flush=True)
            else:
                print(f"  [Exp2-Live] Running {topic['id']}-{arm} (DeepSeek-V4.1-Flash non-thinking)...", flush=True)
                if arm == "P":
                    rec = run_exp2_single_p_arm(client=client, evaluator=evaluator, topic=topic)
                else:
                    rec = run_exp2_single_q_arm(client=client, evaluator=evaluator, topic=topic)
                _write_json(cpath, rec)
                print(
                    f"    -> done: computed={rec['computed']}, oracle={rec['oracle_verdict']}, submitted={rec['submitted']}, "
                    f"valid={rec['valid_complete']}, calls={rec['calls']}, noop={rec['noop_interpret_calls']}, cost=¥{rec['cost_cny']:.4f}",
                    flush=True,
                )
            results.append(rec)

    p_runs = [r for r in results if r["arm"] == "P_frozen"]
    q_runs = [r for r in results if r["arm"] == "Q_new"]
    out = {
        "experiment": "Live_Exp2_Paired_P_vs_Q",
        "executed_utc": _utc(),
        "model": PRIMARY_MODEL,
        "enable_thinking": False,
        "temperature": 0.4,
        "summary": {
            "P_frozen": {
                "runs": len(p_runs),
                "computed": sum(1 for r in p_runs if r["computed"]),
                "oracle_verified": sum(1 for r in p_runs if r["oracle_verdict"] == "VERIFIED"),
                "semantics_q_passed": sum(1 for r in p_runs if r["semantics_q_passed"]),
                "submitted": sum(1 for r in p_runs if r["submitted"]),
                "valid_complete": sum(1 for r in p_runs if r["valid_complete"]),
                "total_calls": sum(r["calls"] for r in p_runs),
                "total_interpret_calls": sum(r["interpret_calls"] for r in p_runs),
                "total_noop_interpret": sum(r["noop_interpret_calls"] for r in p_runs),
                "total_cost_cny": round(sum(r["cost_cny"] for r in p_runs), 6),
            },
            "Q_new": {
                "runs": len(q_runs),
                "computed": sum(1 for r in q_runs if r["computed"]),
                "oracle_verified": sum(1 for r in q_runs if r["oracle_verdict"] == "VERIFIED"),
                "semantics_q_passed": sum(1 for r in q_runs if r["semantics_q_passed"]),
                "submitted": sum(1 for r in q_runs if r["submitted"]),
                "valid_complete": sum(1 for r in q_runs if r["valid_complete"]),
                "first_pass_claims": sum(1 for r in q_runs if r.get("first_pass_claims")),
                "total_calls": sum(r["calls"] for r in q_runs),
                "total_interpret_calls": sum(r["interpret_calls"] for r in q_runs),
                "total_noop_blocked_locally": sum(r["noop_interpret_calls"] for r in q_runs),
                "total_cost_cny": round(sum(r["cost_cny"] for r in q_runs), 6),
            },
        },
        "runs": results,
    }
    _write_json(LIVE_OUT / "live_exp2_p_vs_q.json", out)
    return out


def _run_live_llm_autoresearch_arm(
    *,
    client: DeepSeekQClient,
    evaluator: SplitResearchEvaluator,
    theme: dict[str, Any],
    arm_mode: str,  # "single_round" | "independent_multistart" | "multi_round_autoresearch"
    max_rounds: int,
) -> dict[str, Any]:
    """Run one REAL LLM-driven AutoResearch arm on the real 2009–2025 CSI500 panel."""
    tid = theme["id"]
    research_id = f"live_{tid}_{arm_mode}"
    chain_id = research_id
    tree_dir = LIVE_OUT / "trees"
    tree_dir.mkdir(parents=True, exist_ok=True)
    tree = ResearchTree(research_id=research_id, goal=theme["question"], mode=f"live_llm_{arm_mode}")

    t_start = time.monotonic()
    attempt = client.ledger.next_attempt_index(research_id)
    total_calls_local = 0
    total_cost = 0.0
    novelty_blocks: list[dict[str, Any]] = []
    prior_formulas_blind: list[str] = []

    sys_proposer = (
        "你是自主量化研究员（QuantEvo P05-Q）。你在受控预算下进行多轮量化研究。\n"
        + Q_OPERATOR_MANUAL
        + "\n研究纪律：\n"
        "- 探索期间你只能看到 2010–2019 物理截断探索集的结果（2020–2025 留出集绝对不可见）。\n"
        "- 严禁重复完全相同的公式、严禁纯符号翻转（-expr）、严禁伪装成新机制的单纯窗口微调（如仅把 5 改成 10）；若做参数稳健性检验，必须把 action_kind 设为 parameter_sensitivity（每支最多 1 次）。\n"
        "- 每次必须提出结构真正不同的金融机制（例如：压降双周换手的中周期平滑、行业中性化 neutral、相对自身常态偏离、条件 where 非对称分解、与换手率/波动率/振幅的交互结构等）。\n"
        "- 仅输出严格 JSON 对象：\n"
        '{"stop": false, "stop_reason": "", "parent_id": null或"node-01", "action_kind": "initial|cost_mitigation|style_neutralization|asymmetry_decomposition|interaction_mechanism|parameter_sensitivity|independent_draw", '
        '"evidence_trigger": "触发本步探索的具体前轮证据（独立抽样写无前轮反馈）", "diff_from_parent": "相对父节点的结构差异", '
        '"hypothesis": "简洁可证伪中文经济假设", "method": "方法简述", "formula_main": "主表达式", "formula_challenge": "有区分度的同样本反证表达式"}'
    )

    for r_idx in range(1, max_rounds + 1):
        # Build strict arm-specific observation context
        if arm_mode == "independent_multistart":
            # Strictly BLIND to prior Exploration metrics & diagnostics! Only lists prior formulas so it draws distinct hypotheses.
            user_ctx = {
                "mode": "independent_multistart_baseline (NO prior exploration feedback visible)",
                "round": f"{r_idx} / {max_rounds}",
                "question": theme["question"],
                "already_tried_formulas_do_not_repeat": prior_formulas_blind,
                "instruction": "请提出一个与已尝试公式结构明显不同的全新独立假设和表达式对（禁止只改窗口或翻转符号）。",
            }
        elif arm_mode == "single_round" or not tree.nodes:
            user_ctx = {
                "mode": arm_mode,
                "round": f"{r_idx} / {max_rounds}",
                "question": theme["question"],
                "instruction": "请提出本主题的初始可证伪经济假设、主因子表达式与同样本反证表达式。",
            }
        else:
            # Multi-round evidence-guided: receives full Exploration diagnostics & ResearchMemory!
            history_nodes = []
            for n in tree.nodes:
                history_nodes.append({
                    "experiment_id": n.experiment_id,
                    "parent_id": n.parent_id,
                    "action_kind": n.action_kind,
                    "formula_main": n.formula_main,
                    "exploration_metrics": {
                        "mean_ic": n.main_result.get("mean_ic"),
                        "nw_t10": n.main_result.get("nw_t10"),
                        "partial_ic": n.main_result.get("partial_ic"),
                        "full_ic": n.main_result.get("full_ic"),
                        "full_ctrl_t10": n.main_result.get("full_ctrl_t10"),
                        "corr_vol10": n.main_result.get("corr_vol10"),
                        "corr_ret5": n.main_result.get("corr_ret5"),
                        "corr_low_turn60": n.main_result.get("corr_low_turn60"),
                        "excess_0x": (n.backtest_result or {}).get("excess_0x"),
                        "excess_1x": (n.backtest_result or {}).get("excess_1x"),
                        "excess_2x": (n.backtest_result or {}).get("excess_2x"),
                        "turnover": (n.backtest_result or {}).get("turnover"),
                    },
                    "diagnosis": n.new_information,
                })
            user_ctx = {
                "mode": "multi_round_evidence_guided_autoresearch",
                "round": f"{r_idx} / {max_rounds}",
                "question": theme["question"],
                "exploration_tree_so_far": history_nodes,
                "memory": tree.memory,
                "instruction": (
                    "请仔细分析上述探索集（2010–2019）真实诊断结果（重点关注：全控制残差是否衰减、最大风格重叠、换手是否过高导致 0x→1x 费后被吞噬、毛超额正负）。"
                    "然后决定：提出一个针对性、结构真正不同的下一轮研究分支（设置正确的 parent_id、evidence_trigger 和 diff_from_parent），"
                    "或者在已经找到强健候选 / 进一步探索价值不足时理性提前停止（stop=true）。"
                ),
            }

        round_msgs = [
            {"role": "system", "content": sys_proposer},
            {"role": "user", "content": json.dumps(user_ctx, ensure_ascii=False)},
        ]

        accepted_prop: dict[str, Any] | None = None
        round_calls = 0
        round_cost = 0.0
        t_node = time.monotonic()

        for repair_i in range(3):
            resp = client.chat(
                run_id=research_id,
                chain_id=chain_id,
                attempt_index=attempt,
                role=f"exp3_{arm_mode}_propose",
                enable_thinking=False,
                messages=round_msgs,
            )
            attempt += 1
            total_calls_local += 1
            round_calls += 1
            round_cost += resp["settlement"]["charged_cny"]
            total_cost += resp["settlement"]["charged_cny"]
            round_msgs.append({"role": "assistant", "content": resp["content"]})

            try:
                prop = extract_json_object(resp["content"])
                if bool(prop.get("stop")) and r_idx >= 2 and arm_mode == "multi_round_autoresearch":
                    tree.stop_reason = str(prop.get("stop_reason") or "模型基于探索证据主动理性提前停止")
                    if tree.nodes:
                        tree.nodes[-1].next_action = f"STOP: {tree.stop_reason}"
                    accepted_prop = {"_stopped": True}
                    break

                m_e = str(prop.get("formula_main") or "").strip()
                c_e = str(prop.get("formula_challenge") or "").strip()
                hyp = str(prop.get("hypothesis") or "").strip()
                act_kind = str(prop.get("action_kind") or ("initial" if r_idx == 1 else "mechanism_refinement")).strip()
                if arm_mode == "independent_multistart":
                    act_kind = f"independent_draw_{r_idx}"
                    prop["parent_id"] = None
                    prop["evidence_trigger"] = "无前轮反馈（独立抽样基线）"
                    prop["diff_from_parent"] = "相互独立的单轮抽样（不读取前轮实验反馈）"
                elif r_idx > 1 and not prop.get("parent_id"):
                    prop["parent_id"] = tree.nodes[-1].experiment_id

                # 1. Grammar + active temporal/observable semantics preflight
                compile_graph_q(m_e, c_e, ordered=True)
                check_semantics_q(question=theme["question"], main=m_e, challenge=c_e, hypothesis=hyp)
                # 2. AST structural skeleton novelty & anti-parameter-mining guard!
                nov = tree.check_novelty(
                    formula_main=m_e,
                    action_kind=act_kind,
                    parent_id=prop.get("parent_id"),
                    rationale=str(prop.get("diff_from_parent") or ""),
                )
                if not nov["allowed"]:
                    novelty_blocks.append({"round": r_idx, "repair": repair_i, **nov})
                    raise ValueError(f"防参数穷举守卫拦截 ({nov['code']}): {nov['reason']}")

                prop["action_kind"] = act_kind
                prop["formula_main"] = m_e
                prop["formula_challenge"] = c_e
                prop["hypothesis"] = hyp
                accepted_prop = prop
                break
            except Exception as exc:
                round_msgs.append({
                    "role": "user",
                    "content": f"提案被预检拦截：{str(exc)[:300]}。请提出符合算子规范且与历史结构真正不同的方案，仅输出 JSON。",
                })

        if not accepted_prop or accepted_prop.get("_stopped"):
            break

        exp_id = f"node-{r_idx:02d}"
        prior_formulas_blind.append(accepted_prop["formula_main"])

        # Execute strictly on physically truncated Exploration split (2010–2019)!
        receipt = evaluator.evaluate_on_split(
            split_name="exploration",
            question=theme["question"],
            hypothesis=accepted_prop["hypothesis"],
            main_expr=accepted_prop["formula_main"],
            challenge_expr=accepted_prop["formula_challenge"],
            history="current",
            min_names=40,
            run_backtest=True,
            verify_oracle=True,
        )
        diag = diagnose_exploration_receipt(receipt)

        node = ExperimentNode(
            research_id=research_id,
            experiment_id=exp_id,
            parent_id=accepted_prop.get("parent_id"),
            round_index=r_idx,
            goal=theme["question"],
            hypothesis=accepted_prop["hypothesis"],
            method=str(accepted_prop.get("method") or accepted_prop["action_kind"]),
            formula_main=accepted_prop["formula_main"],
            formula_challenge=accepted_prop["formula_challenge"],
            history="current",
            min_names=40,
            diff_from_parent=str(accepted_prop.get("diff_from_parent") or ""),
            action_kind=accepted_prop["action_kind"],
            data_snapshot=receipt["panel_sha256"],
            sample_split="exploration",
            main_result=receipt["main"],
            challenge_result=receipt["challenge"],
            backtest_result=receipt["backtest"] or {},
            oracle_status=receipt["oracle"]["verdict"],
            new_information=diag["summary"],
            evidence_trigger=str(accepted_prop.get("evidence_trigger") or ""),
            calls=round_calls,
            cost_cny=round(round_cost, 6),
            seconds=round(time.monotonic() - t_node, 2),
            status="active",
        )
        if node.parent_id:
            pnode = tree.get_node(node.parent_id)
            if pnode:
                pnode.next_action = f"分支探索 {exp_id} ({node.action_kind})"
        tree.add_node(node)
        tree.save(tree_dir / f"{research_id}_tree.json")
        print(
            f"      [{research_id}] {exp_id} ({node.action_kind}): exp_IC={node.main_result.get('mean_ic')}, "
            f"full_IC={node.main_result.get('full_ic')}, 1x={(node.backtest_result or {}).get('excess_1x')}, "
            f"turn={(node.backtest_result or {}).get('turnover')}, oracle={node.oracle_status}",
            flush=True,
        )

    # Validation ranking (2020–2022) on top-2 Exploration nodes -> Lock -> One-Shot Sealed Holdout (2023–2025)
    valid_nodes = [n for n in tree.nodes if n.status == "active" and n.oracle_status == "VERIFIED"]
    validation_results: dict[str, Any] = {}
    selected: ExperimentNode | None = None
    holdout_record = None
    claims_res: dict[str, Any] | None = None
    review_res: dict[str, Any] | None = None
    report_md = ""

    if valid_nodes:
        def _exp_rank(n: ExperimentNode) -> tuple[int, float]:
            fic = n.main_result.get("full_ic") or -1.0
            ft = n.main_result.get("full_ctrl_t10") or -9.0
            ex1 = (n.backtest_result or {}).get("excess_1x") or -1.0
            ic = n.main_result.get("mean_ic") or -1.0
            return (1 if (fic > 0 and ft >= 2.0) else 0, ic * 10.0 + fic * 15.0 + ex1 * 3.0)

        ranked = sorted(valid_nodes, key=_exp_rank, reverse=True)
        for cand in ranked[:2]:
            vr = evaluator.evaluate_on_split(
                split_name="validation",
                question=theme["question"],
                hypothesis=cand.hypothesis,
                main_expr=cand.formula_main,
                challenge_expr=cand.formula_challenge,
                history=cand.history,
                min_names=cand.min_names,
                run_backtest=True,
                verify_oracle=False,
            )
            validation_results[cand.experiment_id] = {
                "mean_ic": vr["main"].get("mean_ic"),
                "nw_t10": vr["main"].get("nw_t10"),
                "full_ic": vr["main"].get("full_ic"),
                "full_ctrl_t10": vr["main"].get("full_ctrl_t10"),
                "excess_0x": (vr["backtest"] or {}).get("excess_0x"),
                "excess_1x": (vr["backtest"] or {}).get("excess_1x"),
                "excess_2x": (vr["backtest"] or {}).get("excess_2x"),
                "turnover": (vr["backtest"] or {}).get("turnover"),
            }

        def _val_rank(n: ExperimentNode) -> float:
            vr = validation_results.get(n.experiment_id) or {}
            ic = vr.get("mean_ic") if vr.get("mean_ic") is not None else -1.0
            fic = vr.get("full_ic") if vr.get("full_ic") is not None else -1.0
            ex1 = vr.get("excess_1x") if vr.get("excess_1x") is not None else -1.0
            return ic * 10.0 + fic * 15.0 + ex1 * 3.0

        selected = max(ranked[:2], key=_val_rank)
        selected.status = "selected"
        tree.selected_experiment_id = selected.experiment_id
        for other in valid_nodes:
            if other.experiment_id != selected.experiment_id:
                other.status = "pruned"

        lock = CandidateLock.create(
            research_id=research_id,
            selected_experiment_id=selected.experiment_id,
            question=theme["question"],
            hypothesis=selected.hypothesis,
            main_expr=selected.formula_main,
            challenge_expr=selected.formula_challenge,
            history=selected.history,
            min_names=selected.min_names,
            direction=1,
            selection_rationale=(
                f"Live LLM ({PRIMARY_MODEL}) selected {selected.experiment_id} ({selected.action_kind}) "
                f"from {len(tree.nodes)} exploration nodes via Exploration (2010–2019) + Validation (2020–2022)."
            ),
            total_exploration_trials=len(tree.nodes),
        )
        holdout_record = evaluator.open_sealed_holdout_once(lock)
        tree.sealed_holdout_record = holdout_record

        # Have DeepSeek-V4.1-Flash author structured claims for the sealed holdout receipt
        claims_res = _llm_author_structured_claims(
            client,
            run_id=research_id,
            chain_id=chain_id,
            start_attempt=attempt,
            question=theme["question"],
            hypothesis=selected.hypothesis,
            main_expr=selected.formula_main,
            challenge_expr=selected.formula_challenge,
            receipt=holdout_record["result"],
            max_revision_rounds=3,
        )
        attempt = claims_res["next_attempt"]
        total_calls_local += claims_res["interpret_calls"]
        total_cost += claims_res["cost_cny"]
        report_md = claims_res["report_md"]

        if claims_res["valid"] and report_md:
            review_res = _independent_llm_review(
                client,
                run_id=research_id,
                chain_id=chain_id,
                attempt_idx=client.ledger.next_attempt_index(f"{research_id}-review"),
                question=theme["question"],
                main_expr=selected.formula_main,
                challenge_expr=selected.formula_challenge,
                receipt=holdout_record["result"],
                report_md=report_md,
            )
            total_calls_local += 1
            total_cost += review_res["cost_cny"]

    tree.save(tree_dir / f"{research_id}_tree.json")
    (tree_dir / f"{research_id}_tree.md").write_text(tree.render_markdown_tree(), encoding="utf-8")
    if report_md:
        (tree_dir / f"{research_id}_report.md").write_text(report_md, encoding="utf-8")

    run_bundle = {
        "research_id": research_id,
        "mode": f"live_llm_{arm_mode}",
        "policy": f"live_{PRIMARY_MODEL}_non_thinking",
        "total_seconds": round(time.monotonic() - t_start, 2),
        "total_llm_calls": total_calls_local,
        "total_llm_cost_cny": round(total_cost, 6),
        "tree": tree.to_dict(),
        "validation_results": validation_results,
        "novelty_blocks": novelty_blocks,
        "claims_validation": {
            "passed": bool(claims_res and claims_res["valid"]),
            "valid": bool(claims_res and claims_res["valid"]),
            "first_pass": bool(claims_res and claims_res["first_pass"]),
            "noop_blocked_locally": (claims_res or {}).get("noop_blocked_locally", 0),
        },
        "independent_review": review_res,
    }
    ev_mat = evaluate_autoresearch_run(run_bundle)
    # Override dimension D & E with actual live LLM call/cost/review totals
    ev_mat["dimension_D_efficiency"]["llm_calls"] = total_calls_local
    ev_mat["dimension_D_efficiency"]["llm_cost_cny"] = round(total_cost, 6)
    ev_mat["dimension_E_verified_delivery"]["independent_review_passed"] = bool(review_res and review_res.get("passed"))
    ev_mat["dimension_E_verified_delivery"]["note"] = (
        f"Live cloud autonomous execution by {PRIMARY_MODEL} (enable_thinking=False, temperature=0.4) "
        "on real 2009–2025 CSI500 panel with physical Exploration/Validation/Sealed-Holdout isolation."
    )
    run_bundle["evaluation"] = ev_mat
    return run_bundle


def run_live_exp3_autoresearch(client: DeepSeekQClient, evaluator: SplitResearchEvaluator) -> dict[str, Any]:
    """Run real LLM 3-Arm AutoResearch on 2 independent themes with per-arm checkpointing."""
    ckpt_dir = LIVE_OUT / "exp3_arms"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    theme_reports = []

    for theme in AUTORESEARCH_THEMES:
        tid = theme["id"]
        arm_specs = [
            ("single_round", 1),
            ("independent_multistart", 4),
            ("multi_round_autoresearch", 4),
        ]
        arms_out: dict[str, Any] = {}
        for arm_name, max_r in arm_specs:
            cpath = ckpt_dir / f"{tid}_{arm_name}.json"
            if cpath.is_file():
                bundle = json.loads(cpath.read_text(encoding="utf-8"))
                print(f"  [Exp3-Live] Loaded checkpoint {tid}/{arm_name}: selected={bundle['tree'].get('selected_experiment_id')}, cost=¥{bundle['total_llm_cost_cny']:.4f}", flush=True)
            else:
                print(f"  [Exp3-Live] Running {tid} / {arm_name} (max_rounds={max_r}, DeepSeek-V4.1-Flash)...", flush=True)
                bundle = _run_live_llm_autoresearch_arm(
                    client=client,
                    evaluator=evaluator,
                    theme=theme,
                    arm_mode=arm_name,
                    max_rounds=max_r,
                )
                _write_json(cpath, bundle)
                c = bundle["evaluation"]["dimension_C_financial_quality"]
                print(
                    f"    -> done {tid}/{arm_name}: selected={bundle['tree'].get('selected_experiment_id')}, "
                    f"holdout_IC={c['holdout_mean_ic']}, full_IC={c['holdout_full_ic']}, 1x={c['holdout_excess_1x']}, "
                    f"turn={c['holdout_turnover']}, calls={bundle['total_llm_calls']}, cost=¥{bundle['total_llm_cost_cny']:.4f}",
                    flush=True,
                )
            arms_out[arm_name] = {
                "evaluation": bundle["evaluation"],
                "selected": bundle["tree"].get("selected_experiment_id"),
                "stop_reason": bundle["tree"].get("stop_reason"),
                "novelty_blocks": bundle["novelty_blocks"],
                "claims_validation": bundle["claims_validation"],
                "independent_review": bundle["independent_review"],
                "validation_results": bundle["validation_results"],
                "nodes_summary": [
                    {
                        "experiment_id": n["experiment_id"],
                        "parent_id": n["parent_id"],
                        "action_kind": n["action_kind"],
                        "status": n["status"],
                        "oracle_status": n["oracle_status"],
                        "formula_main": n["formula_main"],
                        "evidence_trigger": n["evidence_trigger"],
                        "diff_from_parent": n["diff_from_parent"],
                        "exploration_mean_ic": (n.get("main_result") or {}).get("mean_ic"),
                        "exploration_nw_t10": (n.get("main_result") or {}).get("nw_t10"),
                        "exploration_full_ic": (n.get("main_result") or {}).get("full_ic"),
                        "exploration_full_t": (n.get("main_result") or {}).get("full_ctrl_t10"),
                        "exploration_excess_0x": (n.get("backtest_result") or {}).get("excess_0x"),
                        "exploration_excess_1x": (n.get("backtest_result") or {}).get("excess_1x"),
                        "exploration_turnover": (n.get("backtest_result") or {}).get("turnover"),
                    }
                    for n in bundle["tree"]["nodes"]
                ],
            }
        theme_reports.append({
            "theme_id": tid,
            "title": theme["title"],
            "question": theme["question"],
            "arms": arms_out,
        })

    out = {
        "experiment": "Live_Exp3_Real_LLM_Bounded_AutoResearch",
        "executed_utc": _utc(),
        "model": PRIMARY_MODEL,
        "enable_thinking": False,
        "temperature": 0.4,
        "split_protocol": SPLIT_SPEC,
        "historical_exposure_disclosure": HISTORICAL_EXPOSURE_AUDIT,
        "themes": theme_reports,
    }
    _write_json(LIVE_OUT / "live_exp3_autoresearch.json", out)
    return out


def run_live_thinking_spot_checks(client: DeepSeekQClient) -> dict[str, Any]:
    """Run 2 controlled Thinking spot-checks (32,768 reserve) vs identical Non-Thinking controls."""
    cpath = LIVE_OUT / "live_thinking_spot_checks.json"
    if cpath.is_file():
        print("  [Thinking-SpotCheck] Loaded checkpoint.", flush=True)
        return json.loads(cpath.read_text(encoding="utf-8"))

    cases = [
        {
            "id": "spot1_lower_shadow_confound",
            "title": "下影线与换手率混淆诊断",
            "prompt": (
                "已知真实中证 500 2023–2025 留出期证据：\n"
                "- 主因子 `neutral(rolling_mean(lower_shadow, 20) - rolling_mean(ts_rank(turn, 60), 20))`：RankIC=+0.01794 (t=3.05)，全控残差 IC=+0.00173 (t=0.37)，毛超额 +2.35%，1x 费后 -1.19%，换手 13.58x。\n"
                "- 同样本反证 `neutral(-rolling_mean(ts_rank(turn, 60), 20))`：RankIC=+0.01768 (t=2.91)。\n"
                "请严格依据上述聚合证据，给出简洁中文结构化诊断（不超过 350 字）：(1) 下影线是否提供了独立于换手率分位的增量信息？(2) 下一步若继续探索应设计何种反证或直接停止？禁止编造未给指标或过度因果归因。"
            ),
        },
        {
            "id": "spot2_dispersion_style_cost_tradeoff",
            "title": "日内离散度：风格纯净度与换手成本权衡",
            "prompt": (
                "已知真实中证 500 探索集（2010–2019）与验证集（2020–2022）证据：\n"
                "- 候选 A（20 日行业中性日内离散）：探索 full_ic=+0.01164 (t=4.31), corr_vol10=-0.658, 换手 11.5x；验证 1x=+3.97%, 2x=+0.86%, 换手 10.2x。\n"
                "- 候选 B（5 日日内离散相对自身 60 日常态偏离，行业中性）：探索 full_ic=+0.01237 (t=7.21), corr_vol10=-0.182, 换手 20.4x；验证毛超额 +5.16%, 1x=-1.51%, 换手 21.9x。\n"
                "请给出简洁中文结构化诊断（不超过 350 字）：(1) 为什么候选 B 风格更纯净但费后更差？(2) 若在不触碰留出集的前提下提出下一轮改造方案，具体应改信号平滑还是组合缓冲？"
            ),
        },
    ]

    comparisons = []
    for idx, case in enumerate(cases, start=1):
        print(f"  [Thinking-SpotCheck] Running {case['id']} (non-thinking vs thinking @ 32k reserve)...", flush=True)
        r_off = client.chat(
            run_id=f"spot-{case['id']}-off",
            chain_id="thinking_spot_checks",
            attempt_index=idx * 2 - 1,
            role="spot_check_non_thinking",
            enable_thinking=False,
            messages=[{"role": "user", "content": case["prompt"]}],
            per_chain_cap_override_micro=1_200_000,
        )
        r_on = client.chat(
            run_id=f"spot-{case['id']}-on",
            chain_id="thinking_spot_checks",
            attempt_index=idx * 2,
            role="spot_check_thinking_32k",
            enable_thinking=True,
            messages=[{"role": "user", "content": case["prompt"]}],
            per_chain_cap_override_micro=1_200_000,
        )
        comparisons.append({
            "case_id": case["id"],
            "title": case["title"],
            "non_thinking": {
                "status": r_off["status"],
                "elapsed_s": r_off["elapsed_s"],
                "reserved_micro": r_off["reserved_micro"],
                "charged_micro": r_off["settlement"]["charged_micro"],
                "charged_cny": r_off["settlement"]["charged_cny"],
                "prompt_tokens": r_off["settlement"]["prompt_tokens"],
                "completion_tokens": r_off["settlement"]["completion_tokens"],
                "reasoning_tokens": r_off["settlement"]["reasoning_tokens"],
                "breaker_tripped": r_off["settlement"]["breaker_tripped"],
                "answer_excerpt": r_off["content"][:800],
            },
            "thinking_32k_reserve": {
                "status": r_on["status"],
                "elapsed_s": r_on["elapsed_s"],
                "reserved_micro": r_on["reserved_micro"],
                "charged_micro": r_on["settlement"]["charged_micro"],
                "charged_cny": r_on["settlement"]["charged_cny"],
                "prompt_tokens": r_on["settlement"]["prompt_tokens"],
                "completion_tokens": r_on["settlement"]["completion_tokens"],
                "reasoning_tokens": r_on["settlement"]["reasoning_tokens"],
                "breaker_tripped": r_on["settlement"]["breaker_tripped"],
                "answer_excerpt": r_on["content"][:800],
            },
        })
        print(
            f"    -> off: ¥{r_off['settlement']['charged_cny']:.5f} ({r_off['elapsed_s']}s) | "
            f"on: ¥{r_on['settlement']['charged_cny']:.5f} ({r_on['elapsed_s']}s, reasoning_tok={r_on['settlement']['reasoning_tokens']}, breaker={r_on['settlement']['breaker_tripped']})",
            flush=True,
        )

    out = {
        "experiment": "Live_Thinking_SpotCheck_32k_Reserve",
        "executed_utc": _utc(),
        "model": PRIMARY_MODEL,
        "thinking_reasoning_reserve_tokens": 32768,
        "comparisons": comparisons,
    }
    _write_json(cpath, out)
    return out


def main() -> int:
    LIVE_OUT.mkdir(parents=True, exist_ok=True)
    vault_dir = LIVE_OUT / "holdout_vault"
    vault_dir.mkdir(parents=True, exist_ok=True)

    ledger = SharedBillingLedgerQ(global_cap_cny=8.0, per_chain_cap_cny=2.0)
    client = DeepSeekQClient(ledger=ledger, temperature=0.4, max_tokens=4096, timeout_s=150.0)
    evaluator = SplitResearchEvaluator(repo_root=ROOT, vault_dir=vault_dir, enable_v2_backtest=True)

    print(f"[P05-Q Live Plan B] Authorized cap=¥{ledger.global_cap_micro/1e6:.2f}, model={PRIMARY_MODEL} (live catalog verified)", flush=True)
    print("[P05-Q Live Plan B] Part 1/3: Live Experiment 2 (4 new topics x Frozen P vs Q, interleaved)...", flush=True)
    e2 = run_live_exp2_p_vs_q(client, evaluator)

    print("[P05-Q Live Plan B] Part 2/3: Live Experiment 3 (2 themes x 3 arms real LLM AutoResearch)...", flush=True)
    e3 = run_live_exp3_autoresearch(client, evaluator)

    print("[P05-Q Live Plan B] Part 3/3: Controlled Thinking Spot-Checks (32k reserve vs non-thinking)...", flush=True)
    th = run_live_thinking_spot_checks(client)

    summary = {
        "plan": "Plan_B_Full_Live_Cloud_Control",
        "executed_utc": _utc(),
        "model": PRIMARY_MODEL,
        "ledger_summary": ledger.summary(),
        "exp2_summary": e2["summary"],
        "exp3_themes_completed": len(e3["themes"]),
        "thinking_spot_checks_completed": len(th["comparisons"]),
    }
    _write_json(LIVE_OUT / "live_plan_b_summary.json", summary)
    print(f"[P05-Q Live Plan B] ALL DONE! Ledger summary: {json.dumps(summary['ledger_summary'], ensure_ascii=False)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
