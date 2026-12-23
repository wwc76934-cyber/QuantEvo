"""P05-R One-Command Authorized Live Cloud A0/A1/A2/A3 Controlled Experiment Runner.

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
- Every accepted AND rejected model proposal is logged in `FullResearchTreeR`.
- Validation & Sealed Holdout BOTH run `full_universe_verified` Oracle + dual prefix causality +
  purge-safe V2 backtest (`E_R`), and independent reviews enforce strict `parse_strict_bool` +
  canonical full evidence bundle (`build_canonical_evidence_bundle`).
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
from .tasks_r import FROZEN_EVAL_TASKS_R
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
        "主/反证独立回看窗口、反证语义判定与双轨 Oracle 状态。\n"
        "2. 报告作者在定性论断中按规定不重复手写小数，具体数值以程序签名表为准；只要定性方向、显著性、残差衰减、成本转负与签名表一致即视为忠实，不要因正文未手写小数而拒稿。\n"
        "3. 仅输出严格 JSON 对象，且 pass_finance 与 pass_semantics 必须是原生 JSON 布尔值 true 或 false（绝不用字符串）：\n"
        '{"pass_finance": true, "pass_semantics": true, "issues": ["..."], "summary": "简洁中文终审结论"}'
    )
    payload = json.dumps(
        {
            "question": question,
            "canonical_evidence_bundle": canonical_bundle,
            "submitted_report_markdown": report_md[:6500],
        },
        ensure_ascii=False,
    )
    resp = client.chat(
        run_id=f"{run_id}-review",
        chain_id=chain_id,
        attempt_index=client.ledger.next_attempt_index(f"{run_id}-review"),
        role="independent_reviewer_r",
        enable_thinking=False,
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
            "cost_cny": resp["settlement"]["charged_cny"],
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
            "cost_cny": resp["settlement"]["charged_cny"],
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
        + "\n输出严格单个 JSON 对象（不要额外正文），格式：\n"
        '{"stop": false, "stop_reason": "", "parent_id": "node-01或null", "action_kind": "简短机制动作名", '
        '"evidence_trigger": "依据的历史探索集证据", "diff_from_parent": "与父节点差异", '
        '"hypothesis": "中文金融假设", "method": "方法简述", "formula_main": "...", "formula_challenge": "...", '
        '"countertest_purpose": "robustness|competition|direction|negative_control|placebo|incremental", '
        '"countertest_expected": "positive|negative|null", "complexity_justification": ""}\n'
        "其中 `stop` 必须是原生 JSON 布尔值 true 或 false。"
    )

    if round_index == 1 or not tree.nodes:
        user_body = (
            f"研究任务（{task['category_zh']}）：{task['question']}\n"
            f"反证方向参考：{task['expected_countertest_guidance']}\n"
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
            + "\n请根据上述真实探索集证据提出下一轮改进提案（或若已充分证伪则设置 `stop: true`）。"
        )

    msgs: list[dict[str, str]] = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": user_body},
    ]
    total_cost = 0.0
    for retry in range(max_retries):
        att_id = f"att-r{round_index:02d}-{retry}"
        resp = client.chat(
            run_id=f"{tree.research_id}-r{round_index}",
            chain_id=chain_id,
            attempt_index=client.ledger.next_attempt_index(f"{tree.research_id}-r{round_index}"),
            role=f"propose_{harness.single_mechanism_tag}",
            enable_thinking=False,
            messages=msgs,
        )
        cost = float(resp["settlement"]["charged_cny"])
        total_cost += cost
        raw_txt = resp["content"]
        u = resp.get("usage") or {}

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
                prompt_tokens=int(u.get("prompt_tokens") or 0), completion_tokens=int(u.get("completion_tokens") or 0),
                cost_cny=cost, elapsed_s=float(resp["elapsed_s"]),
            ))
            msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": fb}])
            continue

        if prop["stop"]:
            tree.record_attempt(ProposalAttempt(
                attempt_id=att_id, round_index=round_index, retry_index=retry, parent_id=prop.get("parent_id"),
                action_kind="stop", raw_proposal=raw_txt[:1500], status="early_stop",
                rejection_reason=prop["stop_reason"],
                prompt_tokens=int(u.get("prompt_tokens") or 0), completion_tokens=int(u.get("completion_tokens") or 0),
                cost_cny=cost, elapsed_s=float(resp["elapsed_s"]),
            ))
            return prop, total_cost

        # Compile + semantics + novelty precheck
        f_main, f_chal = prop["formula_main"], prop["formula_challenge"]
        try:
            compile_graph_q(f_main, f_chal, ordered=True)
            check_semantics_q(question=task["question"], main=f_main, challenge=f_chal, hypothesis=prop["hypothesis"])
            nov = tree.check_proposal_novelty(f_main, prop["action_kind"], prop.get("diff_from_parent", ""))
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
                feedback_given=fb, prompt_tokens=int(u.get("prompt_tokens") or 0),
                completion_tokens=int(u.get("completion_tokens") or 0), cost_cny=cost, elapsed_s=float(resp["elapsed_s"]),
            ))
            msgs.extend([{"role": "assistant", "content": raw_txt}, {"role": "user", "content": fb}])
            continue

        # Accepted!
        prop["_attempt_meta"] = {
            "attempt_id": att_id,
            "retry_index": retry,
            "raw_proposal": raw_txt[:1500],
            "prompt_tokens": int(u.get("prompt_tokens") or 0),
            "completion_tokens": int(u.get("completion_tokens") or 0),
            "cost_cny": cost,
            "elapsed_s": float(resp["elapsed_s"]),
        }
        return prop, total_cost

    return None, total_cost


def _generate_claims_and_review_r(
    *,
    client: DeepSeekQClient,
    run_id: str,
    chain_id: str,
    task: dict[str, Any],
    selected: ExperimentNode,
    holdout_receipt: dict[str, Any],
    report_path: Path,
) -> tuple[dict[str, Any], dict[str, Any], float]:
    """Generate structured claims, compile canonical report, and run strict independent review under `E_R`."""
    bundle = build_canonical_evidence_bundle(
        receipt=holdout_receipt,
        main_expr=selected.formula_main,
        challenge_expr=selected.formula_challenge,
        history=selected.history,
        min_names=selected.min_names,
    )
    sys_prompt = (
        "你是量化研究报告撰稿人（P05-R 统一协议 E_R）。\n"
        "请基于 canonical_evidence_bundle 中的 signed_facts 撰写 5 条中文研究论断（claims），每条必须严格引用合法键名"
        "（仅来自 signed_facts 的键），并在正文定性准确描述方向、显著性、残差衰减、反证语义与交易成本拖累，不在 statement 中手写小数。\n"
        "仅输出 JSON 对象：{\"claims\": [{\"claim_id\": \"c1\", \"section\": \"conclusion|mechanism|residual|countertest|risk\", "
        "\"statement\": \"...\", \"cited_metrics\": [\"main.mean_ic\", ...], \"claim_type\": \"empirical|economic_interpretation|limitation\"}]}"
    )
    user_payload = json.dumps(
        {
            "question": task["question"],
            "selected_hypothesis": selected.hypothesis,
            "canonical_evidence_bundle": bundle,
        },
        ensure_ascii=False,
    )
    resp = client.chat(
        run_id=f"{run_id}-claims",
        chain_id=chain_id,
        attempt_index=client.ledger.next_attempt_index(f"{run_id}-claims"),
        role="research_claims_r",
        enable_thinking=False,
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_payload},
        ],
    )
    claims_cost = float(resp["settlement"]["charged_cny"])
    claims_ok = False
    report_md = ""
    claims_meta: dict[str, Any] = {}
    try:
        raw_obj = extract_json_object(resp["content"])
        raw_claims = raw_obj.get("claims") if isinstance(raw_obj, dict) else []
        claims = [
            ResearchClaim(
                claim_id=str(c.get("claim_id") or f"c{i+1}"),
                section=str(c.get("section") or "conclusion"),
                statement=str(c.get("statement") or ""),
                cited_metrics=[str(m) for m in (c.get("cited_metrics") or [])],
                claim_type=str(c.get("claim_type") or "empirical"),
            )
            for i, c in enumerate(raw_claims)
            if isinstance(c, dict)
        ]
        ctrl = RevisionController(max_revisions=2)
        compiled = compile_structured_report(
            question=task["question"],
            hypothesis=selected.hypothesis,
            formula_main=selected.formula_main,
            formula_challenge=selected.formula_challenge,
            receipt=holdout_receipt,
            claims=claims,
            revision_ctrl=ctrl,
        )
        claims_ok = bool(compiled["validation"]["passed"])
        report_md = compiled["report_markdown"]
        claims_meta = compiled["validation"]
    except Exception as exc:
        claims_meta = {"passed": False, "error": str(exc)}
        report_md = f"# Claims compilation failed\n\n{exc}\n"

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
    return {"passed": claims_ok, "detail": claims_meta}, review, claims_cost + float(review.get("cost_cny") or 0.0)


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

    print(f"[P05-R Live] Plan={plan}, cap=¥{cap:.2f}, tasks={len(FROZEN_EVAL_TASKS_R)}, arms={len(arm_specs)}", flush=True)
    tasks_dir = LIVE_OUT_R / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    all_task_results: list[dict[str, Any]] = []

    for task in FROZEN_EVAL_TASKS_R:
        tid = task["id"]
        t_path = tasks_dir / f"{tid}.json"
        if t_path.is_file():
            all_task_results.append(json.loads(t_path.read_text(encoding="utf-8")))
            continue

        print(f"  [Task {tid}] Generating shared initial node-01...", flush=True)
        init_tree = FullResearchTreeR(research_id=f"{tid}_shared_init", goal=task["question"], mode="shared_init", harness_id=q0.harness_id)
        init_prop, init_cost = _propose_valid_node_r(
            client=client, tree=init_tree, harness=q0, task=task, chain_id=f"{tid}_init",
            round_index=1, sees_prior_feedback=False, max_retries=3,
        )
        if not init_prop or init_prop.get("stop"):
            all_task_results.append({"task_id": tid, "status": "shared_init_failed", "init_cost_cny": init_cost})
            _write_json(t_path, all_task_results[-1])
            continue

        init_rec = evaluator.evaluate_on_split(
            split_name="exploration", question=task["question"], hypothesis=init_prop["hypothesis"],
            main_expr=init_prop["formula_main"], challenge_expr=init_prop["formula_challenge"],
            countertest_purpose=init_prop["countertest_purpose"], countertest_expected=init_prop["countertest_expected"],
            full_universe_oracle=False,
        )

        arm_results: dict[str, Any] = {}
        for arm_name, harness, max_rounds, sees_fb in arm_specs:
            t0 = time.time()
            rid = f"{tid}_{arm_name}"
            chain_id = f"{tid}_{arm_name}"
            tree = FullResearchTreeR(research_id=rid, goal=task["question"], mode=arm_name, harness_id=harness.harness_id)

            # Seed EXACT SAME shared initial node-01 across all arms!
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
                rec = evaluator.evaluate_on_split(
                    split_name="exploration", question=task["question"], hypothesis=prop["hypothesis"],
                    main_expr=prop["formula_main"], challenge_expr=prop["formula_challenge"],
                    countertest_purpose=prop["countertest_purpose"], countertest_expected=prop["countertest_expected"],
                    full_universe_oracle=False,
                )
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
            arm_results[arm_name] = {
                "harness_id": harness.harness_id,
                "selected_experiment_id": best.experiment_id,
                "selected_formula_main": best.formula_main,
                "selected_ast_complexity": extract_ast_complexity(best.formula_main),
                "trajectory_summary": tree.trajectory_summary(),
                "validation_full_ic": val_records[best.experiment_id]["main"].get("full_ic"),
                "holdout_mean_ic": h_res["main"].get("mean_ic"),
                "holdout_full_ic": h_res["main"].get("full_ic"),
                "holdout_excess_1x": (h_res.get("backtest") or {}).get("excess_1x"),
                "holdout_turnover": (h_res.get("backtest") or {}).get("turnover"),
                "holdout_oracle_scope": h_res["oracle"]["oracle_scope"],
                "holdout_dual_prefix_passed": h_res["prefix_causality"]["passed"],
                "countertest_semantics": h_res["countertest_semantics"],
                "acceptance_stages": stages,
                "independent_review": review,
                "arm_incremental_cost_cny": round(arm_cost, 6),
                "wall_seconds": round(time.time() - t0, 2),
            }

        task_pack = {
            "task_id": tid,
            "shared_init_cost_cny": round(init_cost, 6),
            "shared_init_formula_main": init_prop["formula_main"],
            "arms": arm_results,
        }
        _write_json(t_path, task_pack)
        all_task_results.append(task_pack)

    out = {
        "plan": plan,
        "status": "COMPLETED",
        "executed_utc": _utc(),
        "evaluator_version": EVALUATOR_VERSION_R,
        "authorized_cap_cny": cap,
        "tasks": all_task_results,
        "ledger_summary": ledger.summary(),
        "promotion_decision": evaluate_promotion_decision({"status": "COMPLETED", "tasks": all_task_results}),
    }
    _write_json(LIVE_OUT_R / f"live_r_{plan}_results.json", out)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="P05-R Authorized Live Cloud Controlled RSI Runner")
    parser.add_argument("--plan", choices=("core", "extended"), default="core")
    args = parser.parse_args()
    run_live_plan_r(plan=args.plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
