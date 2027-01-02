"""Track G: Dual-Memory Architecture (Financial Research Memory + Harness Evolution Memory) with Frozen Snapshots.

Separates:
1. `financial_memory.json`: Financial hypotheses, verified factor conclusions, statistical
   evidence, failed strategies, applicability boundaries, and verified quant knowledge.
2. `harness_memory.json`: Agent capability defects, failure traces, root-cause attributions,
   autonomous patches, behavioral test results, admission/rejection outcomes, and verified
   engineering/RSI lessons.

Supports **frozen read-only snapshots** during controlled experiments (Track D1) so arms
running in the same paired experiment see the EXACT same knowledge snapshot and NEVER
cross-contaminate each other!
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from quantevo.p04 import ROOT
from quantevo.p05b.knowledge import SEED_KNOWLEDGE_ITEMS

from . import OUT


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class DualMemoryStore:
    """Separates Financial Research Memory & Harness Evolution Memory with snapshot freezing."""

    def __init__(self, root_dir: Path | None = None, *, read_only: bool = False):
        self.root_dir = Path(root_dir) if root_dir else (OUT / "memory")
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.read_only = read_only
        self.fin_path = self.root_dir / "financial_memory.json"
        self.har_path = self.root_dir / "harness_memory.json"
        self.query_log_path = self.root_dir / "kb_query_log.jsonl"
        if not self.fin_path.is_file() and not read_only:
            self._seed_initial()

    def _seed_initial(self) -> None:
        fin_items = []
        har_items = []
        # Import verified P05-B KB assets if present, plus core seeds
        p05b_kb = ROOT / "experiments" / "p05b" / "knowledge" / "research_assets.json"
        src_items = json.loads(p05b_kb.read_text(encoding="utf-8")) if p05b_kb.is_file() else list(SEED_KNOWLEDGE_ITEMS)
        for it in src_items:
            cat = it.get("category")
            if cat == "harness_experience":
                har_items.append(it)
            else:
                fin_items.append(it)
        # Add P05-B verified low-turnover + momentum suppression discovery & turnover falsification
        fin_items.append(
            {
                "asset_id": "fk-p05b-lowturn-mom-suppression",
                "category": "financial_knowledge",
                "epistemic_status": "verified_historical_finding",
                "title": "Low Turnover + Skip-Momentum Mutual Complementarity via Suppression Confounding (2010-2025)",
                "research_question": "Does skip-momentum add incremental value to low_turn60?",
                "data_scope": "2010-2025 CSI500 (3,880 days) + 2017-2025 TS-CSNet V2 Top50 biweekly",
                "key_results": {
                    "standalone_low_turn60_ic": 0.04237,
                    "standalone_low_turn60_excess": 0.0224,
                    "standalone_skip_mom_ic": 0.00543,
                    "standalone_skip_mom_orthog_resid_t": 4.08,
                    "ew_50_50_smooth20_excess": 0.0655,
                    "ew_50_50_smooth20_ir": 0.559,
                    "ew_50_50_smooth20_2x_excess": 0.0546,
                },
                "falsification_evidence": "Pure low turnover suffers low Beta (0.675) and weak Top50 excess (+2.24%) despite high full-section IC; short-horizon reversal/cooling legs (>6.4x turnover) fail 2x fees.",
                "limitations": "Historical exposed CSI500 panel; not live trading proof.",
                "tags": ["low_turnover", "momentum", "strategy", "suppression", "turnover", "complementarity"],
                "created_at": _utc(),
                "updated_at": _utc(),
            }
        )
        har_items.append(
            {
                "asset_id": "he-p05b-r1a-r1b-bloat-vs-surgical",
                "category": "harness_experience",
                "epistemic_status": "verified_controlled_rsi_lesson",
                "title": "Prompt Bloat (20.6 KB, 5 files) Severely Regresses (-0.1714, z=-1.92); Surgical Runtime Fixes Avoid Cost Bloat",
                "research_question": "Do long checklists + unused /checks/ scripts help Research Agents?",
                "key_results": {
                    "r1a_delta": -0.1714,
                    "r1a_z": -1.92,
                    "r1a_cost_ratio": 1.506,
                    "r1b_delta": 0.01,
                    "r1b_cost_ratio": 1.1863,
                    "r1b_bug": "throw inside auditBash try/catch was swallowed; behavioral test required before rollout",
                },
                "falsification_evidence": "Agent ignored /checks/ scripts (0/5 calls) while bloated instructions caused 33/24 call exhaustion and 720s timeouts.",
                "limitations": "5-pair P05-B sample had high variance; P05-C requires behavioral test gate + 10-pair controlled screen.",
                "tags": ["harness", "bloat", "surgical", "behavioral_test", "rsi", "extension"],
                "created_at": _utc(),
                "updated_at": _utc(),
            }
        )
        self.fin_path.write_text(json.dumps(fin_items, indent=2, ensure_ascii=False), encoding="utf-8")
        self.har_path.write_text(json.dumps(har_items, indent=2, ensure_ascii=False), encoding="utf-8")

    def freeze_snapshot(self, dest_dir: Path) -> "DualMemoryStore":
        """Create an immutable frozen copy of both memories for controlled experiments (zero cross-arm leakage)."""
        dest_dir = Path(dest_dir)
        if dest_dir.exists():
            shutil.rmtree(dest_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.fin_path, dest_dir / "financial_memory.json")
        shutil.copy2(self.har_path, dest_dir / "harness_memory.json")
        return DualMemoryStore(dest_dir, read_only=True)

    def load_financial(self) -> list[dict[str, Any]]:
        return json.loads(self.fin_path.read_text(encoding="utf-8")) if self.fin_path.is_file() else []

    def load_harness(self) -> list[dict[str, Any]]:
        return json.loads(self.har_path.read_text(encoding="utf-8")) if self.har_path.is_file() else []

    def upsert(self, item: dict[str, Any]) -> dict[str, Any]:
        if self.read_only:
            raise PermissionError("Cannot write to frozen memory snapshot")
        target_p = self.har_path if item.get("category") == "harness_experience" else self.fin_path
        items = json.loads(target_p.read_text(encoding="utf-8")) if target_p.is_file() else []
        now = _utc()
        entry = {**item, "updated_at": now}
        for i, old in enumerate(items):
            if old.get("asset_id") == entry["asset_id"]:
                entry.setdefault("created_at", old.get("created_at", now))
                items[i] = entry
                break
        else:
            entry.setdefault("created_at", now)
            items.append(entry)
        target_p.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
        return entry

    def search(
        self,
        query: str,
        *,
        category: str | None = None,
        top_k: int = 5,
        run_id: str | None = None,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        """Compatible with TrustedResearchServiceB's `kb.search(...)` interface."""
        q_raw = query or ""
        zh_map = {
            "低换手": "low_turnover", "换手": "turnover", "动量": "momentum", "流动性": "liquidity",
            "增量": "incremental", "价值": "value", "质量": "quality", "反转": "reversal",
            "策略": "strategy", "指数增强": "strategy", "衰减": "decay", "证伪": "falsification",
        }
        expanded = q_raw + " " + " ".join(en for zh, en in zh_map.items() if zh in q_raw)
        tokens = list(dict.fromkeys([t.lower() for t in re.findall(r"[a-zA-Z0-9_]+", expanded) if len(t) >= 2]))

        pool = self.load_harness() if category == "harness_experience" else (
            self.load_financial() if category in ("financial_knowledge", "unconfirmed_observation") else (self.load_financial() + self.load_harness())
        )
        scored = []
        for it in pool:
            blob = json.dumps({k: it.get(k) for k in ("title", "research_question", "tags", "falsification_evidence", "economic_interpretation")}, ensure_ascii=False).lower()
            sc = sum(2 if t in [str(x).lower() for x in (it.get("tags") or [])] else (1 if t in blob else 0) for t in tokens)
            if not tokens or sc > 0:
                scored.append((sc, it))
        scored.sort(key=lambda x: (-x[0], x[1].get("asset_id", "")))
        hits = [
            {
                "asset_id": it["asset_id"],
                "category": it.get("category"),
                "epistemic_status": it.get("epistemic_status"),
                "title": it.get("title"),
                "key_results": it.get("key_results"),
                "falsification_evidence": it.get("falsification_evidence"),
                "limitations": it.get("limitations"),
            }
            for _, it in scored[: max(1, min(int(top_k), 6))]
        ]
        with self.query_log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _utc(), "run_id": run_id, "task_id": task_id, "query": q_raw[:200], "hit_ids": [h["asset_id"] for h in hits]}, ensure_ascii=False) + "\n")
        return {"kind": "kb_query_result", "query": q_raw[:200], "total_assets": len(pool), "hits": hits}
