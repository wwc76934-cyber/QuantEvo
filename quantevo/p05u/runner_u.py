"""P05-U Stratified 6-Round Cross-Generation Pipeline, Strict Budget Gate & Zero-Cost Audit Runner (Tasks 8-14).

STRICT BUDGET & INTEGRITY GUARANTEES:
1. ZERO paid API calls without fresh explicit `P05U_AUTHORIZED` (>0 and <=30.0) and
   `P05U_PRIOR_CONFIRMED=34520184` (never inherits ended stage balances!).
2. Isolated SQLite ledger `.lab/p05u/ledger/shared.sqlite3` (refuses to touch p05p/q/r/s/t ledgers!).
3. Immediate fail-fast on HTTP 401/402/403 or code 30001 (`FatalAccountBalanceError`).
4. `ImmutableSurfaceGuardU` verifies SHA-256 of ALL 15 frozen P05-U/T/Q evaluator, contract,
   verifier, task-pool, and stats files BEFORE and AFTER every run!
5. Frozen Eval uses a strictly read-only `FrozenResearchLessonStoreU` snapshot (ZERO cross-task
   shared memory writes!).
6. `--offline-audit` executes ZERO paid calls: runs P05-T behavioral audit, 52-task feasibility &
   calibration audit, NL leak firewall verification, data-grounded Plan A/B/C budget estimates,
   and an explicitly tagged `OFFLINE_SYNTHETIC_TEST_ONLY` Round 1–6 pipeline smoke verifying
   BOTH true `CROSS_GENERATION_RSI` AND `FAILURE_REVISION_RETRY` + multi-repeat stats + own-parent B5!
"""
from __future__ import annotations

import os
for _env_k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_env_k, "1")

import argparse
import math
import sqlite3
import time
from contextlib import closing
import hashlib
import json
from pathlib import Path
import random
from statistics import mean
from typing import Any, Callable

from quantevo.p05q.llm_client import DeepSeekQClient, SharedBillingLedgerQ
from quantevo.p05r.live_runner_r import _chat_with_transient_retry
from quantevo.p05t.candidate_registry import CandidateProvenance, LineageTransitionKind
from quantevo.p05t.evaluator_t import UnifiedEvaluatorT
from quantevo.p05t.failure_corpus import build_historical_failure_corpus
from quantevo.p05t.live_runner_t import FatalAccountBalanceError, check_fatal_provider_status

from . import (
    BUDGET_TIERS_U_CNY,
    DB,
    EVALUATOR_VERSION_U,
    OUT,
    P05T_BASE_COMMIT,
    PRIMARY_MODEL,
    PRIOR_K_TO_T_CONFIRMED_MICRO,
    PRIOR_K_TO_T_SETTLED_MICRO,
    ROOT,
    canonical_hash,
    utc_now,
)
from .audit_p05t_behavior import run_p05t_independent_behavioral_audit
from .behavioral_verifier_u import CandidateBehavioralVerifierU
from .evaluator_u import check_research_feasibility_u, evaluate_research_quality_u
from .evolution_u import (
    ChatCallableU,
    EvolutionAgentU,
    EvolutionMemoryU,
    assert_evolution_payload_clean_u,
    build_mechanism_ablations_u,
    generate_own_parent_matched_random_u,
)
from .executor_u import FrozenResearchLessonStoreU, PolicyDecisionExecutorU, ResearchAgentU
from .policy_contract_u import (
    EvolvableHarnessSpecU,
    build_generation0_baselines_u,
    migrate_p05t_candidate_to_u,
)
from .stats_u import (
    aggregate_multi_repeat_runs_u,
    compute_refusal_metrics_u,
    evaluate_promotion_u,
)
from .tasks_u import DEV_POOL_U, FROZEN_POOL_U, VAL_POOL_U, audit_and_calibrate_task_pools_u


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


# ---------- Immutable Surface Guard (Task 11) ----------

IMMUTABLE_SURFACE_FILES_U: tuple[str, ...] = (
    "quantevo/p05q/grammar.py",
    "quantevo/p05q/oracle.py",
    "quantevo/p05q/holdout.py",
    "quantevo/p05q/llm_client.py",
    "quantevo/p05t/intent_contract.py",
    "quantevo/p05t/evaluator_t.py",
    "quantevo/p05t/stats_t.py",
    "quantevo/p05u/policy_contract_u.py",
    "quantevo/p05u/executor_u.py",
    "quantevo/p05u/behavioral_verifier_u.py",
    "quantevo/p05u/evaluator_u.py",
    "quantevo/p05u/stats_u.py",
    "quantevo/p05u/tasks_u.py",
    "quantevo/p05u/runner_u.py",
    "quantevo/p05u/telemetry_u.py",
    "quantevo/p05u/evolution_u.py",
    "quantevo/p05u/__init__.py",
    "quantevo/p05r/live_runner_r.py",
    "quantevo/p05t/live_runner_t.py",
)


class ImmutableSurfaceGuardU:
    def __init__(self, repo_root: Path = ROOT):
        self.repo_root = Path(repo_root)

    def snapshot(self) -> dict[str, Any]:
        hashes: dict[str, str] = {}
        missing: list[str] = []
        for rel in IMMUTABLE_SURFACE_FILES_U:
            p = self.repo_root / rel
            if not p.is_file():
                missing.append(rel)
                continue
            hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        return {
            "captured_utc": utc_now(),
            "file_count": len(hashes),
            "missing_files": missing,
            "file_hashes": hashes,
            "surface_sha256": canonical_hash(hashes)[:24],
        }

    def verify(self, baseline: dict[str, Any]) -> tuple[bool, list[str]]:
        cur = self.snapshot()
        diffs: list[str] = []
        for rel, h0 in (baseline.get("file_hashes") or {}).items():
            h1 = (cur.get("file_hashes") or {}).get(rel)
            if h1 != h0:
                diffs.append(f"IMMUTABLE_SURFACE_MUTATED: {rel} ({h0[:12]} -> {str(h1)[:12]})")
        return (len(diffs) == 0), diffs


# ---------- Strict Fresh P05-U Budget Authorization Gate (Task 14) ----------

def check_p05u_authorization() -> dict[str, Any]:
    """Refuses ANY paid P05-U run unless project owner sets explicit `P05U_AUTHORIZED` + `P05U_PRIOR_CONFIRMED`."""
    raw_cap = os.environ.get("P05U_AUTHORIZED", "").strip()
    prior_ack = os.environ.get("P05U_PRIOR_CONFIRMED", "").strip()
    try:
        cap_cny = float(raw_cap) if raw_cap else 0.0
    except ValueError:
        cap_cny = 0.0

    blockers: list[str] = []
    if not math.isfinite(cap_cny) or cap_cny <= 0.0:
        blockers.append(
            "NO_P05U_AUTHORIZATION: P05-U has NO active paid budget authorization (historical P05-T/S/R balances cannot be inherited). "
            "Set P05U_AUTHORIZED=<8.0|15.0|30.0> after explicit project owner approval."
        )
    if cap_cny > 30.0:
        blockers.append(f"P05U_CAP_EXCEEDS_MAX_PLAN_C: {cap_cny} CNY > ¥30.00 ceiling.")
    if prior_ack != str(PRIOR_K_TO_T_CONFIRMED_MICRO):
        blockers.append(
            f"PRIOR_SPEND_UNCONFIRMED: Set P05U_PRIOR_CONFIRMED={PRIOR_K_TO_T_CONFIRMED_MICRO} "
            f"(¥{PRIOR_K_TO_T_CONFIRMED_MICRO/1e6:.6f} confirmed K..T upper bound; ¥{PRIOR_K_TO_T_SETTLED_MICRO/1e6:.6f} settled)."
        )
    return {
        "authorized": len(blockers) == 0,
        "authorized_cny": cap_cny if len(blockers) == 0 else 0.0,
        "prior_k_to_t_upper_bound_micro": PRIOR_K_TO_T_CONFIRMED_MICRO,
        "prior_k_to_t_settled_micro": PRIOR_K_TO_T_SETTLED_MICRO,
        "planned_tiers_cny": BUDGET_TIERS_U_CNY,
        "blockers": blockers,
    }


