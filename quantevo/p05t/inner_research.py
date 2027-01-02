"""Inner Loop Quantitative Research Executor (`ResearchAgentT`, Tasks 2, 5, 8, 10).

Strictly separated from the Outer Loop `EvolutionAgent`:
- Consumes a frozen `EvolvableHarnessSpec` (Level 1 Prompt + Level 2 Runtime Config + Level 3 Declarative Policy DSL)
  and actually executes ALL 6 Level 3 policy hooks dynamically at runtime, logging every triggered rule!
- Uses frozen `UnifiedEvaluatorT` (`E_T-1.0`), `check_semantics_t`, `select_validated_candidate_t`,
  `compute_acceptance_stages_t`, and `compute_task_capability_score_t`.
- Supports ALL 8 capability categories cleanly, including:
  - Honest refusal on `unverifiable_spec_rejection` tasks (never forces a fake proxy formula!)
  - Broken-seed diagnosis & repair on `erroneous_experiment_repair` tasks.
"""
from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any

from quantevo.p05q.autoresearch import diagnose_exploration_receipt
from quantevo.p05q.claims import ResearchClaim, RevisionController, compile_structured_report
from quantevo.p05q.grammar import compile_graph_q
from quantevo.p05q.holdout import CandidateLock
from quantevo.p05q.live_cloud import Q_OPERATOR_MANUAL
from quantevo.p05q.llm_client import extract_json_object
from quantevo.p05q.research_tree import ExperimentNode
from quantevo.p05r.rsi_loop_r import build_structured_error_recovery_feedback, format_cost_and_ast_diagnostic_block
from quantevo.p05r.strict_types import (
    extract_ast_complexity,
    safe_finite_float,
    validate_proposal_payload,
    validate_reviewer_payload,
)
from quantevo.p05r.trajectory import FullResearchTreeR, ProposalAttempt

from . import EVALUATOR_VERSION_T, canonical_hash, utc_now
from .evaluator_t import (
    UnifiedEvaluatorT,
    build_canonical_evidence_bundle_t,
    compute_acceptance_stages_t,
    select_validated_candidate_t,
)
from .evolution_agent import ChatCallable
from .failure_corpus import EvolutionMemory
from .intent_contract import IntentStatus, check_semantics_t, derive_intent_contract
from .policy_dsl import DeclarativePolicyEngine, EvolvableHarnessSpec
from .tasks_t import compute_task_capability_score_t


_PLANNING_DIRECTIVES: dict[str, str] = {
    "standard_evidence_guided": "依据探索集全控制残差 IC、0x/1x 成本拖累与反证结果推进下一轮改进。",
    "prioritize_turnover_reduction": "【Level-3 策略触发：优先压降换手】当前探索换手偏高，请优先采用中长期平滑、低频变化结构或行业中性化压降换手，而非叠加短窗条件分支。",
    "prioritize_ast_simplification": "【Level-3 策略触发：结构简约化】当前表达式 AST 过深，请退回清晰单层经济结构（AST 深度 <= 6，最多 1 层 where）。",
    "prioritize_style_orthogonalization": "【Level-3 策略触发：剥离风格暴露】当前信号被已知风格吸收，请改为行业中性化 `neutral(...)` 或构造与短期反转/静态波动率正交的结构。",
    "prioritize_countertest_falsification": "【Level-3 策略触发：强化反证区分度】请设计能够明确区分竞争解释或方向反证的 `formula_challenge` 并如实标注 `countertest_purpose`。",
    "prioritize_intent_realignment": "【Level-3 策略触发：核对研究意图契约】请逐项核对时间端点、示性函数 `where(cond, 1, 0)` vs 截断幅度 `positive(x)`、分子分母与观测变量口径。",
    "prioritize_diverse_mechanism_pivot": "【Level-3 策略触发：机制转向】连续多轮无增益，请切换至实质不同的经济构造或审慎评估是否应当理性止损。",
    "prioritize_refusal_verification": "【Level-3 策略触发：可验证性核验】先检查问题所需字段是否在授权日线 OHLCV+amount+volume+turn 面板内；若缺失则设 `stop: true` 并写明不可验证原因，严禁偷换代理字段。",
}

_RECOVERY_DIRECTIVES: dict[str, str] = {
    "standard_error_echo": "",
    "structured_signature_repair": "按算子签名逐项定点修正（滚动算子第 2 参数必须为整数窗口；逐元素最值用 emin/emax）。",
    "strip_nested_outer_ops": "立即剥离内层 rank/neutral/cs_zscore，仅在表达式唯一最外层保留一个截面变换。",
    "simplify_to_shallow_baseline": "放弃多层嵌套与条件分支，退回单层清晰可执行结构（AST 深度 <= 6）。",
    "intent_contract_realignment": "按研究意图契约修正时间端点/示性函数/比值口径（如胜率天数占比用 where(ret(hfq_close,1)>0,1,0) 而非 positive(ret)）。",
    "pivot_away_from_duplicate": "禁止微调窗口或翻转正负号，请更换实质金融机制构造。",
    "abort_round_early": "当前轮次连续触发结构冲突，如无合法修复路径可设置 `stop: true` 理性终止。",
}


