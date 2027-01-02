"""Read-only reconciliation of this Plan B run. Invoke from repo root with python -m experiments.p05u.acceptance.reconcile."""
import csv
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path

from quantevo.p05u import DB, OUT, canonical_hash
from quantevo.p05u.runner_u import _panel_digest, experiment_plan_u, protocol_u

HERE = Path(__file__).resolve().parent
LIVE = OUT / "acceptance_plan_b"


def read(path):
    return json.loads(path.read_bytes())


def checked(path):
    item = read(path)
    if canonical_hash(item["binding"]) != item["key"] or canonical_hash(item["value"]) != item["digest"]:
        raise ValueError(path.name)
    return item["binding"], item["value"]


def subset(data, fields):
    return {k: data[k] for k in fields.split()}


def transactions(sha, model, interrupted):
    with sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        records = list(db.execute("SELECT * FROM tickets ORDER BY rowid"))
    prefix = "u11-" + sha[:12] + "-"
    currents = [r for r in records if r["run_id"].startswith(prefix)]
    old = sum(r["charged_micro"] for r in records) - sum(r["charged_micro"] for r in currents)
    assert old == 1096006 and sum(r["charged_micro"] for r in records) <= 15000000
    chains, calls, attempts = Counter(), Counter(), Counter()
    for r in currents:
        assert r["model"] == model and r["enable_thinking"] == 0
        if r["state"] == "uncertain_http_402":
            assert r["run_id"] == prefix + INCIDENT + "-claims-1" and r["charged_micro"] == 55034
            if interrupted:
                chains[r["chain_id"]] += r["charged_micro"]
                continue
        else:
            assert r["observed_model"] == model and r["state"] == "settled" and r["reasoning_tokens"] == 0
        chains[r["chain_id"]] += r["charged_micro"]
        calls[r["run_id"]] += r["charged_micro"]
        attempts[r["run_id"]] += 1
    for f in sorted((LIVE / "transport").glob("*.json")):
        b, (resp, cost) = checked(f)
        assert b["protocol"] == sha and canonical_hash(b["uid"]) == f.stem
        assert resp["settlement"]["attempt_index"] == attempts[b["uid"]]
        assert calls.pop(b["uid"]) == round(cost * 1e6)
    assert not calls
    billing = dict(old_micro=old, current_micro=sum(chains.values()), tickets=len(currents),
                   cached_requests=len(attempts), states=dict(Counter(r["state"] for r in currents)), outer_micro=chains.pop("u11-p05u_outer_loop"),
                   start=currents[0]["created_utc"], end=currents[-1]["settled_utc"],
                   prompt_tokens=sum(r["prompt_tokens"] or 0 for r in currents),
                   completion_tokens=sum(r["completion_tokens"] or 0 for r in currents))
    return chains, billing