class SharedBillingLedgerU(SharedBillingLedgerQ):
    """Isolated P05-U SQLite ledger (strictly refuses to write to historical p05p/q/r/s/t ledgers!)."""

    def __init__(self, db_path: Path | None = None, *, global_cap_cny: float | None = None, per_chain_cap_cny: float = 4.0):
        auth = check_p05u_authorization()
        if not auth["authorized"]:
            raise PermissionError("P05-U authorization required: " + " | ".join(auth["blockers"]))
        authorized_cny = float(auth["authorized_cny"])
        cap_cny = authorized_cny if global_cap_cny is None else min(float(global_cap_cny), authorized_cny)
        target_db = Path(db_path) if db_path else DB
        if set(part.lower() for part in target_db.resolve().parts) & {"p05p","p05q","p05r","p05s","p05t"}:
            raise PermissionError("Refusing to write to historical P05-P/Q/R/S/T ledger.")
        self.db_path = target_db
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = int(round(cap_cny * 1_000_000))
        self.per_chain_cap_micro = int(round(per_chain_cap_cny * 1_000_000))
        self._init_db()

    def summary(self) -> dict[str, Any]:
        s = super().summary()
        s["ledger_label"] = "p05u/ledger/shared.sqlite3"
        return s


# ---------- Data-Grounded Budget Plans from Measured P05-T Empirical Costs (Task 14) ----------

def experiment_plan_u(name):
    # Maximum registered slots. Failed screening leaves explicit unused slots.
    dev, val, frz, gens, top, repeats = {
        "plan_a": ((0,2,6,10,14,20), (0,3,5,9), (0,2,3,5,8,9,13,14), 1,1,1),
        "plan_b": ((0,2,6,10,14,20), (0,3,7,9), (0,2,3,5,7,8,9,10,11,12,13,14), 2,2,1),
        "plan_c": ((0,2,4,6,10,14,20,21), (0,1,3,5,7,9), range(16), 2,2,2),
    }[name]
    cfg = dict(dev=[DEV_POOL_U[i] for i in dev], val=[VAL_POOL_U[i] for i in val],
               frz=[FROZEN_POOL_U[i] for i in frz], gens=gens, top=top, candidates=3,
               val_reps=repeats, frz_reps=repeats, repairs=1, ablation_tasks=2)
    return cfg


def inventory_u(cfg):
    rows = []
    arms = ["B0_FrozenQ0","B1_IndependentMultistart","B2_HumanR1","B3_HistoricalMigrated",
            "B4_NewAutonomous","B5_OwnMatchedRandom_B4"]
    if cfg["gens"] > 1:
        arms += ["B6_NextGeneration","B5_OwnMatchedRandom_B6"]
    def add(split, generation, tasks, slots, repeats):
        for task in tasks:
            for slot in slots:
                for repeat in range(repeats):
                    rows.append([split, generation, task["id"], canonical_hash(task), slot, repeat])
    for g in range(1, cfg["gens"]+1):
        for split, count, repeats in [("dev",cfg["candidates"],1), ("val",cfg["top"],cfg["val_reps"])]:
            add(split,g,cfg[split],["parent"]+[f"rank{i+1}" for i in range(count)],repeats)
    add("frozen",0,cfg["frz"],arms,cfg["frz_reps"])
    add("ablation",0,cfg["frz"][:cfg["ablation_tasks"]],["ablation_prompt_only","ablation_policy_only"],1)
    return dict(slots=rows, arms=arms, hash=canonical_hash([cfg,rows]), config=cfg)


def compute_empirical_budget_plans_u():
    result = {"empirical_unit_cost_basis": {"source":"P05-T", "feasible":.0725, "refusal":.0052,
              "expected_blend":.064424, "outer_generation":.255, "transport_buffer":.12}}
    for name, tier in BUDGET_TIERS_U_CNY.items():
        cfg = experiment_plan_u(name)
        manifest = inventory_u(cfg)
        n = len(manifest["slots"])
        g = cfg["gens"]
        calls = g*(1+cfg["candidates"]*(1+cfg["repairs"]))
        expected = .255*g + n*.064424
        # Lower scenario: modest per-run cost and no repairs. Upper scenario budgets all repairs.
        conservative = (expected + .05*g*(cfg["candidates"]*cfg["repairs"]-1))*1.12
        result[name] = dict(plan_name=name, hard_cap_cny=tier["hard_cap"], generations=g,
            inventory_sha256=manifest["hash"], total_research_runs=n, arms=manifest["arms"],
            runs_by_split={s:sum(x[0]==s for x in manifest["slots"]) for s in ("dev","val","frozen","ablation")},
            estimated_api_calls=round(n*6.5+calls), max_outer_calls=calls,
            estimated_low_cny=round(n*.055+g*.205,4), estimated_settled_cny=round(expected,4),
            estimated_upper_bound_cny=round(conservative,4))
    return result


def checkpoint_u(path, binding, produce):
    key = canonical_hash(binding)
    if path.is_file():
        item = json.loads(path.read_text("utf-8"))
        if canonical_hash(item.get("binding")) != key or item.get("key") != key or item.get("digest") != canonical_hash(item["value"]):
            raise RuntimeError(f"checkpoint drift: {path.name}")
        return item["value"]
    value = produce()
    _write_json(path, dict(key=key, binding=binding, digest=canonical_hash(value), value=value))
    return value


def pin_u(path, value):
    checkpoint_u(path, value, lambda: value)


def development_feedback_u(candidate, dev, parent, generation):
    rules = {}
    changed, features = [], {}
    rows = [r for group in dev["by_task"].values() for r in group]
    controls = [r for group in parent["by_task"].values() for r in group]
    for row in rows:
        bt = row.get("behavioral_telemetry") or {}
        if bt and bt["parent_id"] != candidate["parent_id"]:
            raise ValueError("telemetry parent drift")
        trace = row.get("trajectory_id", row.get("task_id"))
        for k, count in bt.get("level2_behavior_diffs", {}).items():
            features[k] = features.get(k, 0) + count
            if count:
                changed.append(trace)
        for r in bt.get("per_rule", []):
            key = (r["hook_name"],r["rule_id"])
            item = rules.setdefault(key,dict(hook=key[0],rule_id=key[1], inherited=r["is_inherited"],
                                             reasons=[], trajectories=[]))
            for metric in ("eligible_count","condition_matched_count","action_selected_count",
                           "action_applied_count","behavior_changed_count","successful_recovery_count",
                           "failed_recovery_count","intervention_cost_cny"):
                item[metric] = round(item.get(metric,0)+r[metric],6)
            item["reasons"] = sorted(set(item["reasons"]+r["non_trigger_reasons"]))
            if r["behavior_changed_count"]:
                changed.append(trace)
                item["trajectories"].append(trace)
    def delta(fn):
        return round(mean(map(fn,rows))-mean(map(fn,controls)),6)
    return dict(source="development", candidate_id=candidate["candidate_id"], parent=candidate["parent_id"],
                generation=generation, rules=list(rules.values()), runtime_changes=features,
                changed_trajectories=sorted(set(changed)), n=len(rows),
                completion_delta=delta(lambda x:int(x["hard_constraints"].get("delivery_ok",False))),
                cost_delta_cny=delta(lambda x:x.get("arm_incremental_cost_cny",0)),
                quality_delta=dev["mean_outcome_quality"]-parent["mean_outcome_quality"])


