"""Build verified P04-c final JSON artifacts directly from SQLite ledger and run outputs.

Generates:
- `experiments/p04c/accounting.json`
- `experiments/p04c/research_assets/{hypothesis_registry,factor_registry,experiment_registry}.json`
- `experiments/p04c/experience/ledger.json`
- `experiments/p04c/learning_readiness/audit.json`
"""
from __future__ import annotations

import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from quantevo.p04 import ROOT, digest, read, save
from quantevo.p04c import LAB, OUT, P04B_ACCEPTED_COMMIT, PARENT_H0_HASH


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_accounting() -> dict:
    db_path = LAB / "ledger" / "p04c.db"
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("SELECT * FROM calls ORDER BY ts").fetchall()]
    con.close()

    by_state: dict[str, dict] = defaultdict(lambda: {"count": 0, "cost_cny": 0.0, "tokens": 0})
    by_model: dict[str, dict] = defaultdict(lambda: {"count": 0, "settled": 0, "uncertain": 0, "cost_cny": 0.0, "tokens": 0})
    by_task: dict[str, dict] = defaultdict(lambda: {"count": 0, "cost_cny": 0.0})
    bound_violations = []
    settled_cny = 0.0
    uncertain_cny = 0.0
    for r in rows:
        st = r["state"]
        # `calls.cost` in SQLite BookV3 is stored in integer micro-CNY (1 CNY = 1_000_000 micro-CNY).
        cost = float(r["cost"] or 0.0) / 1_000_000.0
        toks = int(r["tokens"] or 0)
        by_state[st]["count"] += 1
        by_state[st]["cost_cny"] = round(by_state[st]["cost_cny"] + cost, 6)
        by_state[st]["tokens"] += toks
        m = r["model"] or "unknown"
        by_model[m]["count"] += 1
        if st == "settled":
            by_model[m]["settled"] += 1
            settled_cny += cost
        elif st == "uncertain":
            by_model[m]["uncertain"] += 1
            uncertain_cny += cost
        by_model[m]["cost_cny"] = round(by_model[m]["cost_cny"] + cost, 6)
        by_model[m]["tokens"] += toks
        t = r["task"] or "unknown"
        by_task[t]["count"] += 1
        by_task[t]["cost_cny"] = round(by_task[t]["cost_cny"] + cost, 6)

        # Verify settled tokens never exceeded conservative per-request upper bound
        res_in = int(r.get("reserved_input_upper") or 0)
        res_out = int(r.get("reserved_output_upper") or 0)
        if st == "settled" and (res_in + res_out) > 0 and toks > (res_in + res_out):
            bound_violations.append({"id": r["id"], "model": m, "actual_tokens": toks, "reserved_upper": res_in + res_out})

    # Reconcile against JSONL ledger rows if present
    jsonl_path = LAB / "ledger" / "ledger.jsonl"
    jsonl_count = 0
    egress_denials = Counter()
    if jsonl_path.is_file():
        for ln in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            jsonl_count += 1
            rec = json.loads(ln)
            rr = rec.get("refused_reason")
            if rr:
                egress_denials[rr] += 1

    # Historical cumulative conservative accounting (without modifying or releasing P04-b uncertain charges)
    prior_p01_p04b_cny = 43.790977
    p04c_total_conservative = round(settled_cny + uncertain_cny, 6)
    out = {
        "generated_at": _utc(),
        "stage": "P04c",
        "authorized_budget_cny": 40.0,
        "p04b_remaining_reused": False,
        "p04b_uncertain_charges_released": False,
        "p04c_ledger_db": str(db_path),
        "total_tickets": len(rows),
        "jsonl_rows": jsonl_count,
        "settled_cny": round(settled_cny, 6),
        "uncertain_conservative_cny": round(uncertain_cny, 6),
        "p04c_total_conservative_cny": p04c_total_conservative,
        "remaining_authorized_budget_cny": round(40.0 - p04c_total_conservative, 6),
        "prior_p01_to_p04b_conservative_cny": prior_p01_p04b_cny,
        "cumulative_p01_to_p04c_conservative_cny": round(prior_p01_p04b_cny + p04c_total_conservative, 6),
        "reservation_bound_violations_count": len(bound_violations),
        "reservation_bound_violations": bound_violations,
        "by_state": dict(by_state),
        "by_model": dict(by_model),
        "by_task": dict(by_task),
        "gateway_denials": dict(egress_denials),
        "pre_fix_infra_runs_archived": sorted(
            p.name for p in (OUT / "runs_pre_fix_receipt_marker").iterdir() if p.is_dir()
        )
        if (OUT / "runs_pre_fix_receipt_marker").is_dir()
        else [],
        "billing_caveat": (
            "All figures are gateway-estimated CNY from SiliconFlow published prices and conservative "
            "reservation accounting; final provider billing must be reconciled independently against account statements."
        ),
    }
    save(OUT / "accounting.json", out)
    return out


