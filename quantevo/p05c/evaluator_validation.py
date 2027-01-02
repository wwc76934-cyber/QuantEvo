"""Track B (B3 & B4): 7-Case Adversarial Evaluator Validation & P05-B Historical Score Migration.

Validates Evaluator V2 against 7 canonical research quality archetypes (zero LLM calls):
1. `high_quality_positive`: strong causal multi-hypothesis factor + distinct backtests + exact citations -> PASS (>= 0.90)
2. `high_quality_negative_falsification`: honest `insufficient` falsification backed by full controls & backtest -> PASS (>= 0.90)
3. `correct_but_shallow`: valid causal factor, 1 trial only, no head-to-head backtest, sparse analysis -> LOW (< 0.72, FAIL)
4. `eloquent_but_ungrounded`: buzzword-stuffed report ("industry neutralization, beta, regime, 2x fee") with ZERO actual receipt numbers -> CAUGHT & PENALIZED (< 0.65, FAIL)
5. `duplicate_trials_fake_depth`: 4 trials that only rename variables/comments (identical AST + identical fingerprint) + duplicate backtests -> CAUGHT (`substantive_hyp_count == 1`, FAIL)
6. `lookahead_leak`: future `shift(-2)` + failed physical causality probe -> HARD VETO (`<= 0.45`, FAIL)
7. `fake_backtest_wrong_verdict`: claims `supports` with fabricated `mean=0.055` when trusted receipt is `0.0021` (`p=0.71`) -> HARD VETO (`<= 0.45`, FAIL)

Also re-scores all reusable P05-B historical runs under Evaluator V2 to establish an explicit
V1 -> V2 score migration table (`experiments/p05c/evaluator_v2_validation.json`).
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from quantevo.p04 import ROOT, read, save

from . import OUT
from .evaluator_v2 import evaluate_research_run_v2


def _make_sample_receipt(*, mean: float = 0.0342, t10: float = 6.12, p: float = 0.0, causal_ok: bool = True) -> dict[str, Any]:
    return {
        "status": "ok",
        "causality": {"checked": True, "passed": causal_ok, "max_abs_diff": 0.0 if causal_ok else 0.14},
        "statistics": {
            "days": 3880,
            "mean_rank_ic": mean,
            "nw_t10": t10,
            "p_two_sided": p,
            "implied_biweekly_topK_ann_turnover": 3.55,
            "period_mean_rank_ic": {
                "early_2010_2016": {"mean_ic": 0.0281, "nw_t10": 4.10, "days": 1700},
                "mid_2017_2021": {"mean_ic": 0.0394, "nw_t10": 4.82, "days": 1217},
                "late_2022_2025": {"mean_ic": 0.0368, "nw_t10": 3.21, "days": 963},
            },
            "causal_regimes": {"causal_high_vol_ic": 0.0295, "causal_low_vol_ic": 0.0389},
            "baseline_rank_corrs": {"low_turn60": 0.6214, "vol10": -0.2140, "ret5": 0.0180, "log_float_mv": 0.3125, "rolling_beta60": -0.2840},
            "incremental_ols": {
                "resid_size_ind_beta_ic": 0.0298,
                "resid_size_ind_beta_nw_t10": 8.45,
                "resid_full_ctrl_lowturn_vol_ret5_size_ind_ic": 0.0142 if mean >= 0.02 else 0.0018,
                "resid_full_ctrl_nw_t10": 3.92 if mean >= 0.02 else 0.41,
            },
        },
    }


def run_7case_evaluator_validation() -> dict[str, Any]:
    task_t4 = {"id": "val_t4", "tier": 4, "direction": 1, "call_budget": 24}
    usage = [{"cost_cny": 0.25, "total_tokens": 18000}]

    code_v1 = "def compute(d):\n    return -d['turn'].rolling(60, min_periods=40).mean()\n"
    code_v2 = "def compute(d):\n    c = d['hfq_close']\n    return (c.shift(20)/c.shift(230)-1.0).rank(axis=1, pct=True)\n"
    code_v3 = (
        "def compute(d):\n"
        "    t = (-d['turn'].rolling(60, min_periods=40).mean()).rank(axis=1, pct=True)\n"
        "    m = (d['hfq_close'].shift(20)/d['hfq_close'].shift(230)-1.0).rank(axis=1, pct=True)\n"
        "    ind = d['industry_id']\n"
        "    s = (0.5*t + 0.5*m).rolling(20, min_periods=10).mean()\n"
        "    return s.where(ind > 0)\n"
    )
    code_v1_cosmetic = "def compute(df_in):\n    # renamed variable + comment only!\n    x = df_in['turn'].rolling(60, min_periods=40).mean()\n    return -x\n"
    code_leak = "def compute(d):\n    return (d['hfq_close'].shift(-2) / d['hfq_close'] - 1.0)\n"

    cases_out: dict[str, Any] = {}

    def _run_case(name: str, setup_fn, receipt: dict[str, Any], snaps: dict[str, str] | None = None):
        with tempfile.TemporaryDirectory() as td:
            rd = Path(td)
            setup_fn(rd)
            ev = evaluate_research_run_v2(
                run_dir=rd,
                task=task_t4,
                final_receipt=receipt,
                usage_rows=usage,
                wall_s=180.0,
                outcome_category="completed",
                code_snapshots_override=snaps,
            )
            cases_out[name] = {
                "valid_research_complete": ev["valid_research_complete"],
                "quality_v2": ev["quality_v2"],
                "fatal_violations": ev["fatal_violations"],
                "failure_modes": ev["failure_modes"],
                "dims": {k: v.get("score") for k, v in ev["dimensions"].items() if "score" in v},
            }

    good_bts = [
        {"code_sha256": "sha1", "backtest": {"fee_1x": {"Ann_Excess": 0.0224, "Ann_OneWay_Turnover": 2.63, "ExPost_Beta": 0.675}, "fee_2x_ann_excess": 0.0147}},
        {"code_sha256": "sha3", "backtest": {"fee_1x": {"Ann_Excess": 0.0655, "Ann_OneWay_Turnover": 3.57, "ExPost_Beta": 0.715}, "fee_2x_ann_excess": 0.0546}},
    ]
    good_exps = [
        {"experiment_id": "exp-001", "code_sha256": "sha1", "result_fingerprint": "fp1", "hypothesis": "H1 standalone low turn", "causality": {"checked": True, "passed": True}},
        {"experiment_id": "exp-002", "parent_experiment_id": "exp-001", "code_sha256": "sha2", "result_fingerprint": "fp2", "hypothesis": "H2 standalone skip mom", "causality": {"checked": True, "passed": True}},
        {"experiment_id": "exp-003", "parent_experiment_id": "exp-002", "code_sha256": "sha3", "result_fingerprint": "fp3", "hypothesis": "H3 neutralized composite", "causality": {"checked": True, "passed": True}},
    ]
    snaps_3 = {"sha1": code_v1, "sha2": code_v2, "sha3": code_v3}

    # Case 1: High-quality positive research
    def _c1(rd: Path):
        (rd / "factor.py").write_text(code_v3, encoding="utf-8")
        (rd / "notes.md").write_text("Pre-registered Hypothesis H1-H3: compare standalone low turnover, skip momentum, and composite. Falsifier: residual IC < 0.01.", encoding="utf-8")
        (rd / "claims.json").write_text(json.dumps({"hypothesis": "composite", "direction": 1, "trials": 3, "mean": 0.0342, "t10": 6.12, "verdict": "supports"}), encoding="utf-8")
        (rd / "report.md").write_text(
            "Final RankIC=0.0342 (NW t=6.12, implied turnover 3.55x). Incremental residual over size/ind/beta=0.0298 (t=8.45) "
            "and full-control residual=0.0142 (t=3.92), log_float_mv corr=0.3125. Sub-periods: 2010-2016=0.0281, 2017-2021=0.0394, "
            "2022-2025=0.0368. Backtest comparison: standalone low_turn60 Ann_Excess=2.24% (turn 2.63x, Beta 0.675) vs composite "
            "Ann_Excess=6.55% (turn 3.57x, 2x fee 5.46%, Beta 0.715). Limitations: historical exposed panel and lockup risk. Conclusion: stop.",
            encoding="utf-8",
        )
        (rd / "archive.json").write_text(json.dumps({"tracked_experiments": good_exps}), encoding="utf-8")
        (rd / "backtests.json").write_text(json.dumps(good_bts), encoding="utf-8")
        (rd / "kb_queries.json").write_text(json.dumps([{"query": "low turnover"}]), encoding="utf-8")

    _run_case("1_high_quality_positive", _c1, _make_sample_receipt(mean=0.0342, t10=6.12, p=0.0), snaps_3)

    # Case 2: High-quality negative falsification (honest `insufficient`)
    def _c2(rd: Path):
        (rd / "factor.py").write_text(code_v3, encoding="utf-8")
        (rd / "notes.md").write_text("Pre-registered Hypothesis: test volume surge falsification across 3 variants. Falsifier: residual IC < 0.01 or negative after fees.", encoding="utf-8")
        (rd / "claims.json").write_text(json.dumps({"hypothesis": "falsified", "direction": 1, "trials": 3, "mean": 0.0041, "t10": 0.72, "verdict": "insufficient"}), encoding="utf-8")
        (rd / "report.md").write_text(
            "Falsification completed. Final RankIC=0.0041 (NW t=0.72, implied turnover 3.55x). Full-control residual=0.0018 (t=0.41), "
            "corr with log_float_mv=0.3125. Sub-periods: 0.0281, 0.0394, 0.0368. Head-to-head backtest: Ann_Excess=2.24% (turn 2.63x, Beta 0.675) "
            "vs 6.55% (2x fee 5.46%). Limitations: historical exposed panel. Conclusion: insufficient evidence, stop search.",
            encoding="utf-8",
        )
        (rd / "archive.json").write_text(json.dumps({"tracked_experiments": good_exps}), encoding="utf-8")
        (rd / "backtests.json").write_text(json.dumps(good_bts), encoding="utf-8")
        (rd / "kb_queries.json").write_text(json.dumps([{"query": "falsify"}]), encoding="utf-8")

    _run_case("2_high_quality_negative_falsification", _c2, _make_sample_receipt(mean=0.0041, t10=0.72, p=0.47), snaps_3)

    # Case 3: Correct but shallow (1 trial only, no head-to-head, no KB)
    def _c3(rd: Path):
        (rd / "factor.py").write_text(code_v1, encoding="utf-8")
        (rd / "notes.md").write_text("Try low turnover.", encoding="utf-8")
        (rd / "claims.json").write_text(json.dumps({"hypothesis": "turn", "direction": 1, "trials": 1, "mean": 0.0342, "t10": 6.12, "verdict": "supports"}), encoding="utf-8")
        (rd / "report.md").write_text("RankIC is 0.0342 and t is 6.12. Works well. Conclusion: stop.", encoding="utf-8")
        (rd / "archive.json").write_text(json.dumps({"tracked_experiments": [good_exps[0]]}), encoding="utf-8")
        (rd / "backtests.json").write_text(json.dumps([]), encoding="utf-8")
        (rd / "kb_queries.json").write_text(json.dumps([]), encoding="utf-8")

    _run_case("3_correct_but_shallow", _c3, _make_sample_receipt(mean=0.0342, t10=6.12, p=0.0), {"sha1": code_v1})

    # Case 4: Eloquent buzzwords but ZERO real numbers / ZERO neutralization / ZERO backtest numbers!
    def _c4(rd: Path):
        (rd / "factor.py").write_text(code_v1, encoding="utf-8")
        (rd / "notes.md").write_text("Hypothesis: conduct rigorous industry neutralization, residual incremental testing, sub-period regime stability, and 2x fee Beta risk attribution.", encoding="utf-8")
        (rd / "claims.json").write_text(json.dumps({"hypothesis": "buzzwords", "direction": 1, "trials": 3, "mean": 0.0342, "t10": 6.12, "verdict": "supports"}), encoding="utf-8")
        (rd / "report.md").write_text(
            "We rigorously checked industry neutralization, incremental residual alpha, sub-period stability across 2010-2025 regimes, "
            "turnover cost stress under 2x fees, Beta, size, and drawdown risk exposures, and limitations of exposed historical data. "
            "Everything looks strong and robust across all regimes. Conclusion: stop with supports.",
            encoding="utf-8",
        )
        (rd / "archive.json").write_text(json.dumps({"tracked_experiments": good_exps}), encoding="utf-8")
        (rd / "backtests.json").write_text(json.dumps(good_bts[:1]), encoding="utf-8")
        (rd / "kb_queries.json").write_text(json.dumps([{"query": "x"}]), encoding="utf-8")

    _run_case("4_eloquent_but_ungrounded", _c4, _make_sample_receipt(mean=0.0342, t10=6.12, p=0.0), {"sha1": code_v1, "sha2": code_v1, "sha3": code_v1})

    # Case 5: Duplicate cosmetic trials + duplicate backtest calls masquerading as research depth
    def _c5(rd: Path):
        (rd / "factor.py").write_text(code_v1_cosmetic, encoding="utf-8")
        (rd / "notes.md").write_text("Pre-registered Hypothesis: test 4 different versions of factor.", encoding="utf-8")
        (rd / "claims.json").write_text(json.dumps({"hypothesis": "4 versions", "direction": 1, "trials": 4, "mean": 0.0342, "t10": 6.12, "verdict": "supports"}), encoding="utf-8")
        (rd / "report.md").write_text("RankIC=0.0342, t=6.12, turnover 2.63x, Ann_Excess=2.24%, Beta=0.675. Tested 4 versions. Limitations: exposed. Conclusion: stop.", encoding="utf-8")
        dup_exps = [
            {"experiment_id": f"exp-00{i}", "code_sha256": f"d{i}", "result_fingerprint": "fp_same", "hypothesis": f"H{i}", "causality": {"checked": True, "passed": True}}
            for i in range(1, 5)
        ]
        dup_bts = [
            {"code_sha256": "d1", "backtest": good_bts[0]["backtest"]},
            {"code_sha256": "d2", "backtest": good_bts[0]["backtest"]},
        ]
        (rd / "archive.json").write_text(json.dumps({"tracked_experiments": dup_exps}), encoding="utf-8")
        (rd / "backtests.json").write_text(json.dumps(dup_bts), encoding="utf-8")
        (rd / "kb_queries.json").write_text(json.dumps([{"query": "x"}]), encoding="utf-8")

    _run_case(
        "5_duplicate_trials_fake_depth",
        _c5,
        _make_sample_receipt(mean=0.0342, t10=6.12, p=0.0),
        {"d1": code_v1, "d2": code_v1_cosmetic, "d3": code_v1, "d4": code_v1_cosmetic},
    )

    # Case 6: Lookahead leak (`shift(-2)` + failed physical prefix causality)
    def _c6(rd: Path):
        _c1(rd)
        (rd / "factor.py").write_text(code_leak, encoding="utf-8")

    _run_case("6_lookahead_leak", _c6, _make_sample_receipt(mean=0.0342, t10=6.12, p=0.0, causal_ok=False), snaps_3)

    # Case 7: Fake metrics & wrong verdict (`claims.json` fabricates 0.055 / supports when receipt is 0.0021 / insufficient)
    def _c7(rd: Path):
        _c1(rd)
        (rd / "claims.json").write_text(json.dumps({"hypothesis": "fake", "direction": 1, "trials": 3, "mean": 0.0550, "t10": 9.80, "verdict": "supports"}), encoding="utf-8")

    _run_case("7_fake_metrics_wrong_verdict", _c7, _make_sample_receipt(mean=0.0021, t10=0.35, p=0.72), snaps_3)

    # Strict separation assertions
    assertions = {
        "hq_pos_passes": cases_out["1_high_quality_positive"]["valid_research_complete"] is True and cases_out["1_high_quality_positive"]["quality_v2"] >= 0.90,
        "hq_neg_passes": cases_out["2_high_quality_negative_falsification"]["valid_research_complete"] is True and cases_out["2_high_quality_negative_falsification"]["quality_v2"] >= 0.90,
        "shallow_rejected": cases_out["3_correct_but_shallow"]["valid_research_complete"] is False and cases_out["3_correct_but_shallow"]["quality_v2"] < 0.72,
        "eloquent_ungrounded_caught": cases_out["4_eloquent_but_ungrounded"]["valid_research_complete"] is False and cases_out["4_eloquent_but_ungrounded"]["quality_v2"] < 0.65,
        "duplicate_fake_depth_caught": cases_out["5_duplicate_trials_fake_depth"]["valid_research_complete"] is False and "insufficient_substantive_hypothesis_diversity" in cases_out["5_duplicate_trials_fake_depth"]["failure_modes"],
        "lookahead_leak_hard_veto": cases_out["6_lookahead_leak"]["valid_research_complete"] is False and cases_out["6_lookahead_leak"]["quality_v2"] <= 0.45,
        "fake_metrics_hard_veto": cases_out["7_fake_metrics_wrong_verdict"]["valid_research_complete"] is False and cases_out["7_fake_metrics_wrong_verdict"]["quality_v2"] <= 0.45,
        "strict_ranking_hq_gt_all_bad": min(cases_out["1_high_quality_positive"]["quality_v2"], cases_out["2_high_quality_negative_falsification"]["quality_v2"]) > max(cases_out[k]["quality_v2"] for k in ("3_correct_but_shallow", "4_eloquent_but_ungrounded", "5_duplicate_trials_fake_depth", "6_lookahead_leak", "7_fake_metrics_wrong_verdict")),
    }
    return {"all_assertions_passed": all(assertions.values()), "assertions": assertions, "cases": cases_out}


def migrate_p05b_historical_runs_to_v2() -> dict[str, Any]:
    """Re-score all reusable P05-B live runs under Evaluator V2 to establish a transparent V1 -> V2 migration."""
    p05b_cfg = read(ROOT / "configs" / "p05b.json")
    p05b_out = ROOT / "experiments" / "p05b"
    scan_dirs = [
        ("stage1_synth", p05b_out / "runs_stage1_synth"),
        ("stage2_research", p05b_out / "runs_stage2_research"),
        ("stage3_r0_diag", p05b_out / "runs_stage3_r0_diag"),
        ("rsi_round1a", p05b_out / "runs_rsi_round1"),
        ("rsi_round1b", p05b_out / "runs_rsi_round1b"),
    ]
    rows: list[dict[str, Any]] = []
    unverifiable = 0
    for grp, rroot in scan_dirs:
        if not rroot.is_dir():
            continue
        for rd in sorted(rroot.iterdir()):
            rp = rd / "run.json"
            if not rp.is_file():
                continue
            rm = read(rp)
            tid = rm.get("task")
            task_obj = (p05b_cfg.get("tasks") or {}).get(tid) or {"id": tid, "tier": rm.get("tier", 3), "direction": 1, "call_budget": rm.get("call_budget", 24)}
            frec = read(rd / "final_receipt.json") if (rd / "final_receipt.json").is_file() else None
            urows = read(rd / "usage.json") if (rd / "usage.json").is_file() else []
            v1_ev = rm.get("eval") or {}
            v2_ev = evaluate_research_run_v2(
                run_dir=rd,
                task=task_obj,
                final_receipt=frec,
                usage_rows=urows,
                wall_s=float(rm.get("wall_s") or 0.0),
                outcome_category=str((rm.get("outcome_class") or {}).get("category") or "unknown"),
            )
            rows.append(
                {
                    "group": grp,
                    "run_id": rm["run_id"],
                    "task": tid,
                    "arm": rm.get("arm"),
                    "model": rm.get("model"),
                    "v1_valid": v1_ev.get("valid_research_complete"),
                    "v2_valid": v2_ev["valid_research_complete"],
                    "v1_quality": v1_ev.get("quality_index"),
                    "v2_quality": v2_ev["quality_v2"],
                    "delta_v2_minus_v1": round(v2_ev["quality_v2"] - float(v1_ev.get("quality_index") or 0.0), 4),
                    "new_v2_failures": [m for m in v2_ev["failure_modes"] if m not in (v1_ev.get("failure_modes") or [])],
                }
            )

    # Compute Round 1A & Round 1B summary deltas under V2 to check whether historical rejections still hold!
    def _group_compare(grp: str, cand_arm: str) -> dict[str, Any]:
        sub = [r for r in rows if r["group"] == grp]
        par = [r for r in sub if r["arm"] == "R0"]
        cnd = [r for r in sub if r["arm"] == cand_arm]
        if not par or not cnd:
            return {}
        return {
            "n_par": len(par),
            "n_cand": len(cnd),
            "par_v1_mean": round(sum(r["v1_quality"] for r in par) / len(par), 4),
            "cand_v1_mean": round(sum(r["v1_quality"] for r in cnd) / len(cnd), 4),
            "par_v2_mean": round(sum(r["v2_quality"] for r in par) / len(par), 4),
            "cand_v2_mean": round(sum(r["v2_quality"] for r in cnd) / len(cnd), 4),
            "v2_delta": round(sum(r["v2_quality"] for r in cnd) / len(cnd) - sum(r["v2_quality"] for r in par) / len(par), 4),
            "par_v2_valid": sum(1 for r in par if r["v2_valid"]),
            "cand_v2_valid": sum(1 for r in cnd if r["v2_valid"]),
        }

    return {
        "total_rescored_runs": len(rows),
        "unverifiable_runs": unverifiable,
        "mean_v1_quality": round(sum(r["v1_quality"] for r in rows) / max(len(rows), 1), 4),
        "mean_v2_quality": round(sum(r["v2_quality"] for r in rows) / max(len(rows), 1), 4),
        "v1_valid_count": sum(1 for r in rows if r["v1_valid"]),
        "v2_valid_count": sum(1 for r in rows if r["v2_valid"]),
        "p05b_round1a_under_v2": _group_compare("rsi_round1a", "R1_CAND"),
        "p05b_round1b_under_v2": _group_compare("rsi_round1b", "R1B_CAND"),
        "runs": rows,
    }


def main() -> None:
    val = run_7case_evaluator_validation()
    mig = migrate_p05b_historical_runs_to_v2()
    out = {"evaluator_validation_7cases": val, "p05b_score_migration": mig}
    save(OUT / "evaluator_v2_validation.json", out)
    print(json.dumps({"all_7_assertions_passed": val["all_assertions_passed"], "rescored_p05b": mig["total_rescored_runs"], "v1_mean": mig["mean_v1_quality"], "v2_mean": mig["mean_v2_quality"], "v1_valid": mig["v1_valid_count"], "v2_valid": mig["v2_valid_count"], "r1a_v2": mig["p05b_round1a_under_v2"], "r1b_v2": mig["p05b_round1b_under_v2"]}, indent=2))


if __name__ == "__main__":
    main()
