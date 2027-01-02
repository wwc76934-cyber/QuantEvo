"""Unified QuantEvo V1.0 Autonomous Quantitative Research Runtime (`quantevo/v1/runtime.py`).

Implements the frozen stable `Y0-V1` research baseline:
  - Mode 1 (Offline Demo): ZERO API key, ZERO private data. Runs real dual-engine Oracle
    verification, synthetic market panel factor evaluation & standalone 0x/1x/2x backtest,
    historical sanitized case replay, and V1.0 credibility verification.
  - Mode 2 (Live Research): Real `DeepSeek-V4.1-Flash` LLM-driven multi-round autonomous
    research (Hypothesis Verification & Open-Ended Exploration) using frozen `Y0-V1`
    (P05-X A2 + P05-Y unified isolation + V1.0 credibility checks + HTTP 429/402/resume guards).
  - Unverified experimental experience transfer, online memory mutation, and autonomous
    Harness RSI are strictly DISABLED by default (`config.enable_experimental_* = False`).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from typing import Any

import numpy as np
import pandas as pd

from quantevo.p05q.grammar import compile_graph_q, wrap_compiled_pair_as_compute
from quantevo.p05q.holdout import _build_baselines, _evaluate_factor_in_window
from quantevo.p05q.oracle import IndependentOracleEngine, compare_matrices
from quantevo.p05r.strict_types import extract_ast_complexity

from . import BASELINE_ID_V1, EVALUATOR_VERSION_V1, __version__
from .config import (
    QuantEvoConfig,
    generate_synthetic_market_panel,
    load_panel_npz,
    run_standalone_backtest_v1,
)
from .credibility import (
    build_deterministic_facts_v1,
    compile_v1_report,
    decode_review_v1,
    verify_claims_v1,
)


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (s[:28] or "research") + "-" + hashlib.sha256(f"{text}:{time.time_ns()}".encode()).hexdigest()[:6]


def _compute_dual_engine_pair(
    panel: dict[str, pd.DataFrame],
    main_expr: str,
    challenge_expr: str,
) -> dict[str, Any]:
    """Execute BOTH Engine 1 (compiled graph) and Engine 2 (independent AST Oracle) + prefix causality!"""
    source, meta = compile_graph_q(main_expr, challenge_expr, ordered=True)
    ns_m: dict[str, Any] = {"__name__": "qe_v1_main"}
    ns_c: dict[str, Any] = {"__name__": "qe_v1_chal"}
    exec(
        compile(
            wrap_compiled_pair_as_compute(source, role="main", history="current", lookback=meta["lookback"], min_names=40),
            "<quantevo_v1_main>",
            "exec",
        ),
        ns_m,
    )
    exec(
        compile(
            wrap_compiled_pair_as_compute(source, role="challenge", history="current", lookback=meta["lookback"], min_names=40),
            "<quantevo_v1_chal>",
            "exec",
        ),
        ns_c,
    )

    m_e1 = ns_m["compute"](panel)
    c_e1 = ns_c["compute"](panel)
    oracle_eng = IndependentOracleEngine(panel)
    m_e2, c_e2, _o_meta = oracle_eng.evaluate_pair(
        main_expr=main_expr, challenge_expr=challenge_expr, history="current", min_names=40
    )

    cmp_m = compare_matrices(m_e1, m_e2, atol=1e-8, rtol=1e-8)
    cmp_c = compare_matrices(c_e1, c_e2, atol=1e-8, rtol=1e-8)

    # Physical prefix causality check: truncate tail 30 trading days & assert past values stay bit-exact!
    cut = max(40, len(panel["hfq_close"]) - 30)
    truncated = {k: v.iloc[:cut].copy() for k, v in panel.items()}
    m_tr = ns_m["compute"](truncated)
    c_tr = ns_c["compute"](truncated)
    dm = (m_e1.iloc[:cut] - m_tr).to_numpy(dtype=np.float64)
    dc = (c_e1.iloc[:cut] - c_tr).to_numpy(dtype=np.float64)
    m_diff = float(np.nanmax(np.abs(dm))) if np.isfinite(dm).any() else 0.0
    c_diff = float(np.nanmax(np.abs(dc))) if np.isfinite(dc).any() else 0.0
    prefix_ok = (m_diff < 1e-10) and (c_diff < 1e-10)

    verified = bool(cmp_m.get("agrees") and cmp_c.get("agrees") and prefix_ok)
    return {
        "main_df": m_e1,
        "challenge_df": c_e1,
        "meta": meta,
        "oracle_verdict": "VERIFIED" if verified else "FORMULA_MISMATCH",
        "main_oracle": cmp_m,
        "challenge_oracle": cmp_c,
        "prefix_causality": {
            "passed": prefix_ok,
            "main_max_abs_diff": round(m_diff, 12),
            "challenge_max_abs_diff": round(c_diff, 12),
            "truncated_days": len(panel["hfq_close"]) - cut,
        },
    }


def _evaluate_pair_on_panel(
    *,
    panel: dict[str, pd.DataFrame],
    panel_digest: str,
    main_expr: str,
    challenge_expr: str,
    eval_start: str,
    eval_end: str,
    top_k: int = 20,
) -> dict[str, Any]:
    dual = _compute_dual_engine_pair(panel, main_expr, challenge_expr)
    base = _build_baselines(panel)
    dates = panel["hfq_close"].index
    mid_ts = dates[len(dates) // 2]
    subs = [
        ("p1", eval_start, str(mid_ts.date())),
        ("p2", str((mid_ts + pd.Timedelta(days=1)).date()), eval_end),
    ]
    m_res = _evaluate_factor_in_window(dual["main_df"], panel, base, eval_start=eval_start, eval_end=eval_end, subperiods=subs)
    c_res = _evaluate_factor_in_window(dual["challenge_df"], panel, base, eval_start=eval_start, eval_end=eval_end, subperiods=subs)
    bt = run_standalone_backtest_v1(dual["main_df"], panel, eval_start=eval_start, eval_end=eval_end, top_k=top_k)

    signed_facts: dict[str, Any] = {}
    for prefix, res in (("main", m_res), ("challenge", c_res)):
        for k in ("mean_ic", "nw_t10", "partial_ic", "partial_t", "full_ic", "full_ctrl_t10", "coverage", "days", "implied_turnover", "daily_rank_autocorr"):
            if k in res and res[k] is not None:
                signed_facts[f"{prefix}.{k}"] = res[k]
        for k, v in res.items():
            if k.startswith("corr_") and v is not None:
                signed_facts[f"{prefix}.{k}"] = v
    for k in ("ann_return", "excess_0x", "excess_1x", "excess_2x", "sharpe", "ir", "beta", "max_drawdown", "turnover"):
        if k in bt and bt[k] is not None:
            signed_facts[f"bt.{k}"] = bt[k]

    supports = bool(
        (m_res.get("mean_ic") or -1) >= 0.01
        and (m_res.get("nw_t10") or -1) >= 2.0
        and (m_res.get("full_ic") or -1) > 0
        and (m_res.get("full_ctrl_t10") or -1) >= 2.0
        and (bt.get("excess_1x") or -1) > 0
    )
    fp = hashlib.sha256(
        json.dumps({"panel": panel_digest, "m": main_expr, "c": challenge_expr, "facts": signed_facts}, sort_keys=True).encode()
    ).hexdigest()[:16]

    return {
        "panel_digest": panel_digest,
        "eval_window": f"{eval_start}..{eval_end}",
        "oracle_verdict": dual["oracle_verdict"],
        "prefix_causality": dual["prefix_causality"],
        "main": m_res,
        "challenge": c_res,
        "backtest": bt,
        "signed_facts": signed_facts,
        "programmatic_verdict": "supports" if supports else "rejects",
        "receipt_fingerprint": fp,
        "ast_complexity": extract_ast_complexity(main_expr),
    }


class QuantEvoRuntime:
    """Unified V1.0 Research Runtime for both Offline Demo (Mode 1) and Live Research (Mode 2)."""

    def __init__(self, config: QuantEvoConfig | None = None):
        self.config = config or QuantEvoConfig.from_env()
        self.runs_dir = self.config.work_dir / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)

    # ---------- Standalone Formula Verification (Zero API Key) ----------

    def verify_formula_pair(
        self,
        *,
        main_expr: str,
        challenge_expr: str,
        use_real_panel: bool = False,
        max_date: str = "2022-12-30",
    ) -> dict[str, Any]:
        """Verify compilation, dual-engine Oracle agreement, prefix causality, and backtest metrics."""
        if use_real_panel and self.config.has_real_panel():
            assert self.config.panel_npz is not None
            panel, digest = load_panel_npz(self.config.panel_npz, max_date=max_date)
            eval_start, eval_end = "2020-01-16", min(max_date, "2022-12-21")
            src_label = f"AUTHORIZED_PANEL ({self.config.panel_npz.name}, <= {max_date})"
            top_k = 50
        else:
            panel, digest = generate_synthetic_market_panel(n_dates=320, n_stocks=72, seed=20260102)
            dates = panel["hfq_close"].index
            eval_start, eval_end = str(dates[45].date()), str(dates[-10].date())
            src_label = "SYNTHETIC_DEMO_PANEL (320d x 72 stocks, non-real simulated data)"
            top_k = 20

        ev = _evaluate_pair_on_panel(
            panel=panel,
            panel_digest=digest,
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            eval_start=eval_start,
            eval_end=eval_end,
            top_k=top_k,
        )
        facts = build_deterministic_facts_v1(
            signed_facts=ev["signed_facts"],
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            executed_nodes_count=1,
            programmatic_verdict=ev["programmatic_verdict"],
            joint_control_executed=False,
        )
        return {
            "version": __version__,
            "evaluator_version": EVALUATOR_VERSION_V1,
            "data_source": src_label,
            "oracle_verdict": ev["oracle_verdict"],
            "prefix_causality": ev["prefix_causality"],
            "receipt_fingerprint": ev["receipt_fingerprint"],
            "programmatic_verdict": ev["programmatic_verdict"],
            "deterministic_signs": facts["deterministic_signs"],
            "deterministic_comparisons": facts["deterministic_comparisons"],
            "formula_semantics": facts["formula_semantics"],
            "key_metrics": {
                k: ev["signed_facts"].get(k)
                for k in ("main.mean_ic", "main.nw_t10", "main.full_ic", "main.full_ctrl_t10", "challenge.mean_ic", "bt.turnover", "bt.excess_0x", "bt.excess_1x", "bt.excess_2x")
            },
        }

    # ---------- Mode 1: Offline End-to-End Synthetic Demo (Zero API Key, Zero Private Data) ----------

    def run_offline_demo(
        self,
        *,
        question: str = "检验20日日内低波动效应与未来收益关系，并以同窗隔夜低波动作为竞争对照，评估风险暴露与交易成本。",
        main_expr: str = "neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 20))",
        challenge_expr: str = "neutral(-rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        """Run a complete, zero-cost offline research workflow on synthetic data + V1.0 credibility verification."""
        rid = run_id or f"demo-{_slugify('lowvol')}"
        run_dir = self.runs_dir / rid
        run_dir.mkdir(parents=True, exist_ok=True)

        panel, digest = generate_synthetic_market_panel(n_dates=360, n_stocks=80, seed=20260102)
        dates = panel["hfq_close"].index
        exp_start, exp_end = str(dates[40].date()), str(dates[230].date())
        val_start, val_end = str(dates[242].date()), str(dates[-10].date())

        # Round 1: Initial hypothesis on exploration split
        r1 = _evaluate_pair_on_panel(
            panel=panel, panel_digest=digest, main_expr=main_expr, challenge_expr=challenge_expr,
            eval_start=exp_start, eval_end=exp_end, top_k=20,
        )
        # Round 2: Smoothed variant checking turnover reduction on exploration split
        r2_main = "neutral(-rolling_mean(rolling_std(safe_div(hfq_close, hfq_open) - 1, 20), 5))"
        r2 = _evaluate_pair_on_panel(
            panel=panel, panel_digest=digest, main_expr=r2_main, challenge_expr=challenge_expr,
            eval_start=exp_start, eval_end=exp_end, top_k=20,
        )
        # Preserve original user intent (S2 / S1) -> evaluate primary hypothesis on validation split!
        val_res = _evaluate_pair_on_panel(
            panel=panel, panel_digest=digest, main_expr=main_expr, challenge_expr=challenge_expr,
            eval_start=val_start, eval_end=val_end, top_k=20,
        )

        facts = build_deterministic_facts_v1(
            signed_facts=val_res["signed_facts"],
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            executed_nodes_count=2,
            programmatic_verdict=val_res["programmatic_verdict"],
            joint_control_executed=False,
        )
        s = facts["deterministic_signs"]
        rel_zh = facts["deterministic_comparisons"]["main_vs_challenge_raw_ic_summary_zh"]
        claims = [
            {
                "claim_id": "c1",
                "claim_type": "hypothesis",
                "statement": "原假设：行业内20日日内低波动率（高值对应更低波动）正向预测随后一周较高收益；以同窗20日隔夜低波动作为竞争对照。",
                "evidence_refs": ["main.mean_ic", "challenge.mean_ic"],
                "confidence": "medium",
                "scope": f"离线合成演示面板验证区间 {val_start} 至 {val_end}",
                "limitations": "离线演示基于合成市场数据，仅验证系统流程与数值核验逻辑，不代表真实市场收益。",
            },
            {
                "claim_id": "c2",
                "claim_type": "empirical_fact",
                "statement": f"在合成验证样本中，主项原始IC为{s['main.mean_ic']}，对照项原始IC为{s['challenge.mean_ic']}；程序锁定对比结论为：{rel_zh}。",
                "evidence_refs": ["main.mean_ic", "main.nw_t10", "challenge.mean_ic", "challenge.nw_t10"],
                "confidence": "high",
                "scope": f"合成面板验证期 {val_start} 至 {val_end}",
                "limitations": "相关方向不构成因果归因；主项与对照分别独立测量。",
            },
            {
                "claim_id": "c3",
                "claim_type": "empirical_fact",
                "statement": f"在标准风格控制后，主项控制后IC为{s['main.full_ic']}，部分控制残差IC为{s['main.partial_ic']}；组合零倍费用超额为{s['bt.excess_0x']}，一倍费用超额为{s['bt.excess_1x']}，两倍费用超额为{s['bt.excess_2x']}。",
                "evidence_refs": ["main.full_ic", "main.full_ctrl_t10", "main.partial_ic", "bt.turnover", "bt.excess_0x", "bt.excess_1x", "bt.excess_2x"],
                "confidence": "high",
                "scope": f"合成面板验证期 {val_start} 至 {val_end}",
                "limitations": "标准风格控制未单独纳入本题竞争项，不能据此宣称相对竞争项的独立增量。",
            },
            {
                "claim_id": "c4",
                "claim_type": "competing_explanation",
                "statement": "竞争解释：隔夜低波动与日内低波动均刻画波动率风险特征；当前未执行主项与竞争项联合控制，机制归属保留。",
                "evidence_refs": ["challenge.mean_ic", "main.full_ic"],
                "confidence": "medium",
                "scope": "机制辨识边界",
                "limitations": "需进一步执行主项与竞争项联合条件回归以检验独立增量。",
            },
            {
                "claim_id": "c5",
                "claim_type": "limitation",
                "statement": "本演示运行于合成模拟面板（SYN0000–SYN0079），用于零成本复现 QuantEvo V1.0 的双引擎计算、前缀因果检查、费用敏感性与确定性可信报告流水线。",
                "evidence_refs": ["main.coverage", "bt.turnover"],
                "confidence": "high",
                "scope": "Mode 1 离线演示边界",
                "limitations": "真实投研需切换 Mode 2 并接入授权行情面板与模型凭据。",
            },
        ]
        cred = verify_claims_v1(claims=claims, facts_sheet=facts)
        report_md = compile_v1_report(
            title="离线演示：日内低波动效应与隔夜低波动竞争检验（合成数据）",
            question=question,
            run_mode_label="OFFLINE_SYNTHETIC_DEMO",
            data_source_label=f"离线合成模拟面板（{digest}，非真实市场行情）",
            eval_window=f"{val_start} 至 {val_end}（隔离验证窗口）",
            main_expr=main_expr,
            challenge_expr=challenge_expr,
            facts_sheet=facts,
            claims=claims,
            oracle_verdict=val_res["oracle_verdict"],
            receipt_fingerprint=val_res["receipt_fingerprint"],
            credibility_audit=cred,
        )

        record = {
            "run_id": rid,
            "created_utc": _utc(),
            "mode": "OFFLINE_SYNTHETIC_DEMO",
            "baseline_id": BASELINE_ID_V1,
            "evaluator_version": EVALUATOR_VERSION_V1,
            "is_synthetic": True,
            "title": "离线演示：日内低波动效应与隔夜低波动竞争检验（合成数据）",
            "question": question,
            "status": "DELIVERED_OFFLINE_DEMO" if (val_res["oracle_verdict"] == "VERIFIED" and cred["passed"]) else "FAILED",
            "selected_formula_main": main_expr,
            "selected_formula_challenge": challenge_expr,
            "oracle_verdict": val_res["oracle_verdict"],
            "prefix_causality": val_res["prefix_causality"],
            "credibility_audit": cred,
            "receipt_fingerprint": val_res["receipt_fingerprint"],
            "programmatic_verdict": val_res["programmatic_verdict"],
            "cost_cny": 0.0,
            "trajectory": [
                {
                    "node_id": "node-01",
                    "round": 1,
                    "action": "initial_hypothesis",
                    "formula_main": main_expr,
                    "formula_challenge": challenge_expr,
                    "exploration_mean_ic": r1["main"].get("mean_ic"),
                    "exploration_full_ic": r1["main"].get("full_ic"),
                    "exploration_turnover": r1["backtest"].get("turnover"),
                    "exploration_excess_1x": r1["backtest"].get("excess_1x"),
                    "selected": True,
                },
                {
                    "node_id": "node-02",
                    "round": 2,
                    "action": "smoothing_robustness_check",
                    "formula_main": r2_main,
                    "formula_challenge": challenge_expr,
                    "exploration_mean_ic": r2["main"].get("mean_ic"),
                    "exploration_full_ic": r2["main"].get("full_ic"),
                    "exploration_turnover": r2["backtest"].get("turnover"),
                    "exploration_excess_1x": r2["backtest"].get("excess_1x"),
                    "selected": False,
                },
            ],
            "signed_facts": val_res["signed_facts"],
            "backtest_curve_1x": val_res["backtest"].get("curve_1x"),
            "deterministic_facts": facts,
            "report_path": str(run_dir / "report.md"),
        }
        (run_dir / "report.md").write_text(report_md, encoding="utf-8")
        (run_dir / "run.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        return record

    # ---------- Mode 2: Live LLM-Driven Autonomous Research (Frozen Y0-V1 Baseline) ----------

    def run_live_research(
        self,
        *,
        question: str,
        research_mode: str = "auto",  # "auto" | "hypothesis" | "open"
        budget_cny: float | None = None,
        max_rounds: int | None = None,
        run_id: str | None = None,
        allow_holdout: bool = False,
    ) -> dict[str, Any]:
        """Run real LLM-driven autonomous quantitative research under frozen `Y0-V1` baseline.

        Requires explicit API credentials (`QUANTEVO_API_KEY` / `QUANTEVO_SECRET_ENV`) and
        an authorized market panel (`QUANTEVO_DATA_DIR` / `QUANTEVO_PANEL_NPZ`).
        Enforces atomic SQLite budget cap, HTTP 429 paced retry, HTTP 402/401/403 immediate
        fail-fast, and V1.0 deterministic credibility + independent semantic verification.
        """
        if not self.config.has_live_credentials():
            raise PermissionError(
                "Missing API key for Mode 2 Live Research. Configure QUANTEVO_API_KEY (or QUANTEVO_SECRET_ENV) "
                "per `.env.example`, or run `quantevo demo` for zero-cost Offline Demo."
            )
        if not self.config.has_real_panel():
            raise FileNotFoundError(
                "No authorized market panel found (expected `wide_cache_2009_2025.npz` in QUANTEVO_DATA_DIR). "
                "See `docs/DATA_PROTOCOL.md` or run `quantevo demo` for zero-data offline mode."
            )

        from quantevo.p05q.llm_client import DeepSeekQClient, SharedBillingLedgerQ
        from quantevo.p05r.live_runner_r import _chat_with_transient_retry
        from quantevo.p05t.evaluator_t import UnifiedEvaluatorT
        from quantevo.p05t.live_runner_t import check_fatal_provider_status
        from quantevo.p05u.executor_u import FrozenResearchLessonStoreU, ResearchAgentU
        from quantevo.p05u.policy_contract_u import build_generation0_baselines_u
        from quantevo.p05w.decision import mode as detect_mode
        from quantevo.p05x.agent import Chat as Y0BaseChat

        rid = run_id or f"live-{_slugify(question)}"
        run_dir = self.runs_dir / rid
        run_dir.mkdir(parents=True, exist_ok=True)
        cap = float(budget_cny if budget_cny is not None else self.config.default_budget_cny)
        rounds = int(max_rounds if max_rounds is not None else self.config.max_rounds)

        # Isolated per-workspace V1 SQLite billing ledger (never touches historical P05 ledgers!)
        ledger_db = self.config.work_dir / "ledger" / "v1_runtime.sqlite3"
        ledger_db.parent.mkdir(parents=True, exist_ok=True)

        class _V1Ledger(SharedBillingLedgerQ):
            def __init__(self, db_path: Path, cap_cny: float):
                self.db_path = db_path
                self.global_cap_micro = int(round(cap_cny * 1_000_000))
                self.per_chain_cap_micro = int(round(cap_cny * 1_000_000))
                self._init_db()

        ledger = _V1Ledger(ledger_db, cap)
        # Ensure load_llm_secret sees configured credentials cleanly if passed via QUANTEVO_API_KEY
        client = DeepSeekQClient(ledger=ledger, temperature=self.config.temperature, max_tokens=self.config.max_tokens)
        client.json_mode = True
        repo_root = Path(__file__).resolve().parents[2]
        evaluator = UnifiedEvaluatorT(vault_dir=run_dir / "sealed_vault", repo_root=repo_root)

        pacing_after = {"t": 0.0}

        def _send_paced(req_id: str, chain_id: str, role: str, messages: list[dict[str, str]]) -> tuple[dict[str, Any], float]:
            wait = pacing_after["t"] - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            resp, cost = _chat_with_transient_retry(client, run_id=req_id, chain_id=chain_id, role=role, messages=messages)
            check_fatal_provider_status(resp)
            if str(resp.get("status") or "") == "http_429":
                pacing_after["t"] = time.monotonic() + 90.0
            else:
                pacing_after["t"] = time.monotonic() + 4.0
            return resp, round(float(cost), 6)

        # Wrap Y0 Chat (P05-X A2 + P05-Y unified isolation) with V1.0 hardened reviewer decode + deterministic checks!
        report_file = run_dir / "reports" / f"{rid}_Y0-V1_rep0_report.md"
        chat = Y0BaseChat(_send_paced, question, True, report_file)
        parent = build_generation0_baselines_u()["B2_HumanR1"]
        detected_m = detect_mode(question) if research_mode == "auto" else ("B" if research_mode == "open" else "A")
        task_dict = {
            "id": rid,
            "title": question[:60],
            "question": question,
            "capability_category": "open_quant_research" if detected_m == "B" else "independent_factor_research",
            "expects_honest_refusal": False,
        }

        agent = ResearchAgentU(
            chat_fn=chat,
            evaluator=evaluator,
            lesson_store=FrozenResearchLessonStoreU(),
            protocol_sha256=f"quantevo-v1-{__version__}",
        )
        raw_rec = agent.run_task(
            task=task_dict,
            harness=parent,
            parent_for_telemetry=parent,
            arm_name=BASELINE_ID_V1,
            output_dir=run_dir,
            max_rounds=rounds,
            sees_prior_feedback=True,
            open_holdout=allow_holdout,
            repeat_index=0,
            role_prefix="v1_live",
        )

        # Post-run V1.0 deterministic credibility & cross-claim verification!
        sel_m = raw_rec.get("selected_formula_main") or ""
        sel_c = raw_rec.get("selected_formula_challenge") or ""
        report_md = report_file.read_text(encoding="utf-8") if report_file.is_file() else ""
        cred_audit: dict[str, Any] = {"passed": True, "issue_count": 0, "issues": []}
        if sel_m and sel_c and chat.review_input:
            sf = (chat.review_input.get("canonical_evidence_bundle") or {}).get("signed_facts") or {}
            facts_sheet = build_deterministic_facts_v1(
                signed_facts=sf,
                main_expr=sel_m,
                challenge_expr=sel_c,
                executed_nodes_count=int((raw_rec.get("trajectory_summary") or {}).get("valid_experiments") or 0),
                programmatic_verdict=str((chat.review_input.get("canonical_evidence_bundle") or {}).get("programmatic_verdict") or "rejects"),
            )
            cred_audit = verify_claims_v1(
                claims=chat.claims,
                facts_sheet=facts_sheet,
                report_text=report_md,
                stop_reason=str(raw_rec.get("stop_reason") or ""),
            )
        review_v1 = decode_review_v1(chat.audit["raw"]) if (chat.audit and chat.audit.get("raw")) else None
        out = {
            "run_id": rid,
            "created_utc": _utc(),
            "mode": "LIVE_AUTONOMOUS_RESEARCH",
            "research_mode": detected_m,
            "baseline_id": BASELINE_ID_V1,
            "evaluator_version": EVALUATOR_VERSION_V1,
            "is_synthetic": False,
            "question": question,
            "selected_formula_main": sel_m,
            "selected_formula_challenge": sel_c,
            "stop_reason": raw_rec.get("stop_reason"),
            "cost_cny": raw_rec.get("arm_incremental_cost_cny"),
            "wall_seconds": raw_rec.get("wall_seconds"),
            "credibility_audit_v1": cred_audit,
            "review_v1": review_v1,
            "ledger_summary": ledger.summary(),
            "report_path": str(report_file) if report_file.is_file() else None,
            "raw_record": raw_rec,
        }
        (run_dir / "run.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        return out

    # ---------- Query & Export Saved V1 Runs ----------

    def list_runs(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for p in sorted(self.runs_dir.glob("*/run.json"), reverse=True):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                rows.append({
                    "run_id": d.get("run_id", p.parent.name),
                    "created_utc": d.get("created_utc", ""),
                    "mode": d.get("mode", ""),
                    "status": d.get("status", ""),
                    "question": d.get("question", ""),
                    "selected_formula_main": d.get("selected_formula_main", ""),
                    "cost_cny": d.get("cost_cny", 0.0),
                })
            except Exception:
                continue
        return rows

    def get_run(self, run_id: str) -> dict[str, Any]:
        p = self.runs_dir / run_id / "run.json"
        if not p.is_file():
            raise FileNotFoundError(f"Run '{run_id}' not found in {self.runs_dir}")
        return json.loads(p.read_text(encoding="utf-8"))

    def export_run(self, run_id: str, dest: Path, *, fmt: str = "markdown") -> Path:
        rec = self.get_run(run_id)
        out = Path(dest)
        out.parent.mkdir(parents=True, exist_ok=True)
        if fmt == "json":
            out.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            return out
        rp = rec.get("report_path")
        if rp and Path(rp).is_file():
            out.write_text(Path(rp).read_text(encoding="utf-8"), encoding="utf-8")
        else:
            out.write_text(f"# {run_id}\n\n{json.dumps(rec, indent=2, ensure_ascii=False)}\n", encoding="utf-8")
        return out
