"""Track E: Persistent Quantitative Research Knowledge Base & Asset Registry (`quantevo.p05b.knowledge`).

Maintains structured, searchable registries separating:
1. `financial_knowledge`: verified empirical factor/strategy findings & falsifications
2. `harness_experience`: verified RSI harness changes, failures, and admission outcomes
3. `model_behavior`: model-specific strengths/failure modes observed in live runs
4. `unconfirmed_observation`: exploratory / single-sample findings NOT yet confirmed

Directly queried by live Pi Research Agents via `/tools/kb_query.py` -> sidecar `/kb_query`
so agents can reuse prior verified factors, avoid rediscovering refuted hypotheses, and
explicitly challenge historical claims.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import OUT


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


SEED_KNOWLEDGE_ITEMS: list[dict[str, Any]] = [
    {
        "asset_id": "fk-p05a-liquidity-instability-decay",
        "category": "financial_knowledge",
        "epistemic_status": "verified_historical_falsification",
        "title": "16-Year Liquidity Instability Factor Decays Post-2021 and Fails After Fees",
        "research_question": "Does liquidity instability (10d log-amount std + 20d amount CV) provide tradable incremental alpha over 2010-2025 CSI500?",
        "hypothesis": "Higher short-term trading liquidity instability predicts lower 5-day forward returns.",
        "data_scope": "2009-2025 CSI500 (3,880 days, common sample 1,759,226 pairs; exposed historical panel)",
        "key_results": {
            "raw_combo_rank_ic": -0.04192,
            "controlled_vol_ret5_size_ind_ic": -0.01396,
            "subperiod_controlled_ic": {"2010-2016": -0.02122, "2017-2021": -0.01284, "2022-2025": -0.00256},
            "late_2022_2025_nw_t": -0.69,
            "ts_csnet_v2_biweekly_top50_ann_excess_1x_fee": -0.0881,
            "ann_oneway_turnover": 17.11,
        },
        "falsification_evidence": "Incremental IC decayed monotonically to -0.00256 (t=-0.69) in 2022-2025; 17.11x turnover causes -4.18% (0x fee) and -8.81% (1x fee) net excess return.",
        "economic_interpretation": "Short-horizon liquidity shocks reflect transient microstructure volatility heavily confounded with vol10 and ret5, with prohibitive rebalancing drag.",
        "limitations": "Historical CSI500 panel only; not an out-of-sample blind test; no intraday execution simulation.",
        "next_directions": ["Test longer-horizon turnover stability (40-60d) instead of 10-20d amount spikes."],
        "tags": ["liquidity", "instability", "turnover", "decay", "falsification", "vol10", "ret5"],
        "source": "P04-d + P05-A Verified.md",
    },
    {
        "asset_id": "fk-p05a-lowturn-vs-momentum-decomp",
        "category": "financial_knowledge",
        "epistemic_status": "preliminary_historical_observation",
        "title": "Low Turnover vs Turnover-Modulated 230d-Skip-20d Momentum Decomposition (b25ee50d)",
        "research_question": "Does low turnover independently explain the b25ee50d composite (+6.52% excess), or does momentum add incremental information?",
        "hypothesis": "Low 60-day turnover multiplied by long-horizon skip momentum yields stable excess returns.",
        "data_scope": "2009-2025 CSI500 (3,875 days, 1,766,390 common pairs; 2017-2025 TS-CSNet V2 backtest)",
        "key_results": {
            "standalone_skip_momentum_ic": 0.00490,
            "standalone_skip_momentum_nw_t": 0.81,
            "standalone_low_turn60_ic": 0.04068,
            "standalone_low_turn60_nw_t": 7.31,
            "standalone_low_turn60_smoothed20_ic": 0.03482,
            "composite_b25ee50d_ic": 0.02711,
            "composite_size_ind_beta_resid_ic": 0.02709,
            "composite_size_ind_beta_resid_nw_t": 9.04,
            "composite_corr_log_mv": 0.4594,
            "composite_ind_r2": 0.1841,
            "composite_corr_beta": -0.1917,
            "composite_backtest_ann_excess": 0.06521,
            "composite_backtest_ir": 0.564,
            "composite_backtest_turnover": 3.64,
            "composite_expost_beta": 0.744,
            "lockup_events": {"affected_rebalances": 189, "distinct_stocks": 3, "repeat_lock_counts": 479, "peak_locked_weight": 0.0433},
        },
        "falsification_evidence": "Standalone low_turn60 IC (0.04068) exceeds the composite (0.02711) while standalone skip-momentum is insignificant (0.00490, t=0.81); composite carries 0.459 size correlation and 0.744 ex-post Beta.",
        "economic_interpretation": "Open research question: momentum may dilute low-turnover IC or could still help risk/drawdown/turnover diversification — requires head-to-head controlled & backtest comparison on the exact same sample.",
        "limitations": "Historical exposed panel; 3 locked stocks lack real delisting recovery prices; unverified incremental value of momentum over low_turn60.",
        "next_directions": [
            "Compare standalone low_turn60, smoothed low_turn60, size/industry/Beta-neutralized low_turn60, and momentum-blended/residualized variants on both IC and TS-CSNet V2 backtest.",
            "Evaluate delisting/lockup recovery sensitivity (0%-80% recovery).",
        ],
        "tags": ["low_turnover", "momentum", "b25ee50d", "strategy", "size", "beta", "lockup", "incremental"],
        "source": "P04-d b25ee50d + P05-A Verified.md",
    },
    {
        "asset_id": "fk-p04d-simple-vs-ridge-baseline",
        "category": "financial_knowledge",
        "epistemic_status": "verified_historical_observation",
        "title": "Simple Low-Turnover Equal-Weight Benchmarks Beat 3-Year Purged Rolling Ridge",
        "research_question": "Does rolling multivariate Ridge regression outperform simple equal-weight low-turnover signals net of A-share fees?",
        "hypothesis": "Adaptive rolling linear combinations beat static equal weights.",
        "data_scope": "2017-2025 CSI500 biweekly Top50 TS-CSNet V2 backtest",
        "key_results": {
            "LowTurn20_ann_excess": 0.0284,
            "LowTurn20_turnover": 4.68,
            "EW_4F_ann_excess": 0.0162,
            "EW_4F_turnover": 3.41,
            "RollingRidge_3y_purged_ann_excess": -0.0103,
            "RollingRidge_turnover": 9.14,
        },
        "falsification_evidence": "Rolling Ridge more than doubled turnover (9.14x vs 3.41x) and turned net excess return negative (-1.03%).",
        "economic_interpretation": "Time-varying regression weights chase noisy factor IC fluctuations and incur severe turnover drag in biweekly A-share rebalancing.",
        "limitations": "Single Ridge regularization grid; historical CSI500 panel.",
        "next_directions": ["Prefer turnover-aware smoothing or low-turnover shrinkage over unconstrained rolling regression."],
        "tags": ["ridge", "multifactor", "turnover", "baseline", "strategy", "equal_weight"],
        "source": "P04-d multifactor_strategy_study.json",
    },
    {
        "asset_id": "fk-p04d-pit-quality-standalone",
        "category": "unconfirmed_observation",
        "epistemic_status": "exploratory_negative_observation",
        "title": "Standalone PIT Quarterly Quality Showed Weak 5-Day RankIC in 2014-2025 CSI500",
        "research_question": "Does standalone PIT quarterly quality (ROE/gross_margin/np_yoy/cfo) predict 5-day CSI500 returns?",
        "hypothesis": "Higher PIT fundamental quality predicts higher 5-day forward returns.",
        "data_scope": "2014-2025 CSI500 PIT quarterly financials (pub_date aligned)",
        "key_results": {"exploratory_nw_t": 1.01},
        "falsification_evidence": "Single exploratory run found t~1.01 at 5-day horizon; conditional value/quality interaction with volatility/turnover remains under-explored.",
        "economic_interpretation": "Slow-moving accounting fundamentals may have low 5-day RankIC standalone yet still help medium-horizon risk/drawdown control or regime conditioning.",
        "limitations": "2009-2013 PIT quarterly financials not yet collected; single exploratory trajectory.",
        "next_directions": ["Test EP/BP value and PIT quality conditioned on volatility/turnover regimes and longer smoothing."],
        "tags": ["value", "quality", "roe", "pe_ttm", "pb_mrq", "pit", "fundamentals", "regime"],
        "source": "P04-d b25ee50d intermediate trial",
    },
    {
        "asset_id": "he-p04d-deterministic-bookkeeping",
        "category": "harness_experience",
        "epistemic_status": "verified_engineering_finding",
        "title": "Move Objective Bookkeeping (Trial Count, Budget, Causality Checks) Out of LLM Into Runtime",
        "research_question": "Should LLMs manually track evaluation counts or rely on deterministic runtime sync?",
        "hypothesis": "Deterministic runtime bookkeeping eliminates avoidable compliance failures and frees LLM budget for real quant intelligence.",
        "data_scope": "P04-d E2 4-arm experiment (Arm D vs H0/be959e32/Arm C)",
        "key_results": {"arm_d_trial_discrepancy": "0/4", "arm_d_budget_limit_failures": "0/4", "arm_c_l1": "12/12", "arm_c_l2_cost_ratio": 1.8473},
        "falsification_evidence": "ARM_C passed 9/9 Level 1 gates but failed Level 2 conservative cost gate (1.847x > 1.25x) due to 1 transient uncertain ticket; ARM_D avoided extra check calls altogether.",
        "economic_interpretation": "Objective facts belong in deterministic harness infrastructure; RSI should target deeper research-quality bottlenecks (incremental testing, falsification, turnover attribution).",
        "limitations": "Small E2 sample size (n=4 per arm at 14 calls).",
        "next_directions": ["Build P05-B development reference harness R0 with runtime bookkeeping, then let RSI target real research-quality failures."],
        "tags": ["harness", "bookkeeping", "rsi", "arm_c", "arm_d", "budget"],
        "source": "P04-d E1/E2/E3 + P05-A level2.json",
    },
]


class ResearchKnowledgeBase:
    """File-backed searchable Knowledge Base for live Pi Agents and RSI Evolution."""

    def __init__(self, root_dir: Path | None = None):
        self.root_dir = Path(root_dir) if root_dir else (OUT / "knowledge")
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.kb_path = self.root_dir / "research_assets.json"
        self.query_log_path = self.root_dir / "kb_query_log.jsonl"
        if not self.kb_path.is_file():
            self._save_items(
                [
                    {**item, "created_at": _utc(), "updated_at": _utc()}
                    for item in SEED_KNOWLEDGE_ITEMS
                ]
            )

    def load_items(self) -> list[dict[str, Any]]:
        if not self.kb_path.is_file():
            return []
        return json.loads(self.kb_path.read_text(encoding="utf-8"))

    def _save_items(self, items: list[dict[str, Any]]) -> None:
        self.kb_path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    def upsert(self, item: dict[str, Any]) -> dict[str, Any]:
        required = ("asset_id", "category", "epistemic_status", "title", "research_question")
        for k in required:
            if not item.get(k):
                raise ValueError(f"KB asset missing required field: {k}")
        if item["category"] not in (
            "financial_knowledge",
            "harness_experience",
            "model_behavior",
            "unconfirmed_observation",
        ):
            raise ValueError(f"Invalid KB category: {item['category']}")
        items = self.load_items()
        now = _utc()
        entry = {**item, "updated_at": now}
        replaced = False
        for i, old in enumerate(items):
            if old.get("asset_id") == entry["asset_id"]:
                entry.setdefault("created_at", old.get("created_at", now))
                items[i] = entry
                replaced = True
                break
        if not replaced:
            entry.setdefault("created_at", now)
            items.append(entry)
        self._save_items(items)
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
        q_raw = query or ""
        zh_alias_map = {
            "低换手": "low_turnover",
            "换手": "turnover",
            "动量": "momentum",
            "流动性": "liquidity",
            "不稳定": "instability",
            "增量": "incremental",
            "价值": "value",
            "质量": "quality",
            "反转": "reversal",
            "策略": "strategy",
            "指数增强": "strategy",
            "回测": "strategy",
            "锁仓": "lockup",
            "衰减": "decay",
            "反证": "falsification",
            "证伪": "falsification",
            "多因子": "multifactor",
            "市值": "size",
            "行业": "industry",
        }
        expanded = q_raw
        for zh, en in zh_alias_map.items():
            if zh in q_raw:
                expanded += f" {en}"
        tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9_]+", expanded) if len(t) >= 2]
        # Add Chinese 2-char bigrams for native Chinese title/content matching
        for chunk in re.findall(r"[\u4e00-\u9fff]{2,}", q_raw):
            for i in range(len(chunk) - 1):
                tokens.append(chunk[i : i + 2])
        tokens = list(dict.fromkeys(tokens))
        items = self.load_items()
        scored: list[tuple[int, dict[str, Any]]] = []
        for it in items:
            if category and it.get("category") != category:
                continue
            blob = json.dumps(
                {
                    "title": it.get("title"),
                    "research_question": it.get("research_question"),
                    "hypothesis": it.get("hypothesis"),
                    "tags": it.get("tags"),
                    "economic_interpretation": it.get("economic_interpretation"),
                    "falsification_evidence": it.get("falsification_evidence"),
                },
                ensure_ascii=False,
            ).lower()
            score = sum(2 if t in [str(x).lower() for x in (it.get("tags") or [])] else (1 if t in blob else 0) for t in tokens)
            if not tokens or score > 0:
                scored.append((score, it))
        scored.sort(key=lambda x: (-x[0], x[1].get("asset_id", "")))
        hits = []
        for sc, it in scored[: max(1, min(int(top_k), 8))]:
            hits.append(
                {
                    "asset_id": it["asset_id"],
                    "category": it["category"],
                    "epistemic_status": it["epistemic_status"],
                    "match_score": sc,
                    "title": it["title"],
                    "data_scope": it.get("data_scope"),
                    "key_results": it.get("key_results"),
                    "falsification_evidence": it.get("falsification_evidence"),
                    "limitations": it.get("limitations"),
                    "next_directions": it.get("next_directions"),
                }
            )
        log_row = {
            "ts": _utc(),
            "run_id": run_id,
            "task_id": task_id,
            "query": query[:200],
            "category": category,
            "hit_ids": [h["asset_id"] for h in hits],
        }
        with self.query_log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(log_row, ensure_ascii=False) + "\n")
        return {
            "kind": "kb_query_result",
            "query": query[:200],
            "total_assets": len(items),
            "hits": hits,
            "note": "Distinguish verified_historical_falsification from preliminary/unconfirmed observations; always re-verify on the exact common sample.",
        }
