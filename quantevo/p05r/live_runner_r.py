"""P05-R One-Command Authorized Live Cloud A0/A1/A2/A3 (+ Ablations A3-B/A3-C & Dev Regression) Runner.

STRICT AUTHORIZATION GATE:
- Refuses to start unless fresh `P05R_AUTHORIZED` (>0 and <=10.0) and
  `P05R_PRIOR_CONFIRMED=19723756` are explicitly set by the project owner.
- NEVER inherits P05-Q remaining authorization (`¥7.369342`) and NEVER touches
  `.lab/p05p/ledger/shared.sqlite3` or `.lab/p05q/ledger/shared.sqlite3`.
- Writes exclusively to isolated `.lab/p05r/ledger/shared.sqlite3` and `experiments/p05r/live_cloud/`.

Experimental Fairness Guarantees (Task 3):
- All arms (`A0_SingleRound`, `A1_IndependentMultistart`, `A2_Q0_EvidenceGuided`,
  `A3_R1_ShadowCandidate`, plus `A3B_StructuredRecovery` & `A3C_InfoGainAntiAnchor` in Extended mode)
  start from the EXACT SAME shared initial node `node-01` per task!
- Identical `max_rounds=4`, `max_calls=14`, `max_heavy_evals=4`, `max_tokens=4096`,
  `temperature=0.4`, `enable_thinking=False`, `DeepSeek-V4.1-Flash`.
- Every accepted AND rejected model proposal is logged in `FullResearchTreeR` with exact token & micro-CNY costs.
- Validation & Sealed Holdout BOTH run `full_universe_verified` Oracle + dual prefix causality +
  purge-safe V2 backtest (`E_R`), and independent reviews enforce strict `parse_strict_bool` +
  canonical full evidence bundle (`build_canonical_evidence_bundle`).
- Granular per-arm checkpointing guarantees crash/network resume with ZERO duplicate spend or holdout re-open!
"""
from __future__ import annotations

import os
for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any

from quantevo.p05q.autoresearch import diagnose_exploration_receipt
from quantevo.p05q.claims import ResearchClaim, RevisionController, compile_structured_report
from quantevo.p05q.grammar import check_semantics_q, compile_graph_q
from quantevo.p05q.holdout import CandidateLock
from quantevo.p05q.live_cloud import Q_OPERATOR_MANUAL
from quantevo.p05q.llm_client import DeepSeekQClient, SharedBillingLedgerQ, extract_json_object
from quantevo.p05q.research_tree import ExperimentNode

from . import DB, EVALUATOR_VERSION_R, OUT, PRIMARY_MODEL, PRIOR_K_TO_Q_MICRO, ROOT
from .audit_p05q import run_full_p05q_independent_audit
from .evaluator_r import (
    UnifiedEvaluatorR,
    build_canonical_evidence_bundle,
    compute_acceptance_stages,
    score_candidate_r,
)
from .experiment_r import (
    PREREGISTRATION_R,
    check_p05r_authorization,
    evaluate_promotion_decision,
    paired_task_statistics,
)
from .rsi_loop_r import (
    HarnessSpecR,
    build_structured_error_recovery_feedback,
    format_cost_and_ast_diagnostic_block,
    generate_single_mechanism_candidates,
    get_frozen_q0_harness,
)
from .strict_types import (
    extract_ast_complexity,
    safe_finite_float,
    validate_proposal_payload,
    validate_reviewer_payload,
)
from .tasks_r import DEV_TASKS_R, FROZEN_EVAL_TASKS_R
from .trajectory import FullResearchTreeR, ProposalAttempt


LIVE_OUT_R = OUT / "live_cloud"


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


class SharedBillingLedgerR(SharedBillingLedgerQ):
    """P05-R isolated atomic SQLite ledger enforcing fresh P05-R authorization (never inherits P05-Q)."""

    def __init__(self, db_path: Path | None = None, *, global_cap_cny: float | None = None, per_chain_cap_cny: float = 1.6):
        auth = check_p05r_authorization()
        if not auth["authorized"]:
            raise PermissionError("P05-R authorization required: " + " | ".join(auth["blockers"]))
        authorized_cny = float(auth["authorized_cny"])
        cap_cny = authorized_cny if global_cap_cny is None else min(float(global_cap_cny), authorized_cny)
        if cap_cny <= 0.0 or cap_cny > 10.0:
            raise PermissionError(f"P05-R cap {cap_cny} CNY outside approved (0, 10.0] ceiling.")
        target_db = Path(db_path) if db_path else DB
        low = str(target_db).lower()
        if "p05p" in low or "p05q" in low:
            raise PermissionError("Refusing to open historical P05-P or P05-Q ledger for write.")
        self.db_path = target_db
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = int(round(cap_cny * 1_000_000))
        self.per_chain_cap_micro = int(round(per_chain_cap_cny * 1_000_000))
        self._init_db()

    def summary(self) -> dict[str, Any]:
        s = super().summary()
        s["ledger_label"] = "p05r/ledger/shared.sqlite3"
        return s


def _chat_with_transient_retry(
    client: DeepSeekQClient,
    *,
    run_id: str,
    chain_id: str,
    role: str,
    messages: list[dict[str, str]],
    max_transport_retries: int = 2,
) -> tuple[dict[str, Any], float]:
    """Invoke `client.chat` with bounded retry on transient 429/5xx/timeout; accumulate ALL settled costs."""
    acc_cost = 0.0
    last_resp: dict[str, Any] | None = None
    for t_i in range(max_transport_retries + 1):
        resp = client.chat(
            run_id=run_id,
            chain_id=chain_id,
            attempt_index=client.ledger.next_attempt_index(run_id),
            role=role,
            enable_thinking=False,
            messages=messages,
        )
        acc_cost += float((resp.get("settlement") or {}).get("charged_cny") or 0.0)
        last_resp = resp
        st = str(resp.get("status") or "")
        if st == "ok":
            return resp, acc_cost
        if st in ("http_429", "http_500", "http_502", "http_503", "http_504", "timeout", "transport_error") and t_i < max_transport_retries:
            time.sleep(3.0 * (t_i + 1))
            continue
        break
    assert last_resp is not None
    return last_resp, acc_cost


