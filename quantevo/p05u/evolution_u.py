"""Behaviorally-Grounded Outer Loop EvolutionAgentU, Natural-Language Leak Firewall,
Own-Parent Matched Random Mutation B5 & Mechanism Ablations (P05-U Tasks 7, 9, 11).

Upgrades over P05-T:
1. Natural-Language + Structured Holdout Leak Firewall (`assert_evolution_payload_clean_u`):
   Scans BOTH dict keys AND natural-language text for frozen task IDs, holdout-period metric
   leaks (`2023-2025` / `留出期` + numbers), tickers, and secrets!
2. Single-Source-of-Truth Typed Prompt Contract (`export_policy_contract_prompt_spec()`):
   EvolutionAgentU receives exact canonical `RejectionCategory` enums and exact executor-consumed
   `params` schemas — eliminating P05-T's enum/param mismatch by construction.
3. Behavioral Telemetry Feedback Loop:
   EvolutionAgentU reads `BehavioralTelemetryTrackerU` summaries (non-trigger reasons, dead rules,
   recovery outcomes, intervention cost) AND receives 5-Stage `CandidateBehavioralVerifierU`
   feedback to autonomously self-repair (`MODEL_REVISED`) unreachable or behaviorally inert drafts!
4. Own-Parent Matched Random Mutation `B5(C)`:
   Matched to EACH candidate `C`'s OWN parent, changed layers, exact count of changed Level-2 keys,
   and exact count of autonomous new Level-3 rules — AND verified non-inert via Stage 1–5!
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import random
import re
from typing import Any, Callable

from quantevo.p05q.llm_client import extract_json_object
from quantevo.p05t.candidate_registry import CandidateProvenance, LineageTransitionKind

from . import OUT, PRIMARY_MODEL, canonical_hash, utc_now
from .behavioral_verifier_u import CandidateBehavioralVerifierU
from .executor_u import FrozenResearchLessonStoreU
from .policy_contract_u import (
    ALLOWED_FEEDBACK_FIELDS_U,
    ALLOWED_POLICY_HOOKS,
    HOOK_ACTION_SPECS_U,
    DeclarativePolicySpecU,
    DeclarativeRuleU,
    EvolvableHarnessSpecU,
    RejectionCategory,
    export_policy_contract_prompt_spec,
)

ChatCallableU = Callable[[str, str, str, list[dict[str, str]]], tuple[dict[str, Any], float]]

# ---------- Natural-Language + Key Leak Firewall (Task 11) ----------

FORBIDDEN_KEYS_U = frozenset((
    "sealed_holdout_record", "holdout_mean_ic", "holdout_nw_t10", "holdout_partial_ic",
    "holdout_full_ic", "holdout_full_ctrl_t10", "holdout_excess_0x", "holdout_excess_1x",
    "holdout_excess_2x", "holdout_turnover", "holdout_ir", "holdout_verdict",
    "holdout_oracle_verdict", "holdout_bt_boundary", "frozen_eval_answers", "private_test_answers",
))

_NL_LEAK_PATTERNS_U: list[tuple[str, re.Pattern[str]]] = [
    ("secret_key", re.compile(r"sk-[A-Za-z0-9]{12,}")),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}")),
    ("cn_ticker", re.compile(r"\b(?:00|30|60|68)\d{4}\.(?:SZ|SH|BJ)\b", re.I)),
    ("frozen_task_id_leak", re.compile(r"\b(?:eval_u\d+|eval_t\d+|eval_s\d+|eval_r\d+)\b", re.I)),
    ("holdout_key_text_leak", re.compile(r'"(?:sealed_holdout_record|holdout_full_ic|holdout_excess_1x|holdout_turnover|holdout_mean_ic)"')),
    ("nl_holdout_metric_leak", re.compile(r"(?:留出期|留出集|封存留出|holdout|2023[–\-—]2025|2023至2025).{0,28}(?:full_ic|rankic|ic\s*=|超额|1x|换手|[-+]?\d+\.\d+%?)", re.I)),
    ("nl_metric_then_holdout_leak", re.compile(r"(?:full_ic|rankic|excess_1x|1x超额).{0,24}(?:留出期|留出集|holdout|2023[–\-—]2025)", re.I)),
]


def assert_evolution_payload_clean_u(payload: Any) -> None:
    """Fail-closed firewall scanning BOTH structured keys AND natural-language text for holdout/frozen/secret leaks."""
    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                ks = str(k)
                if ks in FORBIDDEN_KEYS_U or ks.startswith("holdout_") or ks.startswith("frozen_eval"):
                    raise PermissionError(f"P05-U Evolution firewall BLOCKED forbidden key: '{ks}'")
                _walk(v)
        elif isinstance(obj, list):
            for x in obj:
                _walk(x)

    _walk(payload)
    raw = json.dumps(payload, ensure_ascii=False)
    for label, pat in _NL_LEAK_PATTERNS_U:
        m = pat.search(raw)
        if m:
            raise PermissionError(f"P05-U Evolution firewall BLOCKED natural-language/pattern leak ({label}): '{m.group(0)[:60]}'")


# ---------- Outer-Loop Evolution Memory (Strictly Separated from Inner-Loop Research Store!) ----------

class EvolutionMemoryU:
    """Outer-Loop memory recording Dev/Val outcomes + behavioral telemetry ONLY (NEVER Frozen Eval!)."""

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else (OUT / "evolution_memory_u.json")
        self.data: dict[str, Any] = {
            "schema_version": "p05u-outer-evo-memory-v1",
            "created_utc": utc_now(),
            "diagnoses": [],
            "candidate_behavioral_outcomes": [],
            "distilled_outer_lessons": [],
        }
        if self.path.is_file():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))

    def record_diagnosis(self, diag: dict[str, Any]) -> None:
        assert_evolution_payload_clean_u(diag)
        self.data["diagnoses"].append({"recorded_utc": utc_now(), **diag})
        self.save()

    def record_candidate_outcome(self, outcome: dict[str, Any]) -> None:
        assert_evolution_payload_clean_u(outcome)
        self.data["candidate_behavioral_outcomes"].append({"recorded_utc": utc_now(), **outcome})
        lesson = {
            "lesson_id": f"outer-{len(self.data['distilled_outer_lessons']) + 1:03d}",
            "candidate_id": outcome.get("candidate_id", ""),
            "generation": outcome.get("generation"),
            "dev_decision": outcome.get("dev_decision", ""),
            "behavioral_classification": outcome.get("behavioral_classification", ""),
            "new_rules_applied": outcome.get("new_rules_applied", 0),
            "never_triggered_rules": outcome.get("never_triggered_rules", [])[:4],
            "summary": str(outcome.get("lesson_note", ""))[:220],
        }
        self.data["distilled_outer_lessons"].append(lesson)
        self.save()

    def summary_for_evolution_agent(self) -> dict[str, Any]:
        snap = {
            "diagnoses_count": len(self.data["diagnoses"]),
            "recent_diagnoses": self.data["diagnoses"][-3:],
            "recent_behavioral_outcomes": self.data["candidate_behavioral_outcomes"][-6:],
            "distilled_outer_lessons": self.data["distilled_outer_lessons"][-6:],
        }
        assert_evolution_payload_clean_u(snap)
        return snap

    def save(self) -> None:
        assert_evolution_payload_clean_u(self.data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------- Structured Diff Utility ----------

def compute_structured_diff_u(parent: EvolvableHarnessSpecU, cand: EvolvableHarnessSpecU) -> dict[str, Any]:
    p = parent.to_dict()
    c = cand.to_dict()
    diff: dict[str, Any] = {"level1_prompt": {}, "level2_runtime": {}, "level3_policies": {}}

    for k in set(p["level1_prompt"]) | set(c["level1_prompt"]):
        if p["level1_prompt"].get(k) != c["level1_prompt"].get(k):
            diff["level1_prompt"][k] = {"before": p["level1_prompt"].get(k), "after": c["level1_prompt"].get(k)}
    for k in set(p["level2_runtime"]) | set(c["level2_runtime"]):
        if p["level2_runtime"].get(k) != c["level2_runtime"].get(k):
            diff["level2_runtime"][k] = {"before": p["level2_runtime"].get(k), "after": c["level2_runtime"].get(k)}
    for k in set(p["level3_policies"]) | set(c["level3_policies"]):
        if p["level3_policies"].get(k) != c["level3_policies"].get(k):
            diff["level3_policies"][k] = {"before": p["level3_policies"].get(k), "after": c["level3_policies"].get(k)}

    # Count genuinely new/modified L3 rules vs parent
    p_rules = {
        (hk, r["rule_id"]): (r["condition"], r["action"], r.get("params"))
        for hk, pol in p["level3_policies"].items()
        for r in pol.get("rules", [])
    }
    new_l3_rules = 0
    for hk, pol in c["level3_policies"].items():
        for r in pol.get("rules", []):
            if p_rules.get((hk, r["rule_id"])) != (r["condition"], r["action"], r.get("params")):
                new_l3_rules += 1

    flags = cand.has_non_prompt_changes(parent)
    return {
        "parent_sha256": parent.spec_sha256(),
        "candidate_sha256": cand.spec_sha256(),
        "edit_magnitude": {
            "level1_slots_changed": len(diff["level1_prompt"]),
            "level1_char_delta": cand.level1_prompt.total_chars() - parent.level1_prompt.total_chars(),
            "level2_keys_changed": len(diff["level2_runtime"]),
            "level3_hooks_changed": len(diff["level3_policies"]),
            "level3_new_or_modified_rules": new_l3_rules,
        },
        **flags,
        "changes": diff,
    }


def _apply_patch_u(
    parent: EvolvableHarnessSpecU,
    *,
    new_id: str,
    generation: int,
    provenance: str,
    patch: dict[str, Any],
) -> EvolvableHarnessSpecU:
    d = copy.deepcopy(parent.to_dict())
    d["harness_id"] = new_id
    d["parent_id"] = parent.harness_id
    d["generation"] = generation
    d["provenance"] = provenance

    for k, v in (patch.get("level1_patch") or {}).items():
        if k in d["level1_prompt"]:
            d["level1_prompt"][k] = v
    for k, v in (patch.get("level2_patch") or {}).items():
        if k in d["level2_runtime"]:
            d["level2_runtime"][k] = v
    for hname, hspec in (patch.get("level3_policies_patch") or {}).items():
        if isinstance(hspec, dict) and hname in ALLOWED_POLICY_HOOKS:
            hcopy = copy.deepcopy(hspec)
            hcopy["hook_name"] = hname
            d["level3_policies"][hname] = hcopy
    return EvolvableHarnessSpecU.from_dict(d)


# ---------- Behaviorally-Grounded EvolutionAgentU ----------

DIAGNOSIS_SYSTEM_PROMPT_U = """你是 QuantEvo P05-U 自主进化外循环（Outer Loop）的独立行为诊断专家。
你会收到开发集失败轨迹以及上一代候选的**真实行为遥测（Behavioral Telemetry）**——包括哪些规则从未触发及未触发原因（阈值过高/枚举错配/被前序规则抢占/参数未消费）、哪些规则增加了调用成本却没有改善恢复率。