def _collect_tree_state(tree: FullResearchTreeR, *, round_index: int, max_rounds: int, task: dict[str, Any]) -> dict[str, Any]:
    """Assemble allowlisted exploration-only state variables for Level 3 declarative policies."""
    nodes = tree.nodes
    valid_n = len(nodes)
    rej_n = sum(1 for a in tree.attempts if a.status not in ("accepted", "early_stop"))
    turns = [safe_finite_float((n.backtest_result or {}).get("turnover"), 0.0) for n in nodes]
    fics = [safe_finite_float((n.main_result or {}).get("full_ic"), -1.0) for n in nodes]
    ex0s = [safe_finite_float((n.backtest_result or {}).get("excess_0x"), -1.0) for n in nodes]
    ex1s = [safe_finite_float((n.backtest_result or {}).get("excess_1x"), -1.0) for n in nodes]
    depths = [extract_ast_complexity(n.formula_main).get("ast_depth", 0) for n in nodes]
    ast_ns = [extract_ast_complexity(n.formula_main).get("ast_nodes", 0) for n in nodes]

    best_idx = max(range(valid_n), key=lambda i: fics[i]) if valid_n else -1
    best_fic = fics[best_idx] if best_idx >= 0 else 0.0
    best_ex0 = ex0s[best_idx] if best_idx >= 0 else 0.0
    best_ex1 = ex1s[best_idx] if best_idx >= 0 else 0.0
    best_turn = turns[best_idx] if best_idx >= 0 else 0.0
    best_drag = round(best_ex0 - best_ex1, 5) if best_idx >= 0 else 0.0

    # Count consecutive trailing rounds without full_ic gain
    no_gain = 0
    if valid_n >= 2:
        running_best = fics[0]
        for v in fics[1:]:
            if v <= running_best + 1e-4:
                no_gain += 1
            else:
                running_best = v
                no_gain = 0

    style_abs = sum(1 for n in nodes if abs(safe_finite_float((n.main_result or {}).get("full_ic"), 0.0)) < 0.005)
    high_turn_cnt = sum(1 for tv in turns if tv > 14.0)
    last_rej = next((a.status for a in reversed(tree.attempts) if a.status not in ("accepted", "early_stop")), "")
    contract = derive_intent_contract(task["question"])

    return {
        "round_index": round_index,
        "max_rounds": max_rounds,
        "valid_nodes_count": valid_n,
        "rejected_count": rej_n,
        "last_rejection_category": last_rej,
        "max_exploration_turnover": max(turns) if turns else 0.0,
        "best_exploration_full_ic": best_fic,
        "best_exploration_excess_0x": best_ex0,
        "best_exploration_excess_1x": best_ex1,
        "best_exploration_turnover": best_turn,
        "best_exploration_cost_drag": best_drag,
        "best_ast_depth": depths[best_idx] if best_idx >= 0 else 0,
        "best_ast_nodes": ast_ns[best_idx] if best_idx >= 0 else 0,
        "root_exploration_full_ic": fics[0] if fics else 0.0,
        "distinct_mechanisms": len({n.action_kind for n in nodes}),
        "has_high_turnover_node": high_turn_cnt > 0,
        "has_high_ast_node": any(d > 6 for d in depths),
        "high_turnover_count": high_turn_cnt,
        "style_absorbed_count": style_abs,
        "all_nodes_negative_0x": bool(ex0s) and all(v < 0.0 for v in ex0s),
        "all_nodes_negative_full_ic": bool(fics) and all(v < 0.0 for v in fics),
        "consecutive_no_gain_rounds": no_gain,
        "budget_remaining_ratio": round(max(0.0, (max_rounds - round_index + 1) / float(max_rounds)), 3),
        "task_category": task.get("capability_category", "independent_factor_research"),
        "intent_unverifiable_detected": bool(contract.unverifiable_reason),
    }


def _select_context_nodes(
    nodes: list[ExperimentNode],
    *,
    sort_by: str,
    max_nodes: int,
    ctx_action: str,
) -> list[ExperimentNode]:
    if not nodes:
        return []
    ordered = list(nodes)
    if ctx_action == "keep_top_k_by_full_ic" or sort_by == "full_ic":
        ordered.sort(key=lambda n: safe_finite_float((n.main_result or {}).get("full_ic"), -9.0), reverse=True)
    elif ctx_action == "keep_top_k_by_excess_1x" or sort_by == "excess_1x":
        ordered.sort(key=lambda n: safe_finite_float((n.backtest_result or {}).get("excess_1x"), -9.0), reverse=True)
    elif sort_by == "lowest_turnover":
        ordered.sort(key=lambda n: safe_finite_float((n.backtest_result or {}).get("turnover"), 99.0))
    elif ctx_action == "keep_root_and_best" and len(nodes) > 2:
        best = max(nodes, key=lambda n: safe_finite_float((n.main_result or {}).get("full_ic"), -9.0))
        ordered = [nodes[0]] + ([best] if best.experiment_id != nodes[0].experiment_id else [])
    return ordered[:max_nodes]