def _strict_independent_review_r(
    client: DeepSeekQClient,
    *,
    run_id: str,
    chain_id: str,
    question: str,
    canonical_bundle: dict[str, Any],
    report_md: str,
) -> dict[str, Any]:
    """Unified independent review using IDENTICAL canonical evidence bundle + strict boolean parsing."""
    sys_prompt = (
        "你是独立的量化研究金融与语义终审专家（P05-R 统一协议 E_R）。\n"
        "重要说明：\n"
        "1. 你收到的 canonical_evidence_bundle 与报告程序事实表来自完全相同的单一可信源，包含全部 main.*、challenge.*、bt.*、"
        "主/反证独立回看窗口（lookback_main / lookback_challenge / lookback_joint）、反证语义判定与双轨 Oracle 状态。\n"
        "2. 报告作者在定性论断中按规定不重复手写小数，具体数值以程序签名表为准；只要定性方向、显著性、残差衰减、反证语义与成本拖累忠实于签名表，即视为通过，绝不因正文未抄写小数而拒稿。\n"
        "3. 诚实证伪无效假设（verdict=rejects 且报告如实指出未通过门槛与局限）同样应判为通过。\n"
        "4. 仅输出严格 JSON 对象，且 pass_finance 与 pass_semantics 必须是原生 JSON 布尔值 true 或 false（绝不用字符串）：\n"
        '{"pass_finance": true, "pass_semantics": true, "issues": [], "summary": "简洁中文终审结论"}'
    )
    payload = json.dumps(
        {
            "question": question,
            "canonical_evidence_bundle": canonical_bundle,
            "submitted_report_markdown": report_md[:7000],
        },
        ensure_ascii=False,
    )
    resp, total_cost = _chat_with_transient_retry(
        client,
        run_id=f"{run_id}-review",
        chain_id=chain_id,
        role="independent_reviewer_r",
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": payload},
        ],
    )
    try:
        raw = extract_json_object(resp["content"])
        validated = validate_reviewer_payload(raw)
        return {
            "status": "ok",
            **validated,
            "cost_cny": round(total_cost, 6),
            "elapsed_s": resp["elapsed_s"],
        }
    except Exception as exc:
        return {
            "status": "schema_error",
            "pass_finance": False,
            "pass_semantics": False,
            "passed": False,
            "issues": [f"strict_reviewer_validation_failed: {exc}"],
            "summary": resp["content"][:200],
            "cost_cny": round(total_cost, 6),
            "elapsed_s": resp["elapsed_s"],
        }


def _propose_valid_node_r(
    *,
    client: DeepSeekQClient,
    tree: FullResearchTreeR,
    harness: HarnessSpecR,
    task: dict[str, Any],
    chain_id: str,
    round_index: int,
    sees_prior_feedback: bool,
    max_retries: int = 3,
) -> tuple[dict[str, Any] | None, float]:
    """Request one proposal with full rejected+accepted telemetry in `FullResearchTreeR`."""
    sys_prompt = (
        "你是自主量化研究员（P05-R 受控实验协议 E_R）。你只能阅读 2010–2019 探索集回执，不可访问验证集或留出集。\n"
        + Q_OPERATOR_MANUAL
        + harness.prompt_suffix
        + "\n输出严格单个 JSON 对象（不要任何多余正文），格式：\n"
        '{"stop": false, "stop_reason": "", "parent_id": "node-01或null", "action_kind": "简短机制动作名", '
        '"evidence_trigger": "依据的历史探索集证据", "diff_from_parent": "与父节点差异", '
        '"hypothesis": "中文金融假设", "method": "方法简述", "formula_main": "...", "formula_challenge": "...", '
        '"countertest_purpose": "robustness|competition|direction|negative_control|placebo|incremental", '
        '"countertest_expected": "positive|negative|null", "complexity_justification": ""}\n'
        "严格要求：`stop` 必须是原生 JSON 布尔值 true 或 false；`formula_main` 与 `formula_challenge` 必须不同且仅在最外层使用至多一个截面算子（rank/neutral/cs_zscore）。"
    )

    if round_index == 1 or not tree.nodes:
        user_body = (
            f"研究任务（{task.get('category_zh', '量化研究')}）：{task['question']}\n"
            f"反证方向参考：{task.get('expected_countertest_guidance', '设计有金融区分度的竞争或方向反证')}\n"
            "请提出第 1 轮可证伪的初始主因子与具有明确金融语义的反证因子。"
        )
    elif not sees_prior_feedback:
        used_sigs = [f"- {n.experiment_id}: {n.formula_main}" for n in tree.nodes]
        user_body = (
            f"研究任务：{task['question']}\n"
            "【独立多起点模式 A1】仅提供已尝试公式清单用于去重，不提供任何前序绩效指标。\n"
            "已尝试主表达式：\n" + "\n".join(used_sigs) + "\n"
            "请提出一个与上述公式实质不同的独立研究假设与主/反证表达式（`parent_id` 设为 null）。"
        )
    else:
        prior_blocks = []
        diag_nodes = []
        for n in tree.nodes:
            m = n.main_result or {}
            bt = n.backtest_result or {}
            diag = diagnose_exploration_receipt({"main": m, "backtest": bt})
            prior_blocks.append(
                f"- {n.experiment_id} (action={n.action_kind}, parent={n.parent_id}): main=`{n.formula_main}` | "
                f"mean_ic={m.get('mean_ic')}, full_ic={m.get('full_ic')}, full_t={m.get('full_ctrl_t10')}, "
                f"0x={bt.get('excess_0x')}, 1x={bt.get('excess_1x')}, turn={bt.get('turnover')} | 诊断={diag}"
            )
            diag_nodes.append({
                "experiment_id": n.experiment_id,
                "formula_main": n.formula_main,
                "exploration_full_ic": m.get("full_ic"),
                "exploration_excess_0x": bt.get("excess_0x"),
                "exploration_excess_1x": bt.get("excess_1x"),
                "exploration_turnover": bt.get("turnover"),
            })
        extra_diag = ""
        if harness.diagnostic_feedback_mode == "cost_and_ast_telemetry":
            extra_diag = "\n\n" + format_cost_and_ast_diagnostic_block(diag_nodes)
        user_body = (
            f"研究任务：{task['question']}\n"
            f"当前进入第 {round_index} 轮探索（上限 4 轮）。探索集（2010–2019）已有节点证据：\n"
            + "\n".join(prior_blocks)
            + extra_diag
            + "\n请根据上述真实探索集证据提出下一轮改进提案（或若已充分证伪则设置 `stop: true` 并写明 `stop_reason`）。"
        )

    msgs: list[dict[str, str]] = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": user_body},
    ]
    total_cost = 0.0
    for retry in range(max_retries):
        att_id = f"att-r{round_index:02d}-{retry}"
        resp, call_cost = _chat_with_transient_retry(
            client,
            run_id=f"{tree.research_id}-r{round_index}",
            chain_id=chain_id,
            role=f"propose_{harness.single_mechanism_tag}",
            messages=msgs,
        )
        total_cost += call_cost
        raw_txt = resp["content"]
        settled = resp.get("settlement") or {}
        pt = int(settled.get("prompt_tokens") or 0)
        ct = int(settled.get("completion_tokens") or 0)

        try:
            obj = extract_json_object(raw_txt)
            prop = validate_proposal_payload(obj)
            # Enforce A3-C single-mechanism 5-question reflection schema on rounds >= 2
            if harness.reflection_required and round_index >= 2 and not prop["stop"]:
                refl = prop.get("reflection")
                if not isinstance(refl, dict) or not any(str(refl.get(k) or "").strip() for k in ("evidence_gained", "discriminating_plan")):
                    raise ValueError(
                        "A3-C reflection_required: 第 2 轮起必须附带非空 `reflection` 对象（含 evidence_gained / weakened_or_supported / biggest_unknown / discriminating_plan / stop_trigger）。"
                    )
        except Exception as exc:
            err = f"schema_or_type_error: {exc}"
            fb = f"JSON 结构、反射字段或严格布尔校验失败：{err}。请重新输出严格 JSON。"
            tree.record_attempt(ProposalAttempt(
                attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=None,
                action_kind="parse_failed", raw_proposal=raw_txt[:1500], status="rejected_schema",
                rejection_reason=err, feedback_given=fb,
                prompt_tokens=pt, completion_tokens=ct,
                cost_cny=round(call_cost, 6), elapsed_s=float(resp["elapsed_s"]),
            ))
            msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": fb}])
            continue

        if prop["stop"]:
            tree.record_attempt(ProposalAttempt(
                attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=prop.get("parent_id"),
                action_kind="stop", raw_proposal=raw_txt[:1500], status="early_stop",
                rejection_reason=prop["stop_reason"],
                prompt_tokens=pt, completion_tokens=ct,
                cost_cny=round(call_cost, 6), elapsed_s=float(resp["elapsed_s"]),
            ))
            return prop, round(total_cost, 6)

        f_main, f_chal = prop["formula_main"], prop["formula_challenge"]
        try:
            compile_graph_q(f_main, f_chal, ordered=True)
            check_semantics_q(question=task["question"], main=f_main, challenge=f_chal, hypothesis=prop["hypothesis"])
            nov = tree.check_novelty(
                formula_main=f_main,
                action_kind=prop["action_kind"],
                parent_id=prop.get("parent_id"),
                rationale=prop.get("diff_from_parent", ""),
            )
            if not nov["allowed"]:
                raise ValueError(f"novelty_guard_rejected: {nov['reason']}")
        except Exception as exc:
            err = str(exc)
            status = (
                "rejected_novelty" if "novelty_guard" in err
                else "rejected_semantics" if "Temporal" in err or "semantics" in err.lower()
                else "rejected_syntax"
            )
            fb = (
                build_structured_error_recovery_feedback(err, f_main)
                if harness.error_recovery_mode == "structured_simplification"
                else f"预检失败：{err}。请修正表达式后重新输出合法 JSON。"
            )
            tree.record_attempt(ProposalAttempt(
                attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=prop.get("parent_id"),
                action_kind=prop["action_kind"], raw_proposal=raw_txt[:1500], formula_main=f_main, formula_challenge=f_chal,
                hypothesis=prop["hypothesis"], countertest_purpose=prop["countertest_purpose"],
                countertest_expected=prop["countertest_expected"], status=status, rejection_reason=err,
                feedback_given=fb, prompt_tokens=pt, completion_tokens=ct,
                cost_cny=round(call_cost, 6), elapsed_s=float(resp["elapsed_s"]),
            ))
            msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": fb}])
            continue

        prop["_attempt_meta"] = {
            "attempt_id": att_id,
            "retry_index": retry,
            "raw_proposal": raw_txt[:1500],
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "cost_cny": round(call_cost, 6),
            "elapsed_s": float(resp["elapsed_s"]),
        }
        return prop, round(total_cost, 6)

    return None, round(total_cost, 6)