核心科学原则：
1. 必须基于提供的真实开发期轨迹与行为遥测归因，严禁编造记录或猜测任何冻结集表现。
2. 明确识别：哪些已有策略未生效、哪些阈值需校准、哪些冗余规则应删减、哪些父版本能力值得保留。
3. 严禁预设必须合并历史 B3 与 B4；你可以自主决定删除、继承、修订或重新设计策略。
4. 对 Harness 无法解决的问题必须诚实标注 `solvable_by_harness: false`。
5. 仅输出严格单个 JSON 对象：
{
  "primary_defects": [
    {
      "defect_id": "D1",
      "defect_name": "简洁缺陷名",
      "supporting_trajectory_ids": ["..."],
      "behavioral_telemetry_evidence": "引用未触发规则/无效参数/失败恢复等行为证据",
      "attribution": "harness|model|tool|data|evaluator",
      "solvable_by_harness": true,
      "recommended_action": "add|revise_threshold|delete_overhead|keep_parent|none",
      "target_level": "level1_prompt|level2_runtime|level3_policy|mixed|none",
      "hypothesis": "简洁可证伪因果假设"
    }
  ],
  "ineffective_or_harmful_prior_rules": ["列出未触发或负收益的旧规则及原因"],
  "non_harness_bottlenecks": ["诚实列出非 Harness 瓶颈"],
  "overall_summary": "简洁总结"
}"""


def _build_proposer_system_prompt_u() -> str:
    contract_json = json.dumps(export_policy_contract_prompt_spec(), ensure_ascii=False)
    return (
        "你是 QuantEvo P05-U 外循环 Harness 候选生成器（Evolution Proposer Agent）。\n"
        "每个候选在进入任何实验前，都会经过 **5 阶段行为验证器（含 12 场景确定性回放与父子行为差异检查）**！\n"
        "硬性契约（违反立即被 Stage 1/2/4 拦截并要求修订）：\n"
        "1. 严格使用下方唯一类型化状态契约中的变量名、合法枚举值（例如 `rejection_category` 只能用 `rejected_syntax`/`rejected_intent`/`rejected_novelty`/`rejected_schema`/`rejected_eval_error`，严禁用 `syntax`/`semantics`！）及合法比较符！\n"
        "2. 每条规则的 `params` 只能填写下方 `consumed_params` 中列出的已消费参数键，严禁编造未被执行器读取的参数键！\n"
        "3. 优先采用**小规模、可解释、可回滚**的改动（建议改 1–3 个 Level 2 参数或 1–3 条精准 Level 3 规则），避免大杂烩式同时修改大量参数导致无法归因！\n"
        "4. 严禁出现任务 ID、股票代码、2023–2026 年份、留出指标名或降门槛指令。\n"
        "5. 完整类型化状态与动作契约：\n"
        + contract_json
        + "\n6. 仅输出严格单个 JSON 对象：\n"
        '{"candidates": [{"short_slug": "简短英文slug", "mutation_type": "targeted_non_prompt|mixed|prompt_only|pruning", '
        '"source_trajectory_ids": ["..."], "failure_evidence": ["..."], "hypothesis": "因果假设", '
        '"expected_effect": "预期改善的行为与质量维度", "risk": "潜在副作用", "rollback_plan": "回滚方案", '
        '"level1_patch": {}, "level2_patch": {}, "level3_policies_patch": {}}]}'
    )


class EvolutionAgentU:
    """Model-driven Outer Loop with 5-Stage Behavioral Verification & Autonomous Self-Repair."""

    def __init__(
        self,
        *,
        chat_fn: ChatCallableU,
        memory: EvolutionMemoryU,
        lesson_store: FrozenResearchLessonStoreU | None = None,
        source_model: str = PRIMARY_MODEL,
        chain_id: str = "p05u_outer_loop",
    ):
        self.chat_fn = chat_fn
        self.memory = memory
        self.lesson_store = lesson_store if lesson_store is not None else FrozenResearchLessonStoreU()
        self.source_model = source_model
        self.chain_id = chain_id

    def diagnose_with_behavioral_telemetry(
        self,
        *,
        corpus: dict[str, Any],
        parent_spec: EvolvableHarnessSpecU,
        prior_behavioral_telemetry: list[dict[str, Any]],
        generation: int,
    ) -> tuple[dict[str, Any], float]:
        payload = {
            "generation": generation,
            "current_parent_harness": parent_spec.to_dict(),
            "failure_corpus_stats": corpus.get("aggregate_exploration_stats"),
            "available_trajectory_ids": (corpus.get("trajectory_ids") or [])[:16] + [tid for rec in prior_behavioral_telemetry for tid in rec.get("changed_trajectories", [])],
            "trajectories_excerpt": (corpus.get("trajectories") or [])[:6],
            "prior_candidates_behavioral_telemetry": prior_behavioral_telemetry[-6:],
            "outer_evolution_memory": self.memory.summary_for_evolution_agent(),
        }
        assert_evolution_payload_clean_u(payload)
        msgs = [
            {"role": "system", "content": DIAGNOSIS_SYSTEM_PROMPT_U},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]
        phash = canonical_hash(msgs)[:24]
        resp, cost = self.chat_fn(f"evo-u-gen{generation}-diag", self.chain_id, "evolution_diagnosis", msgs)
        raw = str(resp.get("content") or "")
        diag = extract_json_object(raw)
        if not isinstance(diag.get("primary_defects"), list):
            raise ValueError("Evolution diagnosis JSON missing 'primary_defects' list.")
        rec = {
            "generation": generation,
            "parent_id": parent_spec.harness_id,
            "source_model": self.source_model,
            "diagnosis_prompt_hash": phash,
            "cost_cny": round(cost, 6),
            "diagnosis": diag,
            "raw_response_excerpt": raw[:2000],
        }
        assert_evolution_payload_clean_u(rec)
        if getattr(self.memory, "persist_diagnoses", True):
            self.memory.record_diagnosis(rec)
        return rec, round(cost, 6)

    def propose_behaviorally_verified_candidates(
        self,
        *,
        diagnosis_record: dict[str, Any],
        parent_spec: EvolvableHarnessSpecU,
        generation: int,
        transition_kind: str,
        min_candidates: int = 3,
        max_behavioral_repairs: int = 1,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
        """Generate >=3 mechanistically distinct candidates, verify ALL 5 stages, and autonomously revise failures!"""
        sys_prompt = _build_proposer_system_prompt_u()
        accepted: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        prior_summaries: list[dict[str, str]] = []
        total_cost = 0.0

        for slot_idx in range(1, min_candidates + 1):
            require_non_prompt = (slot_idx <= 2)
            user_payload = {
                "generation": generation,
                "candidate_slot": f"{slot_idx}/{min_candidates}",
                "parent_harness": parent_spec.to_dict(),
                "diagnosis": diagnosis_record["diagnosis"],
                "already_proposed_this_gen": prior_summaries,
                "instruction": (
                    f"请仅输出 1 个新的小规模、可解释、可回滚候选（candidates 数组长度=1），必须与已提候选机制不同！"
                    + ("本候选**必须产生可复现的非 Prompt 运行时行为差异**（修改 Level 2 和/或 Level 3 并能通过 12 场景回放验证）。" if require_non_prompt else "")
                ),
            }
            assert_evolution_payload_clean_u(user_payload)
            msgs = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ]
            phash = canonical_hash(msgs)[:24]
            resp, c_cost = self.chat_fn(f"evo-u-gen{generation}-prop-{slot_idx}", self.chain_id, "evolution_candidate_generation", msgs)
            total_cost += c_cost
            raw_txt = str(resp.get("content") or "")
            try:
                parsed = extract_json_object(raw_txt)
                item = (parsed.get("candidates") or [parsed])[0]
                if not isinstance(item, dict):
                    raise ValueError("candidate must be an object")
                assert_evolution_payload_clean_u(item)
            except Exception as exc:
                rejected.append({"slot": slot_idx, "reason": f"json_parse_error: {exc}", "raw_excerpt": raw_txt[:400]})
                continue

            slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(item.get("short_slug") or f"cand{slot_idx}"))[:28].strip("_") or f"cand{slot_idx}"
            cid = f"U-G{generation}-{slot_idx:02d}-{slug}"
            try:
                claims_np = require_non_prompt or str(item.get("mutation_type") or "") != "prompt_only"
                cand_spec = _apply_patch_u(parent_spec, new_id=cid, generation=generation, provenance=CandidateProvenance.MODEL_GENERATED.value, patch=item)
                ver = CandidateBehavioralVerifierU.verify(
                    candidate=cand_spec,
                    parent=parent_spec,
                    claims_non_prompt_improvement=claims_np,
                    lesson_store=self.lesson_store,
                )
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                rejected.append(dict(slot=slot_idx, reason=f"contract: {exc}"))
                continue

            revision_trace: list[dict[str, Any]] = []
            # Autonomous MODEL_REVISED self-repair when Stage 1/2/4 fails!
            if (not ver["passed"]) and max_behavioral_repairs > 0:
                revision_trace.append({"initial_classification": ver["classification"], "initial_errors": ver["errors"]})
                rev_msgs = [
                    {"role": "system", "content": sys_prompt},
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "task": "你的上一版候选未通过 P05-U 五阶段行为验证器，请依据以下具体报错自主修订（输出 1 个修正后的候选 JSON）",
                                "failed_candidate": item,
                                "verifier_classification": ver["classification"],
                                "verifier_errors": ver["errors"],
                                "parent_harness": parent_spec.to_dict(),
                            },
                            ensure_ascii=False,
                        ),
                    },
                ]
                assert_evolution_payload_clean_u(rev_msgs)
                rev_resp, rev_cost = self.chat_fn(f"evo-u-gen{generation}-rev-{slot_idx}", self.chain_id, "evolution_candidate_revision", rev_msgs)
                total_cost += rev_cost
                rev_raw = str(rev_resp.get("content") or "")
                try:
                    rev_parsed = extract_json_object(rev_raw)
                    rev_item = (rev_parsed.get("candidates") or [rev_parsed])[0]
                    assert_evolution_payload_clean_u(rev_item)
                    rev_cid = f"{cid}-rev1"
                    rev_spec = _apply_patch_u(parent_spec, new_id=rev_cid, generation=generation, provenance=CandidateProvenance.MODEL_REVISED.value, patch=rev_item)
                    rev_ver = CandidateBehavioralVerifierU.verify(
                        candidate=rev_spec,
                        parent=parent_spec,
                        claims_non_prompt_improvement=require_non_prompt or (str(rev_item.get("mutation_type") or "") != "prompt_only"),
                        lesson_store=self.lesson_store,
                    )
                    if rev_ver["passed"]:
                        item, cid, cand_spec, ver, raw_txt = rev_item, rev_cid, rev_spec, rev_ver, rev_raw
                        revision_trace.append({"repaired": True, "new_classification": rev_ver["classification"]})
                    else:
                        revision_trace.append({"repaired": False, "remaining_errors": rev_ver["errors"]})
                except Exception as exc:
                    revision_trace.append({"repaired": False, "parse_error": str(exc)})

            if not ver["passed"]:
                rejected.append({
                    "candidate_id": cid,
                    "classification": ver["classification"],
                    "errors": ver["errors"],
                    "revision_trace": revision_trace,
                })
                continue

            diff_obj = compute_structured_diff_u(parent_spec, cand_spec)
            record = {
                "candidate_id": cid,
                "parent_id": parent_spec.harness_id,
                "generation": generation,
                "provenance": cand_spec.provenance,
                "lineage_transition": transition_kind,
                "mutation_type": str(item.get("mutation_type") or "targeted_non_prompt"),
                "behavioral_classification": ver["classification"],
                "has_verified_non_prompt_behavioral_diff": ver["has_verified_non_prompt_behavioral_diff"],
                "source_model": self.source_model,
                "generation_prompt_hash": phash,
                "source_trajectory_ids": item.get("source_trajectory_ids") if isinstance(item.get("source_trajectory_ids"), list) else [],
                "failure_evidence": item.get("failure_evidence") if isinstance(item.get("failure_evidence"), list) else [],
                "hypothesis": str(item.get("hypothesis") or ""),
                "expected_effect": str(item.get("expected_effect") or ""),
                "risk": str(item.get("risk") or ""),
                "rollback_plan": str(item.get("rollback_plan") or "Restore parent_id snapshot."),
                "proposed_change": cand_spec.to_dict(),
                "executable_diff": diff_obj,
                "behavioral_verification": ver,
                "revision_trace": revision_trace,
                "raw_model_response_sanitized": raw_txt[:2000],
                "created_utc": utc_now(),
            }
            accepted.append(record)
            prior_summaries.append({
                "candidate_id": cid,
                "mutation_type": record["mutation_type"],
                "hypothesis": record["hypothesis"][:140],
            })

        return accepted, rejected, round(total_cost, 6)


# ---------- Own-Parent Matched Random Mutation B5(C) (Tasks 4.5 & 9) ----------

def generate_own_parent_matched_random_u(*, parent_spec, reference_candidate, seed=20260521, lesson_store=None):
    for offset in range(24):
        result = _random_trial(parent_spec=parent_spec, reference_candidate=reference_candidate,
                               seed=seed+offset, lesson_store=lesson_store)
        if result["matches_own_parent_and_size"]:
            break
    result["draws"] = offset+1
    return result


def _random_trial(
    *,
    parent_spec: EvolvableHarnessSpecU,
    reference_candidate: dict[str, Any],
    seed: int = 20260521,
    lesson_store: FrozenResearchLessonStoreU | None = None,
) -> dict[str, Any]:
    """Generate a non-diagnostic random perturbation strictly matched to `reference_candidate`'s OWN:
      - parent_spec
      - changed layers (Level 1 / Level 2 / Level 3)
      - exact number of changed Level 2 keys
      - exact number of autonomous new Level 3 rules
    AND verifies it passes 5-stage behavioral verification (non-inert control!)."""
    rng = random.Random(seed + sum(ord(ch) for ch in reference_candidate["candidate_id"]))
    ref_diff = reference_candidate["executable_diff"]
    mag = ref_diff["edit_magnitude"]
    n_l1 = int(mag.get("level1_slots_changed", 0))
    n_l2 = int(mag.get("level2_keys_changed", 0))
    n_l3 = int(mag.get("level3_new_or_modified_rules", 0))

    d = copy.deepcopy(parent_spec.to_dict())
    cid = f"B5-matched-to-{reference_candidate['candidate_id'][:24]}"
    d["harness_id"] = cid
    d["parent_id"] = parent_spec.harness_id
    d["generation"] = int(reference_candidate.get("generation", 1))
    d["provenance"] = CandidateProvenance.DETERMINISTIC_COMPOSITION.value

    # 1. Matched Level 1 neutral wording edits
    l1_slots = ["tool_guidance", "planning_template", "reflection_requirement", "error_recovery_guidance"]
    neutral_texts = [
        "开展多轮研究时保持推理条理清晰，逐项核对提交字段完整性。",
        "记录每次实验假设与结论时保持表述简洁规范。",
        "在反思总结中依次回顾数据结构与表达式写法。",
        "提交修正前核查括号配对与算子拼写。",
    ]
    rng.shuffle(l1_slots)
    rng.shuffle(neutral_texts)
    for idx in range(min(n_l1, len(l1_slots))):
        d["level1_prompt"][l1_slots[idx]] = neutral_texts[idx]

    # 2. Matched count of Level 2 runtime parameter perturbations (non-diagnostic!)
    l2_pool = [
        ("context_sort_by", [x for x in ("chronological", "full_ic", "excess_1x", "lowest_turnover") if x != d["level2_runtime"]["context_sort_by"]]),
        ("trajectory_compression_mode", [x for x in ("full", "compact", "top_and_failures") if x != d["level2_runtime"]["trajectory_compression_mode"]]),
        ("context_max_nodes", [x for x in (2, 3, 5, 6) if x != d["level2_runtime"]["context_max_nodes"]]),
        ("early_stop_patience", [x for x in (1, 2, 4) if x != d["level2_runtime"]["early_stop_patience"]]),
        ("turnover_warning_threshold", [x for x in (11.0, 12.5, 16.0, 18.0) if abs(x - float(d["level2_runtime"]["turnover_warning_threshold"])) > 0.5]),
        ("ast_soft_depth_cap", [x for x in (5, 7, 9, 10) if x != d["level2_runtime"]["ast_soft_depth_cap"]]),
        ("memory_retrieval_k", [x for x in (1, 2, 3) if x != d["level2_runtime"]["memory_retrieval_k"]]),
    ]
    rng.shuffle(l2_pool)
    for k_name, choices in l2_pool[:n_l2]:
        if choices:
            d["level2_runtime"][k_name] = rng.choice(choices)

    # 3. Matched count of Level 3 executable non-diagnostic rules guaranteed to fire in replay!
    random_rule_templates = [
        ("exploration_branch_policy", {
            "rule_id": "b5_rand_branch_simplest",
            "condition": {"var": "round_index", "op": "gte", "value": 3},
            "action": "branch_from_simplest_valid",
            "params": {},
            "rationale": "Matched-size non-diagnostic random rule (own-parent B5 control).",
        }),
        ("context_selection_policy", {
            "rule_id": "b5_rand_ctx_top_ic",
            "condition": {"var": "valid_nodes_count", "op": "gte", "value": 2},
            "action": "keep_top_k_by_full_ic",
            "params": {"max_nodes": 2},
            "rationale": "Matched-size non-diagnostic random context rule (own-parent B5 control).",
        }),
        ("exploration_branch_policy", {
            "rule_id": "b5_rand_branch_root",
            "condition": {"var": "round_index", "op": "eq", "value": 2},
            "action": "branch_from_root",
            "params": {},
            "rationale": "Matched-size non-diagnostic random branch rule (own-parent B5 control).",
        }),
        ("research_memory_policy", {
            "rule_id": "b5_rand_mem_general",
            "condition": {"var": "round_index", "op": "gte", "value": 2},
            "action": "retrieve_top_failures",
            "params": {"k": 2},
            "rationale": "Matched-size non-diagnostic random memory rule (own-parent B5 control).",
        }),
    ]
    default_actions = {
        "exploration_branch_policy": "branch_from_best",
        "context_selection_policy": "keep_all_chronological",
        "research_memory_policy": "retrieve_none",
    }
    rng.shuffle(random_rule_templates)
    for hk, r_obj in random_rule_templates[: max(n_l3, 1 if (n_l2 == 0 and ref_diff.get("has_non_prompt_config_diff")) else 0)]:
        if hk not in d["level3_policies"]:
            d["level3_policies"][hk] = {"hook_name": hk, "default_action": default_actions[hk], "default_params": {}, "rules": []}
        d["level3_policies"][hk]["rules"].append(r_obj)

    b5_spec = EvolvableHarnessSpecU.from_dict(d)
    ver = CandidateBehavioralVerifierU.verify(
        candidate=b5_spec,
        parent=parent_spec,
        claims_non_prompt_improvement=bool(n_l2 > 0 or n_l3 > 0),
        lesson_store=lesson_store,
    )
    actual = compute_structured_diff_u(parent_spec, b5_spec)
    observed = actual["edit_magnitude"]
    target = reference_candidate.get("proposed_change")
    match = {
        "parent": ref_diff["parent_sha256"] == parent_spec.spec_sha256() and
                  reference_candidate.get("parent_id", parent_spec.harness_id) == b5_spec.parent_id,
        "size": all(mag[k] == observed[k] for k in mag if k != "level1_char_delta"),
        "text": abs(mag["level1_char_delta"]-observed["level1_char_delta"]) <= 64,
        "behavior": bool(ver["passed"] and (not (n_l2 or n_l3) or ver["has_verified_non_prompt_behavioral_diff"])),
        "distinct": actual["changes"] != ref_diff["changes"],
    }
    if target:
        ref = EvolvableHarnessSpecU.from_dict(target)
        match["reference"] = (ref.parent_id == parent_spec.harness_id and
            ref.harness_id == reference_candidate["candidate_id"] and
            compute_structured_diff_u(parent_spec,ref) == ref_diff and
            bool(reference_candidate.get("has_verified_non_prompt_behavioral_diff")) ==
            bool(ver["has_verified_non_prompt_behavioral_diff"]))
    return {
        "match_checks": match,
        "candidate_id": cid,
        "parent_id": parent_spec.harness_id,
        "matched_to_candidate_id": reference_candidate["candidate_id"],
        "matches_own_parent_and_size": all(match.values()),
        "generation": int(reference_candidate.get("generation", 1)),
        "provenance": CandidateProvenance.DETERMINISTIC_COMPOSITION.value,
        "lineage_transition": LineageTransitionKind.MATCHED_RANDOM_MUTATION.value,
        "behavioral_classification": ver["classification"],
        "has_verified_non_prompt_behavioral_diff": ver["has_verified_non_prompt_behavioral_diff"],
        "proposed_change": b5_spec.to_dict(),
        "executable_diff": compute_structured_diff_u(parent_spec, b5_spec),
        "behavioral_verification": ver,
        "created_utc": utc_now(),
    }


# ---------- Targeted Mechanism Ablation Builder (Task 9) ----------

def build_mechanism_ablations_u(
    *,
    parent_spec: EvolvableHarnessSpecU,
    candidate_spec: EvolvableHarnessSpecU,
    top_rule_to_remove: tuple[str, str] | None = None,
) -> dict[str, EvolvableHarnessSpecU]:
    """Construct targeted ablations around a high-value candidate to isolate Prompt vs Policy vs Memory causality."""
    p_d = parent_spec.to_dict()
    c_d = candidate_spec.to_dict()

    # 1. Prompt-only ablation (C's L1 + Parent's L2/L3)
    d_prompt = copy.deepcopy(p_d)
    d_prompt["harness_id"] = f"{candidate_spec.harness_id[:20]}__ablation_prompt_only"
    d_prompt["parent_id"] = parent_spec.harness_id
    d_prompt["provenance"] = CandidateProvenance.DETERMINISTIC_COMPOSITION.value
    d_prompt["level1_prompt"] = copy.deepcopy(c_d["level1_prompt"])

    # 2. Policy-only ablation (Parent's L1 + C's L2/L3)
    d_policy = copy.deepcopy(c_d)
    d_policy["harness_id"] = f"{candidate_spec.harness_id[:20]}__ablation_policy_only"
    d_policy["provenance"] = CandidateProvenance.DETERMINISTIC_COMPOSITION.value
    d_policy["level1_prompt"] = copy.deepcopy(p_d["level1_prompt"])

    # 3. No-memory ablation (C with memory_retrieval_k=0 and research_memory_policy=retrieve_none)
    d_nomem = copy.deepcopy(c_d)
    d_nomem["harness_id"] = f"{candidate_spec.harness_id[:20]}__ablation_no_memory"
    d_nomem["provenance"] = CandidateProvenance.DETERMINISTIC_COMPOSITION.value
    d_nomem["level2_runtime"]["memory_retrieval_k"] = 0
    d_nomem["level3_policies"]["research_memory_policy"] = {
        "hook_name": "research_memory_policy",
        "default_action": "retrieve_none",
        "default_params": {},
        "rules": [],
    }

    # 4. Drop-key-rule ablation
    d_drop = copy.deepcopy(c_d)
    d_drop["harness_id"] = f"{candidate_spec.harness_id[:20]}__ablation_drop_key_rule"
    d_drop["provenance"] = CandidateProvenance.DETERMINISTIC_COMPOSITION.value
    if top_rule_to_remove is not None:
        hk, rid = top_rule_to_remove
        if hk in d_drop["level3_policies"]:
            d_drop["level3_policies"][hk]["rules"] = [
                r for r in d_drop["level3_policies"][hk]["rules"] if r["rule_id"] != rid
            ]
    else:
        # Remove first autonomous non-inherited rule found
        p_rids = {(hk, r["rule_id"]) for hk, pol in p_d["level3_policies"].items() for r in pol.get("rules", [])}
        removed = False
        for hk, pol in d_drop["level3_policies"].items():
            for r in list(pol.get("rules", [])):
                if (hk, r["rule_id"]) not in p_rids:
                    pol["rules"].remove(r)
                    removed = True
                    break
            if removed:
                break

    return {
        "ablation_prompt_only": EvolvableHarnessSpecU.from_dict(d_prompt),
        "ablation_policy_only": EvolvableHarnessSpecU.from_dict(d_policy),
        "ablation_no_memory": EvolvableHarnessSpecU.from_dict(d_nomem),
        "ablation_drop_key_rule": EvolvableHarnessSpecU.from_dict(d_drop),
    }