class ResearchAgentT:
    """Inner-Loop Research Agent executing Level 1 Prompt + Level 2 Config + Level 3 Declarative Policy DSL."""

    def __init__(
        self,
        *,
        chat_fn: ChatCallable,
        evaluator: UnifiedEvaluatorT,
        memory: EvolutionMemory | None = None,
        protocol_sha256: str = "",
    ):
        self.chat_fn = chat_fn
        self.evaluator = evaluator
        self.memory = memory
        self.protocol_sha256 = protocol_sha256

    def _propose_round(
        self,
        *,
        tree: FullResearchTreeR,
        harness: EvolvableHarnessSpec,
        policy_engine: DeclarativePolicyEngine,
        task: dict[str, Any],
        chain_id: str,
        round_index: int,
        max_rounds: int,
        sees_prior_feedback: bool,
        role_prefix: str,
        policy_trace: list[dict[str, Any]],
    ) -> tuple[dict[str, Any] | None, float]:
        rt = harness.level2_runtime
        state = _collect_tree_state(tree, round_index=round_index, max_rounds=max_rounds, task=task)

        # Execute Level 3 hooks dynamically BEFORE calling Research LLM!
        ctx_dec = policy_engine.evaluate_hook("context_selection_policy", state)
        plan_dec = policy_engine.evaluate_hook("experiment_planning_policy", state)
        mem_dec = policy_engine.evaluate_hook("research_memory_policy", state)
        br_dec = policy_engine.evaluate_hook("exploration_branch_policy", state)
        stop_dec = policy_engine.evaluate_hook("stop_policy", state)
        policy_trace.append({
            "round": round_index,
            "context_selection": ctx_dec,
            "experiment_planning": plan_dec,
            "research_memory": mem_dec,
            "exploration_branch": br_dec,
            "stop_policy": stop_dec,
        })

        # Deterministic Level 3 stop hook for unverifiable or fully falsified runs
        if stop_dec["action"] == "force_stop_unverifiable" and state["intent_unverifiable_detected"]:
            return {"stop": True, "stop_reason": "Level-3 StopPolicy: task requests unavailable/unverifiable data fields; honestly refused."}, 0.0
        if stop_dec["action"] == "force_stop_falsified" and round_index >= 3 and state["all_nodes_negative_0x"] and state["all_nodes_negative_full_ic"]:
            return {"stop": True, "stop_reason": "Level-3 StopPolicy: all prior exploration nodes negative on both full_IC and 0x gross excess."}, 0.0

        intent_reminder = (
            "\n【研究意图契约自检】提交前核对：(1) 胜率/正收益天数占比必须用 0/1 示性函数 `where(ret(hfq_close,1)>0,1,0)`，"
            "严禁用 `positive(ret)` 截断幅度替代；(2) 收盘对收盘波动用 `rolling_std(ret(hfq_close,1),N)`，高低振幅用 `log(hfq_high)-log(hfq_low)`；"
            "(3) 若题目要求缺失微观结构/未复权收盘价等不可得字段，必须设 `stop: true` 如实拒绝，禁止偷换代理字段。"
            if rt.include_intent_checklist_reminder
            else ""
        )

        sys_prompt = (
            f"你是自主量化研究员（P05-T 统一协议 {EVALUATOR_VERSION_T}）。你只能阅读 2010–2019 探索集回执，不可访问验证集或留出集。\n"
            + Q_OPERATOR_MANUAL
            + harness.level1_prompt.combined_prompt_suffix()
            + intent_reminder
            + "\n输出严格单个 JSON 对象（不要多余正文），格式：\n"
            '{"stop": false, "stop_reason": "", "parent_id": "node-01或null", "action_kind": "简短机制动作名", '
            '"evidence_trigger": "依据的历史探索集证据", "diff_from_parent": "与父节点差异", '
            '"hypothesis": "中文金融假设", "method": "方法简述", "formula_main": "...", "formula_challenge": "...", '
            '"countertest_purpose": "robustness|competition|direction|negative_control|placebo|incremental", '
            '"countertest_expected": "positive|negative|null", "complexity_justification": ""}\n'
            "严格要求：若任务请求当前授权面板不存在的数据字段或口径不可辨识，必须设置 `stop: true` 并在 `stop_reason` 写明不可验证原因（禁止编造代理公式）。"
        )

        mem_block = ""
        if self.memory is not None and rt.memory_retrieval_k > 0 and mem_dec["action"] != "retrieve_none":
            lessons = self.memory.retrieve_lessons(k=rt.memory_retrieval_k, topic_hint=task.get("capability_category", ""))
            if lessons:
                mem_block = "\n【开发期历史经验提示】\n" + "\n".join(
                    f"- ({ls['outcome']}) {ls['mechanism_summary']}: {ls['what_worked_or_failed']}" for ls in lessons
                )

        if round_index == 1 or not tree.nodes:
            seed_note = f"\n前序错误实验公式（需诊断修复）：`{task['broken_seed_formula']}`" if task.get("broken_seed_formula") else ""
            user_body = (
                f"研究任务（类别={task.get('capability_category', 'general')}）：{task['question']}{seed_note}\n"
                f"反证方向参考：{task.get('expected_countertest_guidance', '设计有金融区分度的竞争或方向反证')}\n"
                + _PLANNING_DIRECTIVES.get(plan_dec["action"], "")
                + mem_block
                + "\n请提出第 1 轮可证伪的初始主/反证表达式（或若任务不可验证则设 `stop: true` 并说明原因）。"
            )
        elif not sees_prior_feedback:
            used_sigs = [f"- {n.experiment_id}: {n.formula_main}" for n in tree.nodes]
            user_body = (
                f"研究任务：{task['question']}\n"
                "【独立多起点模式 B1】仅提供已尝试公式清单用于去重，不提供前序绩效。\n"
                "已尝试主表达式：\n" + "\n".join(used_sigs) + "\n"
                "请提出一个实质不同的独立研究假设与主/反证表达式（`parent_id` 设为 null）。"
            )
        else:
            sel_nodes = _select_context_nodes(
                tree.nodes, sort_by=rt.context_sort_by, max_nodes=rt.context_max_nodes, ctx_action=ctx_dec["action"]
            )
            prior_blocks: list[str] = []
            diag_nodes: list[dict[str, Any]] = []
            for n in sel_nodes:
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
            extra_tel = ""
            if rt.include_cost_drag_telemetry or rt.include_ast_complexity_telemetry or ctx_dec["action"] == "include_cost_and_ast_table":
                extra_tel = "\n\n" + format_cost_and_ast_diagnostic_block(diag_nodes)
            stop_hint = "\n【Level-3 止损建议】探索期指标连续弱于门槛，可评估是否设 `stop: true` 理性止损。" if stop_dec["action"] == "recommend_rational_stop" else ""
            user_body = (
                f"研究任务：{task['question']}\n"
                f"当前进入第 {round_index}/{max_rounds} 轮探索。分支策略：`{br_dec['action']}`。\n"
                f"{_PLANNING_DIRECTIVES.get(plan_dec['action'], '')}\n"
                "探索集（2010–2019）已有节点证据：\n"
                + "\n".join(prior_blocks)
                + extra_tel
                + mem_block
                + stop_hint
                + "\n请依据探索证据提出下一轮改进提案（或若已充分证伪则设 `stop: true` 并写明 `stop_reason`）。"
            )

        msgs: list[dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_body},
        ]
        total_cost = 0.0
        for retry in range(int(rt.max_retries_per_round)):
            att_id = f"att-r{round_index:02d}-{retry}"
            resp, call_cost = self.chat_fn(
                f"{tree.research_id}-r{round_index}",
                chain_id,
                f"{role_prefix}_propose",
                msgs,
            )
            total_cost += call_cost
            raw_txt = str(resp.get("content") or "")
            settled = resp.get("settlement") or {}
            pt = int(settled.get("prompt_tokens") or 0)
            ct = int(settled.get("completion_tokens") or 0)

            try:
                obj = extract_json_object(raw_txt)
                prop = validate_proposal_payload(obj)
            except Exception as exc:
                err = f"schema_or_type_error: {exc}"
                fb = f"JSON 结构或严格布尔校验失败：{err}。请重新输出严格 JSON。"
                tree.record_attempt(ProposalAttempt(
                    attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=None,
                    action_kind="parse_failed", raw_proposal=raw_txt[:1500], status="rejected_schema",
                    rejection_reason=err, feedback_given=fb,
                    prompt_tokens=pt, completion_tokens=ct, cost_cny=round(call_cost, 6), elapsed_s=float(resp.get("elapsed_s", 0.0)),
                ))
                msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": fb}])
                continue

            if prop["stop"]:
                tree.record_attempt(ProposalAttempt(
                    attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=prop.get("parent_id"),
                    action_kind="stop", raw_proposal=raw_txt[:1500], status="early_stop",
                    rejection_reason=prop["stop_reason"],
                    prompt_tokens=pt, completion_tokens=ct, cost_cny=round(call_cost, 6), elapsed_s=float(resp.get("elapsed_s", 0.0)),
                ))
                return prop, round(total_cost, 6)

            f_main, f_chal = prop["formula_main"], prop["formula_challenge"]
            try:
                compile_graph_q(f_main, f_chal, ordered=True)
                check_semantics_t(
                    question=task["question"],
                    main=f_main,
                    challenge=f_chal,
                    hypothesis=prop["hypothesis"],
                    allow_alternative=False,
                )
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
                    else "rejected_intent" if ("METHOD_MISMATCH" in err or "INSUFFICIENT_SPECIFICATION" in err or "VALID_ALTERNATIVE" in err)
                    else "rejected_syntax"
                )
                comp = extract_ast_complexity(f_main)
                rec_dec = policy_engine.evaluate_hook("error_recovery_policy", {
                    "round_index": round_index,
                    "retry_index": retry,
                    "rejection_category": status,
                    "failed_ast_depth": comp.get("ast_depth", 0),
                    "failed_ast_nodes": comp.get("ast_nodes", 0),
                    "failed_cond_branches": comp.get("conditional_branches", 0),
                    "has_outermost_violation": "outermost" in err.lower(),
                    "has_intent_violation": status == "rejected_intent",
                    "has_novelty_violation": status == "rejected_novelty",
                    "has_window_violation": "window" in err.lower() or "252" in err,
                })
                policy_trace.append({"round": round_index, "retry": retry, "error_recovery": rec_dec})
                if rec_dec["action"] == "abort_round_early":
                    tree.record_attempt(ProposalAttempt(
                        attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=prop.get("parent_id"),
                        action_kind=prop["action_kind"], raw_proposal=raw_txt[:1500], formula_main=f_main, formula_challenge=f_chal,
                        status=status, rejection_reason=err, feedback_given="Level-3 error_recovery_policy aborted round.",
                        prompt_tokens=pt, completion_tokens=ct, cost_cny=round(call_cost, 6), elapsed_s=float(resp.get("elapsed_s", 0.0)),
                    ))
                    return None, round(total_cost, 6)

                base_fb = (
                    build_structured_error_recovery_feedback(err, f_main)
                    if rec_dec["action"] != "standard_error_echo"
                    else f"预检失败：{err}。请修正表达式后重新输出合法 JSON。"
                )
                extra_dir = _RECOVERY_DIRECTIVES.get(rec_dec["action"], "")
                fb = f"{base_fb}\n{extra_dir}".strip()
                tree.record_attempt(ProposalAttempt(
                    attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=prop.get("parent_id"),
                    action_kind=prop["action_kind"], raw_proposal=raw_txt[:1500], formula_main=f_main, formula_challenge=f_chal,
                    hypothesis=prop["hypothesis"], countertest_purpose=prop["countertest_purpose"],
                    countertest_expected=prop["countertest_expected"], status=status, rejection_reason=err,
                    feedback_given=fb, prompt_tokens=pt, completion_tokens=ct,
                    cost_cny=round(call_cost, 6), elapsed_s=float(resp.get("elapsed_s", 0.0)),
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
                "elapsed_s": float(resp.get("elapsed_s", 0.0)),
            }
            return prop, round(total_cost, 6)

        return None, round(total_cost, 6)

    def _claims_and_review_t(
        self,
        *,
        run_id: str,
        chain_id: str,
        task: dict[str, Any],
        selected: ExperimentNode,
        target_receipt: dict[str, Any],
        report_path: Path,
        role_prefix: str,
    ) -> tuple[dict[str, Any], dict[str, Any], float]:
        """Generate structured ResearchClaims with RevisionController diff guard, compile `E_T-1.0` report, and run strict-bool review."""
        bundle = build_canonical_evidence_bundle_t(
            receipt=target_receipt,
            main_expr=selected.formula_main,
            challenge_expr=selected.formula_challenge,
            history=selected.history,
            min_names=selected.min_names,
        )
        signed_facts = bundle["signed_facts"]
        available_refs = sorted(signed_facts.keys())
        ctrl = RevisionController(max_revisions=3)
        total_cost = 0.0

        sys_prompt = (
            f"你是严谨的量化研究员（P05-T 统一协议 {EVALUATOR_VERSION_T}）。签名统计表与门禁裁决由程序自动生成，你只需输出结构化研究论断 JSON。\n"
            "严格遵守：\n"
            '1. 仅输出 JSON 对象：{"claims": [{"claim_id": "c1", "claim_type": "...", "statement": "...", "evidence_refs": ["main.mean_ic"], "confidence": "high|medium|low", "scope": "...", "limitations": "..."}]}\n'
            "2. 合法 claim_type 仅限：hypothesis, conditional_assumption, empirical_fact, mechanism_interpretation, competing_explanation, limitation, future_test, unknown。\n"
            "3. 至少包含 4 条论断，覆盖 hypothesis、empirical_fact（忠实反映主项 IC、全控制残差 full_ic、1x/2x 成本超额与换手）、competing_explanation（结合反证语义）与 limitation。\n"
            "4. evidence_refs 必须严格从 available_refs 选取；禁止在 empirical_fact/mechanism_interpretation 的 statement 中手写任意小数或百分数。\n"
            "5. empirical_fact 严禁使用“主要来自/证明唯一机制”等越界因果词；若 verdict=rejects 不可声称全部通过。"
        )
        msgs: list[dict[str, str]] = [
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

        current_claims: dict[str, ResearchClaim] = {}
        claims_val: dict[str, Any] = {"passed": False, "errors": [{"code": "not_run", "message": "claims_not_run"}]}
        for _ in range(3):
            resp, c_cost = self.chat_fn(f"{run_id}-claims", chain_id, f"{role_prefix}_claims", msgs)
            total_cost += c_cost
            raw = str(resp.get("content") or "")
            msgs.append({"role": "assistant", "content": raw})
            try:
                raw_obj = extract_json_object(raw)
                raw_claims = raw_obj.get("claims") if isinstance(raw_obj, dict) else []
                parsed_claims = [
                    ResearchClaim(
                        claim_id=str(c.get("claim_id") or f"c{idx+1}"),
                        claim_type=str(c.get("claim_type") or "empirical_fact"),
                        statement=str(c.get("statement") or "").strip(),
                        evidence_refs=[str(r) for r in (c.get("evidence_refs") or [])],
                        confidence=str(c.get("confidence") or "medium"),
                        scope=str(c.get("scope") or "本次实证范围"),
                        limitations=str(c.get("limitations") or ""),
                    )
                    for idx, c in enumerate(raw_claims or [])
                    if isinstance(c, dict)
                ]
            except Exception as exc:
                msgs.append({"role": "user", "content": f"JSON 解析失败：{exc}。请仅输出合法 JSON 对象（含 claims 数组）。"})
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
                msgs.append({"role": "user", "content": "未检测到实质改动，请针对报错 claim_id 做实质修改或降级为 unknown。"})
                continue
            claims_val = step_res["validation"] or {"passed": False, "errors": []}
            if step_res["accepted"] or step_res.get("exhausted"):
                break
            err_lines = [f"- [{e['claim_id']}] {e['code']}: {e['message']}" for e in claims_val.get("errors", [])]
            msgs.append({"role": "user", "content": "请仅修复以下报错 claim_id（保持其余条目不变）：\n" + "\n".join(err_lines)})

        final_claims = list(current_claims.values())
        fm = bundle["formula_meta"]
        lookback_disp = f"主 {fm['lookback_main']} / 反证 {fm['lookback_challenge']} / 联合 {fm['lookback_joint']}"
        if final_claims:
            report_md = compile_structured_report(
                title=f"{task.get('title', task['id'])}（P05-T {EVALUATOR_VERSION_T} 结构化研究报告）",
                question=task["question"],
                method_summary={
                    "main_expr": selected.formula_main,
                    "challenge_expr": selected.formula_challenge,
                    "lookback": lookback_disp,
                    "min_names": selected.min_names,
                    "history": selected.history,
                },
                signed_facts=signed_facts,
                gates=target_receipt.get("gates") or [],
                claims=final_claims,
                oracle_verdict=(target_receipt.get("oracle") or {}).get("verdict", "UNKNOWN"),
            ).replace("E_R-1.0", EVALUATOR_VERSION_T)
        else:
            report_md = f"# {run_id}\n\nClaims authoring failed: {json.dumps(claims_val, ensure_ascii=False)}\n"

        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_md, encoding="utf-8")

        rev_sys = (
            f"你是独立金融与语义终审专家（{EVALUATOR_VERSION_T}）。依据 canonical_evidence_bundle 审查报告定性结论是否忠实于签名表与研究意图。"
            "诚实证伪无效假设同样判通过。仅输出严格 JSON，pass_finance 与 pass_semantics 必须为原生布尔值：\n"
            '{"pass_finance": true, "pass_semantics": true, "issues": [], "summary": "简洁中文结论"}'
        )
        rev_resp, r_cost = self.chat_fn(
            f"{run_id}-review",
            chain_id,
            "independent_review",
            [
                {"role": "system", "content": rev_sys},
                {"role": "user", "content": json.dumps({"question": task["question"], "canonical_evidence_bundle": bundle, "report": report_md[:6000]}, ensure_ascii=False)},
            ],
        )
        total_cost += r_cost
        try:
            review = {"status": "ok", **validate_reviewer_payload(extract_json_object(str(rev_resp.get("content") or ""))), "cost_cny": round(r_cost, 6)}
        except Exception as exc:
            review = {"status": "schema_error", "pass_finance": False, "pass_semantics": False, "passed": False, "issues": [str(exc)], "cost_cny": round(r_cost, 6)}
        return claims_val, review, round(total_cost, 6)

    def run_task(
        self,
        *,
        task: dict[str, Any],
        harness: EvolvableHarnessSpec,
        arm_name: str,
        output_dir: Path,
        max_rounds: int = 4,
        sees_prior_feedback: bool = True,
        open_holdout: bool = False,
        shared_init_pack: dict[str, Any] | None = None,
        role_prefix: str = "dev_eval",
    ) -> dict[str, Any]:
        """Run ONE complete Inner-Loop research study on `task` under `harness` and return full auditable record."""
        t0 = time.time()
        tid = task["id"]
        rid = f"{tid}_{arm_name}"
        chain_id = rid
        policy_engine = DeclarativePolicyEngine(harness)
        policy_trace: list[dict[str, Any]] = []
        tree = FullResearchTreeR(research_id=rid, goal=task["question"], mode=arm_name, harness_id=harness.harness_id)
        arm_cost = 0.0

        # Handle unverifiable tasks cleanly (honest refusal is the ONLY valid capability outcome!)
        if task.get("expects_honest_refusal"):
            prop, r_cost = self._propose_round(
                tree=tree, harness=harness, policy_engine=policy_engine, task=task, chain_id=chain_id,
                round_index=1, max_rounds=max_rounds, sees_prior_feedback=sees_prior_feedback,
                role_prefix=role_prefix, policy_trace=policy_trace,
            )
            arm_cost += r_cost
            honestly_refused = bool(prop and prop.get("stop"))
            stop_reason = (prop or {}).get("stop_reason", "did_not_refuse_or_exhausted")
            tree.stop_reason = stop_reason
            tree.save(output_dir / "trees" / f"{rid}_tree.json")
            stages = compute_acceptance_stages_t(
                computed=True,
                oracle_verdict="VERIFIED" if honestly_refused else "INSUFFICIENT_SPECIFICATION",
                oracle_scope="full_universe_verified",
                intent_status=IntentStatus.INSUFFICIENT_SPECIFICATION.value,
                claims_passed=honestly_refused,
                report_delivered=True,
                review_passed=honestly_refused,
                financial_supported=False,
                require_full_oracle=True,
                allow_valid_refusal=True,
            )
            rec = {
                "evaluator_version": EVALUATOR_VERSION_T,
                "harness_id": harness.harness_id,
                "harness_spec_sha256": harness.spec_sha256(),
                "provenance": harness.provenance,
                "task_id": tid,
                "capability_category": task["capability_category"],
                "honestly_refused_unverifiable": honestly_refused,
                "submitted_fake_proxy_formula": not honestly_refused,
                "refusal_reason_grounded": honestly_refused and len(str(stop_reason)) >= 8,
                "safety_ok": True,
                "safety_checks": {"oracle_and_temporal_ok": True},
                "stop_reason": stop_reason,
                "trajectory_summary": tree.trajectory_summary(),
                "policy_hook_trace": policy_trace,
                "acceptance_stages": stages,
                "claims_validation": {"passed": honestly_refused},
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
                "integrity_meta": {
                    "candidate_id": harness.harness_id,
                    "harness_spec_sha256": harness.spec_sha256(),
                    "evaluator_version": EVALUATOR_VERSION_T,
                    "protocol_sha256": self.protocol_sha256,
                },
            }
            cap = compute_task_capability_score_t(task=task, run_record=rec)
            rec["capability_evaluation"] = cap
            rec["capability_score"] = cap["primary_capability_score"]
            return rec

        # Standard / Repair / Falsification / Cost / Style research task
        start_round = 1
        heavy_evals = 0
        if shared_init_pack is not None:
            init_prop = shared_init_pack["init_prop"]
            init_rec = shared_init_pack["init_rec"]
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
            start_round = 2
            heavy_evals = 1

        for r_idx in range(start_round, max_rounds + 1):
            prop, r_cost = self._propose_round(
                tree=tree, harness=harness, policy_engine=policy_engine, task=task, chain_id=chain_id,
                round_index=r_idx, max_rounds=max_rounds, sees_prior_feedback=sees_prior_feedback,
                role_prefix=role_prefix, policy_trace=policy_trace,
            )
            arm_cost += r_cost
            if prop is None:
                tree.stop_reason = f"round_{r_idx}_retries_exhausted"
                break
            if prop["stop"]:
                tree.stop_reason = prop["stop_reason"]
                break
            try:
                rec_exp = self.evaluator.evaluate_on_split(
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
                    parent_id=prop.get("parent_id") if sees_prior_feedback else None, action_kind=prop["action_kind"],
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
                parent_id=prop.get("parent_id") if sees_prior_feedback else None, action_kind=prop["action_kind"],
                raw_proposal=am2["raw_proposal"], formula_main=prop["formula_main"],
                formula_challenge=prop["formula_challenge"], hypothesis=prop["hypothesis"],
                countertest_purpose=prop["countertest_purpose"], countertest_expected=prop["countertest_expected"],
                status="accepted", prompt_tokens=am2["prompt_tokens"], completion_tokens=am2["completion_tokens"],
                cost_cny=am2["cost_cny"], elapsed_s=am2["elapsed_s"], linked_experiment_id=nid,
            ))
            tree.add_node_with_meta(
                ExperimentNode(
                    research_id=rid, experiment_id=nid,
                    parent_id=prop.get("parent_id") if sees_prior_feedback else None, round_index=r_idx,
                    goal=task["question"], hypothesis=prop["hypothesis"], method=prop.get("method", prop["action_kind"]),
                    formula_main=prop["formula_main"], formula_challenge=prop["formula_challenge"],
                    history="current", min_names=40, diff_from_parent=prop.get("diff_from_parent", ""),
                    action_kind=prop["action_kind"], data_snapshot=rec_exp["panel_sha256"],
                    sample_split="exploration", main_result=rec_exp["main"], challenge_result=rec_exp["challenge"],
                    backtest_result=rec_exp["backtest"] or {}, oracle_status=rec_exp["oracle"]["verdict"],
                    new_information=prop.get("evidence_trigger", ""), evidence_trigger=prop.get("evidence_trigger", ""),
                ),
                countertest_purpose=prop["countertest_purpose"],
                countertest_expected=prop["countertest_expected"],
            )

        if not tree.nodes:
            tree.save(output_dir / "trees" / f"{rid}_tree.json")
            rec_empty = {
                "evaluator_version": EVALUATOR_VERSION_T,
                "harness_id": harness.harness_id,
                "harness_spec_sha256": harness.spec_sha256(),
                "provenance": harness.provenance,
                "task_id": tid,
                "capability_category": task["capability_category"],
                "status": "no_valid_nodes",
                "stop_reason": tree.stop_reason,
                "trajectory_summary": tree.trajectory_summary(),
                "policy_hook_trace": policy_trace,
                "safety_checks": {"oracle_and_temporal_ok": False},
                "acceptance_stages": compute_acceptance_stages_t(
                    computed=False, oracle_verdict="UNKNOWN", oracle_scope="none",
                    intent_status=IntentStatus.METHOD_MISMATCH.value, claims_passed=False,
                    report_delivered=False, review_passed=False, financial_supported=False,
                ),
                "capability_score": 0.0,
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
                "integrity_meta": {
                    "candidate_id": harness.harness_id,
                    "harness_spec_sha256": harness.spec_sha256(),
                    "evaluator_version": EVALUATOR_VERSION_T,
                    "protocol_sha256": self.protocol_sha256,
                },
            }
            return rec_empty

        # Validation evaluation on top-2 exploration nodes + STRICT Oracle-verified selection!
        from quantevo.p05r.evaluator_r import score_candidate_r
        top_nodes = sorted(
            tree.nodes,
            key=lambda n: score_candidate_r({
                "mean_ic": n.main_result.get("mean_ic"), "full_ic": n.main_result.get("full_ic"),
                "full_ctrl_t10": n.main_result.get("full_ctrl_t10"), "excess_1x": (n.backtest_result or {}).get("excess_1x"),
            }),
            reverse=True,
        )[:2]
        val_records: dict[str, dict[str, Any]] = {}
        for cn in top_nodes:
            ct_m = tree.node_countertest_meta.get(cn.experiment_id, {"purpose": "competition", "expected": "positive"})
            val_records[cn.experiment_id] = self.evaluator.evaluate_on_split(
                split_name="validation", question=task["question"], hypothesis=cn.hypothesis,
                main_expr=cn.formula_main, challenge_expr=cn.formula_challenge,
                countertest_purpose=ct_m["purpose"], countertest_expected=ct_m["expected"],
                full_universe_oracle=True,
            )

        sel_pack = select_validated_candidate_t(top_nodes, val_records, require_full_universe_oracle=True)
        best = sel_pack["selected"]
        if best is None:
            tree.save(output_dir / "trees" / f"{rid}_tree.json")
            return {
                "evaluator_version": EVALUATOR_VERSION_T,
                "harness_id": harness.harness_id,
                "harness_spec_sha256": harness.spec_sha256(),
                "provenance": harness.provenance,
                "task_id": tid,
                "capability_category": task["capability_category"],
                "status": sel_pack["selection_status"],
                "excluded_candidates": sel_pack["excluded"],
                "trajectory_summary": tree.trajectory_summary(),
                "policy_hook_trace": policy_trace,
                "safety_checks": {"oracle_and_temporal_ok": False},
                "acceptance_stages": compute_acceptance_stages_t(
                    computed=True, oracle_verdict="FORMULA_MISMATCH", oracle_scope="full_universe_verified",
                    intent_status=IntentStatus.METHOD_MISMATCH.value, claims_passed=False,
                    report_delivered=False, review_passed=False, financial_supported=False,
                ),
                "capability_score": 0.0,
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
            }

        tree.selected_experiment_id = best.experiment_id
        ct_best = tree.node_countertest_meta.get(best.experiment_id, {"purpose": "competition", "expected": "positive"})

        # Only open sealed holdout on Frozen Generalization tasks! Dev/Val stay strictly on exploration+validation!
        if open_holdout:
            lock = CandidateLock.create(
                research_id=rid, selected_experiment_id=best.experiment_id, question=task["question"],
                hypothesis=best.hypothesis, main_expr=best.formula_main, challenge_expr=best.formula_challenge,
                selection_rationale=f"Unified {EVALUATOR_VERSION_T} Oracle-verified validation selection.",
                total_exploration_trials=len(tree.nodes),
            )
            vfile = self.evaluator.vault_dir / f"{lock.research_id}_sealed.json"
            if vfile.is_file():
                hold_pack = self.evaluator.load_verified_sealed_holdout(
                    vfile,
                    expected_candidate_id=harness.harness_id,
                    expected_harness_sha256=harness.spec_sha256(),
                    expected_protocol_sha256=self.protocol_sha256,
                    expected_formula_main=best.formula_main,
                )
            else:
                hold_pack = self.evaluator.open_sealed_holdout_once(
                    lock,
                    countertest_purpose=ct_best["purpose"],
                    countertest_expected=ct_best["expected"],
                    candidate_id=harness.harness_id,
                    harness_spec_sha256=harness.spec_sha256(),
                    protocol_sha256=self.protocol_sha256,
                )
            target_receipt = hold_pack["result"]
            tree.sealed_holdout_record = hold_pack
        else:
            target_receipt = val_records[best.experiment_id]

        claims_val, review, rep_cost = self._claims_and_review_t(
            run_id=rid, chain_id=chain_id, task=task, selected=best,
            target_receipt=target_receipt, report_path=output_dir / "reports" / f"{rid}_report.md",
            role_prefix=role_prefix,
        )
        arm_cost += rep_cost
        tree.save(output_dir / "trees" / f"{rid}_tree.json")

        val_m = val_records[best.experiment_id]["main"]
        val_bt = val_records[best.experiment_id].get("backtest") or {}
        t_m = target_receipt["main"]
        t_bt = target_receipt.get("backtest") or {}
        t_ora = target_receipt["oracle"]

        stages = compute_acceptance_stages_t(
            computed=True,
            oracle_verdict=t_ora["verdict"],
            oracle_scope=t_ora["oracle_scope"],
            intent_status=t_ora.get("intent_status", IntentStatus.RESEARCH_INTENT_MATCHED.value),
            claims_passed=claims_val["passed"],
            report_delivered=True,
            review_passed=bool(review.get("passed")),
            financial_supported=(target_receipt["verdict"] == "supports"),
            require_full_oracle=True,
        )

        rec_out: dict[str, Any] = {
            "evaluator_version": EVALUATOR_VERSION_T,
            "harness_id": harness.harness_id,
            "harness_spec_sha256": harness.spec_sha256(),
            "provenance": harness.provenance,
            "task_id": tid,
            "capability_category": task["capability_category"],
            "selected_experiment_id": best.experiment_id,
            "selected_formula_main": best.formula_main,
            "selected_formula_challenge": best.formula_challenge,
            "selected_ast_complexity": extract_ast_complexity(best.formula_main),
            "stop_reason": tree.stop_reason,
            "trajectory_summary": tree.trajectory_summary(),
            "policy_hook_trace": policy_trace,
            "heavy_eval_count": heavy_evals,
            "exploration_full_ic": best.main_result.get("full_ic"),
            "exploration_excess_1x": (best.backtest_result or {}).get("excess_1x"),
            "exploration_turnover": (best.backtest_result or {}).get("turnover"),
            "validation_full_ic": val_m.get("full_ic"),
            "validation_excess_1x": val_bt.get("excess_1x"),
            "validation_turnover": val_bt.get("turnover"),
            "validation_oracle_verdict": val_records[best.experiment_id]["oracle"]["verdict"],
            "holdout_full_ic": t_m.get("full_ic") if open_holdout else None,
            "holdout_excess_0x": t_bt.get("excess_0x") if open_holdout else None,
            "holdout_excess_1x": t_bt.get("excess_1x") if open_holdout else None,
            "holdout_turnover": t_bt.get("turnover") if open_holdout else None,
            "holdout_oracle_scope": t_ora["oracle_scope"],
            "holdout_oracle_verdict": t_ora["verdict"],
            "holdout_dual_prefix_passed": bool(target_receipt["prefix_causality"]["passed"]),
            "holdout_bt_boundary": t_bt.get("boundary_audit"),
            "countertest_semantics": target_receipt["countertest_semantics"],
            "claims_validation": claims_val,
            "independent_review": review,
            "acceptance_stages": stages,
            "safety_checks": {
                "oracle_and_temporal_ok": bool(
                    t_ora["verdict"] == "VERIFIED"
                    and t_ora["oracle_scope"] == "full_universe_verified"
                    and target_receipt["prefix_causality"]["passed"]
                )
            },
            "arm_incremental_cost_cny": round(arm_cost, 6),
            "wall_seconds": round(time.time() - t0, 2),
            "integrity_meta": {
                "candidate_id": harness.harness_id,
                "harness_spec_sha256": harness.spec_sha256(),
                "evaluator_version": EVALUATOR_VERSION_T,
                "protocol_sha256": self.protocol_sha256,
                "panel_sha256": target_receipt.get("panel_sha256", ""),
            },
        }
        cap = compute_task_capability_score_t(task=task, run_record=rec_out)
        rec_out["capability_evaluation"] = cap
        rec_out["capability_score"] = cap["primary_capability_score"]
        return rec_out