def _generate_claims_and_review_r(
    *,
    client: DeepSeekQClient,
    run_id: str,
    chain_id: str,
    task: dict[str, Any],
    selected: ExperimentNode,
    holdout_receipt: dict[str, Any],
    report_path: Path,
    max_revision_rounds: int = 2,
) -> tuple[dict[str, Any], dict[str, Any], float]:
    """Generate structured ResearchClaims with RevisionController diff guard, compile report, and run strict review."""
    bundle = build_canonical_evidence_bundle(
        receipt=holdout_receipt,
        main_expr=selected.formula_main,
        challenge_expr=selected.formula_challenge,
        history=selected.history,
        min_names=selected.min_names,
    )
    signed_facts = bundle["signed_facts"]
    available_refs = sorted(signed_facts.keys())
    ctrl = RevisionController(max_revisions=max_revision_rounds + 1)

    sys_prompt = (
        "你是严谨的量化研究员（P05-R 统一协议 E_R）。签名统计表与门禁裁决由程序自动生成，你只需输出结构化研究论断 JSON。\n"
        "严格遵守：\n"
        '1. 仅输出 JSON 对象：{"claims": [{"claim_id": "c1", "claim_type": "...", "statement": "...", "evidence_refs": ["main.mean_ic"], "confidence": "high|medium|low", "scope": "...", "limitations": "..."}]}\n'
        "2. 合法 claim_type 仅限：hypothesis, conditional_assumption, empirical_fact, mechanism_interpretation, competing_explanation, limitation, future_test, unknown。\n"
        "3. 至少包含 4 条论断，覆盖 hypothesis、empirical_fact（须忠实反映主项 IC、全控制残差 full_ic 正负与显著性、1x/2x 成本超额与换手负担）、competing_explanation（结合反证语义 countertest_semantics）与 limitation。\n"
        "4. evidence_refs 必须严格从给定 available_refs 中选取；禁止在 empirical_fact/mechanism_interpretation 的 statement 中手写任意小数或百分数。\n"
        "5. empirical_fact 严禁使用“主要来自/证明唯一机制”等越界因果词；若 verdict=rejects 不可声称全部通过；corr_low_turn60<0 指向更高原始换手，>0 指向更低换手。\n"
        "6. 若收到定向修订反馈，仅修改报错的 claim_id，确保产生实质文本改动。"
    )
    messages: list[dict[str, str]] = [
        {"role": "system", "content": sys_prompt},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "question": task["question"],
                    "selected_hypothesis": selected.hypothesis,
                    "available_refs": available_refs,
                    "canonical_evidence_bundle": bundle,
                },
                ensure_ascii=False,
            ),
        },
    ]

    total_cost = 0.0
    noop_blocked = 0
    claims_calls = 0
    current_claims: dict[str, ResearchClaim] = {}
    final_val: dict[str, Any] = {"passed": False, "errors": []}

    for rev_i in range(max_revision_rounds + 1):
        resp, c_cost = _chat_with_transient_retry(
            client,
            run_id=f"{run_id}-claims",
            chain_id=chain_id,
            role="research_claims_r",
            messages=messages,
        )
        total_cost += c_cost
        claims_calls += 1
        messages.append({"role": "assistant", "content": resp["content"]})

        try:
            raw_obj = extract_json_object(resp["content"])
            raw_claims = raw_obj.get("claims") if isinstance(raw_obj, dict) else []
            parsed_claims = [
                ResearchClaim(
                    claim_id=str(c.get("claim_id") or f"c{idx+1}"),
                    claim_type=str(c.get("claim_type") or "empirical_fact"),
                    statement=str(c.get("statement") or "").strip(),
                    evidence_refs=[str(r) for r in (c.get("evidence_refs") or [])],
                    confidence=str(c.get("confidence") or "medium"),
                    scope=str(c.get("scope") or "本次留出实证范围"),
                    limitations=str(c.get("limitations") or ""),
                )
                for idx, c in enumerate(raw_claims or [])
                if isinstance(c, dict)
            ]
        except Exception as exc:
            messages.append({"role": "user", "content": f"JSON 解析失败：{exc}。请仅输出合法 JSON 对象（含 claims 数组）。"})
            continue

        step_res = ctrl.submit_patch(
            current_claims,
            parsed_claims,
            available_refs=set(signed_facts),
            signed_facts=signed_facts,
            stock_volatility_factor=("波动" in task["question"] or "离散" in task["question"]),
        )
        current_claims = step_res["claims"]
        if step_res["blocked_noop"]:
            noop_blocked += 1
            messages.append({"role": "user", "content": "未检测到实质改动（本地 diff 拦截），请针对报错 claim_id 做实质修改或降级为 unknown。"})
            continue
        final_val = step_res["validation"] or {"passed": False, "errors": []}
        if step_res["accepted"] or step_res.get("exhausted"):
            break
        err_lines = [f"- [{e['claim_id']}] {e['code']}: {e['message']}" for e in final_val["errors"]]
        messages.append({"role": "user", "content": "请仅修复以下报错 claim_id（保持其余条目不变）：\n" + "\n".join(err_lines)})

    final_claims = list(current_claims.values())
    fm = bundle["formula_meta"]
    lookback_disp = f"主 {fm['lookback_main']} / 反证 {fm['lookback_challenge']} / 联合 {fm['lookback_joint']}"
    if final_claims:
        report_md = compile_structured_report(
            title=f"{task.get('title', task['id'])}（P05-R E_R 结构化研究报告）",
            question=task["question"],
            method_summary={
                "main_expr": selected.formula_main,
                "challenge_expr": selected.formula_challenge,
                "lookback": lookback_disp,
                "min_names": selected.min_names,
                "history": selected.history,
            },
            signed_facts=signed_facts,
            gates=holdout_receipt.get("gates") or [],
            claims=final_claims,
            oracle_verdict=(holdout_receipt.get("oracle") or {}).get("verdict", "UNKNOWN"),
        )
    else:
        report_md = f"# {task['id']} — Claims authoring failed\n\n{json.dumps(final_val, ensure_ascii=False)}\n"

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_md, encoding="utf-8")

    review = _strict_independent_review_r(
        client,
        run_id=run_id,
        chain_id=chain_id,
        question=task["question"],
        canonical_bundle=bundle,
        report_md=report_md,
    )
    total_cost += float(review.get("cost_cny") or 0.0)
    claims_summary = {
        "passed": bool(final_val.get("passed")),
        "claims_calls": claims_calls,
        "noop_blocked": noop_blocked,
        "error_count": int(final_val.get("error_count") or 0),
        "errors": final_val.get("errors") or [],
    }
    return claims_summary, review, round(total_cost, 6)


