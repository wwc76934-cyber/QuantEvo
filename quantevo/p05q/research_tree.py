"""P05-Q Lightweight Research Tree, Experiment Graph & Separated Research Memory (Section 8).

Features:
1. Full node schema with parent/sibling lineage, formula diffs, verified metrics,
   new information gained, next action, failure reasons, and resource costs.
2. AST-level novelty & anti-parameter-mining guard:
   - Blocks exact duplicate experiments.
   - Blocks pure sign flips (`-x`) without explicit falsification rationale.
   - Blocks repetitive single-window parameter sweeps unless explicitly marked
     `parameter_sensitivity` with stated economic purpose (max 1 per branch).
3. Strictly separated Research Memory (`verified_facts` vs `refuted_hypotheses` vs
   `unverified_speculations`) + checkpoint persistence for interruption recovery.
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from . import canonical_hash
from .grammar import _norm_op


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def formula_exact_signature(expr: str) -> str:
    """Normalized whitespace-insensitive AST dump preserving constants & signs."""
    tree = ast.parse(expr.strip(), mode="eval").body
    return canonical_hash(ast.dump(tree, include_attributes=False))[:16]


def formula_structural_skeleton(expr: str) -> str:
    """AST skeleton stripping outermost unary sign and replacing integer window constants with <W>."""
    tree = ast.parse(expr.strip(), mode="eval").body
    if isinstance(tree, ast.UnaryOp) and isinstance(tree.op, (ast.USub, ast.UAdd)):
        tree = tree.operand

    def _skel(n: ast.AST) -> Any:
        if isinstance(n, ast.Name):
            return ("F", n.id)
        if isinstance(n, ast.Constant):
            if type(n.value) is int:
                return ("W",)
            return ("C", round(float(n.value), 6))
        if isinstance(n, ast.UnaryOp):
            return ("U", type(n.op).__name__, _skel(n.operand))
        if isinstance(n, ast.BinOp):
            return ("B", type(n.op).__name__, _skel(n.left), _skel(n.right))
        if isinstance(n, ast.Compare):
            return ("CMP", type(n.ops[0]).__name__, _skel(n.left), _skel(n.comparators[0]))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            op = _norm_op(n.func.id)
            return ("OP", op, [_skel(a) for a in n.args])
        return (type(n).__name__,)

    return canonical_hash(_skel(tree))[:16]


@dataclass
class ExperimentNode:
    research_id: str
    experiment_id: str
    parent_id: str | None
    round_index: int
    goal: str
    hypothesis: str
    method: str
    formula_main: str
    formula_challenge: str
    history: str
    min_names: int
    diff_from_parent: str
    action_kind: str  # initial | mechanism_pivot | control_residual | regime_condition | cost_mitigation | interaction_test | parameter_sensitivity | stop
    data_snapshot: str
    sample_split: str
    main_result: dict[str, Any] = field(default_factory=dict)
    challenge_result: dict[str, Any] = field(default_factory=dict)
    backtest_result: dict[str, Any] = field(default_factory=dict)
    oracle_status: str = "UNKNOWN"
    failure_reason: str | None = None
    new_information: str = ""
    next_action: str = ""
    evidence_trigger: str = ""  # Exact previous-node observation that motivated this experiment
    calls: int = 0
    cost_cny: float = 0.0
    seconds: float = 0.0
    status: str = "active"  # active | pruned | stopped | selected | failed
    exact_sig: str = ""
    skeleton_sig: str = ""
    created_utc: str = field(default_factory=_utc)


class ResearchTree:
    """Directed acyclic experiment tree with novelty checks, memory separation, and JSON checkpointing."""

    def __init__(self, *, research_id: str, goal: str, mode: str = "multi_round"):
        self.research_id = research_id
        self.goal = goal
        self.mode = mode
        self.created_utc = _utc()
        self.nodes: list[ExperimentNode] = []
        self.memory: dict[str, list[dict[str, Any]]] = {
            "verified_facts": [],
            "refuted_hypotheses": [],
            "unverified_speculations": [],
        }
        self.stop_reason: str | None = None
        self.selected_experiment_id: str | None = None
        self.sealed_holdout_record: dict[str, Any] | None = None

    def get_node(self, experiment_id: str) -> ExperimentNode | None:
        return next((n for n in self.nodes if n.experiment_id == experiment_id), None)

    def children_of(self, parent_id: str | None) -> list[ExperimentNode]:
        return [n for n in self.nodes if n.parent_id == parent_id]

    def siblings_of(self, experiment_id: str) -> list[ExperimentNode]:
        node = self.get_node(experiment_id)
        if not node:
            return []
        return [n for n in self.nodes if n.parent_id == node.parent_id and n.experiment_id != experiment_id]

    def check_novelty(
        self,
        *,
        formula_main: str,
        action_kind: str,
        parent_id: str | None = None,
        rationale: str = "",
    ) -> dict[str, Any]:
        """Prevent duplicate runs, blind sign-flipping, and disguised window grid search."""
        ex_sig = formula_exact_signature(formula_main)
        sk_sig = formula_structural_skeleton(formula_main)

        for prev in self.nodes:
            if prev.exact_sig == ex_sig:
                return {
                    "allowed": False,
                    "reason": f"DUPLICATE_EXPERIMENT: exact same formula already tested in {prev.experiment_id}.",
                    "matched_experiment_id": prev.experiment_id,
                    "exact_sig": ex_sig,
                    "skeleton_sig": sk_sig,
                }

        same_skeleton = [prev for prev in self.nodes if prev.skeleton_sig == sk_sig]
        if same_skeleton:
            # Check if pure sign flip of a prior node
            stripped_new = formula_main.strip()
            for prev in same_skeleton:
                stripped_old = prev.formula_main.strip()
                if stripped_new == f"-({stripped_old})" or stripped_new == f"-{stripped_old}" or stripped_old == f"-{stripped_new}":
                    return {
                        "allowed": False,
                        "reason": (
                            f"PURE_SIGN_FLIP_BLOCKED: negating {prev.experiment_id} without changing economic design "
                            "is trivial sign mining, not new research."
                        ),
                        "matched_experiment_id": prev.experiment_id,
                        "exact_sig": ex_sig,
                        "skeleton_sig": sk_sig,
                    }

            # Same AST skeleton with only window tweaks -> allowed at most once when explicitly declared parameter_sensitivity!
            if action_kind != "parameter_sensitivity" or len(rationale.strip()) < 10:
                return {
                    "allowed": False,
                    "reason": (
                        f"TRIVIAL_WINDOW_SEARCH_BLOCKED: matches structural skeleton of {same_skeleton[0].experiment_id}. "
                        "Either propose a substantively distinct economic mechanism or explicitly declare "
                        "action_kind='parameter_sensitivity' with stated research rationale (max 1 per branch)."
                    ),
                    "matched_experiment_id": same_skeleton[0].experiment_id,
                    "exact_sig": ex_sig,
                    "skeleton_sig": sk_sig,
                }
            prior_sens = [n for n in same_skeleton if n.action_kind == "parameter_sensitivity"]
            if len(prior_sens) >= 1:
                return {
                    "allowed": False,
                    "reason": "SENSITIVITY_CAP_EXCEEDED: at most one parameter sensitivity check allowed per structural family.",
                    "matched_experiment_id": prior_sens[0].experiment_id,
                    "exact_sig": ex_sig,
                    "skeleton_sig": sk_sig,
                }

        return {
            "allowed": True,
            "is_structurally_novel": len(same_skeleton) == 0,
            "exact_sig": ex_sig,
            "skeleton_sig": sk_sig,
        }

    def add_node(self, node: ExperimentNode) -> ExperimentNode:
        if not node.exact_sig and node.formula_main:
            node.exact_sig = formula_exact_signature(node.formula_main)
        if not node.skeleton_sig and node.formula_main:
            node.skeleton_sig = formula_structural_skeleton(node.formula_main)
        self.nodes.append(node)

        # Record strictly verified facts separately from hypotheses
        if node.main_result.get("status") == "ok":
            fact = {
                "experiment_id": node.experiment_id,
                "split": node.sample_split,
                "mean_ic": node.main_result.get("mean_ic"),
                "nw_t10": node.main_result.get("nw_t10"),
                "full_ic": node.main_result.get("full_ic"),
                "full_ctrl_t10": node.main_result.get("full_ctrl_t10"),
                "excess_0x": (node.backtest_result or {}).get("excess_0x"),
                "excess_1x": (node.backtest_result or {}).get("excess_1x"),
                "turnover": (node.backtest_result or {}).get("turnover"),
                "oracle_status": node.oracle_status,
            }
            self.memory["verified_facts"].append(fact)

            # Record refuted hypotheses cleanly
            ic = node.main_result.get("mean_ic")
            full_t = node.main_result.get("full_ctrl_t10")
            ex1 = (node.backtest_result or {}).get("excess_1x")
            if (ic is not None and ic < 0.01) or (full_t is not None and full_t < 2.0) or (ex1 is not None and ex1 <= 0):
                self.memory["refuted_hypotheses"].append({
                    "experiment_id": node.experiment_id,
                    "hypothesis": node.hypothesis,
                    "why_refuted": node.new_information or "Did not clear exploration signal/incremental/cost thresholds.",
                })
        return node

    def prune_branch(self, experiment_id: str, reason: str) -> None:
        node = self.get_node(experiment_id)
        if node:
            node.status = "pruned"
            node.failure_reason = reason

    def compare_nodes(self, ids: list[str] | None = None) -> list[dict[str, Any]]:
        subset = [self.get_node(i) for i in ids] if ids else list(self.nodes)
        rows = []
        for n in subset:
            if not n:
                continue
            rows.append({
                "experiment_id": n.experiment_id,
                "parent_id": n.parent_id,
                "round": n.round_index,
                "action_kind": n.action_kind,
                "status": n.status,
                "oracle_status": n.oracle_status,
                "mean_ic": n.main_result.get("mean_ic"),
                "nw_t10": n.main_result.get("nw_t10"),
                "partial_ic": n.main_result.get("partial_ic"),
                "full_ic": n.main_result.get("full_ic"),
                "full_ctrl_t10": n.main_result.get("full_ctrl_t10"),
                "excess_0x": (n.backtest_result or {}).get("excess_0x"),
                "excess_1x": (n.backtest_result or {}).get("excess_1x"),
                "excess_2x": (n.backtest_result or {}).get("excess_2x"),
                "turnover": (n.backtest_result or {}).get("turnover"),
                "new_information": n.new_information,
            })
        return rows

    def to_dict(self) -> dict[str, Any]:
        return {
            "research_id": self.research_id,
            "goal": self.goal,
            "mode": self.mode,
            "created_utc": self.created_utc,
            "selected_experiment_id": self.selected_experiment_id,
            "stop_reason": self.stop_reason,
            "node_count": len(self.nodes),
            "nodes": [asdict(n) for n in self.nodes],
            "memory": self.memory,
            "sealed_holdout_record": self.sealed_holdout_record,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "ResearchTree":
        data = json.loads(path.read_text(encoding="utf-8"))
        tree = cls(research_id=data["research_id"], goal=data["goal"], mode=data.get("mode", "multi_round"))
        tree.created_utc = data.get("created_utc", _utc())
        tree.selected_experiment_id = data.get("selected_experiment_id")
        tree.stop_reason = data.get("stop_reason")
        tree.memory = data.get("memory") or tree.memory
        tree.sealed_holdout_record = data.get("sealed_holdout_record")
        tree.nodes = [ExperimentNode(**nd) for nd in data.get("nodes", [])]
        return tree

    def render_markdown_tree(self) -> str:
        lines = [
            f"### Research Tree: `{self.research_id}` ({self.mode})",
            f"- **研究目标**：{self.goal}",
            f"- **总实验节点**：{len(self.nodes)} · **最终选中**：`{self.selected_experiment_id or '无（审慎停止/全拒绝）'}`",
            f"- **停止原因**：{self.stop_reason or '达到轮次上限'}",
            "",
        ]
        for n in self.nodes:
            indent = "  " * (0 if n.parent_id is None else 1)
            ic = n.main_result.get("mean_ic")
            nw = n.main_result.get("nw_t10")
            fic = n.main_result.get("full_ic")
            ft = n.main_result.get("full_ctrl_t10")
            ex0 = (n.backtest_result or {}).get("excess_0x")
            ex1 = (n.backtest_result or {}).get("excess_1x")
            turn = (n.backtest_result or {}).get("turnover")
            ic_s = f"{ic:.5f} (t={nw:.2f})" if ic is not None and nw is not None else "N/A"
            fic_s = f"{fic:.5f} (t={ft:.2f})" if fic is not None and ft is not None else "N/A"
            bt_s = (
                f"0x={ex0 * 100:+.2f}%, 1x={ex1 * 100:+.2f}%, turn={turn:.1f}x"
                if ex0 is not None and ex1 is not None and turn is not None
                else "N/A"
            )
            lines.append(
                f"{indent}- **`{n.experiment_id}`** (parent=`{n.parent_id or 'root'}`, action=`{n.action_kind}`, status=`{n.status}`, oracle=`{n.oracle_status}`)"
            )
            lines.append(f"{indent}  - 假设：{n.hypothesis}")
            lines.append(f"{indent}  - 相对父节点差异：{n.diff_from_parent}")
            lines.append(f"{indent}  - 触发证据：{n.evidence_trigger or '初始研究假设'}")
            lines.append(f"{indent}  - 主公式：`{n.formula_main}`")
            lines.append(f"{indent}  - 反证公式：`{n.formula_challenge}`")
            lines.append(f"{indent}  - 探索集结果 (`{n.sample_split}`): RankIC={ic_s} · 全控制残差={fic_s} · 回测={bt_s}")
            lines.append(f"{indent}  - 新增信息：{n.new_information}")
            if n.next_action:
                lines.append(f"{indent}  - 下一步决策：{n.next_action}")
        return "\n".join(lines) + "\n"