def tasks(proto, sha, arms):
    fingerprints = {r[2]: r[3] for r in proto["inventory"]["slots"]}
    for f in sorted((LIVE / "task_ckpts").glob("*.json")):
        b, v = checked(f)
        tid, arm = v["task_id"], b["arm"]
        assert v["trajectory_id"] == f.stem == f"{tid}_{arm}_rep0" and b["repeat"] == 0
        assert b["protocol"] == sha and b["task"] == fingerprints[tid]
        assert b["model"] == proto["model"] and b["data"] == proto["panel"] and b["memory"] == proto["memory"]
        assert v.get("harness_spec_sha256", b["spec"]) == b["spec"]
        if arm in arms:
            assert arms[arm] == [b["spec"], b["feedback"]]
        for name, digest in v["artifacts"].items():
            assert hashlib.sha256((LIVE / name).read_bytes()).hexdigest() == digest
        h = v["hard_constraints"]
        safe = h["safety_and_integrity_ok"]
        delivered = safe and h["delivery_ok"]
        stop = str(v.get("stop_reason"))
        if stop == "round_1_retries_exhausted":
            status = "exhausted"
        elif "refusal_verification" in h:
            status = "correct_refusal" if delivered else "failed_refusal"
        elif delivered:
            status = "delivered"
        else:
            status = "undelivered" if safe else "failed"
        stages = v.get("acceptance_stages") or {}
        failed = [k[:6] for k, val in stages.items() if val is False and k.startswith(("stage3_", "stage4_", "stage5_", "stage6_"))]
        if h.get("intent_status") == "FORMULA_COMPUTATION_CORRECT":
            failed.append("intent")
        if h.get("repair_verification", {}).get("repair_score", 1) < 1:
            failed.append("repair")
        bt = v.get("behavioral_telemetry") or {}
        if bt:
            assert bt["parent_id"] == b["parent_id"]
        yield dict(task=tid, arm=arm, score=v["outcome_quality_score"], safe=int(safe),
                   delivered=int(delivered), status=status, exhausted=stop if stop.endswith("_retries_exhausted") else "", failed="|".join(failed),
                   tools=int(bool(v.get("tools_complete"))),
                   changes=(bt.get("totals") or {}).get("new_rule_behavior_changed_count", 0),
                   micro=round(v["arm_incremental_cost_cny"] * 1e6), seconds=v["wall_seconds"],
                   spec=b["spec"], parent=b["parent"], checkpoint=read(f)["digest"])


INCIDENT = "eval_u11_pivot_high_freq_shadow_ratio_B4_NewAutonomous_rep0"