def _run_task_group(
    *,
    client: DeepSeekQClient,
    evaluator: UnifiedEvaluatorR,
    tasks: list[dict[str, Any]],
    arm_specs: list[tuple[str, HarnessSpecR, int, bool]],
    q0: HarnessSpecR,
    out_subdir: Path,
    group_label: str,
) -> list[dict[str, Any]]:
    """Run a group of tasks with shared initial node-01 and per-arm resume checkpointing."""
    out_subdir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    for t_idx, task in enumerate(tasks, 1):
        tid = task["id"]
        t_dir = out_subdir / tid
        t_dir.mkdir(parents=True, exist_ok=True)
        t_summary_path = out_subdir / f"{tid}.json"
        if t_summary_path.is_file():
            cached = json.loads(t_summary_path.read_text(encoding="utf-8"))
            if cached.get("status") == "completed" and all(a[0] in (cached.get("arms") or {}) for a in arm_specs):
                print(f"  [{group_label} {t_idx}/{len(tasks)}] {tid}: loaded from checkpoint.", flush=True)
                results.append(cached)
                continue

        # 1. Shared initial node-01 (persisted so resume never re-generates it!)
        init_path = t_dir / "shared_init.json"
        if init_path.is_file():
            init_pack = json.loads(init_path.read_text(encoding="utf-8"))
            init_prop = init_pack["init_prop"]
            init_rec = init_pack["init_rec"]
            init_cost = float(init_pack["init_cost_cny"])
        else:
            print(f"  [{group_label} {t_idx}/{len(tasks)}] {tid}: generating shared initial node-01...", flush=True)
            init_tree = FullResearchTreeR(
                research_id=f"{tid}_shared_init", goal=task["question"], mode="shared_init", harness_id=q0.harness_id
            )
            init_prop, init_cost = _propose_valid_node_r(
                client=client, tree=init_tree, harness=q0, task=task, chain_id=f"{tid}_init",
                round_index=1, sees_prior_feedback=False, max_retries=3,
            )
            if not init_prop or init_prop.get("stop"):
                init_tree.save(t_dir / "shared_init_failed_tree.json")
                fail_rec = {"task_id": tid, "status": "shared_init_failed", "init_cost_cny": init_cost, "arms": {}}
                _write_json(t_summary_path, fail_rec)
                results.append(fail_rec)
                continue
            init_rec = evaluator.evaluate_on_split(
                split_name="exploration", question=task["question"], hypothesis=init_prop["hypothesis"],
                main_expr=init_prop["formula_main"], challenge_expr=init_prop["formula_challenge"],
                countertest_purpose=init_prop["countertest_purpose"], countertest_expected=init_prop["countertest_expected"],
                full_universe_oracle=False,
            )
            _write_json(init_path, {
                "task_id": tid,
                "init_prop": init_prop,
                "init_rec": init_rec,
                "init_cost_cny": round(init_cost, 6),
                "created_utc": _utc(),
            })

        # 2. Run each arm starting from the EXACT SAME shared initial node-01
        arm_results: dict[str, Any] = {}
        for arm_name, harness, max_rounds, sees_fb in arm_specs:
            arm_ckpt = t_dir / f"{arm_name}.json"
            if arm_ckpt.is_file():
                arm_results[arm_name] = json.loads(arm_ckpt.read_text(encoding="utf-8"))
                print(f"    -> {tid} / {arm_name}: loaded from arm checkpoint.", flush=True)
                continue

            t0 = time.time()
            rid = f"{tid}_{arm_name}"
            chain_id = f"{tid}_{arm_name}"
            tree = FullResearchTreeR(research_id=rid, goal=task["question"], mode=arm_name, harness_id=harness.harness_id)

            am = init_prop["_attempt_meta"]
            tree.record_attempt(ProposalAttempt(
                attempt_id="att-r01-shared", round_index=1, retry_index=am["retry_index"], parent_id=None,
                action_kind="shared_initial", raw_proposal=am["raw_proposal"],
                formula_main=init_prop["formula_main"], formula_challenge=init_prop["formula_challenge"],
                hypothesis=init_prop["hypothesis"], countertest_purpose=init_prop["countertest_purpose"],
                countertest_expected=init_prop["countertest_expected"], status="accepted",
                prompt_tokens=am["prompt_tokens"], completion_tokens=am["completion_tokens"],
                cost_cny=am["cost_cny"], elapsed_s=am["elapsed_s"], linked_experiment_id="node-01",
            ))
            tree.add_node_with_meta(
                ExperimentNode(
                    research_id=rid, experiment_id="node-01", parent_id=None, round_index=1,
                    goal=task["question"], hypothesis=init_prop["hypothesis"], method=init_prop.get("method", "shared_init"),
                    formula_main=init_prop["formula_main"], formula_challenge=init_prop["formula_challenge"],
                    history="current", min_names=40, diff_from_parent="shared_initial_root",
                    action_kind="shared_initial", data_snapshot=init_rec["panel_sha256"],
                    sample_split="exploration", main_result=init_rec["main"], challenge_result=init_rec["challenge"],
                    backtest_result=init_rec["backtest"] or {}, oracle_status=init_rec["oracle"]["verdict"],
                    new_information="shared initial node",
                ),
                countertest_purpose=init_prop["countertest_purpose"],
                countertest_expected=init_prop["countertest_expected"],
            )

            arm_cost = 0.0
            heavy_evals = 1  # shared node-01 counts as 1 heavy exploration eval
            for r_idx in range(2, max_rounds + 1):
                prop, r_cost = _propose_valid_node_r(
                    client=client, tree=tree, harness=harness, task=task, chain_id=chain_id,
                    round_index=r_idx, sees_prior_feedback=sees_fb, max_retries=3,
                )
                arm_cost += r_cost
                if prop is None:
                    tree.stop_reason = f"round_{r_idx}_retries_exhausted"
                    break
                if prop["stop"]:
                    tree.stop_reason = prop["stop_reason"]
                    break
                try:
                    rec = evaluator.evaluate_on_split(
                        split_name="exploration", question=task["question"], hypothesis=prop["hypothesis"],
                        main_expr=prop["formula_main"], challenge_expr=prop["formula_challenge"],
                        countertest_purpose=prop["countertest_purpose"], countertest_expected=prop["countertest_expected"],
                        full_universe_oracle=False,
                    )
                    heavy_evals += 1
                except Exception as eval_exc:
                    am_err = prop["_attempt_meta"]
                    tree.record_attempt(ProposalAttempt(
                        attempt_id=am_err["attempt_id"], round_index=r_idx, retry_index=am_err["retry_index"],
                        parent_id=prop.get("parent_id") if sees_fb else None, action_kind=prop["action_kind"],
                        raw_proposal=am_err["raw_proposal"], formula_main=prop["formula_main"],
                        formula_challenge=prop["formula_challenge"], hypothesis=prop["hypothesis"],
                        status="failed_eval", rejection_reason=str(eval_exc)[:300],
                        prompt_tokens=am_err["prompt_tokens"], completion_tokens=am_err["completion_tokens"],
                        cost_cny=am_err["cost_cny"], elapsed_s=am_err["elapsed_s"],
                    ))
                    continue

                nid = f"node-{len(tree.nodes) + 1:02d}"
                am2 = prop["_attempt_meta"]
                tree.record_attempt(ProposalAttempt(
                    attempt_id=am2["attempt_id"], round_index=r_idx, retry_index=am2["retry_index"],
                    parent_id=prop.get("parent_id") if sees_fb else None,
                    action_kind=prop["action_kind"], raw_proposal=am2["raw_proposal"],
                    formula_main=prop["formula_main"], formula_challenge=prop["formula_challenge"],
                    hypothesis=prop["hypothesis"], countertest_purpose=prop["countertest_purpose"],
                    countertest_expected=prop["countertest_expected"], status="accepted",
                    prompt_tokens=am2["prompt_tokens"], completion_tokens=am2["completion_tokens"],
                    cost_cny=am2["cost_cny"], elapsed_s=am2["elapsed_s"], linked_experiment_id=nid,
                ))
                tree.add_node_with_meta(
                    ExperimentNode(
                        research_id=rid, experiment_id=nid,
                        parent_id=prop.get("parent_id") if sees_fb else None,
                        round_index=r_idx, goal=task["question"], hypothesis=prop["hypothesis"],
                        method=prop.get("method", prop["action_kind"]),
                        formula_main=prop["formula_main"], formula_challenge=prop["formula_challenge"],
                        history="current", min_names=40, diff_from_parent=prop.get("diff_from_parent", ""),
                        action_kind=prop["action_kind"], data_snapshot=rec["panel_sha256"],
                        sample_split="exploration", main_result=rec["main"], challenge_result=rec["challenge"],
                        backtest_result=rec["backtest"] or {}, oracle_status=rec["oracle"]["verdict"],
                        new_information=prop.get("evidence_trigger", ""),
                        evidence_trigger=prop.get("evidence_trigger", ""),
                    ),
                    countertest_purpose=prop["countertest_purpose"],
                    countertest_expected=prop["countertest_expected"],
                )

            # Unified Selection on Validation (with FULL-UNIVERSE Oracle!)
            top_nodes = sorted(
                tree.nodes,
                key=lambda n: score_candidate_r({
                    "mean_ic": n.main_result.get("mean_ic"),
                    "full_ic": n.main_result.get("full_ic"),
                    "full_ctrl_t10": n.main_result.get("full_ctrl_t10"),
                    "excess_1x": (n.backtest_result or {}).get("excess_1x"),
                }),
                reverse=True,
            )[:2]
            val_records: dict[str, dict[str, Any]] = {}
            for cand_n in top_nodes:
                ct_m = tree.node_countertest_meta.get(cand_n.experiment_id, {"purpose": "competition", "expected": "positive"})
                val_records[cand_n.experiment_id] = evaluator.evaluate_on_split(
                    split_name="validation", question=task["question"], hypothesis=cand_n.hypothesis,
                    main_expr=cand_n.formula_main, challenge_expr=cand_n.formula_challenge,
                    countertest_purpose=ct_m["purpose"], countertest_expected=ct_m["expected"],
                    full_universe_oracle=True,
                )
            best = max(
                top_nodes,
                key=lambda n: score_candidate_r({
                    "mean_ic": val_records[n.experiment_id]["main"].get("mean_ic"),
                    "full_ic": val_records[n.experiment_id]["main"].get("full_ic"),
                    "full_ctrl_t10": val_records[n.experiment_id]["main"].get("full_ctrl_t10"),
                    "excess_1x": (val_records[n.experiment_id].get("backtest") or {}).get("excess_1x"),
                }),
            )
            tree.selected_experiment_id = best.experiment_id
            ct_best = tree.node_countertest_meta.get(best.experiment_id, {"purpose": "competition", "expected": "positive"})
            lock = CandidateLock.create(
                research_id=rid, selected_experiment_id=best.experiment_id, question=task["question"],
                hypothesis=best.hypothesis, main_expr=best.formula_main, challenge_expr=best.formula_challenge,
                selection_rationale=f"Unified E_R validation selection across {len(tree.nodes)} nodes.",
                total_exploration_trials=len(tree.nodes),
            )
            # Load already-opened vault if process crashed mid-review, else open once
            vault_file = evaluator.vault_dir / f"{lock.research_id}_sealed.json"
            if vault_file.is_file():
                holdout_pack = json.loads(vault_file.read_text(encoding="utf-8"))
            else:
                holdout_pack = evaluator.open_sealed_holdout_once(
                    lock, countertest_purpose=ct_best["purpose"], countertest_expected=ct_best["expected"]
                )
            h_res = holdout_pack["result"]
            tree.sealed_holdout_record = holdout_pack

            claims_val, review, rep_cost = _generate_claims_and_review_r(
                client=client, run_id=rid, chain_id=chain_id, task=task, selected=best,
                holdout_receipt=h_res, report_path=LIVE_OUT_R / "reports" / f"{rid}_report.md",
            )
            arm_cost += rep_cost
            tree.save(LIVE_OUT_R / "trees" / f"{rid}_tree.json")

            val_main = val_records[best.experiment_id]["main"]
            val_bt = val_records[best.experiment_id].get("backtest") or {}
            h_main = h_res["main"]
            h_bt = h_res.get("backtest") or {}
            stages = compute_acceptance_stages(
                computed=True,
                oracle_verdict=h_res["oracle"]["verdict"],
                oracle_scope=h_res["oracle"]["oracle_scope"],
                semantics_ok=bool(h_res["oracle"].get("intent_checked")),
                claims_passed=claims_val["passed"],
                report_delivered=True,
                review_passed=bool(review.get("passed")),
                financial_supported=(h_res["verdict"] == "supports"),
                require_full_oracle=True,
            )
            val_ic_f = safe_finite_float(val_main.get("full_ic"), 0.0)
            h_ic_f = safe_finite_float(h_main.get("full_ic"), 0.0)

            arm_out = {
                "harness_id": harness.harness_id,
                "single_mechanism_tag": harness.single_mechanism_tag,
                "selected_experiment_id": best.experiment_id,
                "selected_formula_main": best.formula_main,
                "selected_formula_challenge": best.formula_challenge,
                "selected_ast_complexity": extract_ast_complexity(best.formula_main),
                "stop_reason": tree.stop_reason,
                "trajectory_summary": tree.trajectory_summary(),
                "heavy_eval_count": heavy_evals,
                "exploration_full_ic": best.main_result.get("full_ic"),
                "exploration_excess_1x": (best.backtest_result or {}).get("excess_1x"),
                "exploration_turnover": (best.backtest_result or {}).get("turnover"),
                "validation_mean_ic": val_main.get("mean_ic"),
                "validation_full_ic": val_main.get("full_ic"),
                "validation_excess_1x": val_bt.get("excess_1x"),
                "validation_turnover": val_bt.get("turnover"),
                "validation_oracle_scope": val_records[best.experiment_id]["oracle"]["oracle_scope"],
                "holdout_mean_ic": h_main.get("mean_ic"),
                "holdout_nw_t10": h_main.get("nw_t10"),
                "holdout_partial_ic": h_main.get("partial_ic"),
                "holdout_full_ic": h_main.get("full_ic"),
                "holdout_full_ctrl_t10": h_main.get("full_ctrl_t10"),
                "holdout_excess_0x": h_bt.get("excess_0x"),
                "holdout_excess_1x": h_bt.get("excess_1x"),
                "holdout_excess_2x": h_bt.get("excess_2x"),
                "holdout_turnover": h_bt.get("turnover"),
                "holdout_ir": h_bt.get("ir"),
                "val_to_holdout_full_ic_decay": round(val_ic_f - h_ic_f, 5),
                "holdout_oracle_scope": h_res["oracle"]["oracle_scope"],
                "holdout_oracle_rows": h_res["oracle"]["verified_rows"],
                "holdout_oracle_cols": h_res["oracle"]["verified_cols"],
                "holdout_dual_prefix_passed": h_res["prefix_causality"]["passed"],
                "holdout_bt_boundary": h_bt.get("boundary_audit"),
                "countertest_semantics": h_res["countertest_semantics"],
                "holdout_verdict": h_res["verdict"],
                "claims_validation": claims_val,
                "independent_review": review,
                "acceptance_stages": stages,
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
            }
            _write_json(arm_ckpt, arm_out)
            arm_results[arm_name] = arm_out
            print(
                f"    -> {tid} / {arm_name}: nodes={len(tree.nodes)}, sel={best.experiment_id}, "
                f"h_full_IC={h_main.get('full_ic')}, h_1x={h_bt.get('excess_1x')}, turn={h_bt.get('turnover')}, "
                f"acc={stages['stage7_full_research_accepted']}, cost=¥{arm_cost:.4f} ({arm_out['wall_seconds']}s)",
                flush=True,
            )

        task_pack = {
            "task_id": tid,
            "category_zh": task.get("category_zh", "开发集回归"),
            "status": "completed",
            "shared_init_cost_cny": round(init_cost, 6),
            "shared_init_formula_main": init_prop["formula_main"],
            "shared_init_ast": extract_ast_complexity(init_prop["formula_main"]),
            "arms": arm_results,
        }
        _write_json(t_summary_path, task_pack)
        results.append(task_pack)

    return results


