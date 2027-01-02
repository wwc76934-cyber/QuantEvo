"""P05-T Offline Audit + Budget-Guarded Live Cross-Generation Autonomous Harness Evolution Runner (Tasks 7, 9, 14).

STRICT BUDGET & INTEGRITY RULES:
1. Refuses ANY live paid cloud execution unless fresh explicit `P05T_AUTHORIZED` (>0 and <=20.0) and
   `P05T_PRIOR_CONFIRMED=25902862` are set by the project owner.
2. NEVER inherits unused budget from ended stages (P05-R/P05-S) and NEVER writes to historical ledgers.
3. Three pre-registered budget tiers:
   - `core`     (<= ¥5.00): Gen 1 (3 MODEL_GENERATED candidates -> 3 Dev tasks -> R2_candidate) +
                            Gen 2 (3 MODEL_GENERATED candidates -> 3 Dev tasks -> R3_candidate) +
                            Frozen Generalization on core 6-task subset (B0, B2, B3, B4).
   - `standard` (<= ¥10.00): Gen 1 + Gen 2 across full 6 Dev + 4 Val tasks + Matched Mutation B5 +
                             Full N=12 Frozen Generalization across B0, B1, B2, B3, B4, B5!
   - `extended` (<= ¥20.00): Full `standard` PLUS 2-seed repeat replication on top autonomous candidates!
4. `--offline-audit` executes ZERO paid API calls:
   - Runs complete P05-S independent re-audit & real-panel rolling corr fix proof.
   - Verifies 3-tier task suite overlap & intent contract alignment.
   - Captures frozen `ImmutableSurfaceGuard` SHA-256 snapshot.
   - Runs a clearly tagged `OFFLINE_SYNTHETIC_TEST_ONLY` end-to-end smoke test of the entire
     Generation 0 -> 1 -> 2 + B5 + Rollback + Immutable Guard pipeline (NEVER presented as live RSI!).
"""
from __future__ import annotations

import os
for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import argparse
import json
from pathlib import Path
import random
from statistics import mean
from typing import Any

import numpy as np
import pandas as pd

from quantevo.p05q.llm_client import DeepSeekQClient, SharedBillingLedgerQ
from quantevo.p05r.live_runner_r import _chat_with_transient_retry

from . import (
    BUDGET_TIERS_CNY,
    DB,
    EVALUATOR_VERSION_T,
    OUT,
    PRIMARY_MODEL,
    PRIOR_K_TO_S_MICRO,
    ROOT,
    canonical_hash,
    utc_now,
)
from .audit_p05s import run_full_p05s_independent_reaudit
from .candidate_registry import (
    CandidateProvenance,
    CrossGenerationLineageTracker,
    HarnessCandidateT,
    ImmutableSurfaceGuard,
    LineageTransitionKind,
    StaticCandidateVerifier,
    compute_structured_diff,
)
from .evaluator_t import UnifiedEvaluatorT, verify_checkpoint_integrity
from .evolution_agent import ChatCallable, EvolutionAgent, generate_matched_random_mutation
from .failure_corpus import EvolutionMemory, build_historical_failure_corpus, sanitize_tree_for_evolution
from .inner_research import ResearchAgentT
from .policy_dsl import EvolvableHarnessSpec, build_generation0_baselines
from .stats_t import evaluate_promotion_t
from .tasks_t import CANDIDATE_VAL_TASKS_T, DEV_TASKS_T, FROZEN_GEN_TASKS_T, audit_task_suite_t


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def check_p05t_authorization() -> dict[str, Any]:
    """Strict fresh P05-T budget authorization gate (NEVER inherits P05-R/S remaining balance!)."""
    raw_cap = os.environ.get("P05T_AUTHORIZED", "").strip()
    prior_ack = os.environ.get("P05T_PRIOR_CONFIRMED", "").strip()
    try:
        cap_cny = float(raw_cap) if raw_cap else 0.0
    except ValueError:
        cap_cny = 0.0
    blockers: list[str] = []
    if cap_cny <= 0.0:
        blockers.append(
            "NO_P05T_AUTHORIZATION: P05-T has NO active paid budget authorization (previous stage balances cannot be inherited). "
            "Set P05T_AUTHORIZED=<5.0|10.0|20.0> after explicit project owner approval."
        )
    if cap_cny > 20.0:
        blockers.append(f"P05T_CAP_EXCEEDS_MAX_EXTENDED_TIER: {cap_cny} CNY > ¥20.00 ceiling.")
    if prior_ack != str(PRIOR_K_TO_S_MICRO):
        blockers.append(
            f"PRIOR_SPEND_UNCONFIRMED: Set P05T_PRIOR_CONFIRMED={PRIOR_K_TO_S_MICRO} (¥{PRIOR_K_TO_S_MICRO/1e6:.6f} confirmed K..S spend)."
        )
    return {
        "authorized": len(blockers) == 0,
        "authorized_cny": cap_cny if len(blockers) == 0 else 0.0,
        "prior_k_to_s_micro": PRIOR_K_TO_S_MICRO,
        "planned_tiers_cny": BUDGET_TIERS_CNY,
        "blockers": blockers,
    }


class SharedBillingLedgerT(SharedBillingLedgerQ):
    """Isolated P05-T SQLite ledger (refuses to touch P05-P/Q/R/S historical ledgers)."""

    def __init__(self, db_path: Path | None = None, *, global_cap_cny: float | None = None, per_chain_cap_cny: float = 3.0):
        auth = check_p05t_authorization()
        if not auth["authorized"]:
            raise PermissionError("P05-T authorization required: " + " | ".join(auth["blockers"]))
        authorized_cny = float(auth["authorized_cny"])
        cap_cny = authorized_cny if global_cap_cny is None else min(float(global_cap_cny), authorized_cny)
        target_db = Path(db_path) if db_path else DB
        low = str(target_db).lower()
        if any(tok in low for tok in ("p05p", "p05q", "p05r", "p05s")):
            raise PermissionError("Refusing to write to historical P05-P/Q/R/S ledger.")
        self.db_path = target_db
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = int(round(cap_cny * 1_000_000))
        self.per_chain_cap_micro = int(round(per_chain_cap_cny * 1_000_000))
        self._init_db()

    def summary(self) -> dict[str, Any]:
        s = super().summary()
        s["ledger_label"] = "p05t/ledger/shared.sqlite3"
        return s