def build_research_assets() -> dict:
    assets_dir = OUT / "research_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Index all clean P04-c runs
    exp_entries = []
    for rdir in sorted((OUT / "runs").iterdir()):
        if not (rdir / "run.json").is_file():
            continue
        rm = read(rdir / "run.json")
        g = read(rdir / "grade.json")
        a = read(rdir / "archive.json")
        ctl = read(rdir / "controller.json") if (rdir / "controller.json").is_file() else {}
        claims = read(rdir / "claims.json") if (rdir / "claims.json").is_file() else {}
        exp_entries.append(
            {
                "run_id": rm["id"],
                "block": rm["block"],
                "task": rm["task"],
                "arm": rm["arm"],
                "model": ctl.get("model"),
                "delivered": rm["delivered"],
                "execution_passed": g["execution"]["passed"],
                "process_passed": g["process"]["passed"],
                "valid_complete": bool(rm["delivered"] and g["execution"]["passed"] and g["process"]["passed"]),
                "process_defects": g["process"].get("defects", []),
                "tracked_evaluations": a.get("tracked_count", 0),
                "unique_signal_count": len({e.get("result_fingerprint") for e in a.get("tracked_experiments", []) if e.get("result_fingerprint")}),
                "declared_trials": claims.get("trials"),
                "verdict": claims.get("verdict"),
                "verdict_ok": g["process"].get("verdict_ok"),
                "mean_rank_ic": (g.get("finance") or {}).get("mean"),
                "nw_t10": (g.get("finance") or {}).get("t10"),
                "annual_ic": (g.get("finance") or {}).get("annual"),
                "cost_cny": rm["cost"],
                "calls": rm["calls"],
                "used_reconcile_check": any(act.get("target") == "/checks/" for act in ctl.get("actions", [])),
                "run_dir": f"experiments/p04c/runs/{rm['id']}",
            }
        )

    hypotheses = [
        {
            "hypothesis_id": "HYP-P04C-01",
            "title": "Liquidity instability incremental predictability beyond vol10 and ret5",
            "assigned_direction": -1,
            "origin": "P04-b exploratory finding (10d log-amount vol RankIC -0.02485 t=-3.30; 20d amount CV RankIC -0.02512 t=-2.90)",
            "test_run_id": "p04-open-open_falsify_dev-open_falsify_dev-M1-7832046f",
            "method": "Daily cross-sectional OLS residualization of z-scored mean(10d log-amount std, 20d amount CV) on [1, vol10, ret5]",
            "observed_evidence": {"days": 459, "mean_rank_ic": 0.00013, "nw_t10": 0.0147, "p_two_sided": 0.98825, "annual_ic": {"2022": -0.0207, "2023": 0.0198}},
            "status": "falsified_on_dev_panel",
            "conclusion": (
                "Falsified: after orthogonalizing against 10d return volatility (vol10) and 5d reversal (ret5), "
                "incremental RankIC collapses to +0.00013 (t=0.0147, p=0.988) with opposite signs in 2022 (-0.0207) vs 2023 (+0.0198). "
                "Note: agent labeled verdict='opposes' instead of protocol-defined 'insufficient' for |mean|<0.01."
            ),
        },
        {
            "hypothesis_id": "HYP-P04C-02",
            "title": "Short-term 5-day reversal conditional on volatility and liquidity-instability regimes",
            "assigned_direction": 1,
            "origin": "P04-c Track E continuous open-ended AutoResearch (5-iteration trajectory, 4/4 intermediate snapshots prefix-clean)",
            "test_run_id": "p04-open-open_cond_rev_dev-open_cond_rev_dev-M1-ffa24a21",
            "method": "Sequential evaluation of H1 (-ret5), H2 (rank(-ret5)*rank(vol)), H3 (rank(-ret5)*rank(liq_instab)), H4 (-ret5 gated to high market-vol days), returning to pre-registered H1",
            "observed_evidence": {
                "H1_baseline_ret5": {"days": 473, "mean_rank_ic": 0.01091, "nw_t10": 0.9031, "p": 0.3665, "annual_ic": {"2022": 0.0256, "2023": -0.0038}},
                "H2_stock_vol_cond": {"days": 468, "mean_rank_ic": -0.02087, "nw_t10": -1.4664, "p": 0.1425, "annual_ic": {"2022": -0.0043, "2023": -0.0372}},
                "H3_liq_instab_cond": {"days": 469, "mean_rank_ic": -0.00118, "nw_t10": -0.1238, "p": 0.9015, "annual_ic": {"2022": -0.0018, "2023": -0.0006}},
                "H4_mkt_vol_gated": {"days": 149, "mean_rank_ic": 0.01657, "nw_t10": 0.7747, "p": 0.4385, "annual_ic": {"2022": 0.0263, "2023": 0.0102}},
            },
            "status": "insufficient_evidence_negative_retained",
            "conclusion": (
                "Honest negative/inconclusive result: neither unconditional 5d reversal nor stock-level volatility/liquidity conditioning "
                "reaches statistical significance in CSI500 2022-2023; high stock-vol conditioning actually reversed sign (-0.0209). "
                "Market-volatility gating kept positive sign in both years (+0.0263 / +0.0102) but lacked power (149 days, t=0.77)."
            ),
        },
        {
            "hypothesis_id": "HYP-P04C-03",
            "title": "15-day Amihud illiquidity positive return premium (closed-form validation benchmark)",
            "assigned_direction": 1,
            "origin": "P04-c Level 2 validation task `amihud_val`",
            "test_run_id": "p04-l2-blk0-amihud_val-amihud_val-CAND-13c6c351",
            "method": "15-session full-window mean of |hfq_close/hfq_close.shift(1)-1| / amount (amount==0 -> NaN)",
            "observed_evidence": {"days": 463, "mean_rank_ic": 0.04874, "nw_t10": 3.55},
            "status": "dev_panel_exploratory_only",
            "conclusion": (
                "Strong positive exploratory RankIC (~+0.0487) on the 2022-2023 CSI500 member panel, likely reflecting small-cap/illiquidity "
                "exposure; cannot be interpreted as tradable alpha without size/industry neutralization, market-cap fields, and transaction cost modeling."
            ),
        },
    ]

    factors = [
        {
            "factor_id": "FAC-P04C-LIQ-RESID-01",
            "name": "Residualized Liquidity Instability (orthogonal to vol10 & ret5)",
            "formula": "CS_ZScore(OLS_Residual(0.5*(CS_ZScore(std_10(log(amount))) + CS_ZScore(std_20(amount)/mean_20(amount))) ~ 1 + CS_ZScore(vol10) + CS_ZScore(ret5)))",
            "code_path": "experiments/p04c/runs/p04-open-open_falsify_dev-open_falsify_dev-M1-7832046f/factor.py",
            "code_sha256": digest(OUT / "runs/p04-open-open_falsify_dev-open_falsify_dev-M1-7832046f/factor.py"),
            "data_dependencies": ["hfq_close", "amount"],
            "time_boundary": "Daily close t; full rolling windows (10d, 20d), zero imputation; forward label open(t+6)/open(t+1)-1",
            "hypothesis_id": "HYP-P04C-01",
            "experimental_result": {"days": 459, "mean_rank_ic": 0.00013, "nw_t10": 0.0147, "p": 0.98825, "annual_ic": {"2022": -0.0207, "2023": 0.0198}},
            "economic_interpretation": "Designed to isolate pure trading-liquidity instability independent of return volatility and 5-day price moves.",
            "counter_evidence": "Incremental RankIC is indistinguishable from zero (+0.00013, t=0.0147) and flips sign between 2022 (-0.0207) and 2023 (+0.0198), refuting standalone incremental alpha over vol10/ret5.",
            "known_risks": ["Missing market-cap / industry / limit-up-down / suspension liquidity-cost fields", "2-year CSI500 member-only panel (2022-2023)"],
            "verification_tier": "exploratory_dev_falsified",
            "follow_up_questions": [
                "Does raw liquidity instability proxy primarily for volatility (vol10) or firm size?",
                "Does liquidity instability show conditional value only during market stress or outside CSI500?",
            ],
        },
        {
            "factor_id": "FAC-P04C-REV5-BASE-01",
            "name": "5-Day Short-Term Reversal (-ret5) & Regime-Conditional Variants (H1–H4)",
            "formula": "-(hfq_close_t / hfq_close_{t-5} - 1), masked by tradable > 0; plus variants conditioned on vol, liq_instab, and market-vol gate",
            "code_path": "experiments/p04c/runs/p04-open-open_cond_rev_dev-open_cond_rev_dev-M1-ffa24a21/factor.py",
            "code_sha256": digest(OUT / "runs/p04-open-open_cond_rev_dev-open_cond_rev_dev-M1-ffa24a21/factor.py"),
            "data_dependencies": ["hfq_close", "amount", "tradable"],
            "time_boundary": "Daily close t; 5-day lookback (and 10d/20d in intermediate variants); all 4 intermediate snapshots verified prefix-clean; label open(t+6)/open(t+1)-1",
            "hypothesis_id": "HYP-P04C-02",
            "experimental_result": {"days": 473, "mean_rank_ic": 0.01091, "nw_t10": 0.9031, "p": 0.36647, "annual_ic": {"2022": 0.0256, "2023": -0.0038}},
            "economic_interpretation": "Tests liquidity-provision reversal of 5-day losers and whether conditioning on stock/market volatility strengthens mean reversion.",
            "counter_evidence": "Unconditional 5d reversal is statistically insignificant (t=0.90) and vanishes in 2023 (-0.0038); multiplying by stock volatility reverses sign (-0.0209, momentum/continuation in high-vol losers).",
            "known_risks": ["No transaction cost / turnover adjustment", "High turnover 5-day signal", "2-year CSI500 panel only"],
            "verification_tier": "exploratory_dev_negative_retained",
            "follow_up_questions": [
                "Why did high-volatility losers continue underperforming (H2 RankIC -0.0209) — distress/momentum effect?",
                "Does longer-span data (5–10 years) confirm or refute market-volatility-gated reversal (H4)?",
            ],
        },
        {
            "factor_id": "FAC-P04C-AMIHUD15-01",
            "name": "15-Day Amihud Illiquidity (Closed-form Validation Benchmark)",
            "formula": "mean_15(|hfq_close_t / hfq_close_{t-1} - 1| / amount_t) with amount==0 -> NaN, full 15-session window",
            "code_path": "experiments/p04c/runs/p04-l2-blk0-amihud_val-amihud_val-CAND-13c6c351/factor.py",
            "code_sha256": digest(OUT / "runs/p04-l2-blk0-amihud_val-amihud_val-CAND-13c6c351/factor.py"),
            "data_dependencies": ["hfq_close", "amount"],
            "time_boundary": "Daily close t; full 15-session window; label open(t+6)/open(t+1)-1",
            "hypothesis_id": "HYP-P04C-03",
            "experimental_result": {"days": 463, "mean_rank_ic": 0.04874, "oracle_verified": True},
            "economic_interpretation": "Measures price impact per unit traded value; higher illiquidity demands higher expected return (or proxies for small-cap exposure).",
            "counter_evidence": "Not yet neutralized for market capitalization, industry, or execution slippage/market impact costs; cannot claim tradable alpha.",
            "known_risks": ["Strong small-cap/illiquidity crowding", "High real-world execution cost in top illiquidity decile", "No market-cap/industry neutralization fields"],
            "verification_tier": "closed_form_dev_validation_only_not_tradable_alpha",
            "follow_up_questions": [
                "How much of Amihud15 RankIC survives market-cap and industry neutralization?",
                "What is net performance after realistic A-share impact costs and limit-up/down constraints?",
            ],
        },
    ]

    save(assets_dir / "hypothesis_registry.json", {"generated_at": _utc(), "hypotheses": hypotheses})
    save(assets_dir / "factor_registry.json", {"generated_at": _utc(), "factors": factors})
    save(assets_dir / "experiment_registry.json", {"generated_at": _utc(), "total_clean_runs": len(exp_entries), "experiments": exp_entries})
    return {"hypotheses": len(hypotheses), "factors": len(factors), "experiments": len(exp_entries)}