def summarize_live_arms(tasks: list[dict[str, Any]], arm_names: list[str]) -> dict[str, Any]:
    """Compute 4-tier metrics, budget-cap-matched & actual-spend-matched comparisons, and paired stats."""
    n = len(tasks)
    per_arm: dict[str, Any] = {}
    for arm in arm_names:
        xs = [t["arms"][arm] for t in tasks if arm in (t.get("arms") or {})]
        if not xs:
            continue
        acc = sum(1 for x in xs if (x.get("acceptance_stages") or {}).get("stage7_full_research_accepted") is True)
        oracle_ok = sum(1 for x in xs if x.get("holdout_oracle_scope") == "full_universe_verified")
        fin_sup = sum(1 for x in xs if (x.get("acceptance_stages") or {}).get("stage8_financial_hypothesis_supported") is True)
        tot_cost = sum(float(x.get("arm_incremental_cost_cny") or 0.0) for x in xs)
        tot_valid_exp = sum(int((x.get("trajectory_summary") or {}).get("valid_experiments") or 0) for x in xs)
        tot_rej = sum(int((x.get("trajectory_summary") or {}).get("rejected_attempts") or 0) for x in xs)
        tot_att = sum(int((x.get("trajectory_summary") or {}).get("total_model_attempts") or 0) for x in xs)
        tot_inv_c = sum(int((x.get("trajectory_summary") or {}).get("invalid_complexification_count") or 0) for x in xs)
        tot_mech = sum(int((x.get("trajectory_summary") or {}).get("distinct_mechanisms") or 0) for x in xs)
        tot_ev_fup = sum(int((x.get("trajectory_summary") or {}).get("evidence_based_followups") or 0) for x in xs)
        r_with_rej = sum(int((x.get("trajectory_summary") or {}).get("rounds_with_rejection") or 0) for x in xs)
        r_recov = sum(int((x.get("trajectory_summary") or {}).get("rounds_recovered_after_rejection") or 0) for x in xs)
        early_stops = sum(int((x.get("trajectory_summary") or {}).get("early_stop_attempts") or 0) for x in xs)

        mean_ic = sum(safe_finite_float(x.get("holdout_mean_ic"), 0.0) for x in xs) / len(xs)
        full_ic = sum(safe_finite_float(x.get("holdout_full_ic"), 0.0) for x in xs) / len(xs)
        ex1 = sum(safe_finite_float(x.get("holdout_excess_1x"), 0.0) for x in xs) / len(xs)
        turn = sum(safe_finite_float(x.get("holdout_turnover"), 0.0) for x in xs) / len(xs)
        decay = sum(safe_finite_float(x.get("val_to_holdout_full_ic_decay"), 0.0) for x in xs) / len(xs)
        ast_d = sum(int((x.get("selected_ast_complexity") or {}).get("ast_depth") or 0) for x in xs) / len(xs)
        ast_n = sum(int((x.get("selected_ast_complexity") or {}).get("ast_nodes") or 0) for x in xs) / len(xs)
        wall = sum(float(x.get("wall_seconds") or 0.0) for x in xs)

        per_arm[arm] = {
            "n_tasks_denominator": n,
            "tier1_engineering": {
                "full_research_acceptance_count": f"{acc}/{n}",
                "full_research_acceptance_rate": round(acc / max(1, n), 4),
                "full_universe_oracle_rate": round(oracle_ok / max(1, n), 4),
                "rounds_with_rejection": r_with_rej,
                "rounds_recovered": r_recov,
                "error_recovery_rate": round(r_recov / r_with_rej, 4) if r_with_rej else None,
            },
            "tier2_autonomy": {
                "mean_valid_experiments": round(tot_valid_exp / max(1, n), 2),
                "mean_distinct_mechanisms": round(tot_mech / max(1, n), 2),
                "total_evidence_based_followups": tot_ev_fup,
                "total_invalid_complexifications": tot_inv_c,
                "early_stops": early_stops,
                "mean_selected_ast_depth": round(ast_d, 2),
                "mean_selected_ast_nodes": round(ast_n, 2),
            },
            "tier3_financial": {
                "mean_holdout_mean_ic": round(mean_ic, 5),
                "mean_holdout_full_ic": round(full_ic, 5),
                "mean_holdout_excess_1x": round(ex1, 5),
                "mean_holdout_turnover": round(turn, 4),
                "mean_val_to_holdout_ic_decay": round(decay, 5),
                "financial_hypothesis_supported_count": f"{fin_sup}/{n}",
            },
            "tier4_efficiency": {
                "total_attempts_incl_shared_init": tot_att,
                "total_rejected_attempts": tot_rej,
                "total_incremental_cost_cny": round(tot_cost, 6),
                "cost_per_accepted_study_cny": round(tot_cost / acc, 6) if acc else None,
                "valid_experiments_per_cny": round(tot_valid_exp / tot_cost, 2) if tot_cost > 0 else None,
                "total_wall_seconds": round(wall, 1),
            },
        }

    # Paired per-task comparisons across key arm pairs
    pairs_to_check = [
        ("A2_vs_A1_feedback_value", "A1_IndependentMultistart", "A2_Q0_EvidenceGuided"),
        ("A3_vs_A2_r1_parsimony_cost", "A2_Q0_EvidenceGuided", "A3_R1_ShadowCandidate"),
        ("A3_vs_A1_r1_over_multistart", "A1_IndependentMultistart", "A3_R1_ShadowCandidate"),
        ("A3B_vs_A2_ablation_recovery", "A2_Q0_EvidenceGuided", "A3B_StructuredRecovery"),
        ("A3C_vs_A2_ablation_antiahchor", "A2_Q0_EvidenceGuided", "A3C_InfoGainAntiAnchor"),
    ]
    paired_comparisons: dict[str, Any] = {}
    for label, base_arm, treat_arm in pairs_to_check:
        if not all(base_arm in t["arms"] and treat_arm in t["arms"] for t in tasks):
            continue
        paired_comparisons[label] = {
            "holdout_full_ic": paired_task_statistics(
                [safe_finite_float(t["arms"][base_arm].get("holdout_full_ic"), -1.0) for t in tasks],
                [safe_finite_float(t["arms"][treat_arm].get("holdout_full_ic"), -1.0) for t in tasks],
                higher_is_better=True,
            ),
            "holdout_excess_1x": paired_task_statistics(
                [safe_finite_float(t["arms"][base_arm].get("holdout_excess_1x"), -1.0) for t in tasks],
                [safe_finite_float(t["arms"][treat_arm].get("holdout_excess_1x"), -1.0) for t in tasks],
                higher_is_better=True,
            ),
            "holdout_turnover": paired_task_statistics(
                [safe_finite_float(t["arms"][base_arm].get("holdout_turnover"), 99.0) for t in tasks],
                [safe_finite_float(t["arms"][treat_arm].get("holdout_turnover"), 99.0) for t in tasks],
                higher_is_better=False,
            ),
            "selected_ast_depth": paired_task_statistics(
                [float((t["arms"][base_arm].get("selected_ast_complexity") or {}).get("ast_depth") or 0) for t in tasks],
                [float((t["arms"][treat_arm].get("selected_ast_complexity") or {}).get("ast_depth") or 0) for t in tasks],
                higher_is_better=False,
            ),
        }

    return {"per_arm_4_tier": per_arm, "paired_comparisons": paired_comparisons}