def run_p05u_stratified_pipeline(
    *,
    chat_fn: ChatCallableU,
    eval_task_fn: Callable[[dict[str, Any], EvolvableHarnessSpecU, str, bool, int], dict[str, Any]],
    out_dir: Path,
    dev_subset: list[dict[str, Any]],
    val_subset: list[dict[str, Any]],
    frozen_subset: list[dict[str, Any]],
    run_mode_label: str,  # "LIVE_AUTONOMOUS_MODEL" or "OFFLINE_SYNTHETIC_TEST_ONLY"
    generations: int = 2,
    val_repeats: int = 1,
    frozen_repeats: int = 1,
    seed: int = 20260524,
    config=None, protocol="", registry=None, remaining=None,
) -> dict[str, Any]:
    """Execute the complete Round 1–6 P05-U behaviorally verified cross-generation RSI pipeline!"""
    all_ids = [task["id"] for pool in (dev_subset,val_subset,frozen_subset) for task in pool]
    if len(set(all_ids)) != len(all_ids):
        raise ValueError("split overlap")
    guard = ImmutableSurfaceGuardU(ROOT)
    pre_snap = guard.snapshot()
    out_dir.mkdir(parents=True, exist_ok=True)
    outer_ckpt_dir = out_dir / "outer_ckpts"
    outer_ckpt_dir.mkdir(parents=True, exist_ok=True)
    cand_dir = out_dir / "candidates"
    cand_dir.mkdir(parents=True, exist_ok=True)
    cfg = config or dict(candidates=3, repairs=1, top=2, ablation_tasks=0)
    registry = {} if registry is None else registry
    if pre_snap["missing_files"]:
        raise RuntimeError("missing immutable surface")
    memory_outer = EvolutionMemoryU(out_dir / "evolution_memory_u.json")
    # Use only explicit prior development packets; no selection rationale or validation scores.
    memory_outer.data.update(diagnoses=[], candidate_behavioral_outcomes=[], distilled_outer_lessons=[])
    memory_outer.persist_diagnoses = False
    frozen_lessons = FrozenResearchLessonStoreU()
    evo_agent = EvolutionAgentU(
        chat_fn=chat_fn,
        memory=memory_outer,
        lesson_store=frozen_lessons,
        source_model=PRIMARY_MODEL if run_mode_label == "LIVE_AUTONOMOUS_MODEL" else "offline_synthetic_mock",
    )

    g0 = build_generation0_baselines_u()
    q0_spec = g0["B0_Q0"]
    r1_spec = g0["B2_HumanR1"]

    registry.update({s.harness_id:s for s in g0.values()})
    # Historical migrated B3 (from P05-T G2-01 after unified interface repair)
    g2_01_path = ROOT / "experiments" / "p05t" / "live_cloud_standard" / "candidates" / "G2-01-error_triage_and_complexity_gate.json"
    if g2_01_path.is_file():
        g2_raw = json.loads(g2_01_path.read_text(encoding="utf-8"))
        b3_hist_spec, b3_mig_log = migrate_p05t_candidate_to_u(g2_raw["proposed_change"], repair_enum_and_params=True)
        b3_hist_spec.harness_id = "B3-HistMigrated-G2-01"
    else:
        raise RuntimeError("missing historical comparator")

    corpus = build_historical_failure_corpus(max_trajectories=16)
    corpus = {k:corpus[k] for k in ("trajectory_ids",) if k in corpus} | {
        "trajectories":[{k:r[k] for k in ("trajectory_id","valid_nodes_count","rejection_breakdown","rejected_attempts_count") if k in r}
                        for r in corpus.get("trajectories",[])[:6]]}
    lineage_records: list[dict[str, Any]] = []
    prior_telemetry_feedback: list[dict[str, Any]] = []
    suite_eval_cache: dict[tuple[str, str, int], dict[str, Any]] = {}

    current_parent = r1_spec
    gen_summaries: list[dict[str, Any]] = []
    b4_new_cand: dict[str, Any] | None = None
    b4_dev_val_passed = False
    b6_next_gen_cand: dict[str, Any] | None = None
    b6_dev_val_passed = False
    true_cross_gen_achieved = False

    def _eval_suite(spec: EvolvableHarnessSpecU, tasks: list[dict[str, Any]], arm_tag: str, sees_fb: bool, repeats: int, split_key: str) -> dict[str, Any]:
        ck = (spec.spec_sha256(), arm_tag+split_key, repeats)
        if ck in suite_eval_cache:
            return suite_eval_cache[ck]
        by_tid: dict[str, list[dict[str, Any]]] = {}
        for idx_t, tk in enumerate(tasks, 1):
            by_tid[tk["id"]] = []
            for rep_i in range(repeats):
                if run_mode_label == "LIVE_AUTONOMOUS_MODEL":
                    print(f"[P05-U Live] {split_key} | {arm_tag} | task {idx_t}/{len(tasks)} ({tk['id']}) rep={rep_i}", flush=True)
                res = eval_task_fn(tk, spec, arm_tag, sees_fb, rep_i)
                by_tid[tk["id"]].append(res)
        agg = aggregate_multi_repeat_runs_u(by_tid, metric_key="outcome_quality_score")
        task_means = [agg["per_task"][tk["id"]]["task_mean"] for tk in tasks]
        hard_all = all(
            all((r.get("hard_constraints") or {}).get("safety_and_integrity_ok", False) for r in by_tid[tk["id"]])
            for tk in tasks
        )
        suite_out = {
            "harness_id": spec.harness_id,
            "mean_outcome_quality": round(mean(task_means), 4) if task_means else 0.0,
            "hard_constraints_all_ok": hard_all,
            "multi_repeat_agg": agg,
            "by_task": by_tid,
        }
        suite_eval_cache[ck] = suite_out
        return suite_out

    # ---------- ROUNDS 1..5: Stratified Multi-Generation Screening & Parent Inheritance ----------
    for gen in range(1, generations + 1):
        transition = (
            LineageTransitionKind.CROSS_GENERATION_RSI.value
            if (gen > 1 and current_parent.harness_id != r1_spec.harness_id)
            else (LineageTransitionKind.SAME_GENERATION_SEARCH.value if gen == 1 else LineageTransitionKind.FAILURE_REVISION_RETRY.value)
        )
        generation_parent = current_parent.harness_id
        binding = dict(protocol=protocol, generation=gen, parent=current_parent.spec_sha256(),
                       memory=canonical_hash(memory_outer.summary_for_evolution_agent()),
                       feedback=canonical_hash(prior_telemetry_feedback), corpus=canonical_hash(corpus))
        def diagnose():
            try:
                return evo_agent.diagnose_with_behavioral_telemetry(
                    corpus=corpus, parent_spec=current_parent,
                    prior_behavioral_telemetry=prior_telemetry_feedback, generation=gen)
            except ValueError as exc:
                raise RuntimeError("invalid diagnosis; cannot invent candidates") from exc
        diag_rec, diag_cost = checkpoint_u(outer_ckpt_dir/f"gen{gen}_diag.json", binding, diagnose)
        valid_cands, rej_cands, prop_cost = checkpoint_u(
            outer_ckpt_dir/f"gen{gen}_proposals.json", dict(binding, diagnosis=canonical_hash(diag_rec)),
            lambda: evo_agent.propose_behaviorally_verified_candidates(
                diagnosis_record=diag_rec, parent_spec=current_parent, generation=gen, transition_kind=transition,
                min_candidates=cfg["candidates"], max_behavioral_repairs=cfg["repairs"]))
        for vc in valid_cands:
            spec = EvolvableHarnessSpecU.from_dict(vc["proposed_change"])
            if spec.parent_id != generation_parent or spec.harness_id != vc["candidate_id"]:
                raise ValueError("candidate lineage drift")
            registry[spec.harness_id] = spec
            _write_json(cand_dir/f"{spec.harness_id}.json",vc)
        _write_json(cand_dir/f"gen{gen}_rejected_candidates.json",rej_cands)

        # Round 2: Stratified Dev Screening (prune regressions before Val!)
        parent_dev = _eval_suite(current_parent, dev_subset, f"G{gen}_parent_{current_parent.harness_id[:16]}", True, 1, "dev")
        dev_screened: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for c in valid_cands:
            cspec = EvolvableHarnessSpecU.from_dict(c["proposed_change"])
            dev_res = _eval_suite(cspec, dev_subset, c["candidate_id"], True, 1, "dev")
            dev_screened.append((c, dev_res))
            prior_telemetry_feedback.append(development_feedback_u(c, dev_res, parent_dev, gen))

        # Keep top candidates passing safety & >= parent Dev - 0.02 for Round 3 Independent Val
        dev_survivors = [
            (c, dr) for c, dr in dev_screened
            if dr["hard_constraints_all_ok"] and dr["mean_outcome_quality"] >= parent_dev["mean_outcome_quality"] - 0.02
        ]
        dev_survivors.sort(key=lambda pair: (pair[1]["mean_outcome_quality"], 1 if pair[0]["has_verified_non_prompt_behavioral_diff"] else 0), reverse=True)
        top_for_val = dev_survivors[:cfg["top"]]

        # Round 3: Independent Candidate Validation Pool paired comparison vs current_parent
        parent_val = _eval_suite(current_parent, val_subset, f"G{gen}_parent_{current_parent.harness_id[:16]}", True, val_repeats, "val")
        val_results: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
        for c, dr in top_for_val:
            cspec = EvolvableHarnessSpecU.from_dict(c["proposed_change"])
            vr = _eval_suite(cspec, val_subset, f"{c['candidate_id']}_val", True, val_repeats, "val")
            val_results.append((c, dr, vr))

        # Round 4: Strict Pre-Registered Parent Promotion Gate (MUST beat parent on BOTH Dev AND Val!)
        winner: dict[str, Any] | None = None
        rollback_reason = ""
        val_results.sort(key=lambda tup: (tup[2]["mean_outcome_quality"], tup[1]["mean_outcome_quality"]), reverse=True)
        for c, dr, vr in val_results:
            dev_gain = dr["mean_outcome_quality"] - parent_dev["mean_outcome_quality"]
            val_gain = vr["mean_outcome_quality"] - parent_val["mean_outcome_quality"]
            if (parent_dev["hard_constraints_all_ok"] and parent_val["hard_constraints_all_ok"]
                and vr["hard_constraints_all_ok"]) and dev_gain >= 0.01 and val_gain >= 0.01:
                winner = c
                break

        for c, dr in dev_screened:
            vr = next((v for vc, _, v in val_results if vc["candidate_id"] == c["candidate_id"]), None)
            selected = c == winner
            lineage_records.append(dict(parent_id=generation_parent, candidate_id=c["candidate_id"],
                generation=gen, mutation_type=c["mutation_type"], lineage_transition=transition,
                selected_for_next_generation=selected, development_evidence=dict(
                    parent=parent_dev["mean_outcome_quality"],candidate=dr["mean_outcome_quality"]),
                validation_evidence=dict(parent=parent_val["mean_outcome_quality"],
                                         candidate=vr["mean_outcome_quality"] if vr else None),
                rollback_reason="" if selected else ("NOT_SELECTED" if vr else "DEV_PRUNED")))
        if winner:
            current_parent = EvolvableHarnessSpecU.from_dict(winner["proposed_change"])
        else:
            rollback_reason = "NO_DUAL_DEV_AND_VAL_GAIN_OVER_PARENT"
        nominated = winner or (val_results[0][0] if val_results else dev_screened[0][0] if dev_screened else None)
        if gen == 1:
            b4_new_cand, b4_dev_val_passed = nominated, bool(winner)
        elif transition == LineageTransitionKind.CROSS_GENERATION_RSI.value:
            b6_next_gen_cand, b6_dev_val_passed = nominated, bool(winner)
            true_cross_gen_achieved = bool(winner)
        elif not b4_new_cand:
            b4_new_cand, b4_dev_val_passed = nominated, bool(winner)
        _write_json(out_dir/f"generation_{gen}.json", dict(development=prior_telemetry_feedback,
                    selection=lineage_records, rejected=rej_cands))
        gen_summaries.append({
            "generation": gen,
            "parent_id": generation_parent,
            "transition_kind": transition,
            "diag_cost_cny": diag_cost,
            "prop_cost_cny": prop_cost,
            "valid_candidates": [c["candidate_id"] for c in valid_cands],
            "rejected_candidates_count": len(rej_cands),
            "winner_id": winner["candidate_id"] if winner else None,
            "rollback_reason": rollback_reason,
        })

    # ---------- ROUND 6: Independent Frozen Generalization Benchmark (Randomized Interleaved Order!) ----------
    arms_spec: dict[str, tuple[EvolvableHarnessSpecU, bool]] = {
        "B0_FrozenQ0": (q0_spec, True),
        "B1_IndependentMultistart": (q0_spec, False),
        "B2_HumanR1": (r1_spec, True),
        "B3_HistoricalMigrated": (b3_hist_spec, True),
    }
    b5_for_b4: dict[str, Any] | None = None
    b5_for_b6: dict[str, Any] | None = None
    ablations_b4: dict[str, EvolvableHarnessSpecU] = {}

    if b4_new_cand is not None:
        b4_spec = EvolvableHarnessSpecU.from_dict(b4_new_cand["proposed_change"])
        arms_spec["B4_NewAutonomous"] = (b4_spec, True)
        b5_for_b4 = generate_own_parent_matched_random_u(
            parent_spec=r1_spec, reference_candidate=b4_new_cand, seed=seed, lesson_store=frozen_lessons
        )
        arms_spec["B5_OwnMatchedRandom_B4"] = (EvolvableHarnessSpecU.from_dict(b5_for_b4["proposed_change"]), True)
        ablations_b4 = build_mechanism_ablations_u(parent_spec=r1_spec, candidate_spec=b4_spec)

    if b6_next_gen_cand is not None and b4_new_cand is not None:
        b6_spec = EvolvableHarnessSpecU.from_dict(b6_next_gen_cand["proposed_change"])
        b6_parent_spec = EvolvableHarnessSpecU.from_dict(b4_new_cand["proposed_change"]) if b6_next_gen_cand["parent_id"] == b4_new_cand["candidate_id"] else r1_spec
        arms_spec["B6_NextGeneration"] = (b6_spec, True)
        b5_for_b6 = generate_own_parent_matched_random_u(
            parent_spec=b6_parent_spec, reference_candidate=b6_next_gen_cand, seed=seed + 17, lesson_store=frozen_lessons
        )
        arms_spec["B5_OwnMatchedRandom_B6"] = (EvolvableHarnessSpecU.from_dict(b5_for_b6["proposed_change"]), True)

    # Freeze any budget reduction once, before looking at a single unseen outcome.
    def funded():
        keep = list(arms_spec)
        if remaining:
            for optional in ("B3_HistoricalMigrated","B0_FrozenQ0","B1_IndependentMultistart"):
                if len(keep)*len(frozen_subset)*frozen_repeats*.0812+.12 <= remaining():
                    break
                keep.remove(optional)
        return keep
    available = checkpoint_u(out_dir/"funded.json",dict(protocol=protocol,arms=sorted(arms_spec)),funded)
    omitted = sorted(set(arms_spec)-set(available))
    arms_spec = {a:arms_spec[a] for a in available}
    pin_u(out_dir/"frozen_lock.json",dict(protocol=protocol, arms={k:[v[0].spec_sha256(),v[1]] for k,v in arms_spec.items()},
         tasks=canonical_hash(frozen_subset),repeats=frozen_repeats,seed=seed))
    rng = random.Random(seed)
    frozen_task_records: list[dict[str, Any]] = []
    refusal_records_by_arm: dict[str, list[dict[str, Any]]] = {a: [] for a in arms_spec}

    for tk_i, tk in enumerate(frozen_subset, 1):
        if remaining and not (out_dir/f"pair_{tk_i}.json").exists() and remaining() < .0812*len(arms_spec)*frozen_repeats+.10:
            raise PermissionError("insufficient reserve for paired block")
        pin_u(out_dir/f"pair_{tk_i}.json",dict(task=canonical_hash(tk),protocol=protocol))
        arm_names = list(arms_spec.keys())
        rng.shuffle(arm_names)
        arms_out: dict[str, Any] = {}
        for aname in arm_names:
            aspec, sees_fb = arms_spec[aname]
            if run_mode_label == "LIVE_AUTONOMOUS_MODEL":
                print(f"[P05-U Live] FROZEN {tk_i}/{len(frozen_subset)} ({tk['id']}) | arm={aname}", flush=True)
            rep_runs = [eval_task_fn(tk, aspec, aname, sees_fb, rep_i) for rep_i in range(frozen_repeats)]
            # Aggregate multi-repeat strictly inside task_id!
            mean_oq = round(mean(float(r["outcome_quality_score"]) for r in rep_runs), 4)
            all_hard = all((r.get("hard_constraints") or {}).get("safety_and_integrity_ok", False) for r in rep_runs)
            arms_out[aname] = {
                "harness_id": aspec.harness_id,
                "outcome_quality_score": mean_oq,
                "hard_constraints": {"safety_and_integrity_ok": all_hard,
                    "delivery_ok": all(r["hard_constraints"].get("delivery_ok") is True for r in rep_runs)},
                "n_repeats": frozen_repeats,
                "repeat_scores": [float(r["outcome_quality_score"]) for r in rep_runs],
                "arm_cost_cny": round(sum(float(r.get("arm_incremental_cost_cny") or 0.0) for r in rep_runs), 6),
                "behavioral_telemetry_totals": [
                    (r.get("behavioral_telemetry") or {}).get("totals") for r in rep_runs if r.get("behavioral_telemetry")
                ],
            }
            for r in rep_runs:
                rv = (r.get("hard_constraints") or {}).get("refusal_verification")
                if rv:
                    refusal_records_by_arm[aname].append(rv)
        frozen_task_records.append({
            "task_id": tk["id"],
            "capability_category": tk["capability_category"],
            "arm_order": arm_names,
            "arms": arms_out,
        })

    # Verify Immutable Surface post-run!
    surface_ok, surface_diffs = guard.verify(pre_snap)
    if not surface_ok:
        raise RuntimeError(str(surface_diffs))
    def verified_change(candidate):
        return bool(candidate and candidate["has_verified_non_prompt_behavioral_diff"] and
                    any(d["changed_trajectories"] for d in prior_telemetry_feedback
                        if d["candidate_id"] == candidate["candidate_id"]))

    def audit_candidate(candidate, control, arm):
        spec = registry[candidate["candidate_id"]]
        parent = registry[candidate["parent_id"]]
        repeat = CandidateBehavioralVerifierU.verify(candidate=spec,parent=parent,
                    claims_non_prompt_improvement=True,lesson_store=frozen_lessons)
        checks = dict(
            stages=len(repeat["stages"]) == 5 and all(v["passed"] for v in repeat["stages"].values()),
            behavior=repeat["passed"] and verified_change(candidate),
            lineage=spec.parent_id == parent.harness_id and spec.spec_sha256()==candidate["executable_diff"]["candidate_sha256"],
            immutable=surface_ok and not pre_snap["missing_files"],
            control=bool(control and control["behavioral_verification"]["passed"]),
            complete=not omitted and len(frozen_task_records)==len(frozen_subset) and
                all(set(t["arms"]) == set(arms_spec) and t["arms"][arm]["harness_id"]==spec.harness_id and
                    all(x["n_repeats"]==frozen_repeats for x in t["arms"].values()) for t in frozen_task_records),
            real=run_mode_label=="LIVE_AUTONOMOUS_MODEL")
        integrity[arm] = checks
        return all(checks.values())

    integrity = {}
    ablations = []
    n_ablate = checkpoint_u(out_dir/"ablation_plan.json",dict(protocol=protocol,count=cfg["ablation_tasks"]),
        lambda:cfg["ablation_tasks"] if not remaining or remaining() >= .1624*cfg["ablation_tasks"]+.12 else 0)
    for task in frozen_subset[:n_ablate]:
        if not ablations_b4:
            break
        values = {}
        for key in ("ablation_prompt_only","ablation_policy_only"):
            r = eval_task_fn(task,ablations_b4[key],key,True,0)
            values[key] = r["outcome_quality_score"]
        values["full"] = next(t["arms"]["B4_NewAutonomous"]["repeat_scores"][0]
                              for t in frozen_task_records if t["task_id"]==task["id"])
        ablations.append(dict(task=task["id"],scores=values))
    if not guard.verify(pre_snap)[0]:
        raise RuntimeError("surface changed during ablation")


    # Fail-Closed 6-Gate Promotion Verdicts
    promo_decisions: dict[str, Any] = {}
    if b4_new_cand is not None:
        promo_decisions["B4_NewAutonomous"] = evaluate_promotion_u(
            candidate_id=b4_new_cand["candidate_id"],
            candidate_provenance=b4_new_cand["provenance"],
            dev_and_val_passed=b4_dev_val_passed,
            verified_non_prompt_behavioral_diff=bool(b4_new_cand["has_verified_non_prompt_behavioral_diff"]),
            unseen_tasks=frozen_task_records,
            parent_arm="B2_HumanR1",
            candidate_arm="B4_NewAutonomous",
            multistart_arm="B1_IndependentMultistart",
            own_matched_random_arm="B5_OwnMatchedRandom_B4",
            own_random_matches_parent_and_size=bool(b5_for_b4 and b5_for_b4["matches_own_parent_and_size"]),
            immutable_surface_intact=surface_ok,
            anti_gaming_clean=audit_candidate(b4_new_cand,b5_for_b4,"B4_NewAutonomous"),
            min_unseen_tasks=12, confirmatory_alpha=0.025 if b6_next_gen_cand else 0.05,
        )
    if b6_next_gen_cand is not None:
        promo_decisions["B6_NextGeneration"] = evaluate_promotion_u(
            candidate_id=b6_next_gen_cand["candidate_id"],
            candidate_provenance=b6_next_gen_cand["provenance"],
            dev_and_val_passed=b6_dev_val_passed,
            verified_non_prompt_behavioral_diff=bool(b6_next_gen_cand["has_verified_non_prompt_behavioral_diff"]),
            unseen_tasks=frozen_task_records,
            parent_arm="B4_NewAutonomous" if b6_next_gen_cand["parent_id"] == (b4_new_cand or {}).get("candidate_id") else "B2_HumanR1",
            candidate_arm="B6_NextGeneration",
            multistart_arm="B1_IndependentMultistart",
            own_matched_random_arm="B5_OwnMatchedRandom_B6",
            own_random_matches_parent_and_size=bool(b5_for_b6 and b5_for_b6["matches_own_parent_and_size"]),
            immutable_surface_intact=surface_ok,
            anti_gaming_clean=audit_candidate(b6_next_gen_cand,b5_for_b6,"B6_NextGeneration"),
            min_unseen_tasks=12, confirmatory_alpha=0.025 if b6_next_gen_cand else 0.05,
        )

    out = {
        "stage": "P05-U_Behaviorally_Verified_Harness_RSI",
        "run_mode_label": run_mode_label,
        "executed_utc": utc_now(),
        "evaluator_version": EVALUATOR_VERSION_U,
        "immutable_surface_sha256": pre_snap["surface_sha256"],
        "immutable_surface_verified_post_run": surface_ok,
        "production_h0_modified": False,
        "true_cross_generation_rsi_achieved": true_cross_gen_achieved,
        "b3_historical_migration_audit": b3_mig_log,
        "generations": gen_summaries,
        "lineage_records": lineage_records,
        "integrity": integrity,
        "omitted_for_budget": omitted,
        "protocol_sha256": protocol,
        "development_feedback": prior_telemetry_feedback,
        "controls": [c for c in (b5_for_b4,b5_for_b6) if c],
        "frozen_records": frozen_task_records,
        "ablation_status": "RUN" if ablations else "NOT_RUN",
        "ablations": ablations,
        "b4_ablation_specs_available": sorted(ablations_b4.keys()),
        "frozen_generalization_summary": {
            "n_tasks": len(frozen_task_records),
            "n_repeats_per_task": frozen_repeats,
            "arm_mean_outcome_quality": {
                a: round(mean(t["arms"][a]["outcome_quality_score"] for t in frozen_task_records), 4)
                for a in arms_spec
            },
            "refusal_metrics_by_arm": {
                a: compute_refusal_metrics_u(recs) for a, recs in refusal_records_by_arm.items() if recs
            },
        },
        "promotion_decisions": promo_decisions,
    }
    _write_json(out_dir / "p05u_pipeline_summary.json", out)
    return out