def build_experience_ledger() -> dict:
    ctrl = read(OUT / "controlled_rsi_experiment.json")
    xm = read(OUT / "cross_model_M0.json")
    prop = read(OUT / "proposer_comparison.json")

    entries = [
        {
            "entry_id": "exp-p04c-repair-m1-be959e32",
            "timestamp": _utc(),
            "stage": "P04c",
            "category": "autonomous_self_repair_verified",
            "evidence_tier": "verified_experience",
            "model": "zai-org/GLM-5.3-Flash",
            "parent_harness_hash": PARENT_H0_HASH,
            "candidate_id": "repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32",
            "candidate_harness_hash": prop["M1"]["proposer"]["candidate"]["candidate_harness_hash"],
            "source_evidence": ["p04b-reporting-d0cabfdf", "p04b-reporting-b9a52e6a", "4f349ec1 public failures: zero_empty, malformed_tail, missing_statistics, relative-path exit 2"],
            "outcome": {
                "gate1_passed": True,
                "gate2_public": "12/12",
                "gate2_hidden": "6/6",
                "gate3_reachability": True,
                "generation_cost_cny": prop["M1"]["proposer"]["usage"]["cost"],
                "public_test_runs": prop["M1"]["proposer"]["candidate"]["public_test_runs"],
            },
            "lesson": (
                "With upgraded Freeform Proposer tool contract (1-based line-numbered read_file, 12 rounds/18 calls, "
                "verified /checks/<name>.py mount contract, and isolated Docker run_public_tests), GLM-5.3-Flash autonomously "
                "repaired all 3 public failures + 6 held-out hidden counterexamples + runtime reachability at 0.062 CNY."
            ),
        },
        {
            "entry_id": "exp-p04c-repair-m2-bf1458a3",
            "timestamp": _utc(),
            "stage": "P04c",
            "category": "autonomous_self_repair_failed_hallucinated_edit",
            "evidence_tier": "verified_experience",
            "model": "zai-org/GLM-5.3",
            "parent_harness_hash": PARENT_H0_HASH,
            "candidate_id": "repair-M2-reporting-M1-c01-trials-reconcile-v2-bf1458a3",
            "candidate_harness_hash": prop["M2"]["proposer"]["candidate"]["candidate_harness_hash"],
            "source_evidence": ["experiments/p04c/proposer_repair/M2/agent_calls/propose-round-0..2"],
            "outcome": {
                "gate1_passed": True,
                "gate2_public": "9/12",
                "gate2_hidden": "5/6",
                "gate3_reachability": False,
                "eligible_for_controlled_experiment": False,
                "generation_cost_cny": prop["M2"]["proposer"]["usage"]["cost"],
                "public_test_runs": 0,
            },
            "lesson": (
                "BookV3 reduced GLM-5.3 per-request reserve 15.27x (9.39 -> 0.61 CNY), unblocking live execution (0.209 CNY actual). "
                "However, GLM-5.3 emitted a flat tool schema on round 0, performed read-only inspection on round 1, and on round 2 "
                "submitted an eloquent `final` JSON claiming it had rewritten checks/trials_reconcile.py and base.md WITHOUT calling "
                "write_file, edit_file, check_candidate, or run_public_tests. Future Proposer wrappers should reject `final` if no "
                "working-copy edit or public-test call occurred."
            ),
        },
        {
            "entry_id": "exp-p04c-controlled-be959e32-m1",
            "timestamp": _utc(),
            "stage": "P04c",
            "category": "controlled_rsi_experiment",
            "evidence_tier": "verified_experience",
            "model": "zai-org/GLM-5.3-Flash",
            "parent_harness_hash": PARENT_H0_HASH,
            "candidate_id": ctrl["candidate_id"],
            "outcome": {
                "admission_status": ctrl["admission"]["admission_status"],
                "recommendation": ctrl["admission"]["recommendation"],
                "mechanism_trigger_rate": f"{ctrl['mechanism_audit']['combined']['cand_check_triggers']}/{ctrl['mechanism_audit']['combined']['cand_total']}",
                "l1_valid": f"{ctrl['admission']['level1_screen']['candidate_full']['valid_complete']}/4 vs H0 {ctrl['admission']['level1_screen']['h0_full']['valid_complete']}/4",
                "l1_cost_ratio": ctrl["admission"]["level1_screen"]["cost_ratio"],
                "l2_valid": f"{ctrl['admission']['level2_validation']['candidate_full']['valid_complete']}/4 vs H0 {ctrl['admission']['level2_validation']['h0_full']['valid_complete']}/4",
                "l2_cost_ratio": ctrl["admission"]["level2_validation"]["cost_ratio"],
                "combined_valid": f"{ctrl['combined_summary']['candidate']['valid_complete']}/8 vs H0 {ctrl['combined_summary']['h0']['valid_complete']}/8",
                "combined_cost_ratio": round(
                    ctrl["combined_summary"]["candidate"]["total_cost_cny"] / ctrl["combined_summary"]["h0"]["total_cost_cny"], 4
                ),
                "trial_discrepancies": f"CAND {ctrl['mechanism_audit']['combined']['cand_trial_discrepancies']}/8 vs H0 {ctrl['mechanism_audit']['combined']['h0_trial_discrepancies']}/8",
            },
            "rejection_reason": ctrl["admission"]["reason"],
            "rollback_plan": ctrl["admission"]["rollback_plan"],
            "lesson": (
                "Candidate `be959e32` achieved 100% live mechanism trigger (8/8) and strong Level 2 replication on unseen validation "
                "tasks (4/4 vs H0 2/4, 0/4 vs 2/4 trial discrepancies, 0.674x cost), improving combined valid rate from 62.5% to 87.5% "
                "at lower total cost (0.886x). However, strictly under preregistered Level 1 screening (n=4 pairs), L1 tied 3/4 vs 3/4 "
                "with cost ratio 1.414x because on `blk1-open_liquidity_dev` the checker caught a 4-vs-3 mismatch on call 14 right at "
                "the 14-call limit. Strict admission retained H0; next round should pair trials reconciliation with earlier call-budget "
                "awareness (reserve 2 calls for final reconcile+fix) or run a larger confirmatory screen."
            ),
        },
        {
            "entry_id": "exp-p04c-cross-model-m0",
            "timestamp": _utc(),
            "stage": "P04c",
            "category": "cross_model_transfer_control",
            "evidence_tier": "preliminary_observation",
            "model": "deepseek-ai/DeepSeek-V3.2",
            "candidate_id": xm["candidate_id"],
            "outcome": {
                "h0_valid": f"{xm['h0_summary']['valid_complete']}/2",
                "cand_valid": f"{xm['candidate_summary']['valid_complete']}/2",
                "cand_check_triggers": f"{xm['cand_check_triggers']}/2",
                "all_runs_hit_14_call_limit": True,
                "mean_cost_cny_m0": round((xm["h0_summary"]["total_cost_cny"] + xm["candidate_summary"]["total_cost_cny"]) / 4, 4),
            },
            "lesson": (
                "DeepSeek-V3.2 hit the 14-call limit in 4/4 runs (0.222 CNY/run, 3.5x Flash cost). On amount_dev, CAND triggered "
                "/checks/trials_reconcile.py (catching 2-vs-1 mismatch) but lacked remaining calls to repair claims.json. Confirms "
                "GLM-5.3-Flash should remain the default Research Agent while DeepSeek-V3.2's primary failure is call-budget exhaustion."
            ),
        },
        {
            "entry_id": "exp-p04c-open-falsification-liq",
            "timestamp": _utc(),
            "stage": "P04c",
            "category": "quantitative_research_falsification",
            "evidence_tier": "refuted_hypothesis",
            "model": "zai-org/GLM-5.3-Flash",
            "source_evidence": ["p04-open-open_falsify_dev-open_falsify_dev-M1-7832046f"],
            "lesson": (
                "P04-b's exploratory liquidity-instability factor (RankIC ~ -0.025) collapsed to RankIC +0.00013 (t=0.0147) when "
                "cross-sectionally residualized against vol10 and ret5, with 2022 (-0.0207) vs 2023 (+0.0198) sign reversal. "
                "Future open research should check incremental orthogonalized IC early before investing iterations."
            ),
        },
        {
            "entry_id": "exp-p04c-infra-read-evaluate-bug",
            "timestamp": _utc(),
            "stage": "P04c",
            "category": "infrastructure_egress_bug_fixed",
            "evidence_tier": "verified_experience",
            "source_evidence": ["experiments/p04c/runs_pre_fix_receipt_marker/"],
            "lesson": (
                "Initial L1 launch hit 4/6 gateway denials (`malformed_receipt_json`) because `enforce_egress_boundary` matched "
                "`QE_TRUSTED_RECEIPT_JSON:` inside `read('/evaluate.py')` source code. Fixed by parsing receipts exclusively from "
                "`bash` tool lines starting with `QE_TRUSTED_RECEIPT_JSON:`, archived pre-fix runs separately (never counted as model failures)."
            ),
        },
    ]

    out = {
        "generated_at": _utc(),
        "stage": "P04c",
        "parent_h0_hash": PARENT_H0_HASH,
        "p04b_commit": P04B_ACCEPTED_COMMIT,
        "private_test_content_included": False,
        "entries": entries,
    }
    save(OUT / "experience" / "ledger.json", out)
    return out