def run_live_plan_r(*, plan: str = "core") -> dict[str, Any]:
    """Execute authorized P05-R live cloud study (`core` <= ¥5.00 or `extended` <= ¥10.00)."""
    auth = check_p05r_authorization()
    if not auth["authorized"]:
        raise PermissionError("P05-R live cloud execution blocked: " + " | ".join(auth["blockers"]))

    cap = min(float(auth["authorized_cny"]), 5.0 if plan == "core" else 10.0)
    ledger = SharedBillingLedgerR(global_cap_cny=cap, per_chain_cap_cny=1.6)
    client = DeepSeekQClient(ledger=ledger, temperature=0.4, max_tokens=4096, timeout_s=150.0)
    evaluator = UnifiedEvaluatorR(repo_root=ROOT, vault_dir=LIVE_OUT_R / "holdout_vault", enable_v2_backtest=True)

    dev_audit = run_full_p05q_independent_audit()
    q0 = get_frozen_q0_harness()
    cands = generate_single_mechanism_candidates(dev_audit)
    cand_map = {c.harness_id: c for c in cands}
    r1 = cand_map["R1-cand-A-parsimony-cost"]

    arm_specs: list[tuple[str, HarnessSpecR, int, bool]] = [
        ("A0_SingleRound", q0, 1, False),
        ("A1_IndependentMultistart", q0, 4, False),
        ("A2_Q0_EvidenceGuided", q0, 4, True),
        ("A3_R1_ShadowCandidate", r1, 4, True),
    ]
    if plan == "extended":
        arm_specs.append(("A3B_StructuredRecovery", cand_map["R1-cand-B-structured-recovery"], 4, True))
        arm_specs.append(("A3C_InfoGainAntiAnchor", cand_map["R1-cand-C-info-gain-anti-anchor"], 4, True))

    print(
        f"[P05-R Live] Starting plan={plan}, hard_cap=¥{cap:.2f}, unseen_tasks={len(FROZEN_EVAL_TASKS_R)}, arms={len(arm_specs)}",
        flush=True,
    )
    unseen_results = _run_task_group(
        client=client, evaluator=evaluator, tasks=FROZEN_EVAL_TASKS_R, arm_specs=arm_specs,
        q0=q0, out_subdir=LIVE_OUT_R / "tasks", group_label="UNSEEN",
    )

    # In Extended mode, ALSO run Dev regression on Case A (dev_lower_shadow) & Case B (dev_intraday_dispersion): Q0 vs R1
    dev_regression: list[dict[str, Any]] = []
    if plan == "extended":
        dev_arms = [
            ("A2_Q0_EvidenceGuided", q0, 4, True),
            ("A3_R1_ShadowCandidate", r1, 4, True),
        ]
        dev_regression = _run_task_group(
            client=client, evaluator=evaluator, tasks=DEV_TASKS_R[:2], arm_specs=dev_arms,
            q0=q0, out_subdir=LIVE_OUT_R / "dev_regression", group_label="DEV_REG",
        )

    arm_names = [a[0] for a in arm_specs]
    summary = summarize_live_arms(unseen_results, arm_names)
    dev_summary = summarize_live_arms(dev_regression, ["A2_Q0_EvidenceGuided", "A3_R1_ShadowCandidate"]) if dev_regression else None

    out = {
        "plan": plan,
        "status": "COMPLETED",
        "executed_utc": _utc(),
        "evaluator_version": EVALUATOR_VERSION_R,
        "primary_model": PRIMARY_MODEL,
        "enable_thinking": False,
        "authorized_cap_cny": cap,
        "unseen_tasks_count": len(unseen_results),
        "arms_executed": arm_names,
        "tasks": unseen_results,
        "unseen_summary": summary,
        "dev_regression_tasks": dev_regression,
        "dev_regression_summary": dev_summary,
        "ledger_summary": ledger.summary(),
        "promotion_decision": evaluate_promotion_decision({"status": "COMPLETED", "tasks": unseen_results}),
    }
    _write_json(LIVE_OUT_R / f"live_r_{plan}_results.json", out)
    print(
        f"[P05-R Live] COMPLETED plan={plan}! Spend=¥{out['ledger_summary']['total_charged_cny']:.6f} / ¥{cap:.2f}, "
        f"Promotion={out['promotion_decision']['decision']}",
        flush=True,
    )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="P05-R Authorized Live Cloud Controlled RSI Runner")
    parser.add_argument("--plan", choices=("core", "extended"), default="core")
    args = parser.parse_args()
    run_live_plan_r(plan=args.plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