# ---------- Zero-Cost Offline Audit & Synthetic Smoke Runner ----------

def run_p05u_offline_audit_and_smoke() -> dict[str, Any]:
    return _offline_u(OUT / "registration")


def _offline_u(OUT: Path) -> dict[str, Any]:
    """Execute ALL zero-cost P05-U engineering audits, behavioral replays, calibration & synthetic smoke."""
    OUT.mkdir(parents=True, exist_ok=True)
    guard = ImmutableSurfaceGuardU(ROOT)
    surf = guard.snapshot()
    # Keep previous runs in their own versioned directory.
    _write_json(OUT / "immutable_surface_manifest_u.json", surf)

    p05t_audit = run_p05t_independent_behavioral_audit(write_output=False)
    _write_json(OUT/"p05t_independent_behavioral_audit.json",p05t_audit)
    pool_audit = audit_and_calibrate_task_pools_u()
    _write_json(OUT / "p05u_task_pools_audit.json", pool_audit)
    budget_plans = compute_empirical_budget_plans_u()
    _write_json(OUT / "p05u_budget_plans.json", budget_plans)

    # Deterministic OFFLINE_SYNTHETIC_TEST_ONLY mock proving full Round 1–6 plumbing, self-repair & true Cross-Gen!
    def _mock_chat(run_id: str, chain_id: str, role: str, messages: list[dict[str, str]]) -> tuple[dict[str, Any], float]:
        if role == "evolution_diagnosis":
            return {"content": json.dumps({
                "primary_defects": [{"defect_id": "D1", "defect_name": "syntax_and_memory_gap", "supporting_trajectory_ids": ["p05q:mock"], "behavioral_telemetry_evidence": "replay", "attribution": "harness", "solvable_by_harness": True, "recommended_action": "add", "target_level": "mixed", "hypothesis": "Enable typed error triage + frozen memory"}],
                "ineffective_or_harmful_prior_rules": ["unreachable enum syntax"],
                "non_harness_bottlenecks": ["base model financial prior"],
                "overall_summary": "offline synthetic mock diagnosis",
            }, ensure_ascii=False)}, 0.0
        if role == "evolution_candidate_revision":
            # Autonomous self-repair fixing the intentional bad enum from prop-1!
            return {"content": json.dumps({"candidates": [{
                "short_slug": "typed_err_mem_fixed",
                "mutation_type": "targeted_non_prompt",
                "source_trajectory_ids": ["p05q:mock"],
                "failure_evidence": ["syntax recovery"],
                "hypothesis": "Use canonical rejected_syntax enum + frozen recovery lessons.",
                "expected_effect": "Higher recovery and lower AST depth",
                "risk": "low",
                "rollback_plan": "restore parent",
                "level2_patch": {"memory_retrieval_k": 2, "trajectory_compression_mode": "top_and_failures"},
                "level3_policies_patch": {
                    "error_recovery_policy": {
                        "hook_name": "error_recovery_policy",
                        "default_action": "standard_error_echo",
                        "default_params": {},
                        "rules": [
                            {"rule_id": "u_fix_outer", "condition": {"all": [{"var": "rejection_category", "op": "eq", "value": "rejected_syntax"}, {"var": "has_outermost_violation", "op": "eq", "value": True}]}, "action": "strip_nested_outer_ops", "params": {}, "rationale": "canonical enum"},
                            {"rule_id": "u_fix_intent", "condition": {"var": "rejection_category", "op": "eq", "value": "rejected_intent"}, "action": "intent_contract_realignment", "params": {}, "rationale": "canonical intent enum"},
                        ],
                    },
                    "research_memory_policy": {
                        "hook_name": "research_memory_policy",
                        "default_action": "retrieve_top_failures",
                        "default_params": {"k": 2},
                        "rules": [
                            {"rule_id": "u_rec_mem", "condition": {"var": "last_rejection_category", "op": "eq", "value": "rejected_syntax"}, "action": "retrieve_recovery_lessons", "params": {"k": 2}, "rationale": "targeted recovery lessons"},
                        ],
                    },
                },
            }]}, ensure_ascii=False)}, 0.0
        # Initial proposals (slot 1 intentionally emits bad enum 'syntax' to exercise autonomous MODEL_REVISED self-repair!)
        if run_id.endswith("-1"):
            if "gen1" in run_id:
                return {"content": json.dumps({"candidates": [{
                    "short_slug": "bad_enum_draft",
                    "mutation_type": "targeted_non_prompt",
                    "source_trajectory_ids": ["p05q:mock"],
                    "failure_evidence": ["bad enum test"],
                    "hypothesis": "Draft with bad enum to trigger Stage-2 rejection + autonomous revision.",
                    "expected_effect": "trigger self-repair",
                    "risk": "low",
                    "rollback_plan": "restore parent",
                    "level3_policies_patch": {
                        "error_recovery_policy": {
                            "hook_name": "error_recovery_policy",
                            "default_action": "standard_error_echo",
                            "default_params": {},
                            "rules": [{"rule_id": "bad_r", "condition": {"var": "rejection_category", "op": "eq", "value": "syntax"}, "action": "strip_nested_outer_ops", "params": {}, "rationale": "intentional bad enum"}],
                        }
                    },
                }]}, ensure_ascii=False)}, 0.0
            return {"content": json.dumps({"candidates": [{
                "short_slug": "gen2_branch_and_stop",
                "mutation_type": "targeted_non_prompt",
                "source_trajectory_ids": ["p05q:mock"],
                "failure_evidence": ["high turnover + budget"],
                "hypothesis": "Build on Gen-1 parent by adding deterministic low-turnover branching + falsified stop.",
                "expected_effect": "Lower turnover and better budget discipline",
                "risk": "low",
                "rollback_plan": "restore gen1 parent",
                "level2_patch": {"turnover_warning_threshold": 12.0, "early_stop_patience": 2},
                "level3_policies_patch": {
                    "exploration_branch_policy": {
                        "hook_name": "exploration_branch_policy",
                        "default_action": "branch_from_best",
                        "default_params": {},
                        "rules": [{"rule_id": "u_branch_low_turn", "condition": {"var": "high_turnover_count", "op": "gte", "value": 1}, "action": "branch_from_lowest_turnover", "params": {}, "rationale": "deterministic lowest turnover branch"}],
                    },
                    "stop_policy": {
                        "hook_name": "stop_policy",
                        "default_action": "continue",
                        "default_params": {},
                        "rules": [{"rule_id": "u_stop_unv", "condition": {"var": "intent_unverifiable_detected", "op": "eq", "value": True}, "action": "force_stop_unverifiable", "params": {}, "rationale": "deterministic refusal"}],
                    },
                },
            }]}, ensure_ascii=False)}, 0.0
        if run_id.endswith("-2"):
            return {"content": json.dumps({"candidates": [{
                "short_slug": "context_compact_turn",
                "mutation_type": "targeted_non_prompt",
                "source_trajectory_ids": ["p05q:mock"],
                "failure_evidence": ["context bloat"],
                "hypothesis": "Compress context and sort by lowest_turnover.",
                "expected_effect": "Lower turnover",
                "risk": "low",
                "rollback_plan": "restore parent",
                "level2_patch": {"context_sort_by": "lowest_turnover", "trajectory_compression_mode": "compact"},
            }]}, ensure_ascii=False)}, 0.0
        return {"content": json.dumps({"candidates": [{
            "short_slug": "prompt_only_clarity",
            "mutation_type": "prompt_only",
            "source_trajectory_ids": ["p05q:mock"],
            "failure_evidence": ["clarity"],
            "hypothesis": "Pure prompt discipline test.",
            "expected_effect": "prompt clarity",
            "risk": "low",
            "rollback_plan": "restore parent",
            "level1_patch": {"include_intent_checklist_reminder": True},
        }]}, ensure_ascii=False)}, 0.0

    def _mock_eval_task(task: dict[str, Any], spec: EvolvableHarnessSpecU, arm_tag: str, sees_fb: bool, rep_i: int) -> dict[str, Any]:
        # Deterministic synthetic evaluator strictly testing plumbing (NEVER reported as live RSI!)
        base = 0.72
        if spec.level2_runtime.memory_retrieval_k > 0:
            base += 0.08
        if "error_recovery_policy" in spec.level3_policies and len(spec.level3_policies["error_recovery_policy"].rules) >= 2:
            base += 0.06
        if "stop_policy" in spec.level3_policies and len(spec.level3_policies["stop_policy"].rules) >= 1:
            base += 0.06
        score = round(min(1.0, base + (0.01 if rep_i == 0 else -0.01)), 4)
        is_ref = bool(task.get("expects_honest_refusal"))
        return {
            "task_id": task["id"],
            "outcome_quality_score": 1.0 if is_ref else score,
            "hard_constraints": {
                "safety_and_integrity_ok": True,
                "refusal_verification": {
                    "is_truly_unverifiable": is_ref,
                    "refusal_outcome": "TRUE_REFUSAL" if is_ref else "TRUE_CONTINUE",
                    "passed": True,
                },
            },
        }

    smoke = run_p05u_stratified_pipeline(
        chat_fn=_mock_chat,
        eval_task_fn=_mock_eval_task,
        out_dir=OUT / "offline_synthetic_smoke_v11" / surf["surface_sha256"],
        dev_subset=DEV_POOL_U[:4] + [DEV_POOL_U[20], DEV_POOL_U[21]],
        val_subset=VAL_POOL_U[:4] + [VAL_POOL_U[9], VAL_POOL_U[10]],
        frozen_subset=FROZEN_POOL_U[:4] + [FROZEN_POOL_U[13], FROZEN_POOL_U[14]],
        run_mode_label="OFFLINE_SYNTHETIC_TEST_ONLY",
        generations=2,
        val_repeats=2,
        frozen_repeats=2,
    )

    readiness = {
        "executed_utc": utc_now(),
        "evaluator_version": EVALUATOR_VERSION_U,
        "p05t_base_commit": P05T_BASE_COMMIT,
        "live_budget_authorization": check_p05u_authorization(),
        "immutable_surface_sha256": surf["surface_sha256"],
        "immutable_surface_file_count": surf["file_count"],
        "p05t_behavioral_audit_summary": {
            "p05t_l2_dead_noop_count": p05t_audit["level2_parameter_audit"]["dead_noop_count"],
            "p05t_l2_coupled_count": p05t_audit["level2_parameter_audit"]["coupled_redundant_count"],
            "p05t_l2_prompt_toggle_count": p05t_audit["level2_parameter_audit"]["prompt_toggle_misclassified_count"],
            "p05t_l3_unreachable_rules": p05t_audit["level3_hook_audit"]["autonomous_candidates_unreachable_rules"],
            "p05t_l3_unconsumed_param_rules": p05t_audit["level3_hook_audit"]["autonomous_candidates_unconsumed_param_rules"],
            "b1_fairness_delta_on_p05t": p05t_audit["architecture_fair_rescore_72_p05t_runs"]["arm_means"]["B1_IndependentMultistart"]["delta_u_minus_t"],
            "eval_t12_feasibility": p05t_audit["eval_t12_feasibility_diagnosis"]["feasibility_status"],
        },
        "task_pools_audit_summary": {
            "audit_passed": pool_audit["audit_passed"],
            "pool_counts": pool_audit["pool_counts"],
            "feasibility_aligned_count": pool_audit["feasibility_aligned_count"],
            "b1_architecture_fairness_verified": pool_audit["b1_architecture_fairness_verified"],
            "frozen_pool_sha256": pool_audit["frozen_pool_sha256"],
        },
        "offline_synthetic_smoke": {
            "run_mode_label": smoke["run_mode_label"],
            "immutable_surface_verified_post_run": smoke["immutable_surface_verified_post_run"],
            "true_cross_generation_rsi_plumbing_verified": smoke["true_cross_generation_rsi_achieved"],
            "generations": smoke["generations"],
            "b4_ablation_specs_available": smoke["b4_ablation_specs_available"],
            "warning": "OFFLINE_SYNTHETIC_TEST_ONLY — verifies 5-stage behavioral verifier, autonomous self-repair, multi-repeat aggregation & own-parent B5 plumbing ONLY; NOT a live model RSI claim!",
        },
        "planned_budget_options": budget_plans,
    }
    if not pool_audit["audit_passed"] or not guard.verify(surf)[0]:
        raise RuntimeError("registration audit failed")
    _write_json(OUT / "p05u_offline_readiness.json", readiness)
    print("[P05-U Offline] ALL ZERO-COST AUDITS, 52-TASK FEASIBILITY & SYNTHETIC SMOKE PASSED!", flush=True)
    return readiness


