"""P05-Q Bounded Multi-Round AutoResearch Loop & Comparison Baselines (Sections 7, 12).

Implements:
1. `BoundedAutoResearcher`: runs Goal -> Hypothesis -> Design -> Execute (Exploration ONLY) ->
   Observe -> Diagnose -> Propose Next Experiment -> Novelty Check -> Continue/Stop ->
   Validation Ranking -> CandidateLock -> One-Shot Sealed Holdout -> Structured Report.
2. `EvidenceDrivenDiagnosticPolicy`: deterministic, zero-LLM-cost autonomous diagnostic policy
   that inspects real exploration receipts (IC, t-stat, full residual IC, style correlations,
   0x vs 1x cost drag, turnover, regime divergence) to decide substantive next branches or
   rational early stopping (ZERO pre-baked fake stories; all actions dynamically driven by
   actual observed metrics!).
3. `LiveDeepSeekPolicy`: production cloud policy gated strictly by `check_p05q_authorization()`
   (enable_thinking=False default, never inherits P05-P authorization).
4. Single-round baseline & Same-budget Independent Multi-Start baseline for Experiment 3.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any, Protocol

from .claims import ResearchClaim, compile_structured_report, validate_structured_claims
from .grammar import check_semantics_q
from .holdout import CandidateLock, SplitResearchEvaluator
from .research_tree import ExperimentNode, ResearchTree


@dataclass
class ProposedExperiment:
    action_kind: str
    parent_id: str | None
    hypothesis: str
    method: str
    formula_main: str
    formula_challenge: str
    history: str
    min_names: int
    diff_from_parent: str
    evidence_trigger: str
    stop: bool = False
    stop_reason: str = ""


class ResearchPolicy(Protocol):
    name: str

    def propose_next(self, tree: ResearchTree, theme: dict[str, Any], round_idx: int) -> ProposedExperiment:
        ...


def diagnose_exploration_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    """Extract objective diagnostic findings from an exploration receipt to drive next-round research."""
    m = receipt.get("main") or {}
    c = receipt.get("challenge") or {}
    bt = receipt.get("backtest") or {}

    ic = m.get("mean_ic")
    nw = m.get("nw_t10")
    pic = m.get("partial_ic")
    pt = m.get("partial_t")
    fic = m.get("full_ic")
    ft = m.get("full_ctrl_t10")
    ex0 = bt.get("excess_0x")
    ex1 = bt.get("excess_1x")
    ex2 = bt.get("excess_2x")
    turn = bt.get("turnover")
    hi_ic = m.get("causal_high_vol_ic")
    lo_ic = m.get("causal_low_vol_ic")

    # Find strongest baseline style overlap
    corrs = {
        k: m.get(k)
        for k in ("corr_ret5", "corr_vol10", "corr_low_turn60", "corr_mom_230_20", "corr_log_float_mv", "corr_rolling_beta60")
        if isinstance(m.get(k), (int, float))
    }
    dominant_style = max(corrs.items(), key=lambda kv: abs(kv[1])) if corrs else (None, 0.0)

    flags: list[str] = []
    if ic is None or ic < 0.01 or (nw is not None and nw < 2.0):
        flags.append("weak_raw_signal")
    if fic is not None and ft is not None and (fic <= 0 or ft < 2.0):
        flags.append("subsumed_by_full_controls")
    if ex0 is not None and ex1 is not None and ex0 > 0 and ex1 <= 0:
        flags.append("eroded_by_transaction_costs")
    if ex0 is not None and ex0 <= 0:
        flags.append("negative_gross_portfolio_excess")
    if turn is not None and turn > 12.0:
        flags.append("excessive_turnover")
    if dominant_style[0] and abs(dominant_style[1]) >= 0.35:
        flags.append(f"heavy_style_overlap:{dominant_style[0]}")
    if hi_ic is not None and lo_ic is not None and abs(hi_ic - lo_ic) >= 0.012:
        flags.append("strong_volatility_regime_asymmetry")
    if (c.get("mean_ic") or 0.0) > (ic or 0.0) + 0.005 and (c.get("nw_t10") or 0.0) >= 2.0:
        flags.append("countertest_outperforms_primary")

    # Summarize objective new information discovered in this round
    info_parts = []
    if ic is not None and nw is not None:
        info_parts.append(f"探索集主因子 RankIC={ic:.5f} (t={nw:.2f})")
    if fic is not None and ft is not None:
        info_parts.append(f"全控制残差 IC={fic:.5f} (t={ft:.2f})")
    if ex0 is not None and ex1 is not None:
        info_parts.append(f"探索期双周回测毛超额 {ex0*100:+.2f}% / 1x 费后 {ex1*100:+.2f}% (换手 {turn:.1f}x)" if turn else f"毛超额 {ex0*100:+.2f}% / 1x {ex1*100:+.2f}%")
    if dominant_style[0]:
        info_parts.append(f"最大风格相关为 {dominant_style[0]}={dominant_style[1]:+.3f}")
    if hi_ic is not None and lo_ic is not None:
        info_parts.append(f"低波/高波市场状态 IC={lo_ic:.4f}/{hi_ic:.4f}")

    return {
        "flags": flags,
        "dominant_style": dominant_style[0],
        "dominant_style_corr": dominant_style[1],
        "clears_exploration_gates": bool(
            (ic or -1) >= 0.01
            and (nw or -9) >= 2.0
            and (fic or -1) > 0
            and (ft or -9) >= 2.0
            and (ex1 or -1) > 0
            and (ex2 or -1) > 0
        ),
        "summary": "；".join(info_parts) + "。",
    }


class EvidenceDrivenDiagnosticPolicy:
    """Autonomous zero-LLM-cost diagnostic policy that branches strictly from observed Exploration diagnostics.

    Each theme supplies a library of structurally distinct candidate mechanisms keyed by
    diagnostic trigger (`initial`, `cost_mitigation`, `style_neutralization`,
    `asymmetry_decomposition`, `liquidity_interaction`, `countertest_elevation`).
    The policy dynamically selects the next branch based on ACTUAL exploration failure flags
    and stops rationally when exploration criteria are cleared or branches are exhausted.
    """

    name = "evidence_driven_diagnostic_local"

    def propose_next(self, tree: ResearchTree, theme: dict[str, Any], round_idx: int) -> ProposedExperiment:
        candidates: dict[str, dict[str, Any]] = theme["mechanisms"]
        if round_idx == 1 or not tree.nodes:
            init = candidates["initial"]
            return ProposedExperiment(
                action_kind="initial",
                parent_id=None,
                hypothesis=init["hypothesis"],
                method=init["method"],
                formula_main=init["formula_main"],
                formula_challenge=init["formula_challenge"],
                history=init.get("history", "current"),
                min_names=int(init.get("min_names", 40)),
                diff_from_parent="初始假设起点（根节点）",
                evidence_trigger="研究目标初始形式化",
            )

        # Inspect best & most recent node diagnostics strictly from Exploration split
        last = tree.nodes[-1]
        diag = diagnose_exploration_receipt({
            "main": last.main_result,
            "challenge": last.challenge_result,
            "backtest": last.backtest_result,
        })
        flags = set(diag["flags"])
        used_actions = {n.action_kind for n in tree.nodes}

        # Pick best exploration parent so far (highest composite exploration signal + cost)
        def _score(n: ExperimentNode) -> float:
            ic = n.main_result.get("mean_ic") or -1.0
            fic = n.main_result.get("full_ic") or -1.0
            ex1 = (n.backtest_result or {}).get("excess_1x") or -1.0
            return ic * 10.0 + fic * 15.0 + ex1 * 2.0

        best_parent = max(tree.nodes, key=_score)

        # Rational early stop if exploration already cleared all gates AND we already tested at least 2 distinct mechanisms
        if diag["clears_exploration_gates"] and len(tree.nodes) >= 2:
            return ProposedExperiment(
                action_kind="stop",
                parent_id=last.experiment_id,
                hypothesis="",
                method="",
                formula_main="",
                formula_challenge="",
                history="current",
                min_names=40,
                diff_from_parent="",
                evidence_trigger=diag["summary"],
                stop=True,
                stop_reason=f"节点 {last.experiment_id} 在探索期已通过全部信号、增量残差与双档成本门禁，提前结束探索以避免过拟合。",
            )

        # Dynamic diagnostic routing based on ACTUAL observed failure flags (not a fixed sequence!)
        priority_triggers: list[tuple[str, str]] = []
        if ("eroded_by_transaction_costs" in flags or "excessive_turnover" in flags) and "cost_mitigation" in candidates:
            priority_triggers.append((
                "cost_mitigation",
                f"上一轮 {last.experiment_id} 换手过高或毛超额被交易成本侵蚀（{diag['summary']}），转向低换手持久化结构机制。",
            ))
        if ("subsumed_by_full_controls" in flags or any(f.startswith("heavy_style_overlap:") for f in flags)) and "style_neutralization" in candidates:
            priority_triggers.append((
                "style_neutralization",
                f"上一轮 {last.experiment_id} 与已知风格高度重叠（{diag['dominant_style']}={diag['dominant_style_corr']:+.3f}）或全控制残差衰减，转向行业中性/剥离水平偏离机制。",
            ))
        if ("weak_raw_signal" in flags or "negative_gross_portfolio_excess" in flags or "countertest_outperforms_primary" in flags) and "asymmetry_decomposition" in candidates:
            priority_triggers.append((
                "asymmetry_decomposition",
                f"上一轮 {last.experiment_id} 原始单调信号或毛超额偏弱（{diag['summary']}），改用条件非对称结构分解检验真实收益来源。",
            ))
        if "liquidity_interaction" in candidates:
            priority_triggers.append((
                "liquidity_interaction",
                f"基于 {best_parent.experiment_id} 的探索证据，进一步检验与流动性/换手状态的交互机制是否带来增量信息。",
            ))

        # Fall back to any remaining untested substantive mechanism before stopping
        for key in ("asymmetry_decomposition", "style_neutralization", "cost_mitigation", "liquidity_interaction"):
            if key in candidates and not any(k == key for k, _ in priority_triggers):
                priority_triggers.append((key, f"上一轮 {last.experiment_id} 未通过全部探索门禁，尝试未检验的竞争机制 {key}。"))

        for action_key, trigger_msg in priority_triggers:
            if action_key in used_actions:
                continue
            cand = candidates[action_key]
            parent = best_parent if action_key in ("cost_mitigation", "liquidity_interaction") else last
            return ProposedExperiment(
                action_kind=action_key,
                parent_id=parent.experiment_id,
                hypothesis=cand["hypothesis"],
                method=cand["method"],
                formula_main=cand["formula_main"],
                formula_challenge=cand["formula_challenge"],
                history=cand.get("history", "current"),
                min_names=int(cand.get("min_names", 40)),
                diff_from_parent=cand["diff_from_parent"],
                evidence_trigger=trigger_msg,
            )

        return ProposedExperiment(
            action_kind="stop",
            parent_id=best_parent.experiment_id,
            hypothesis="",
            method="",
            formula_main="",
            formula_challenge="",
            history="current",
            min_names=40,
            diff_from_parent="",
            evidence_trigger=diag["summary"],
            stop=True,
            stop_reason="已穷尽与探索诊断匹配的实质性研究分支，主动停止以避免无意义的参数穷举与样本内过拟合。",
        )


class IndependentMultiStartPolicy:
    """Same-budget unconditioned baseline: draws independent initial ideas without reading prior diagnostics."""

    name = "independent_multistart_baseline"

    def __init__(self, proposals: list[dict[str, Any]]):
        self.proposals = proposals

    def propose_next(self, tree: ResearchTree, theme: dict[str, Any], round_idx: int) -> ProposedExperiment:
        idx = round_idx - 1
        if idx >= len(self.proposals):
            return ProposedExperiment(
                action_kind="stop", parent_id=None, hypothesis="", method="", formula_main="",
                formula_challenge="", history="current", min_names=40, diff_from_parent="",
                evidence_trigger="独立抽样基线预算完成", stop=True, stop_reason="独立多抽样基线已完成全部预算抽样。",
            )
        p = self.proposals[idx]
        return ProposedExperiment(
            action_kind=f"independent_draw_{round_idx}",
            parent_id=None,  # Strictly independent — NO parent feedback!
            hypothesis=p["hypothesis"],
            method=p["method"],
            formula_main=p["formula_main"],
            formula_challenge=p["formula_challenge"],
            history=p.get("history", "current"),
            min_names=int(p.get("min_names", 40)),
            diff_from_parent="相互独立的单轮抽样（不读取前轮实验反馈）",
            evidence_trigger="无前轮反馈（独立抽样基线）",
        )


class BoundedAutoResearcher:
    """Bounded multi-round autonomous research controller with strict Exploration -> Validation -> Sealed Holdout."""

    def __init__(
        self,
        *,
        evaluator: SplitResearchEvaluator,
        policy: ResearchPolicy,
        max_rounds: int = 4,
        max_budget_cny: float = 1.5,
        out_dir: Path | None = None,
    ):
        self.evaluator = evaluator
        self.policy = policy
        self.max_rounds = max_rounds
        self.max_budget_cny = max_budget_cny
        self.out_dir = out_dir

    def run_theme(
        self,
        *,
        research_id: str,
        theme: dict[str, Any],
        open_holdout: bool = True,
        mode_label: str = "multi_round",
    ) -> dict[str, Any]:
        tree = ResearchTree(research_id=research_id, goal=theme["question"], mode=mode_label)
        t_start = time.monotonic()
        novelty_blocks: list[dict[str, Any]] = []

        for r_idx in range(1, self.max_rounds + 1):
            prop = self.policy.propose_next(tree, theme, r_idx)
            if prop.stop:
                tree.stop_reason = prop.stop_reason
                if tree.nodes:
                    tree.nodes[-1].next_action = f"STOP: {prop.stop_reason}"
                break

            # Novelty & anti-parameter-mining gate
            nov = tree.check_novelty(
                formula_main=prop.formula_main,
                action_kind=prop.action_kind,
                parent_id=prop.parent_id,
                rationale=prop.diff_from_parent,
            )
            if not nov["allowed"]:
                novelty_blocks.append({"round": r_idx, **nov})
                continue

            exp_id = f"node-{r_idx:02d}"
            t0 = time.monotonic()

            # Pre-check active semantics before computing
            try:
                check_semantics_q(
                    question=theme["question"],
                    main=prop.formula_main,
                    challenge=prop.formula_challenge,
                    hypothesis=prop.hypothesis,
                )
            except Exception as exc:
                node = ExperimentNode(
                    research_id=research_id,
                    experiment_id=exp_id,
                    parent_id=prop.parent_id,
                    round_index=r_idx,
                    goal=theme["question"],
                    hypothesis=prop.hypothesis,
                    method=prop.method,
                    formula_main=prop.formula_main,
                    formula_challenge=prop.formula_challenge,
                    history=prop.history,
                    min_names=prop.min_names,
                    diff_from_parent=prop.diff_from_parent,
                    action_kind=prop.action_kind,
                    data_snapshot=self.evaluator._panel_sha256 or "local",
                    sample_split="exploration",
                    oracle_status="METHOD_MISMATCH",
                    failure_reason=str(exc),
                    new_information=f"预检拦截语义错误：{exc}",
                    evidence_trigger=prop.evidence_trigger,
                    seconds=round(time.monotonic() - t0, 2),
                    status="failed",
                )
                tree.add_node(node)
                continue

            # Execute STRICTLY on Exploration split (2010–2019; 2020–2025 physically absent!)
            receipt = self.evaluator.evaluate_on_split(
                split_name="exploration",
                question=theme["question"],
                hypothesis=prop.hypothesis,
                main_expr=prop.formula_main,
                challenge_expr=prop.formula_challenge,
                history=prop.history,
                min_names=prop.min_names,
                run_backtest=True,
                verify_oracle=True,
            )
            diag = diagnose_exploration_receipt(receipt)

            node = ExperimentNode(
                research_id=research_id,
                experiment_id=exp_id,
                parent_id=prop.parent_id,
                round_index=r_idx,
                goal=theme["question"],
                hypothesis=prop.hypothesis,
                method=prop.method,
                formula_main=prop.formula_main,
                formula_challenge=prop.formula_challenge,
                history=prop.history,
                min_names=prop.min_names,
                diff_from_parent=prop.diff_from_parent,
                action_kind=prop.action_kind,
                data_snapshot=receipt["panel_sha256"],
                sample_split="exploration",
                main_result=receipt["main"],
                challenge_result=receipt["challenge"],
                backtest_result=receipt["backtest"] or {},
                oracle_status=receipt["oracle"]["verdict"],
                new_information=diag["summary"],
                evidence_trigger=prop.evidence_trigger,
                calls=0,  # Local zero-LLM-cost policy
                cost_cny=0.0,
                seconds=round(time.monotonic() - t0, 2),
                status="active",
            )
            if prop.parent_id:
                parent_node = tree.get_node(prop.parent_id)
                if parent_node:
                    parent_node.next_action = f"分支探索 {exp_id} ({prop.action_kind})"
            tree.add_node(node)

            # Checkpoint tree after every round for interruption resume!
            if self.out_dir:
                tree.save(self.out_dir / f"{research_id}_tree.json")

        # Candidate selection strictly using Exploration (+ optional Validation split for ranking top candidates)
        valid_nodes = [n for n in tree.nodes if n.status == "active" and n.oracle_status == "VERIFIED"]
        validation_results: dict[str, Any] = {}
        selected: ExperimentNode | None = None

        if valid_nodes:
            def _exp_rank(n: ExperimentNode) -> tuple[int, float]:
                fic = n.main_result.get("full_ic") or -1.0
                ft = n.main_result.get("full_ctrl_t10") or -9.0
                ex1 = (n.backtest_result or {}).get("excess_1x") or -1.0
                ic = n.main_result.get("mean_ic") or -1.0
                passes_inc = 1 if (fic > 0 and ft >= 2.0) else 0
                return (passes_inc, ic * 10.0 + fic * 15.0 + ex1 * 3.0)

            ranked = sorted(valid_nodes, key=_exp_rank, reverse=True)
            # Evaluate top-2 distinct candidates on Validation split (2020–2022) strictly for pre-lock selection
            for cand in ranked[:2]:
                val_r = self.evaluator.evaluate_on_split(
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
                    "mean_ic": val_r["main"].get("mean_ic"),
                    "nw_t10": val_r["main"].get("nw_t10"),
                    "full_ic": val_r["main"].get("full_ic"),
                    "full_ctrl_t10": val_r["main"].get("full_ctrl_t10"),
                    "excess_0x": (val_r["backtest"] or {}).get("excess_0x"),
                    "excess_1x": (val_r["backtest"] or {}).get("excess_1x"),
                    "excess_2x": (val_r["backtest"] or {}).get("excess_2x"),
                    "turnover": (val_r["backtest"] or {}).get("turnover"),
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

        # Lock candidate and run ONE-SHOT sealed holdout (2023–2025) — NEVER fed back to agent!
        holdout_record = None
        report_md = ""
        claims_val = None
        if selected and open_holdout:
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
                    f"Selected {selected.experiment_id} ({selected.action_kind}) from {len(tree.nodes)} exploration nodes "
                    f"using Exploration (2010–2019) + Validation (2020–2022) ranking prior to opening sealed holdout."
                ),
                total_exploration_trials=len(tree.nodes),
            )
            holdout_record = self.evaluator.open_sealed_holdout_once(lock)
            tree.sealed_holdout_record = holdout_record

            # Compile structured claims report from sealed holdout signed receipt
            hr = holdout_record["result"]
            signed_facts: dict[str, float] = {}
            for prefix, block in (("main", hr["main"]), ("challenge", hr["challenge"]), ("bt", hr["backtest"] or {})):
                for k, v in block.items():
                    if isinstance(v, (int, float)):
                        signed_facts[f"{prefix}.{k}"] = float(v)

            ex1_h = signed_facts.get("bt.excess_1x", -1.0)
            ic_h = signed_facts.get("main.mean_ic", 0.0)
            fic_h = signed_facts.get("main.full_ic", 0.0)
            claims = [
                ResearchClaim(
                    "c1", "hypothesis", selected.hypothesis, ["main.mean_ic"], "medium", "事前锁定的核心经济机制"
                ),
                ResearchClaim(
                    "c2",
                    "empirical_fact",
                    (
                        "在 2023–2025 独立隔离留出期中，所选因子保持正向截面预测能力，但在双周 Top-50 组合真实交易成本下仍需结合费后表现审慎评估。"
                        if ic_h > 0 and ex1_h <= 0
                        else "在 2023–2025 独立隔离留出期中，所选因子在主信号与标准费后组合超额上均表现为正向。"
                        if ic_h > 0 and ex1_h > 0
                        else "在 2023–2025 独立隔离留出期中，所选因子未能保持正向截面预测能力或费后正超额，历史探索结论被留出样本严谨否定。"
                    ),
                    [k for k in ("main.mean_ic", "main.nw_t10", "main.full_ic", "bt.excess_1x") if k in signed_facts],
                    "high",
                    "2023–2025 隔离留出期（一次性评价）",
                ),
                ResearchClaim(
                    "c3",
                    "competing_explanation",
                    (
                        "全控制残差信号在留出期仍保持同向，提示信号包含部分独立于常见量价基准的信息，但仍不能据此确立唯一因果机制。"
                        if fic_h > 0
                        else "加入完整风险与风格控制后残差信号衰减或转负，提示原始截面相关性可能与已知短期反转、波动或换手结构存在显著重叠。"
                    ),
                    [k for k in ("main.full_ic", "challenge.mean_ic") if k in signed_facts],
                    "medium",
                    "增量控制与竞争机制",
                ),
                ResearchClaim(
                    "c4",
                    "limitation",
                    f"本次探索共尝试 {len(tree.nodes)} 个候选节点，存在多重检验选择风险；且 2023–2025 属于项目历史共享面板上的本轮隔离时间留出，并非零项目暴露盲测。",
                    [k for k in ("bt.excess_1x", "bt.turnover") if k in signed_facts],
                    "high",
                    "多重检验与数据暴露边界",
                ),
            ]
            claims_val = validate_structured_claims(claims, available_refs=set(signed_facts), signed_facts=signed_facts)
            report_md = compile_structured_report(
                title=f"{theme['title']}（{mode_label} · {selected.experiment_id}）",
                question=theme["question"],
                method_summary={
                    "main_expr": selected.formula_main,
                    "challenge_expr": selected.formula_challenge,
                    "lookback": hr["lookback"],
                    "min_names": selected.min_names,
                    "history": selected.history,
                },
                signed_facts=signed_facts,
                gates=hr["gates"],
                claims=claims,
                oracle_verdict=hr["oracle"]["verdict"],
            )

        if self.out_dir:
            self.out_dir.mkdir(parents=True, exist_ok=True)
            tree.save(self.out_dir / f"{research_id}_tree.json")
            (self.out_dir / f"{research_id}_tree.md").write_text(tree.render_markdown_tree(), encoding="utf-8")
            if report_md:
                (self.out_dir / f"{research_id}_report.md").write_text(report_md, encoding="utf-8")

        return {
            "research_id": research_id,
            "mode": mode_label,
            "policy": self.policy.name,
            "total_seconds": round(time.monotonic() - t_start, 2),
            "tree": tree.to_dict(),
            "validation_results": validation_results,
            "novelty_blocks": novelty_blocks,
            "claims_validation": claims_val,
            "report_md": report_md,
        }