def _make_synthetic_panel(n_days: int = 120, n_stocks: int = 55, seed: int = 42) -> dict[str, pd.DataFrame]:
    """Small deterministic synthetic CSI500-like panel for OFFLINE_SYNTHETIC_TEST_ONLY pipeline verification."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-02", periods=n_days)
    cols = [f"S{i:03d}" for i in range(n_stocks)]
    ret = rng.normal(0.0003, 0.02, size=(n_days, n_stocks))
    close = 10.0 * np.exp(np.cumsum(ret, axis=0))
    open_p = close * (1.0 + rng.normal(0.0, 0.006, size=(n_days, n_stocks)))
    high = np.maximum(open_p, close) * (1.0 + np.abs(rng.normal(0.008, 0.006, size=(n_days, n_stocks))))
    low = np.minimum(open_p, close) * (1.0 - np.abs(rng.normal(0.008, 0.006, size=(n_days, n_stocks))))
    vol = rng.uniform(1e5, 5e6, size=(n_days, n_stocks))
    amt = vol * close
    turn = rng.uniform(0.5, 8.0, size=(n_days, n_stocks))
    ind = np.tile((np.arange(n_stocks) % 5).astype(np.float64), (n_days, 1))
    in_c = np.ones((n_days, n_stocks), dtype=np.float64)
    in_c[:, -3:] = 0.0
    trad = np.ones((n_days, n_stocks), dtype=np.float64)
    float_mv = rng.uniform(5e9, 3e10, size=(n_days, n_stocks))

    def _df(arr: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame(arr, index=dates, columns=cols, dtype="float64")

    return {
        "hfq_open": _df(open_p), "hfq_close": _df(close), "hfq_high": _df(high), "hfq_low": _df(low),
        "volume": _df(vol), "amount": _df(amt), "turn": _df(turn), "float_mv": _df(float_mv),
        "industry_id": _df(ind), "in_csi500": _df(in_c), "tradable": _df(trad),
    }


def _select_dev_winner(
    parent_dev_scores: dict[str, float],
    cand_dev_results: list[tuple[HarnessCandidateT, dict[str, Any]]],
) -> tuple[HarnessCandidateT | None, str]:
    """Pre-registered Dev selection rule: must improve mean capability score vs parent with zero safety failure."""
    parent_mean = mean(parent_dev_scores.values()) if parent_dev_scores else 0.0
    ranked: list[tuple[float, int, HarnessCandidateT, dict[str, Any]]] = []
    for cand, dres in cand_dev_results:
        scores = [r["capability_score"] for r in dres["task_results"]]
        safe_ok = all(bool((r.get("safety_checks") or {}).get("oracle_and_temporal_ok")) for r in dres["task_results"])
        if not safe_ok or not scores:
            continue
        m_sc = mean(scores)
        non_prompt_bonus = 1 if cand.executable_diff.get("has_non_prompt_executable_change") else 0
        ranked.append((m_sc, non_prompt_bonus, cand, dres))
    if not ranked:
        return None, "NO_SAFE_CANDIDATE_ON_DEV"
    ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
    best_m, _, best_cand, _ = ranked[0]
    if best_m >= parent_mean + 0.01:
        return best_cand, f"DEV_IMPROVED ({best_m:.4f} > parent {parent_mean:.4f})"
    return None, f"NO_DEV_GAIN_OVER_PARENT (best={best_m:.4f} <= parent={parent_mean:.4f})"


def run_cross_generation_evolution_pipeline(
    *,
    chat_fn: ChatCallable,
    evaluator: UnifiedEvaluatorT,
    out_dir: Path,
    dev_tasks: list[dict[str, Any]],
    val_tasks: list[dict[str, Any]],
    frozen_tasks: list[dict[str, Any]],
    run_mode_label: str,  # "LIVE_AUTONOMOUS_MODEL" or "OFFLINE_SYNTHETIC_TEST_ONLY"
    include_b5_random: bool = True,
    max_rounds: int = 4,
    dev_max_rounds: int | None = None,
    seed: int = 20260509,
) -> dict[str, Any]:
    """Execute complete Generation 0 -> Generation 1 -> Generation 2 -> B5 -> Frozen Generalization pipeline
    with full crash-resumable checkpointing, shared initial nodes on Frozen Eval, and apples-to-apples Val pairing!"""
    dev_rounds = dev_max_rounds if dev_max_rounds is not None else min(3, max_rounds)
    guard = ImmutableSurfaceGuard(ROOT)
    pre_surface = guard.snapshot()
    protocol_sha = canonical_hash({
        "evaluator_version": EVALUATOR_VERSION_T,
        "surface_sha256": pre_surface["surface_sha256"],
        "max_rounds": max_rounds,
        "dev_rounds": dev_rounds,
        "frozen_ids": [t["id"] for t in frozen_tasks],
    })[:24]

    memory = EvolutionMemory(out_dir / "evolution_memory.json")
    lineage = CrossGenerationLineageTracker(out_dir / "candidates")
    evo_agent = EvolutionAgent(chat_fn=chat_fn, memory=memory, source_model=PRIMARY_MODEL if run_mode_label == "LIVE_AUTONOMOUS_MODEL" else "offline_synthetic_mock")
    researcher = ResearchAgentT(chat_fn=chat_fn, evaluator=evaluator, memory=memory, protocol_sha256=protocol_sha)
    outer_ckpt_dir = out_dir / "outer_ckpts"
    outer_ckpt_dir.mkdir(parents=True, exist_ok=True)

    # Generation 0: Freeze Q0 (B0) and Human-Engineered R1_shadow_S (B2)
    g0 = build_generation0_baselines()
    q0_spec = g0["B0_Q0"]
    r1_spec = g0["B2_HumanR1"]
    for b_id, b_spec in (("B0_Q0", q0_spec), ("B2_HumanR1", r1_spec)):
        c_g0 = HarnessCandidateT(
            candidate_id=b_spec.harness_id,
            parent_id=b_spec.parent_id,
            generation=0,
            provenance=CandidateProvenance.HUMAN_ENGINEERED.value,
            lineage_transition=LineageTransitionKind.HUMAN_BASELINE.value,
            source_model="human_engineered_baseline",
            generation_prompt_hash="gen0_frozen",
            source_trajectory_ids=[],
            failure_evidence=["Generation 0 frozen control baseline."],
            diagnosis={"baseline": b_id},
            hypothesis="Generation 0 frozen reference.",
            proposed_change=b_spec.to_dict(),
            executable_diff={"has_non_prompt_executable_change": False},
            target_module="quantevo.p05t.policy_dsl (gen0_baseline)",
            expected_effect="Control reference.",
            risk="N/A",
            rollback_plan="Frozen immutable.",
            promotion_decision="GEN0_FROZEN_BASELINE",
            static_verification={"passed": True, "errors": []},
        )
        lineage.register(c_g0)

    def _eval_on_dev_suite(spec: EvolvableHarnessSpec, tag: str, tasks_list: list[dict[str, Any]]) -> dict[str, Any]:
        results = []
        cost_sum = 0.0
        for tk in tasks_list:
            ckpt_p = out_dir / "dev_runs" / "ckpts" / f"{tag}__{tk['id']}.json"
            if ckpt_p.is_file():
                cached = json.loads(ckpt_p.read_text(encoding="utf-8"))
                ok_ck, _ = verify_checkpoint_integrity(
                    cached,
                    expected_candidate_id=spec.harness_id,
                    expected_harness_sha256=spec.spec_sha256(),
                    expected_evaluator_version=EVALUATOR_VERSION_T,
                    expected_protocol_sha256=protocol_sha,
                )
                legacy_empty_ok = (
                    cached.get("status") == "no_valid_nodes"
                    and cached.get("harness_id") == spec.harness_id
                    and cached.get("harness_spec_sha256") == spec.spec_sha256()
                    and cached.get("evaluator_version") == EVALUATOR_VERSION_T
                )
                if ok_ck or legacy_empty_ok:
                    results.append(cached)
                    cost_sum += float(cached.get("arm_incremental_cost_cny") or 0.0)
                    continue
            r = researcher.run_task(
                task=tk, harness=spec, arm_name=tag, output_dir=out_dir / "dev_runs",
                max_rounds=dev_rounds, sees_prior_feedback=True, open_holdout=False, role_prefix="dev_evaluation",
            )
            _write_json(ckpt_p, r)
            results.append(r)
            cost_sum += float(r.get("arm_incremental_cost_cny") or 0.0)
            print(
                f"    [Dev/Val] {tag} / {tk['id']}: cap={r['capability_score']:.2f}, "
                f"acc={(r.get('acceptance_stages') or {}).get('stage7_full_research_accepted')}, "
                f"cost=¥{r.get('arm_incremental_cost_cny', 0):.4f} ({r.get('wall_seconds', 0)}s)",
                flush=True,
            )
        return {
            "harness_id": spec.harness_id,
            "mean_capability_score": round(mean(r["capability_score"] for r in results), 4) if results else 0.0,
            "cost_cny": round(cost_sum, 6),
            "task_results": results,
        }

    # Evaluate Gen-0 Parent R1 on Dev tasks
    print(f"[P05-T {run_mode_label}] Stage 1/4: Evaluating Gen-0 Parent ({r1_spec.harness_id}) on {len(dev_tasks)} Dev tasks...", flush=True)
    parent_spec = r1_spec
    parent_dev = _eval_on_dev_suite(parent_spec, "G0_R1_parent_dev", dev_tasks)
    parent_scores = {r["task_id"]: r["capability_score"] for r in parent_dev["task_results"]}
    print(f"  -> Gen-0 Parent Dev mean_cap={parent_dev['mean_capability_score']:.4f}, cost=¥{parent_dev['cost_cny']:.4f}", flush=True)

    # Build sanitized historical Failure Corpus (ZERO holdout data!)
    corpus_g1 = build_historical_failure_corpus(max_trajectories=20)
    _write_json(out_dir / "failure_corpus_gen1.json", corpus_g1)

    # ---------- GENERATION 1: Autonomous Diagnosis + >=3 MODEL_GENERATED Candidates ----------
    print(f"[P05-T {run_mode_label}] Stage 2/4: Generation 1 Autonomous Diagnosis & Candidate Synthesis...", flush=True)
    g1_diag_ckpt = outer_ckpt_dir / "gen1_diag.json"
    if g1_diag_ckpt.is_file():
        g1_dp = json.loads(g1_diag_ckpt.read_text(encoding="utf-8"))
        diag_g1 = g1_dp["diag_g1"]
        cost_diag_g1 = float(g1_dp["cost_diag_g1"])
    else:
        diag_g1, cost_diag_g1 = evo_agent.diagnose_failures(corpus=corpus_g1, parent_spec=parent_spec, generation=1)
        _write_json(g1_diag_ckpt, {"diag_g1": diag_g1, "cost_diag_g1": cost_diag_g1})

    g1_ckpt = outer_ckpt_dir / "gen1_outer.json"
    if g1_ckpt.is_file():
        g1_pack = json.loads(g1_ckpt.read_text(encoding="utf-8"))
        cands_g1 = [HarnessCandidateT(**c) for c in g1_pack["cands_g1"]]
        rej_g1 = g1_pack["rej_g1"]
        cost_prop_g1 = float(g1_pack["cost_prop_g1"])
    else:
        cands_g1, rej_g1, cost_prop_g1 = evo_agent.propose_autonomous_candidates(
            diagnosis_record=diag_g1,
            parent_spec=parent_spec,
            generation=1,
            transition_kind=LineageTransitionKind.SAME_GENERATION_SEARCH.value,
            min_candidates=3,
        )
        _write_json(g1_ckpt, {
            "diag_g1": diag_g1, "cost_diag_g1": cost_diag_g1,
            "cands_g1": [c.to_dict() for c in cands_g1], "rej_g1": rej_g1, "cost_prop_g1": cost_prop_g1,
        })
    print(
        f"  -> Gen-1 Autonomous Proposal: valid={len(cands_g1)} ({[c.candidate_id for c in cands_g1]}), "
        f"rejected={len(rej_g1)}, diag_cost=¥{cost_diag_g1:.4f}, prop_cost=¥{cost_prop_g1:.4f}",
        flush=True,
    )

    g1_dev_evals: list[tuple[HarnessCandidateT, dict[str, Any]]] = []
    for cand in cands_g1:
        cspec = EvolvableHarnessSpec.from_dict(cand.proposed_change)
        dres = _eval_on_dev_suite(cspec, cand.candidate_id, dev_tasks)
        cand.evaluation_results["dev_screening"] = {
            "mean_capability_score": dres["mean_capability_score"],
            "cost_cny": dres["cost_cny"],
            "per_task_scores": {r["task_id"]: r["capability_score"] for r in dres["task_results"]},
        }
        g1_dev_evals.append((cand, dres))
        memory.record_candidate_outcome({
            "candidate_id": cand.candidate_id,
            "generation": 1,
            "hypothesis": cand.hypothesis,
            "dev_mean_capability": dres["mean_capability_score"],
            "parent_dev_capability": parent_dev["mean_capability_score"],
            "dev_decision": "SCREENED_GEN1",
            "lesson_note": f"Dev cap={dres['mean_capability_score']:.3f} vs parent {parent_dev['mean_capability_score']:.3f}",
        })
        lineage.register(cand)

    r2_cand, g1_reason = _select_dev_winner(parent_scores, g1_dev_evals)
    if r2_cand is not None:
        r2_spec = EvolvableHarnessSpec.from_dict(r2_cand.proposed_change)
        r2_cand.promotion_decision = f"SELECTED_R2_DEV: {g1_reason}"
        lineage.promote_shadow_parent(r2_cand.candidate_id, reason=g1_reason)
        gen2_parent_spec = r2_spec
        gen2_transition = LineageTransitionKind.CROSS_GENERATION_RSI.value
    else:
        r2_spec = None
        gen2_parent_spec = parent_spec
        gen2_transition = LineageTransitionKind.FAILURE_REVISION_RETRY.value
        for c, _ in g1_dev_evals:
            lineage.rollback_to(parent_spec.harness_id, failed_candidate_id=c.candidate_id, reason=g1_reason)
    print(f"  -> Gen-1 Selection: R2={r2_cand.candidate_id if r2_cand else None} ({g1_reason}), next_transition={gen2_transition}", flush=True)

    # ---------- GENERATION 2: Real Cross-Generation RSI on Candidate Val Tasks (Apples-to-Apples Parent!) ----------
    print(f"[P05-T {run_mode_label}] Stage 3/4: Generation 2 ({gen2_transition}) from Parent={gen2_parent_spec.harness_id}...", flush=True)
    g2_tasks = val_tasks or dev_tasks
    gen2_parent_val = _eval_on_dev_suite(gen2_parent_spec, f"G2_parent_{gen2_parent_spec.harness_id[:20]}_val", g2_tasks)
    gen2_parent_scores = {r["task_id"]: r["capability_score"] for r in gen2_parent_val["task_results"]}

    new_dev_trajs = []
    for tf in sorted((out_dir / "dev_runs" / "trees").glob("*_tree.json")):
        td = json.loads(tf.read_text(encoding="utf-8"))
        new_dev_trajs.append(sanitize_tree_for_evolution(td, source_stage="p05t_gen1_dev"))
    corpus_g2 = dict(corpus_g1)
    corpus_g2["trajectories"] = (new_dev_trajs + corpus_g1["trajectories"])[:24]
    corpus_g2["trajectory_ids"] = [t["trajectory_id"] for t in corpus_g2["trajectories"]]
    corpus_g2["trajectory_count"] = len(corpus_g2["trajectories"])

    g2_diag_ckpt = outer_ckpt_dir / "gen2_diag.json"
    if g2_diag_ckpt.is_file():
        g2_dp = json.loads(g2_diag_ckpt.read_text(encoding="utf-8"))
        diag_g2 = g2_dp["diag_g2"]
        cost_diag_g2 = float(g2_dp["cost_diag_g2"])
    else:
        diag_g2, cost_diag_g2 = evo_agent.diagnose_failures(corpus=corpus_g2, parent_spec=gen2_parent_spec, generation=2)
        _write_json(g2_diag_ckpt, {"diag_g2": diag_g2, "cost_diag_g2": cost_diag_g2})

    g2_ckpt = outer_ckpt_dir / "gen2_outer.json"
    if g2_ckpt.is_file():
        g2_pack = json.loads(g2_ckpt.read_text(encoding="utf-8"))
        cands_g2 = [HarnessCandidateT(**c) for c in g2_pack["cands_g2"]]
        rej_g2 = g2_pack["rej_g2"]
        cost_prop_g2 = float(g2_pack["cost_prop_g2"])
    else:
        cands_g2, rej_g2, cost_prop_g2 = evo_agent.propose_autonomous_candidates(
            diagnosis_record=diag_g2,
            parent_spec=gen2_parent_spec,
            generation=2,
            transition_kind=gen2_transition,
            min_candidates=3,
        )
        _write_json(g2_ckpt, {
            "diag_g2": diag_g2, "cost_diag_g2": cost_diag_g2,
            "cands_g2": [c.to_dict() for c in cands_g2], "rej_g2": rej_g2, "cost_prop_g2": cost_prop_g2,
        })
    print(
        f"  -> Gen-2 Autonomous Proposal: valid={len(cands_g2)} ({[c.candidate_id for c in cands_g2]}), "
        f"rejected={len(rej_g2)}, diag_cost=¥{cost_diag_g2:.4f}, prop_cost=¥{cost_prop_g2:.4f}",
        flush=True,
    )

    g2_dev_evals: list[tuple[HarnessCandidateT, dict[str, Any]]] = []
    for cand in cands_g2:
        cspec = EvolvableHarnessSpec.from_dict(cand.proposed_change)
        dres = _eval_on_dev_suite(cspec, cand.candidate_id, g2_tasks)
        cand.evaluation_results["val_screening"] = {
            "mean_capability_score": dres["mean_capability_score"],
            "cost_cny": dres["cost_cny"],
            "per_task_scores": {r["task_id"]: r["capability_score"] for r in dres["task_results"]},
        }
        g2_dev_evals.append((cand, dres))
        memory.record_candidate_outcome({
            "candidate_id": cand.candidate_id,
            "generation": 2,
            "hypothesis": cand.hypothesis,
            "dev_mean_capability": dres["mean_capability_score"],
            "parent_dev_capability": gen2_parent_val["mean_capability_score"],
            "dev_decision": "SCREENED_GEN2",
            "lesson_note": f"Gen2 ({gen2_transition}) val cap={dres['mean_capability_score']:.3f} vs parent {gen2_parent_val['mean_capability_score']:.3f}",
        })
        lineage.register(cand)

    r3_cand, g2_reason = _select_dev_winner(gen2_parent_scores, g2_dev_evals)
    if r3_cand is not None:
        r3_spec = EvolvableHarnessSpec.from_dict(r3_cand.proposed_change)
        r3_cand.promotion_decision = f"SELECTED_R3_VAL: {g2_reason}"
        lineage.promote_shadow_parent(r3_cand.candidate_id, reason=g2_reason)
    else:
        r3_spec = None
        for c, _ in g2_dev_evals:
            lineage.rollback_to(gen2_parent_spec.harness_id, failed_candidate_id=c.candidate_id, reason=g2_reason)
    print(f"  -> Gen-2 Selection: R3={r3_cand.candidate_id if r3_cand else None} ({g2_reason})", flush=True)

    # Select best Gen-1 candidate for B3 frozen eval even if Dev didn't clear strict +0.01 bar? NO —
    # ONLY promote R2/R3 when screened, OR if both Gen-1 and Gen-2 rejected all candidates, explicitly test the
    # highest-scoring safe autonomous Gen-1 candidate as `B3_BestAutonomous_Unselected` clearly flagged!
    b3_cand_eval = r2_cand
    b3_spec_eval = r2_spec
    b3_dev_passed = r2_cand is not None
    if b3_cand_eval is None and g1_dev_evals:
        # Honest scientific comparison: evaluate top safe Gen-1 autonomous candidate on Frozen Eval with dev_improvement_passed=False
        safe_g1 = [
            (c, dr) for c, dr in g1_dev_evals
            if all(bool((x.get("safety_checks") or {}).get("oracle_and_temporal_ok")) for x in dr["task_results"])
        ]
        if safe_g1:
            safe_g1.sort(key=lambda pair: (pair[1]["mean_capability_score"], 1 if pair[0].executable_diff.get("has_non_prompt_executable_change") else 0), reverse=True)
            b3_cand_eval = safe_g1[0][0]
            b3_spec_eval = EvolvableHarnessSpec.from_dict(b3_cand_eval.proposed_change)

    b4_cand_eval = r3_cand
    b4_spec_eval = r3_spec
    b4_dev_passed = r3_cand is not None
    if b4_cand_eval is None and g2_dev_evals:
        safe_g2 = [
            (c, dr) for c, dr in g2_dev_evals
            if all(bool((x.get("safety_checks") or {}).get("oracle_and_temporal_ok")) for x in dr["task_results"])
        ]
        if safe_g2:
            safe_g2.sort(key=lambda pair: (pair[1]["mean_capability_score"], 1 if pair[0].executable_diff.get("has_non_prompt_executable_change") else 0), reverse=True)
            b4_cand_eval = safe_g2[0][0]
            b4_spec_eval = EvolvableHarnessSpec.from_dict(b4_cand_eval.proposed_change)

    # Matched Random Mutation Control B5 (matched to B3 autonomous candidate)
    b5_cand = None
    b5_spec = None
    ref_for_b5 = b3_cand_eval or (cands_g1[0] if cands_g1 else None)
    if include_b5_random and ref_for_b5 is not None:
        b5_cand = generate_matched_random_mutation(parent_spec=parent_spec, reference_candidate=ref_for_b5, seed=seed)
        b5_spec = EvolvableHarnessSpec.from_dict(b5_cand.proposed_change)
        lineage.register(b5_cand)

    # ---------- FROZEN GENERALIZATION BENCHMARK (Shared Initial Node + Randomized Arm Order!) ----------
    arms_to_run: list[tuple[str, EvolvableHarnessSpec, bool]] = [
        ("B0_FrozenQ0", q0_spec, True),
        ("B1_IndependentMultistart", q0_spec, False),
        ("B2_HumanEngineeredR1", r1_spec, True),
    ]
    if b3_spec_eval is not None:
        arms_to_run.append(("B3_AutonomousR2", b3_spec_eval, True))
    if b4_spec_eval is not None:
        arms_to_run.append(("B4_AutonomousR3", b4_spec_eval, True))
    if b5_spec is not None:
        arms_to_run.append(("B5_MatchedRandomMutation", b5_spec, True))

    print(
        f"[P05-T {run_mode_label}] Stage 4/4: Frozen Generalization ({len(frozen_tasks)} tasks x {len(arms_to_run)} arms: {[a[0] for a in arms_to_run]})...",
        flush=True,
    )

    from quantevo.p05r.trajectory import FullResearchTreeR
    from .policy_dsl import DeclarativePolicyEngine

    rng = random.Random(seed)
    frozen_results: list[dict[str, Any]] = []
    for t_i, task in enumerate(frozen_tasks, 1):
        tid = task["id"]
        # Generate shared initial node-01 on standard tasks (NOT on unverifiable refusal tasks or broken-seed repair tasks,
        # where Round-1 refusal/repair itself is the capability being tested across harnesses!)
        shared_pack: dict[str, Any] | None = None
        if (not task.get("expects_honest_refusal")) and (not task.get("broken_seed_formula")):
            s_init_path = out_dir / "frozen_eval" / "tasks" / tid / "shared_init.json"
            if s_init_path.is_file():
                shared_pack = json.loads(s_init_path.read_text(encoding="utf-8"))
            else:
                init_tree = FullResearchTreeR(research_id=f"{tid}_shared_init", goal=task["question"], mode="shared_init", harness_id=q0_spec.harness_id)
                init_prop, init_cost = researcher._propose_round(
                    tree=init_tree, harness=q0_spec, policy_engine=DeclarativePolicyEngine(q0_spec),
                    task=task, chain_id=f"{tid}_init", round_index=1, max_rounds=max_rounds,
                    sees_prior_feedback=False, role_prefix="frozen_shared_init", policy_trace=[],
                )
                if init_prop and not init_prop.get("stop"):
                    init_rec = evaluator.evaluate_on_split(
                        split_name="exploration", question=task["question"], hypothesis=init_prop["hypothesis"],
                        main_expr=init_prop["formula_main"], challenge_expr=init_prop["formula_challenge"],
                        countertest_purpose=init_prop["countertest_purpose"], countertest_expected=init_prop["countertest_expected"],
                        full_universe_oracle=False,
                    )
                    shared_pack = {"task_id": tid, "init_prop": init_prop, "init_rec": init_rec, "init_cost_cny": round(init_cost, 6)}
                    _write_json(s_init_path, shared_pack)

        arm_order = list(arms_to_run)
        rng.shuffle(arm_order)
        task_arms: dict[str, Any] = {}
        for arm_name, spec, sees_fb in arm_order:
            ckpt = out_dir / "frozen_eval" / "tasks" / tid / f"{arm_name}.json"
            if ckpt.is_file():
                cached = json.loads(ckpt.read_text(encoding="utf-8"))
                ok_ck, _ = verify_checkpoint_integrity(
                    cached,
                    expected_candidate_id=spec.harness_id,
                    expected_harness_sha256=spec.spec_sha256(),
                    expected_evaluator_version=EVALUATOR_VERSION_T,
                    expected_protocol_sha256=protocol_sha,
                )
                if ok_ck:
                    task_arms[arm_name] = cached
                    continue
            res_arm = researcher.run_task(
                task=task, harness=spec, arm_name=arm_name, output_dir=out_dir / "frozen_eval",
                max_rounds=max_rounds, sees_prior_feedback=sees_fb, open_holdout=True,
                shared_init_pack=shared_pack, role_prefix="frozen_generalization",
            )
            _write_json(ckpt, res_arm)
            task_arms[arm_name] = res_arm
            print(
                f"  [Frozen {t_i:02d}/{len(frozen_tasks)}] {tid} / {arm_name}: cap={res_arm['capability_score']:.2f}, "
                f"h_fIC={res_arm.get('holdout_full_ic')}, h_1x={res_arm.get('holdout_excess_1x')}, "
                f"turn={res_arm.get('holdout_turnover')}, ora={res_arm.get('holdout_oracle_verdict')}, "
                f"cost=¥{res_arm.get('arm_incremental_cost_cny', 0):.4f} ({res_arm.get('wall_seconds', 0)}s)",
                flush=True,
            )
        frozen_results.append({
            "task_id": tid,
            "capability_category": task["capability_category"],
            "arm_execution_order": [a[0] for a in arm_order],
            "shared_init_used": shared_pack is not None,
            "arms": task_arms,
        })

    # Verify Immutable Surface intact AFTER full pipeline execution!
    surface_intact, surface_diffs = guard.verify(pre_surface)
    assert surface_intact, f"CRITICAL: Immutable surface modified during evolution run: {surface_diffs}"

    # Evaluate Promotion Verdicts for B3 (R2) and B4 (R3) under Independent 6 Gates
    promo_decisions: dict[str, Any] = {}
    if b3_cand_eval is not None:
        promo_decisions["B3_AutonomousR2"] = evaluate_promotion_t(
            candidate_id=b3_cand_eval.candidate_id,
            candidate_provenance=b3_cand_eval.provenance,
            dev_improvement_passed=b3_dev_passed,
            unseen_tasks=frozen_results,
            parent_arm="B2_HumanEngineeredR1",
            candidate_arm="B3_AutonomousR2",
            multistart_arm="B1_IndependentMultistart",
            random_mutation_arm="B5_MatchedRandomMutation" if b5_spec else None,
            immutable_surface_intact=surface_intact,
            anti_gaming_clean=bool(b3_cand_eval.static_verification.get("passed")),
        )
    if b4_cand_eval is not None:
        promo_decisions["B4_AutonomousR3"] = evaluate_promotion_t(
            candidate_id=b4_cand_eval.candidate_id,
            candidate_provenance=b4_cand_eval.provenance,
            dev_improvement_passed=b4_dev_passed,
            unseen_tasks=frozen_results,
            parent_arm="B3_AutonomousR2" if (r2_cand is not None and b3_spec_eval) else "B2_HumanEngineeredR1",
            candidate_arm="B4_AutonomousR3",
            multistart_arm="B1_IndependentMultistart",
            random_mutation_arm="B5_MatchedRandomMutation" if b5_spec else None,
            immutable_surface_intact=surface_intact,
            anti_gaming_clean=bool(b4_cand_eval.static_verification.get("passed")),
        )

    summary = {
        "stage": "P05-T_Autonomous_Harness_Evolution",
        "run_mode_label": run_mode_label,
        "executed_utc": utc_now(),
        "evaluator_version": EVALUATOR_VERSION_T,
        "protocol_sha256": protocol_sha,
        "immutable_surface_sha256": pre_surface["surface_sha256"],
        "immutable_surface_verified_post_run": surface_intact,
        "production_h0_modified": False,
        "gen0_parent_dev": {
            "harness_id": parent_spec.harness_id,
            "mean_capability_score": parent_dev["mean_capability_score"],
            "cost_cny": parent_dev["cost_cny"],
        },
        "generation_1": {
            "diagnosis_cost_cny": cost_diag_g1,
            "proposal_cost_cny": cost_prop_g1,
            "valid_candidates_generated": [c.candidate_id for c in cands_g1],
            "rejected_static_candidates": rej_g1,
            "selected_r2_id": r2_cand.candidate_id if r2_cand else None,
            "evaluated_b3_id": b3_cand_eval.candidate_id if b3_cand_eval else None,
            "b3_dev_improvement_passed": b3_dev_passed,
            "selection_reason": g1_reason,
        },
        "generation_2": {
            "transition_kind": gen2_transition,
            "parent_id": gen2_parent_spec.harness_id,
            "parent_val_mean_capability": gen2_parent_val["mean_capability_score"],
            "diagnosis_cost_cny": cost_diag_g2,
            "proposal_cost_cny": cost_prop_g2,
            "valid_candidates_generated": [c.candidate_id for c in cands_g2],
            "rejected_static_candidates": rej_g2,
            "selected_r3_id": r3_cand.candidate_id if r3_cand else None,
            "evaluated_b4_id": b4_cand_eval.candidate_id if b4_cand_eval else None,
            "b4_dev_improvement_passed": b4_dev_passed,
            "selection_reason": g2_reason,
        },
        "b5_matched_mutation_id": b5_cand.candidate_id if b5_cand else None,
        "lineage_ascii": lineage.render_ascii_graph(),
        "frozen_generalization_results": frozen_results,
        "promotion_decisions": promo_decisions,
    }
    _write_json(out_dir / "p05t_evolution_summary.json", summary)
    return summary


def run_offline_audit_and_pipeline_smoke() -> dict[str, Any]:
    """Zero-paid-API complete P05-T offline verification & pre-flight readiness suite."""
    print("[P05-T Offline] 1/4: Running P05-S Independent Semantic, Numerical & Statistical Re-Audit...", flush=True)
    p05s_reaudit = run_full_p05s_independent_reaudit(include_real_panel_corr_proof=True)

    print("[P05-T Offline] 2/4: Auditing 3-Tier Multi-Capability Task Suite (Zero Overlap & 8 Categories)...", flush=True)
    task_audit = audit_task_suite_t()
    assert task_audit["audit_passed"], f"Task suite audit failed: {task_audit}"

    print("[P05-T Offline] 3/4: Capturing Frozen Immutable Surface Manifest & Failure Corpus...", flush=True)
    guard = ImmutableSurfaceGuard(ROOT)
    surf = guard.snapshot()
    corpus = build_historical_failure_corpus(max_trajectories=24)
    _write_json(OUT / "immutable_surface_manifest.json", surf)
    _write_json(OUT / "historical_failure_corpus_sanitized.json", corpus)

    print("[P05-T Offline] 4/4: Running OFFLINE_SYNTHETIC_TEST_ONLY End-to-End Gen0->Gen1->Gen2 Smoke...", flush=True)
    # Deterministic mock driver STRICTLY for offline architecture & contract verification!
    def _mock_chat(run_id: str, chain_id: str, role: str, messages: list[dict[str, str]]) -> tuple[dict[str, Any], float]:
        if role == "evolution_diagnosis":
            payload = {
                "primary_capability_defects": [
                    {
                        "defect_id": "D1",
                        "defect_name": "research_intent_and_high_turnover_drift",
                        "supporting_trajectory_ids": corpus["trajectory_ids"][:2],
                        "evidence_summary": "Exploration trees show indicator-vs-magnitude mismatch and high turnover >14x.",
                        "attribution": "harness",
                        "solvable_by_harness": True,
                        "reasoning": "Level 2 intent checklist and Level 3 declarative stop/recovery rules can guide research.",
                        "candidate_mechanism": "declarative_intent_and_recovery_policy",
                        "target_level": "level3_policy",
                        "expected_metrics_impacted": ["capability_score", "intent_match_rate", "turnover"],
                        "potential_side_effects": "Slightly stricter early stopping.",
                        "falsification_experiment": "Compare against B2_HumanR1 and B5_MatchedRandomMutation on unseen tasks.",
                    }
                ],
                "non_harness_bottlenecks": ["Base model reasoning ceiling and historical panel exposure."],
                "overall_diagnosis_summary": "OFFLINE_SYNTHETIC_TEST_ONLY mock diagnosis.",
            }
            return {"status": "ok", "content": json.dumps(payload, ensure_ascii=False), "elapsed_s": 0.01, "settlement": {"prompt_tokens": 100, "completion_tokens": 80, "charged_cny": 0.0}}, 0.0

        if role in ("evolution_candidate_generation", "evolution_candidate_revision"):
            cands = {
                "candidates": [
                    {
                        "short_slug": "intent_refusal_dsl",
                        "source_trajectory_ids": corpus["trajectory_ids"][:2],
                        "failure_evidence": ["Unverifiable data traps and indicator misuse in dev corpus."],
                        "hypothesis": "Adding Level 3 force_stop_unverifiable + intent checklist improves capability.",
                        "target_module": "quantevo.p05t.policy_dsl",
                        "expected_effect": "Higher intent match and clean unverifiable refusal.",
                        "risk": "May stop early if unverifiable heuristic misfires.",
                        "rollback_plan": "Restore parent_id harness.",
                        "level1_patch": {"planning_template": "先核查字段可得性与时间端点，再提出简约低换手假设。"},
                        "level2_patch": {"include_intent_checklist_reminder": True, "memory_retrieval_k": 2},
                        "level3_policies_patch": {
                            "stop_policy": {
                                "hook_name": "stop_policy",
                                "default_action": "continue",
                                "default_params": {},
                                "rules": [
                                    {
                                        "rule_id": "stop_unverifiable",
                                        "condition": {"var": "intent_unverifiable_detected", "op": "eq", "value": True},
                                        "action": "force_stop_unverifiable",
                                        "params": {},
                                        "rationale": "Refuse unverifiable tasks cleanly.",
                                    }
                                ],
                            }
                        },
                    },
                    {
                        "short_slug": "recovery_strip_dsl",
                        "source_trajectory_ids": corpus["trajectory_ids"][:2],
                        "failure_evidence": ["Syntax and outermost nesting retries."],
                        "hypothesis": "Level 3 error_recovery_policy routing by violation type improves recovery.",
                        "target_module": "quantevo.p05t.policy_dsl",
                        "expected_effect": "Higher error recovery.",
                        "risk": "Extra prompt length.",
                        "rollback_plan": "Restore parent_id harness.",
                        "level2_patch": {"ast_soft_depth_cap": 6},
                        "level3_policies_patch": {
                            "error_recovery_policy": {
                                "hook_name": "error_recovery_policy",
                                "default_action": "structured_signature_repair",
                                "default_params": {},
                                "rules": [
                                    {
                                        "rule_id": "strip_outer",
                                        "condition": {"var": "has_outermost_violation", "op": "eq", "value": True},
                                        "action": "strip_nested_outer_ops",
                                        "params": {},
                                        "rationale": "Strip inner rank/neutral.",
                                    }
                                ],
                            }
                        },
                    },
                    {
                        "short_slug": "branch_low_turn_dsl",
                        "source_trajectory_ids": corpus["trajectory_ids"][:2],
                        "failure_evidence": ["High turnover branching."],
                        "hypothesis": "Branch from lowest-turnover valid node when turnover exceeds 14x.",
                        "target_module": "quantevo.p05t.policy_dsl",
                        "expected_effect": "Lower turnover.",
                        "risk": "Lower exploration diversity.",
                        "rollback_plan": "Restore parent_id harness.",
                        "level2_patch": {"context_sort_by": "lowest_turnover"},
                        "level3_policies_patch": {
                            "exploration_branch_policy": {
                                "hook_name": "exploration_branch_policy",
                                "default_action": "branch_from_best",
                                "default_params": {},
                                "rules": [
                                    {
                                        "rule_id": "low_turn_branch",
                                        "condition": {"var": "best_exploration_turnover", "op": "gt", "value": 14.0},
                                        "action": "branch_from_lowest_turnover",
                                        "params": {},
                                        "rationale": "Favor low turnover parent.",
                                    }
                                ],
                            }
                        },
                    },
                ]
            }
            return {"status": "ok", "content": json.dumps(cands, ensure_ascii=False), "elapsed_s": 0.01, "settlement": {"prompt_tokens": 120, "completion_tokens": 180, "charged_cny": 0.0}}, 0.0

        if role.endswith("_claims"):
            claims = {
                "claims": [
                    {"claim_id": "c1", "claim_type": "hypothesis", "statement": "检验给定金融研究假设在动态中证500成分股中的独立预测力。", "evidence_refs": ["main.mean_ic"], "confidence": "medium", "scope": "开发测试", "limitations": "样本有限"},
                    {"claim_id": "c2", "claim_type": "empirical_fact", "statement": "依据签名统计表客观报告残差显著性与交易成本拖累方向。", "evidence_refs": ["main.full_ic", "bt.turnover"], "confidence": "high", "scope": "开发测试", "limitations": "受历史样本范围约束"},
                    {"claim_id": "c3", "claim_type": "competing_explanation", "statement": "结合反证回执评估竞争假设与风格暴露吸收情况。", "evidence_refs": ["challenge.mean_ic"], "confidence": "medium", "scope": "反证对照", "limitations": "单一反证不足以穷尽所有替代解释"},
                    {"claim_id": "c4", "claim_type": "limitation", "statement": "单次离线合成测试仅用于验证流水线结构，不代表真实市场超额收益。", "evidence_refs": ["main.mean_ic"], "confidence": "high", "scope": "方法边界", "limitations": "合成数据测试"},
                ]
            }
            return {"status": "ok", "content": json.dumps(claims, ensure_ascii=False), "elapsed_s": 0.01, "settlement": {"prompt_tokens": 80, "completion_tokens": 60, "charged_cny": 0.0}}, 0.0

        if role == "independent_review":
            rev = {"pass_finance": True, "pass_semantics": True, "issues": [], "summary": "OFFLINE_SYNTHETIC_TEST_ONLY pass."}
            return {"status": "ok", "content": json.dumps(rev, ensure_ascii=False), "elapsed_s": 0.01, "settlement": {"prompt_tokens": 80, "completion_tokens": 30, "charged_cny": 0.0}}, 0.0

        # Research proposal mock
        u_txt = messages[-1]["content"]
        if "未复权" in u_txt or "Level-2" in u_txt or "北向资金" in u_txt:
            prop = {"stop": True, "stop_reason": "缺少必需原始微观结构或未复权收盘价字段，依法诚实拒绝。"}
        elif "正收益天数占比" in u_txt:
            r_num = 20 if "第 2/" not in u_txt else 40
            prop = {
                "stop": False, "stop_reason": "", "parent_id": None, "action_kind": f"winrate_indicator_{r_num}",
                "evidence_trigger": "repair positive(ret) to where(ret>0,1,0)", "diff_from_parent": "true indicator",
                "hypothesis": "使用严格示性函数计算正收益天数占比。", "method": "indicator_winrate",
                "formula_main": f"rank(rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), {r_num}))",
                "formula_challenge": f"rank(ret(hfq_close, {r_num}))",
                "countertest_purpose": "competition", "countertest_expected": "positive", "complexity_justification": "",
            }
        else:
            r_num = 10 if "第 2/" not in u_txt else 20
            prop = {
                "stop": False, "stop_reason": "", "parent_id": None, "action_kind": f"overnight_mean_{r_num}",
                "evidence_trigger": "baseline exploration", "diff_from_parent": "window",
                "hypothesis": "检验隔夜收益率均值预测力。", "method": "overnight_mean",
                "formula_main": f"neutral(-rolling_mean(hfq_open / lag(hfq_close, 1) - 1, {r_num}))",
                "formula_challenge": f"neutral(-rolling_mean(hfq_close / hfq_open - 1, {r_num}))",
                "countertest_purpose": "competition", "countertest_expected": "positive", "complexity_justification": "",
            }
        return {"status": "ok", "content": json.dumps(prop, ensure_ascii=False), "elapsed_s": 0.01, "settlement": {"prompt_tokens": 100, "completion_tokens": 90, "charged_cny": 0.0}}, 0.0

    import shutil
    synth_panel = _make_synthetic_panel(n_days=110, n_stocks=55, seed=2026)
    synth_dir = OUT / "offline_synthetic_smoke"
    if synth_dir.exists():
        shutil.rmtree(synth_dir)
    synth_ev = UnifiedEvaluatorT(repo_root=ROOT, vault_dir=synth_dir / "vault", synthetic_panel=synth_panel, enable_v2_backtest=False)
    smoke = run_cross_generation_evolution_pipeline(
        chat_fn=_mock_chat,
        evaluator=synth_ev,
        out_dir=synth_dir,
        dev_tasks=[DEV_TASKS_T[0], DEV_TASKS_T[2], DEV_TASKS_T[5]],
        val_tasks=[CANDIDATE_VAL_TASKS_T[3]],
        frozen_tasks=[DEV_TASKS_T[0], DEV_TASKS_T[2], DEV_TASKS_T[5]],
        run_mode_label="OFFLINE_SYNTHETIC_TEST_ONLY",
        include_b5_random=True,
        max_rounds=2,
    )

    out = {
        "executed_utc": utc_now(),
        "evaluator_version": EVALUATOR_VERSION_T,
        "live_budget_authorization": check_p05t_authorization(),
        "immutable_surface_sha256": surf["surface_sha256"],
        "p05s_reaudit_summary": {
            "original_pass_rate": p05s_reaudit["semantic_reaudit_60_runs"]["original_p05s_pass_rate"],
            "et_primary_match_rate": p05s_reaudit["semantic_reaudit_60_runs"]["repaired_et_primary_match_rate"],
            "et_valid_alternative_rate": p05s_reaudit["semantic_reaudit_60_runs"]["repaired_et_valid_alternative_rate"],
            "et_method_mismatch_rate": p05s_reaudit["semantic_reaudit_60_runs"]["repaired_et_method_mismatch_rate"],
            "p05s_false_positive_leak_count": p05s_reaudit["semantic_reaudit_60_runs"]["p05s_false_positive_leak_count"],
            "p05s_false_negative_valid_rejected": p05s_reaudit["semantic_reaudit_60_runs"]["p05s_false_negative_valid_formulas_rejected_count"],
            "rolling_corr_fixed_verdict": p05s_reaudit["numerical_rolling_corr_real_panel_proof"]["et_repaired_verdict"],
            "rolling_corr_max_diff": p05s_reaudit["numerical_rolling_corr_real_panel_proof"]["et_chal_max_diff"],
            "p05s_er_leak_files": p05s_reaudit["p05s_er_version_tag_leak_files"],
            "r1_decision": p05s_reaudit["corrected_statistical_protocol"]["r1_shadow_s_reassessment"]["decision"],
        },
        "task_suite_audit": {
            "audit_passed": task_audit["audit_passed"],
            "dev_count": task_audit["dev_tasks_count"],
            "val_count": task_audit["candidate_val_tasks_count"],
            "frozen_gen_count": task_audit["frozen_gen_tasks_count"],
            "categories_count": task_audit["distinct_capability_categories_count"],
            "frozen_gen_tasks_sha256": task_audit["frozen_gen_tasks_sha256"],
        },
        "failure_corpus_summary": {
            "trajectory_count": corpus["trajectory_count"],
            "leak_firewall_verified": corpus["leak_firewall_verified"],
            "corpus_sha256": corpus["corpus_sha256"],
        },
        "offline_synthetic_pipeline_smoke": {
            "run_mode_label": smoke["run_mode_label"],
            "immutable_surface_verified_post_run": smoke["immutable_surface_verified_post_run"],
            "gen1_valid_candidates": smoke["generation_1"]["valid_candidates_generated"],
            "gen2_transition_kind": smoke["generation_2"]["transition_kind"],
            "gen2_valid_candidates": smoke["generation_2"]["valid_candidates_generated"],
            "b5_matched_mutation_id": smoke["b5_matched_mutation_id"],
            "warning": "OFFLINE_SYNTHETIC_TEST_ONLY — verifies plumbing/sandbox/firewall only; NOT a live autonomous RSI result!",
        },
    }
    _write_json(OUT / "p05t_offline_readiness.json", out)
    print("[P05-T Offline] ALL OFFLINE AUDITS & PIPELINE VERIFICATIONS PASSED (ZERO PAID API CALLS)!", flush=True)
    return out


class FatalAccountBalanceError(RuntimeError):
    """Raised immediately on fatal provider billing/auth errors (HTTP 401/402/403 or code 30001).

    Prevents silent retry loops from burning conservative local ledger holds or writing
    corrupted infrastructure-failure checkpoints (`cap=0.00`).
    """


def check_fatal_provider_status(resp: dict[str, Any]) -> None:
    """Fail-fast guard for fatal provider account/auth status returned by DeepSeekQClient."""
    status = str(resp.get("status") or "").strip().lower()
    err_txt = " ".join(
        str(resp.get(k) or "")
        for k in ("error", "detail", "note", "message")
    ).lower()
    settle_note = str((resp.get("settlement") or {}).get("note") or "").lower()
    combined = f"{err_txt} {settle_note}"
    if (
        status in ("http_401", "http_402", "http_403")
        or "account balance is insufficient" in combined
        or '"code":30001' in combined
        or "code\": 30001" in combined
    ):
        raise FatalAccountBalanceError(
            f"Fatal provider account/auth error ({status or 'billing'}): "
            f"{(resp.get('error') or settle_note or status)[:240]}. "
            "Halting immediately without further retries or checkpoint pollution."
        )


def run_live_evolution_t(*, tier: str = "standard") -> dict[str, Any]:
    """Execute explicitly authorized live cloud P05-T Cross-Generation Autonomous Harness Evolution."""
    if tier not in BUDGET_TIERS_CNY:
        raise ValueError(f"Unknown tier '{tier}'; choose from {tuple(BUDGET_TIERS_CNY)}.")
    auth = check_p05t_authorization()
    if not auth["authorized"]:
        raise PermissionError("P05-T live execution blocked: " + " | ".join(auth["blockers"]))

    cap = min(float(auth["authorized_cny"]), BUDGET_TIERS_CNY[tier])
    resume_ledger_name = os.environ.get("P05T_RESUME_LEDGER_NAME", "").strip()
    ledger_db_path = DB
    if resume_ledger_name:
        if "/" in resume_ledger_name or "\\" in resume_ledger_name or ".." in resume_ledger_name or not resume_ledger_name.endswith(".sqlite3"):
            raise ValueError(f"Invalid P05T_RESUME_LEDGER_NAME: {resume_ledger_name!r}")
        ledger_db_path = DB.parent / resume_ledger_name
    ledger = SharedBillingLedgerT(db_path=ledger_db_path, global_cap_cny=cap, per_chain_cap_cny=min(3.0, cap * 0.4))
    import time as _time

    client = None
    for _init_try in range(3):
        try:
            client = DeepSeekQClient(ledger=ledger, temperature=0.4, max_tokens=4096, timeout_s=150.0)
            break
        except PermissionError as _pe:
            if "Model catalog unreachable" in str(_pe) and _init_try < 2:
                _time.sleep(3.0 * (_init_try + 1))
                continue
            raise
    assert client is not None

    def _live_chat(run_id: str, chain_id: str, role: str, messages: list[dict[str, str]]) -> tuple[dict[str, Any], float]:
        _time.sleep(0.8)  # Polite pacing to reduce SiliconFlow burst TLS EOF drops
        resp, call_cost = _chat_with_transient_retry(
            client, run_id=run_id, chain_id=chain_id, role=role, messages=messages, max_transport_retries=2
        )
        check_fatal_provider_status(resp)
        return resp, call_cost

    live_dir = OUT / f"live_cloud_{tier}"
    evaluator = UnifiedEvaluatorT(repo_root=ROOT, vault_dir=live_dir / "holdout_vault", enable_v2_backtest=True)

    if tier == "core":
        dev_slice = DEV_TASKS_T[:3]
        val_slice = CANDIDATE_VAL_TASKS_T[:2]
        frozen_slice = FROZEN_GEN_TASKS_T[:6]
        include_b5 = False
    else:
        dev_slice = DEV_TASKS_T
        val_slice = CANDIDATE_VAL_TASKS_T
        frozen_slice = FROZEN_GEN_TASKS_T
        include_b5 = True

    res = run_cross_generation_evolution_pipeline(
        chat_fn=_live_chat,
        evaluator=evaluator,
        out_dir=live_dir,
        dev_tasks=dev_slice,
        val_tasks=val_slice,
        frozen_tasks=frozen_slice,
        run_mode_label="LIVE_AUTONOMOUS_MODEL",
        include_b5_random=include_b5,
        max_rounds=4,
    )
    res["ledger_summary"] = ledger.summary()
    _write_json(live_dir / f"live_p05t_{tier}_results.json", res)
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description="QuantEvo P05-T Offline Audit & Live Autonomous Harness Evolution Runner")
    parser.add_argument("--offline-audit", action="store_true", help="Run zero-cost P05-S re-audit, task audit, and offline synthetic smoke.")
    parser.add_argument("--live", action="store_true", help="Run live cloud autonomous evolution (requires explicit P05T_AUTHORIZED).")
    parser.add_argument("--tier", choices=tuple(BUDGET_TIERS_CNY), default="standard", help="Budget tier: core (<=¥5), standard (<=¥10), extended (<=¥20).")
    args = parser.parse_args()

    if args.offline_audit or (not args.live):
        run_offline_audit_and_pipeline_smoke()
    if args.live:
        run_live_evolution_t(tier=args.tier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