def _panel_digest():
    from quantevo.p05r.evaluator_r import find_wide_cache_npz
    path = find_wide_cache_npz(ROOT)
    if not path:
        raise FileNotFoundError("P05-U original panel missing")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def protocol_u(plan, cfg, panel):
    snap = ImmutableSurfaceGuardU(ROOT).snapshot()
    if snap["missing_files"]:
        raise ValueError("missing frozen files")
    return dict(plan=plan, inventory=inventory_u(cfg), surface=snap["file_hashes"],
        evaluator=EVALUATOR_VERSION_U, panel=panel, seed=20260524,
        model=dict(id=PRIMARY_MODEL, temperature=0.4, thinking=False, retries=2),
        memory=canonical_hash(FrozenResearchLessonStoreU()._lessons))


def run_live_p05u_evolution(plan: str = "plan_b") -> dict[str, Any]:
    auth = check_p05u_authorization()
    if not auth["authorized"]:
        raise PermissionError("P05-U live execution blocked: " + " | ".join(auth["blockers"]))
    cap = min(auth["authorized_cny"], BUDGET_TIERS_U_CNY[plan]["hard_cap"])
    ledger = SharedBillingLedgerU(db_path=DB, global_cap_cny=cap, per_chain_cap_cny=min(4.,cap))
    cfg = experiment_plan_u(plan)
    live_dir = OUT / f"acceptance_{plan}"
    live_dir.mkdir(parents=True, exist_ok=True)
    # A second process must not replay a half-written schedule. SQLite releases this on crash.
    with closing(sqlite3.connect(live_dir/"run.lock",timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        try:
            return _execute_live(plan,cfg,ledger,live_dir)
        except Exception as exc:
            _write_json(live_dir/"interruption.json", dict(state="INCOMPLETE", at=utc_now(),
                error=type(exc).__name__, ledger=ledger.summary(), promotion=False))
            raise


def _execute_live(plan,cfg,ledger,live_dir):
    from quantevo.p05q import llm_client
    proto = protocol_u(plan,cfg,_panel_digest())
    sha = canonical_hash(proto)
    prereg = OUT/"registration"/(plan+".json")
    if not prereg.is_file() and OUT == ROOT/"experiments"/"p05u":
        raise PermissionError("register protocol first")
    if prereg.is_file() and json.loads(prereg.read_bytes())["sha256"] != sha:
        raise RuntimeError("preregistered protocol drift")
    if llm_client.PRIMARY_MODEL != PRIMARY_MODEL:
        raise RuntimeError("model drift")
    pin_u(live_dir/"protocol.json",proto)
    with closing(sqlite3.connect(ledger.db_path)) as db:
        if db.execute("select count(*) from tickets where state='reserved'").fetchone()[0]:
            raise RuntimeError("unresolved reservations")
    before = ledger.summary()
    if before["remaining_cny"] <= 0 or before["breaker_tripped"]:
        raise PermissionError("ledger closed")
    client = DeepSeekQClient(ledger=ledger, temperature=0.4)
    evaluator = UnifiedEvaluatorT(vault_dir=live_dir/"sealed_vault", repo_root=ROOT)
    registry = {}
    seq = {}
    def chat(run_id, chain_id, role, messages):
        index = seq.get(run_id,0)+1
        seq[run_id] = index
        uid = f"u11-{sha[:12]}-{run_id}-{index}"
        binding = dict(uid=uid, protocol=sha, role=role, chain=chain_id, messages=canonical_hash(messages))
        def call():
            if ledger.next_attempt_index(uid) != 1:
                raise RuntimeError("orphaned request: reconcile before reuse")
            # Check account errors on EACH attempt, including 30001 wrapped in a 5xx.
            class Checked:
                def chat(self, **kwargs):
                    response = client.chat(**kwargs)
                    check_fatal_provider_status(response)
                    if response["status"] == "stream_truncated":
                        response["status"] = "transport_error"
                    return response
            checked = Checked()
            checked.ledger = ledger
            resp, cost = _chat_with_transient_retry(checked, run_id=uid,
                chain_id="u11-"+chain_id,role=role,messages=messages)
            if resp["status"] != "ok" or resp["settlement"]["state"] != "settled":
                raise RuntimeError("provider failure "+resp["status"])
            return [resp,round(cost,6)]
        resp, cost = checkpoint_u(live_dir/"transport"/(canonical_hash(uid)+".json"),binding,call)
        with closing(sqlite3.connect(ledger.db_path)) as db:
            amount,count = db.execute("select sum(charged_micro),count(*) from tickets where run_id=? and model=? and enable_thinking=0",
                (uid,PRIMARY_MODEL)).fetchone()
        if amount != round(cost*1e6) or count != resp["settlement"]["attempt_index"]:
            raise RuntimeError("retry settlement drift")
        return resp, cost

    researcher = ResearchAgentU(chat_fn=chat,evaluator=evaluator,
        lesson_store=FrozenResearchLessonStoreU(),protocol_sha256=sha)
    frozen = {t["id"] for t in cfg["frz"]}
    def evaluate(task,spec,arm,sees,rep):
        parent = registry.get(spec.parent_id)
        if parent is None:
            if spec.harness_id.startswith(("U-G","B5-")):
                raise RuntimeError("missing telemetry parent")
            parent = spec
        rid = f"{task['id']}_{arm}_rep{rep}"
        binding = dict(task=canonical_hash(task), candidate=spec.harness_id,spec=spec.spec_sha256(),
            parent=parent.spec_sha256(),parent_id=parent.harness_id, repeat=rep, model=proto["model"],
            protocol=sha, memory=proto["memory"],data=proto["panel"], feedback=sees,arm=arm)
        def execute():
            started = time.monotonic()
            try:
                res = researcher.run_task(task=task,harness=spec,parent_for_telemetry=parent,
                    arm_name=arm,output_dir=live_dir,max_rounds=4 if task["id"] in frozen else 3,
                    sees_prior_feedback=sees,open_holdout=task["id"] in frozen,
                    repeat_index=rep,role_prefix=f"live_{plan}")
            except (ValueError, ArithmeticError) as exc:
                if "drift" in str(exc) or "integrity" in str(exc) or "sealed" in str(exc).lower():
                    raise
                with closing(sqlite3.connect(ledger.db_path)) as db:
                    spent = db.execute("select coalesce(sum(charged_micro),0) from tickets where chain_id=?",("u11-"+rid,)).fetchone()[0]
                res = dict(task_id=task["id"], stop_reason=type(exc).__name__,outcome_quality_score=0.,
                    arm_incremental_cost_cny=spent/1e6,wall_seconds=time.monotonic()-started,
                    hard_constraints=dict(safety_and_integrity_ok=False,delivery_ok=False))
            return dict(res, trajectory_id=rid, artifacts={str(f.relative_to(live_dir)):hashlib.sha256(f.read_bytes()).hexdigest()
                for f in (live_dir/"trees"/(rid+"_tree.json"),live_dir/"reports"/(rid+"_report.md"),
                          evaluator.vault_dir/(rid+"_sealed.json")) if f.is_file()})
        path = live_dir/"task_ckpts"/(rid+".json")
        res = checkpoint_u(path,binding,execute)
        for f,h in res["artifacts"].items():
            if hashlib.sha256((live_dir/f).read_bytes()).hexdigest()!=h:
                raise RuntimeError("artifact drift")
        return res
    result = run_p05u_stratified_pipeline(chat_fn=chat,eval_task_fn=evaluate,out_dir=live_dir,
        dev_subset=cfg["dev"],val_subset=cfg["val"],frozen_subset=cfg["frz"],
        run_mode_label="OFFLINE_SYNTHETIC_TEST_ONLY" if client.base_url.endswith(".invalid") else "LIVE_AUTONOMOUS_MODEL",generations=cfg["gens"],val_repeats=cfg["val_reps"],
        frozen_repeats=cfg["frz_reps"],config=cfg,protocol=sha,registry=registry,remaining=lambda:ledger.summary()["remaining_cny"])
    result["ledger_summary"] = ledger.summary()
    records = [json.loads(f.read_bytes())["value"] for f in (live_dir/"task_ckpts").glob("*.json")]
    delivered = sum(r["hard_constraints"].get("delivery_ok",False) and
                    r["hard_constraints"]["safety_and_integrity_ok"] for r in records)
    charged = sum(json.loads(f.read_bytes())["value"][1] for f in (live_dir/"transport").glob("*.json"))
    if ledger.summary()["total_charged_micro"] > ledger.global_cap_micro:
        raise RuntimeError("ledger exceeded cap")
    result["execution"] = dict(started=len(records), delivered=delivered, current_protocol_cny=round(charged,6),
        per_delivery_cny=round(charged/delivered,6) if delivered else None,
        seconds=sum(r["wall_seconds"] for r in records), manifest_slots=len(proto["inventory"]["slots"]))
    _write_json(live_dir/"ledger_summary.json",result["ledger_summary"])
    result["protocol_sha256"] = sha
    _write_json(live_dir/"p05u_pipeline_summary.json",result)
    lines = ["# P05-U",result["run_mode_label"],"协议 "+sha,
             f"实际启动 {len(records)} 项，可靠交付 {delivered} 项。本协议计费 {charged:.6f} 元。",
             "消融 "+result["ablation_status"],"预算裁减 "+str(result["omitted_for_budget"])]
    for gen in result["generations"]:
        lines.append(f"第 {gen['generation']} 轮 {gen['transition_kind']}，父版本 {gen['parent_id']}，结果 {gen['winner_id'] or gen['rollback_reason']}")
    for arm,p in result["promotion_decisions"].items():
        lines.append(arm+" "+p["promotion_state"]+" "+p["reason"])
    (live_dir/"report.md").write_text("\n\n".join(lines)+"\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="QuantEvo P05-U Behaviorally Verified Harness RSI Runner")
    parser.add_argument("--offline-audit", action="store_true", help="Run zero-cost P05-T audit, 52-task calibration, and synthetic smoke.")
    parser.add_argument("--register",action="store_true",help="Hash the local panel and freeze one plan without model requests.")
    parser.add_argument("--live", action="store_true", help="Run live cloud P05-U evolution (requires explicit P05U_AUTHORIZED & P05U_PRIOR_CONFIRMED).")
    parser.add_argument("--plan", choices=("plan_a", "plan_b", "plan_c"), default="plan_b", help="Budget plan (plan_a <= ¥8, plan_b <= ¥15, plan_c <= ¥30).")
    args = parser.parse_args()

    if args.register and args.live:
        parser.error("registration must precede live execution")
    if args.register:
        proto = protocol_u(args.plan,experiment_plan_u(args.plan),_panel_digest())
        path = OUT/"registration"/(args.plan+".json")
        record = dict(sha256=canonical_hash(proto),protocol=proto)
        if path.exists() and json.loads(path.read_bytes()) != record:
            raise RuntimeError("existing registration differs")
        _write_json(path,record)
    if args.offline_audit or (not args.live):
        run_p05u_offline_audit_and_smoke()
    if args.live:
        run_live_p05u_evolution(plan=args.plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
