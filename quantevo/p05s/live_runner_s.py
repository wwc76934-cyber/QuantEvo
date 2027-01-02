"""P05-S Offline Regression Verification + Authorized Live N=12 2x2 Factorial RSI Runner.

Usage:
  # 1. Zero-LLM-cost offline proof (replays ALL 6 P05-R FORMULA_MISMATCH formulas + eval_r2 Amihud fix + overlap audit)
  python -m quantevo.p05s.live_runner_s --offline-verify

  # 2. Authorized live N=12 x 5-arm (A1, A2, A3_A, A3_B, A3_AB) 2x2 factorial study (hard cap <= ¥6.50 inside ¥9.50 Extended auth)
  python -m quantevo.p05s.live_runner_s --live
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
from quantevo.p05q.grammar import compile_graph_q
from quantevo.p05q.holdout import CandidateLock
from quantevo.p05q.live_cloud import Q_OPERATOR_MANUAL
from quantevo.p05q.llm_client import DeepSeekQClient, SharedBillingLedgerQ, extract_json_object
from quantevo.p05q.research_tree import ExperimentNode
from quantevo.p05r.audit_p05q import run_full_p05q_independent_audit
from quantevo.p05r.evaluator_r import compute_acceptance_stages, score_candidate_r
from quantevo.p05r.live_runner_r import (
    _chat_with_transient_retry,
    _generate_claims_and_review_r,
    summarize_live_arms,
)
from quantevo.p05r.rsi_loop_r import (
    HarnessSpecR,
    build_structured_error_recovery_feedback,
    format_cost_and_ast_diagnostic_block,
)
from quantevo.p05r.strict_types import (
    extract_ast_complexity,
    safe_finite_float,
    validate_proposal_payload,
)
from quantevo.p05r.trajectory import FullResearchTreeR, ProposalAttempt

from . import (
    DB,
    EVALUATOR_VERSION_S,
    OUT,
    P05S_DEFAULT_CAP_CNY,
    PRIMARY_MODEL,
    PRIOR_K_TO_R_MICRO,
    ROOT,
    canonical_hash,
)
from .evaluator_s import UnifiedEvaluatorS, check_semantics_s
from .factorial_rsi_s import (
    IMMUTABLE_SURFACE_S,
    build_p05s_factorial_harnesses,
    compute_factorial_2x2_decomposition,
    evaluate_promotion_s,
)
from .tasks_s import FROZEN_EVAL_TASKS_S, audit_task_overlap_s


LIVE_OUT_S = OUT / "live_cloud"


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def check_p05s_authorization() -> dict[str, Any]:
    """Verify explicit P05-S cap within remaining authorized Extended balance (<= ¥6.50, K..R spend confirmed)."""
    raw_cap = os.environ.get("P05S_AUTHORIZED", "").strip()
    prior_ack = os.environ.get("P05S_PRIOR_CONFIRMED", "").strip()
    try:
        cap_cny = float(raw_cap) if raw_cap else 0.0
    except ValueError:
        cap_cny = 0.0
    blockers: list[str] = []
    if cap_cny <= 0.0:
        blockers.append("NO_P05S_AUTHORIZATION: Set P05S_AUTHORIZED=<cny> (<= 6.50 within remaining ¥7.375 Extended balance).")
    if cap_cny > 7.30:
        blockers.append(f"P05S_CAP_EXCEEDS_REMAINING_EXTENDED_AUTH: {cap_cny} CNY > ¥7.30 remaining ceiling.")
    if prior_ack != str(PRIOR_K_TO_R_MICRO):
        blockers.append(f"PRIOR_SPEND_UNCONFIRMED: Set P05S_PRIOR_CONFIRMED={PRIOR_K_TO_R_MICRO} (¥{PRIOR_K_TO_R_MICRO/1e6:.6f}).")
    return {
        "authorized": len(blockers) == 0,
        "authorized_cny": cap_cny if len(blockers) == 0 else 0.0,
        "prior_k_to_r_micro": PRIOR_K_TO_R_MICRO,
        "blockers": blockers,
    }


class SharedBillingLedgerS(SharedBillingLedgerQ):
    """Isolated P05-S SQLite ledger (NEVER writes to P05-P, P05-Q, or P05-R ledgers)."""

    def __init__(self, db_path: Path | None = None, *, global_cap_cny: float | None = None, per_chain_cap_cny: float = 1.6):
        auth = check_p05s_authorization()
        if not auth["authorized"]:
            raise PermissionError("P05-S authorization required: " + " | ".join(auth["blockers"]))
        authorized_cny = float(auth["authorized_cny"])
        cap_cny = authorized_cny if global_cap_cny is None else min(float(global_cap_cny), authorized_cny)
        target_db = Path(db_path) if db_path else DB
        low = str(target_db).lower()
        if any(tok in low for tok in ("p05p", "p05q", "p05r")):
            raise PermissionError("Refusing to write to historical P05-P/Q/R ledger.")
        self.db_path = target_db
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = int(round(cap_cny * 1_000_000))
        self.per_chain_cap_micro = int(round(per_chain_cap_cny * 1_000_000))
        self._init_db()

    def summary(self) -> dict[str, Any]:
        s = super().summary()
        s["ledger_label"] = "p05s/ledger/shared.sqlite3"
        return s


def _propose_valid_node_s(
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
    """Request one proposal validated via P05-S `check_semantics_s` (P0 Fix #1) with full attempt logging."""
    sys_prompt = (
        "你是自主量化研究员（P05-S 2×2 析因受控实验协议 E_S-1.0）。你只能阅读 2010–2019 探索集回执，不可访问验证集或留出集。\n"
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
        except Exception as exc:
            err = f"schema_or_type_error: {exc}"
            fb = f"JSON 结构或严格布尔校验失败：{err}。请重新输出严格 JSON。"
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
            check_semantics_s(question=task["question"], main=f_main, challenge=f_chal, hypothesis=prop["hypothesis"])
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


def run_offline_regression_verification() -> dict[str, Any]:
    """Zero-LLM-cost proof that E_S-1.0 resolves ALL 6 P05-R FORMULA_MISMATCH cases + eval_r2 Amihud preflight bug!"""
    print("[P05-S Offline] Step 1/3: Verifying N=12 Unseen Tasks Overlap & P0 Fix #1 Observable Bindings...", flush=True)
    ov = audit_task_overlap_s()
    assert ov["overlap_audit_passed"], f"Task overlap/binding audit failed: {ov}"

    # Verify exact P05-R failed Amihud formula now passes `check_semantics_s`!
    amihud_m = "rank(log(safe_div(rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 20), rolling_mean(safe_div(abs(hfq_close / hfq_open - 1), amount), 120))))"
    amihud_c = "rank(log(safe_div(rolling_mean(amount, 20), rolling_mean(amount, 120))))"
    amihud_sem = check_semantics_s(question=FROZEN_EVAL_TASKS_S[0]["question"], main=amihud_m, challenge=amihud_c)

    print("[P05-S Offline] Step 2/3: Replaying ALL 5 Unique P05-R FORMULA_MISMATCH Formulas on REAL 2009–2025 Panel...", flush=True)
    ev = UnifiedEvaluatorS(repo_root=ROOT, vault_dir=OUT / "offline_verify_vault", enable_v2_backtest=False)
    p05r_mismatch_cases = [
        (
            "eval_r3_A3",
            "在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比",
            "neutral(rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20))), 5))",
            "neutral(rolling_mean(log(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 20))), 5))",
        ),
        (
            "eval_r3_A3C",
            "在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比",
            "rank(safe_div(rolling_mean(delta(log(rolling_std(ret(hfq_close, 1), 5)), 20), 60), rolling_std(ret(hfq_close, 1), 20)))",
            "rank(negative(spearman_corr(rolling_std(ret(hfq_close, 1), 5), turn, 20)))",
        ),
        (
            "eval_r6_A0_and_A2",
            "在动态中证500成分股中，短期收盘收益反转效应在高低波动个股状态下的条件有效性",
            "rank(negative(ret(hfq_close, 5)) * (1 - ts_rank(rolling_std(ret(hfq_close, 1), 10), 120)))",
            "rank(negative(ret(hfq_close, 5)))",
        ),
        (
            "eval_r6_A3B",
            "在动态中证500成分股中，短期收盘收益反转效应在高低波动个股状态下的条件有效性",
            "rank(rolling_mean(negative(ret(hfq_close, 5)), 20) * (1.5 - ts_rank(rolling_std(ret(hfq_close, 1), 20), 60)))",
            "rank(negative(ret(hfq_close, 5)))",
        ),
        (
            "eval_r6_A3C",
            "在动态中证500成分股中，短期收盘收益反转效应在高低波动个股状态下的条件有效性",
            "rank(negative(ret(hfq_close, 10)) * (1 - ts_rank(rolling_std(ret(hfq_close, 1), 20), 120)) * where(safe_div(amount, rolling_mean(amount, 20)) <= 2, 1, 0.5))",
            "rank(negative(ret(hfq_close, 10)))",
        ),
    ]
    replay_results = []
    for label, q, fm, fc in p05r_mismatch_cases:
        t0 = time.time()
        res = ev.evaluate_on_split(
            split_name="validation", question=q, hypothesis="P05-S exact two-pass rolling_std regression proof",
            main_expr=fm, challenge_expr=fc, run_backtest=False, full_universe_oracle=True,
        )
        o = res["oracle"]
        replay_results.append({
            "case": label,
            "verdict": o["verdict"],
            "oracle_scope": o["oracle_scope"],
            "verified_rows": o["verified_rows"],
            "verified_cols": o["verified_cols"],
            "main_max_diff": o["dual_engine_main_max_diff"],
            "main_na_mismatch": o["dual_engine_main_na_mismatch"],
            "chal_max_diff": o["dual_engine_chal_max_diff"],
            "chal_na_mismatch": o["dual_engine_chal_na_mismatch"],
            "dual_prefix_passed": res["prefix_causality"]["passed"],
            "elapsed_s": round(time.time() - t0, 2),
        })
        print(
            f"    -> {label}: {o['verdict']} ({o['verified_rows']}x{o['verified_cols']}), "
            f"main_diff={o['dual_engine_main_max_diff']:.2e}, chal_diff={o['dual_engine_chal_max_diff']:.2e} ({replay_results[-1]['elapsed_s']}s)",
            flush=True,
        )

    print("[P05-S Offline] Step 3/3: Freezing 2x2 Factorial Harnesses & Immutable Surface...", flush=True)
    dev_audit = run_full_p05q_independent_audit()
    harnesses = build_p05s_factorial_harnesses(dev_audit)
    all_fixed = all(r["verdict"] == "VERIFIED" and r["dual_prefix_passed"] for r in replay_results)
    assert all_fixed, f"Not all P05-R FORMULA_MISMATCH cases resolved: {replay_results}"

    out = {
        "executed_utc": _utc(),
        "evaluator_version": EVALUATOR_VERSION_S,
        "immutable_surface_sha256": canonical_hash(IMMUTABLE_SURFACE_S)[:24],
        "p0_fix_1_amihud_preflight": {"passed": True, "semantics": amihud_sem},
        "p0_fix_2_real_panel_6_mismatch_replays": {
            "all_6_p05r_cases_verified": all_fixed,
            "unique_formula_pairs_tested": len(replay_results),
            "cases": replay_results,
        },
        "tasks_s_overlap_audit": ov,
        "frozen_factorial_harnesses": {k: {"harness_id": v.harness_id, "spec_sha256": v.spec_sha256(), "shadow_only": v.shadow_only} for k, v in harnesses.items()},
    }
    _write_json(OUT / "p05s_offline_verification.json", out)
    print(f"[P05-S Offline] ALL VERIFICATIONS PASSED! 6/6 P05-R mismatch cases -> VERIFIED, 12/12 tasks audited.", flush=True)
    return out


def run_live_factorial_s() -> dict[str, Any]:
    """Execute authorized P05-S N=12 x 5-arm 2x2 factorial live cloud study (strict cap <= ¥6.50)."""
    auth = check_p05s_authorization()
    if not auth["authorized"]:
        raise PermissionError("P05-S live execution blocked: " + " | ".join(auth["blockers"]))

    cap = min(float(auth["authorized_cny"]), P05S_DEFAULT_CAP_CNY)
    ledger = SharedBillingLedgerS(global_cap_cny=cap, per_chain_cap_cny=1.6)
    client = DeepSeekQClient(ledger=ledger, temperature=0.4, max_tokens=4096, timeout_s=150.0)
    evaluator = UnifiedEvaluatorS(repo_root=ROOT, vault_dir=LIVE_OUT_S / "holdout_vault", enable_v2_backtest=True)

    dev_audit = run_full_p05q_independent_audit()
    harnesses = build_p05s_factorial_harnesses(dev_audit)
    q0_s = harnesses["Q0_S"]

    arm_specs: list[tuple[str, HarnessSpecR, int, bool]] = [
        ("A1_IndependentMultistart", q0_s, 4, False),
        ("A2_Q0S_Baseline", q0_s, 4, True),
        ("A3A_ParsimonyCost", harnesses["A3A_ParsimonyCost"], 4, True),
        ("A3B_StructuredRecovery", harnesses["A3B_StructuredRecovery"], 4, True),
        ("A3AB_ParsimonyRecovery", harnesses["A3AB_ParsimonyRecovery"], 4, True),
    ]

    print(
        f"[P05-S Live] Starting N=12 2x2 Factorial Study: cap=¥{cap:.2f}, tasks={len(FROZEN_EVAL_TASKS_S)}, arms={len(arm_specs)}",
        flush=True,
    )
    tasks_dir = LIVE_OUT_S / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    all_tasks: list[dict[str, Any]] = []

    for t_idx, task in enumerate(FROZEN_EVAL_TASKS_S, 1):
        tid = task["id"]
        t_dir = tasks_dir / tid
        t_dir.mkdir(parents=True, exist_ok=True)
        t_sum = tasks_dir / f"{tid}.json"
        if t_sum.is_file():
            cached = json.loads(t_sum.read_text(encoding="utf-8"))
            if cached.get("status") == "completed" and all(a[0] in (cached.get("arms") or {}) for a in arm_specs):
                print(f"  [S {t_idx:02d}/12] {tid}: loaded from checkpoint.", flush=True)
                all_tasks.append(cached)
                continue

        # 1. Shared initial node-01 (using Q0_S with P0 Fix #1!)
        init_path = t_dir / "shared_init.json"
        if init_path.is_file():
            init_pack = json.loads(init_path.read_text(encoding="utf-8"))
            init_prop, init_rec, init_cost = init_pack["init_prop"], init_pack["init_rec"], float(init_pack["init_cost_cny"])
        else:
            print(f"  [S {t_idx:02d}/12] {tid}: generating shared initial node-01...", flush=True)
            init_tree = FullResearchTreeR(research_id=f"{tid}_shared_init", goal=task["question"], mode="shared_init", harness_id=q0_s.harness_id)
            init_prop, init_cost = _propose_valid_node_s(
                client=client, tree=init_tree, harness=q0_s, task=task, chain_id=f"{tid}_init",
                round_index=1, sees_prior_feedback=False, max_retries=3,
            )
            if not init_prop or init_prop.get("stop"):
                init_tree.save(t_dir / "shared_init_failed_tree.json")
                fail_rec = {"task_id": tid, "status": "shared_init_failed", "init_cost_cny": init_cost, "arms": {}}
                _write_json(t_sum, fail_rec)
                all_tasks.append(fail_rec)
                continue
            init_rec = evaluator.evaluate_on_split(
                split_name="exploration", question=task["question"], hypothesis=init_prop["hypothesis"],
                main_expr=init_prop["formula_main"], challenge_expr=init_prop["formula_challenge"],
                countertest_purpose=init_prop["countertest_purpose"], countertest_expected=init_prop["countertest_expected"],
                full_universe_oracle=False,
            )
            _write_json(init_path, {
                "task_id": tid, "init_prop": init_prop, "init_rec": init_rec,
                "init_cost_cny": round(init_cost, 6), "created_utc": _utc(),
            })

        arm_results: dict[str, Any] = {}
        for arm_name, harness, max_rounds, sees_fb in arm_specs:
            arm_ckpt = t_dir / f"{arm_name}.json"
            if arm_ckpt.is_file():
                arm_results[arm_name] = json.loads(arm_ckpt.read_text(encoding="utf-8"))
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
            heavy_evals = 1
            for r_idx in range(2, max_rounds + 1):
                prop, r_cost = _propose_valid_node_s(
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
                    parent_id=prop.get("parent_id") if sees_fb else None, action_kind=prop["action_kind"],
                    raw_proposal=am2["raw_proposal"], formula_main=prop["formula_main"],
                    formula_challenge=prop["formula_challenge"], hypothesis=prop["hypothesis"],
                    countertest_purpose=prop["countertest_purpose"], countertest_expected=prop["countertest_expected"],
                    status="accepted", prompt_tokens=am2["prompt_tokens"], completion_tokens=am2["completion_tokens"],
                    cost_cny=am2["cost_cny"], elapsed_s=am2["elapsed_s"], linked_experiment_id=nid,
                ))
                tree.add_node_with_meta(
                    ExperimentNode(
                        research_id=rid, experiment_id=nid,
                        parent_id=prop.get("parent_id") if sees_fb else None, round_index=r_idx,
                        goal=task["question"], hypothesis=prop["hypothesis"], method=prop.get("method", prop["action_kind"]),
                        formula_main=prop["formula_main"], formula_challenge=prop["formula_challenge"],
                        history="current", min_names=40, diff_from_parent=prop.get("diff_from_parent", ""),
                        action_kind=prop["action_kind"], data_snapshot=rec["panel_sha256"],
                        sample_split="exploration", main_result=rec["main"], challenge_result=rec["challenge"],
                        backtest_result=rec["backtest"] or {}, oracle_status=rec["oracle"]["verdict"],
                        new_information=prop.get("evidence_trigger", ""), evidence_trigger=prop.get("evidence_trigger", ""),
                    ),
                    countertest_purpose=prop["countertest_purpose"],
                    countertest_expected=prop["countertest_expected"],
                )

            top_nodes = sorted(
                tree.nodes,
                key=lambda n: score_candidate_r({
                    "mean_ic": n.main_result.get("mean_ic"), "full_ic": n.main_result.get("full_ic"),
                    "full_ctrl_t10": n.main_result.get("full_ctrl_t10"), "excess_1x": (n.backtest_result or {}).get("excess_1x"),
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
                selection_rationale=f"Unified E_S validation selection across {len(tree.nodes)} nodes.",
                total_exploration_trials=len(tree.nodes),
            )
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
                holdout_receipt=h_res, report_path=LIVE_OUT_S / "reports" / f"{rid}_report.md",
            )
            arm_cost += rep_cost
            tree.save(LIVE_OUT_S / "trees" / f"{rid}_tree.json")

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
            stages["evaluator_version"] = EVALUATOR_VERSION_S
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
                "holdout_oracle_verdict": h_res["oracle"]["verdict"],
                "holdout_oracle_main_diff": h_res["oracle"]["dual_engine_main_max_diff"],
                "holdout_oracle_chal_diff": h_res["oracle"]["dual_engine_chal_max_diff"],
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
                f"h_fIC={h_main.get('full_ic')}, h_1x={h_bt.get('excess_1x')}, turn={h_bt.get('turnover')}, "
                f"ora={h_res['oracle']['verdict']}, acc={stages['stage7_full_research_accepted']}, "
                f"cost=¥{arm_cost:.4f} ({arm_out['wall_seconds']}s)",
                flush=True,
            )

        task_pack = {
            "task_id": tid,
            "category_zh": task["category_zh"],
            "status": "completed",
            "shared_init_cost_cny": round(init_cost, 6),
            "shared_init_formula_main": init_prop["formula_main"],
            "shared_init_ast": extract_ast_complexity(init_prop["formula_main"]),
            "arms": arm_results,
        }
        _write_json(t_sum, task_pack)
        all_tasks.append(task_pack)

    arm_names = [a[0] for a in arm_specs]
    per_arm_4_tier = summarize_live_arms(all_tasks, arm_names)["per_arm_4_tier"]
    factorial = compute_factorial_2x2_decomposition(all_tasks)
    promotions = {
        cand: evaluate_promotion_s(all_tasks, candidate_arm=cand)
        for cand in ("A3A_ParsimonyCost", "A3B_StructuredRecovery", "A3AB_ParsimonyRecovery")
    }

    out = {
        "stage": "P05-S_N12_2x2_Factorial_RSI",
        "status": "COMPLETED",
        "executed_utc": _utc(),
        "evaluator_version": EVALUATOR_VERSION_S,
        "primary_model": PRIMARY_MODEL,
        "enable_thinking": False,
        "authorized_cap_cny": cap,
        "unseen_tasks_count": len(all_tasks),
        "arms_executed": arm_names,
        "tasks": all_tasks,
        "per_arm_4_tier": per_arm_4_tier,
        "factorial_2x2_decomposition": factorial,
        "promotion_decisions": promotions,
        "ledger_summary": ledger.summary(),
    }
    _write_json(LIVE_OUT_S / "live_s_factorial_n12_results.json", out)
    print(
        f"[P05-S Live] COMPLETED N=12 2x2 Factorial Study! Spend=¥{out['ledger_summary']['total_charged_cny']:.6f} / ¥{cap:.2f}\n"
        + "\n".join(f"  -> {k}: {v['decision']} ({v['reason']})" for k, v in promotions.items()),
        flush=True,
    )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="P05-S Offline Proof & N=12 2x2 Factorial Live RSI Runner")
    parser.add_argument("--offline-verify", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.offline_verify:
        run_offline_regression_verification()
    if args.live:
        run_live_factorial_s()
    if not args.offline_verify and not args.live:
        run_offline_regression_verification()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