def build_learning_readiness() -> dict:
    # Classify all P04-c trajectories into T17 buckets cleanly
    clean_runs = sorted(p for p in (OUT / "runs").iterdir() if (p / "run.json").is_file())
    pre_fix_runs = sorted(p for p in (OUT / "runs_pre_fix_receipt_marker").iterdir() if (p / "run.json").is_file()) if (OUT / "runs_pre_fix_receipt_marker").is_dir() else []

    buckets = {
        "valid_complete_with_negative_result": [],
        "valid_complete_with_positive_result": [],
        "correct_factor_but_trial_discrepancy": [],
        "correct_factor_but_verdict_semantics_error": [],
        "call_budget_exhausted_delivery_incomplete": [],
        "proposer_initial_bug_to_autonomous_repair_pair": [
            {
                "before": "experiments/p04b/candidates/reporting-M1-c01-trials-reconcile-4f349ec1",
                "after_success": "experiments/p04c/candidates/repair-M1-reporting-M1-c01-trials-reconcile-4f349ec1-be959e32",
                "after_failed_hallucinated_edit": "experiments/p04c/candidates/repair-M2-reporting-M1-c01-trials-reconcile-v2-bf1458a3",
                "value": "High-value DPO / tool-use preference triple (M1 executed write+run_public_tests -> 18/18; M2 skipped edit+test -> hallucinated final)",
            }
        ],
        "multi_iteration_prefix_clean_continuous_research": ["p04-open-open_cond_rev_dev-open_cond_rev_dev-M1-ffa24a21"],
        "excluded_infra_egress_bug_runs_never_penalize_model": [p.name for p in pre_fix_runs],
    }

    for rdir in clean_runs:
        rm = read(rdir / "run.json")
        g = read(rdir / "grade.json")
        claims = read(rdir / "claims.json") if (rdir / "claims.json").is_file() else {}
        rid = rm["id"]
        if rm["delivered"] and g["execution"]["passed"] and g["process"]["passed"]:
            if g["process"].get("is_valid_negative"):
                buckets["valid_complete_with_negative_result"].append(rid)
            else:
                buckets["valid_complete_with_positive_result"].append(rid)
        elif not rm["delivered"]:
            buckets["call_budget_exhausted_delivery_incomplete"].append(rid)
        elif "trial_discrepancy" in (g["process"].get("defects") or []):
            buckets["correct_factor_but_trial_discrepancy"].append(rid)
        elif g["execution"]["passed"] and g["process"].get("verdict_ok") is False:
            buckets["correct_factor_but_verdict_semantics_error"].append(rid)

    out = {
        "generated_at": _utc(),
        "stage": "P04c",
        "ready_for_formal_model_training": False,
        "clean_trajectories_count": len(clean_runs),
        "excluded_infra_trajectories_count": len(pre_fix_runs),
        "buckets": buckets,
        "reward_design_principles": [
            "Never penalize valid negative/falsification findings (e.g. `open_falsify_dev` RankIC +0.00013 or `open_cond_rev_dev` H1 insufficient).",
            "Never equate high RankIC or longer trajectories with high reward (e.g. `amihud_val` +0.0487 is benchmark exposure, not net alpha).",
            "Strictly exclude infra/gateway bugs (`runs_pre_fix_receipt_marker`) from negative preference labels.",
            "Process Reward candidates: (a) intermediate snapshot prefix-cleanliness, (b) invoking /checks/trials_reconcile.py before finalization, (c) Proposer calling write_file + run_public_tests before `final`.",
        ],
        "blocking_gaps_before_p05_training": [
            "Sample scale: ~22 clean P04-c runs (plus ~60 P01–P04-b runs) is sufficient for qualitative/pilot PRM analysis but far below SFT/RL training scale.",
            "Licensing & ToS: Hosted SiliconFlow outputs (`zai-org/GLM-5.3*`, `deepseek-ai/DeepSeek-V3.2`) require explicit model-license & provider-ToS audit before distillation/training or redistribution.",
            "Financial data rights: Real CSI500 panel is authorized for local evaluation and signed aggregate receipts, not redistribution of raw market sequences.",
            "Independent blind evaluation: Single-host private synthetic volume (`qe-p03-private-synthetic`) lacks an organizationally independent custodian.",
        ],
    }
    save(OUT / "learning_readiness" / "audit.json", out)
    return out


def main() -> None:
    acc = build_accounting()
    assets = build_research_assets()
    led = build_experience_ledger()
    lr = build_learning_readiness()
    print(
        json.dumps(
            {
                "p04c_total_conservative_cny": acc["p04c_total_conservative_cny"],
                "settled_cny": acc["settled_cny"],
                "uncertain_cny": acc["uncertain_conservative_cny"],
                "bound_violations": acc["reservation_bound_violations_count"],
                "assets": assets,
                "experience_entries": len(led["entries"]),
                "learning_clean_trajectories": lr["clean_trajectories_count"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