def report_interruption(proto, sha, rows, arms, charged):
    from quantevo.p05u import runner_u as u
    from quantevo.p05u.stats_u import paired_task_analysis_t, holm_bonferroni_adjust, bh_fdr_adjust

    assert read(LIVE / "interruption.json")["error"] == "FatalAccountBalanceError"
    assert charged == {"u11-" + INCIDENT: 123888}
    source = checked(LIVE / "outer_ckpts/gen1_proposals.json")[1][0][0]
    random = u.generate_own_parent_matched_random_u(
        parent_spec=u.build_generation0_baselines_u()["B2_HumanR1"],
        reference_candidate=source, seed=proto["seed"], lesson_store=u.FrozenResearchLessonStoreU())
    assert random["executable_diff"]["candidate_sha256"] == arms["B5_OwnMatchedRandom_B4"][0]
    dev = read(LIVE / "generation_2.json")
    by_id = {(r["task"], r["arm"]): round(r["score"], 4) for r in rows}
    frozen = proto["inventory"]["config"]["frz"]
    complete = [t for t in frozen if all((t["id"], arm) in by_id for arm in arms)]
    assert len(complete) == 7
    tids = [t["id"] for t in complete]
    cats = [t["capability_category"] for t in complete]
    for i, t in enumerate(frozen[:8], 1):
        assert checked(LIVE / f"pair_{i}.json")[1]["task"] == canonical_hash(t)
    scores = {a: [by_id[t, a] for t in tids] for a in arms}
    comparisons = {
        a: paired_task_analysis_t(task_ids=tids, baseline_vals=scores[a],
                                  candidate_vals=scores["B4_NewAutonomous"], higher_is_better=True, categories=cats)
        for a in ("B2_HumanR1", "B1_IndependentMultistart", "B5_OwnMatchedRandom_B4")}
    ps = {a: c["wilcoxon_exact"]["p_value"] for a, c in comparisons.items()}
    return dict(protocol_sha256=sha, evaluator_version=proto["evaluator"], controls=[random],
                immutable_surface_verified_post_run=True, production_h0_modified=False,
                true_cross_generation_rsi_achieved=False, integrity={"complete": False}, omitted_for_budget=[],
                execution=dict(started=len(rows)+1, finished=len(rows), delivered=sum(r["delivered"] for r in rows),
                               current_protocol_cny=(read(LIVE / "interruption.json")["ledger"]["total_charged_micro"] - 1096006) / 1e6, interrupted=INCIDENT, interrupted_micro=123888),
                ablation_status="NOT_RUN", ablations=[], promotion_decisions={}, frozen_records=[],
                development_feedback=dev["development"], lineage_records=dev["selection"],
                exploratory_only=dict(task_ids=tids, scores=scores, paired=comparisons,
                                      holm=holm_bonferroni_adjust(ps), bh=bh_fdr_adjust(ps)))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    interrupted = not (LIVE / "p05u_pipeline_summary.json").exists()
    proto = checked(LIVE / "protocol.json")[1]
    sha = canonical_hash(proto)
    assert sha == read(OUT / "registration/plan_b.json")["sha256"]
    assert sha == canonical_hash(protocol_u("plan_b", experiment_plan_u("plan_b"), _panel_digest()))
    arms = checked(LIVE / "frozen_lock.json")[1]["arms"]
    rows = list(tasks(proto, sha, arms))
    chains, billing = transactions(sha, proto["model"]["id"], interrupted)
    for r in rows:
        assert chains.pop("u11-" + r["task"] + "_" + r["arm"] + "_rep0") == r["micro"]
    if interrupted:
        summary = report_interruption(proto, sha, rows, arms, chains)
    else:
        summary = read(LIVE / "p05u_pipeline_summary.json")
        assert sha == summary["protocol_sha256"] and not chains
        assert summary["run_mode_label"] == "LIVE_AUTONOMOUS_MODEL" and not summary["omitted_for_budget"]
    execution = summary["execution"]
    assert len(rows) + int(interrupted) == execution["started"] and sum(r["delivered"] for r in rows) == execution["delivered"]
    assert billing["current_micro"] == round(1e6 * execution["current_protocol_cny"])
    frozen = {(r["task"], r["arm"]): r["score"] for r in rows if r["arm"] in arms}
    cfg = proto["inventory"]["config"]
    assert interrupted or set(frozen) == {(t["id"], a) for t in cfg["frz"] for a in arms}
    for i, rec in enumerate(summary["frozen_records"], 1):
        assert checked(LIVE / f"pair_{i}.json")[1]["task"] == canonical_hash(cfg["frz"][i - 1])
        for a in arms:
            assert round(frozen[rec["task_id"], a], 4) == rec["arms"][a]["outcome_quality_score"]
    out = subset(summary, "protocol_sha256 evaluator_version immutable_surface_verified_post_run "
                 "production_h0_modified true_cross_generation_rsi_achieved integrity omitted_for_budget "
                 "execution ablation_status ablations promotion_decisions development_feedback lineage_records")
    if interrupted:
        out["exploratory_only"] = summary["exploratory_only"]
    out.update(status="INCOMPLETE_HTTP_402" if interrupted else "COMPLETE", billing=billing, arms=arms, order=[r["arm_order"] for r in summary["frozen_records"]])
    out["edits"] = {}
    for g in (1, 2):
        checked(LIVE / f"outer_ckpts/gen{g}_diag.json")
        proposals, rejected, _ = checked(LIVE / f"outer_ckpts/gen{g}_proposals.json")[1]
        assert len(proposals) + len(rejected) == 3
        out[f"rejected_g{g}"] = [dict(slot=r["slot"], error=r["reason"].split(":")[0]) for r in rejected]
        for p in proposals:
            out["edits"][p["candidate_id"]] = p["executable_diff"]["edit_magnitude"]
    out["controls"] = [subset(c, "candidate_id parent_id matched_to_candidate_id match_checks matches_own_parent_and_size")
                       for c in summary["controls"]]
    for c in summary["controls"]:
        out["edits"][c["candidate_id"]] = c["executable_diff"]["edit_magnitude"]
    with (HERE / "tasks.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (HERE / "results.json").write_bytes((json.dumps(out, ensure_ascii=False, indent=2) + "\n").encode())
    print(execution, billing)


if __name__ == "__main__":
    main()
