"""Read-only audit of the completed E_V-1.0 experiment. No model calls or split openings."""
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import asdict

from quantevo.p05u import canonical_hash
from quantevo.p05r.evaluator_r import score_candidate_r
from quantevo.p05v.runner import LAB, OUT, TASKS, MODEL, digest, plan, summarize
from quantevo.p05v.evaluation import receipt_valid
from quantevo.p05v.intent import inspect_pair


def read(p):
    return json.loads(p.read_bytes())


def checkpoint(path):
    item = read(path)
    assert canonical_hash(item["value"]) == item["digest"]
    assert canonical_hash(item["binding"]) == item["key"]
    return item["binding"], item["value"]


def rank(node):
    m = node["main_result"]
    return score_candidate_r(dict(mean_ic=m.get("mean_ic"), full_ic=m.get("full_ic"),
                                  full_ctrl_t10=m.get("full_ctrl_t10"),
                                  excess_1x=node["backtest_result"].get("excess_1x")))


def main():
    if not __debug__:
        raise RuntimeError("audit requires assertions")
    cfg = plan()
    sha = canonical_hash(cfg)
    assert sha == read(OUT / "registration.json")["sha"]
    folder = LAB / "paired" / sha
    result = read(folder / "results.json")
    rows = result["rows"]
    assert sha == result["protocol"] and cfg["order"] == [(r["task"], r["arm"]) for r in rows]
    assert result["summary"] == summarize(rows)
    with closing(sqlite3.connect((LAB / "ledger.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        tickets = list(db.execute("select * from tickets order by rowid"))
    calls, chains = defaultdict(list), Counter()
    for t in tickets:
        calls[t["run_id"]].append(t)
        chains[t["chain_id"]] += t["charged_micro"]
        assert t["model"] == MODEL and t["enable_thinking"] == 0
        if t["state"] == "settled":
            assert t["observed_model"] == MODEL and t["reasoning_tokens"] == 0
        else:
            assert t["state"] == "uncertain_interrupted" and t["charged_micro"] == t["reserved_micro"]
    billing = dict(start=tickets[0]["created_utc"], end=tickets[-1]["settled_utc"], requests=len(calls),
                   attempts=len(tickets), total_micro=sum(chains.values()), states={})
    for state in sorted({t["state"] for t in tickets}):
        group = [t for t in tickets if t["state"] == state]
        billing["states"][state] = dict(count=len(group), micro=sum(t["charged_micro"] for t in group))
    assert billing["total_micro"] == result["ledger"]["total_charged_micro"] <= 4_000_000
    for p in (folder / "calls").glob("*.json"):
        b, (response, cost) = checkpoint(p)
        assert canonical_hash(b["uid"]) == p.stem and b["protocol"] == sha
        attempts = calls.pop(b["uid"])
        assert all(t["chain_id"] == b["chain"] and t["role"] == b["role"] for t in attempts)
        assert response["settlement"]["attempt_index"] == len(attempts)
        assert response["status"] == "ok" and response["settlement"]["state"] == "settled"
        assert round(cost * 1e6) == sum(t["charged_micro"] for t in attempts)
    assert not calls
    tasks = {t.name: t for t in TASKS}
    output = []
    for row in rows:
        task, arm = tasks[row["task"]], row["arm"]
        rid = f"{task.name}_{arm}_rep0"
        work = folder / rid
        binding, rec = checkpoint(work / "completed.json")
        assert binding == dict(protocol=sha, task=canonical_hash(asdict(task)), arm=arm, parent=cfg["parent"])
        assert all(row[k] == v for k, v in rec.items())
        assert checkpoint(work / "elapsed.json")[1] == row["seconds"]
        assert chains.pop(rid) == row["micro"]
        assert sum(t["chain_id"] == rid for t in tickets) == row["calls"]
        for path, expected in row["artifacts"].items():
            assert digest(folder / path) == expected
        published = {k: v for k, v in row.items() if k != "artifacts"}
        published["checkpoint"] = canonical_hash(rec)
        research = read(work / "research.json")
        tree = read(work / "trees" / f"{rid}_tree.json")
        assert tree["goal"] == task.question and tree["research_id"] == rid
        nodes = tree["nodes"]
        ranked = sorted(nodes, key=rank, reverse=True)[:2]
        published["node_intent"] = {n["experiment_id"]: inspect_pair(task.contract, n["formula_main"], n["formula_challenge"])
                                    for n in nodes}
        published["shortlist"] = [n["experiment_id"] for n in ranked]
        assert [published["node_intent"][i] for i in published["shortlist"]] == [
            q["intent_status"] for q in research["checks"]]
        published["normalizations"] = len(research["normalizations"])
        raw = research["record"]
        published["selected"] = raw.get("selected_experiment_id")
        sealed = folder / "vault" / (rid + "_sealed.json")
        e = research["evidence"]
        assert sealed.exists() == (task.split == "frozen" and e is not None)
        if sealed.exists():
            packet = read(sealed)
            assert packet["result"] == e and packet["integrity_meta"]["protocol_sha256"] == sha
            assert packet["lock"]["question"] == task.question
            assert packet["lock"]["main_expr"] == raw["selected_formula_main"]
            assert packet["lock"]["challenge_expr"] == raw["selected_formula_challenge"]
            assert receipt_valid(e) and e["sample_split"] == "sealed_holdout"
            published["held_out"] = dict(
                main=raw["selected_formula_main"], control=raw["selected_formula_challenge"],
                stats={k: e["main"][k] for k in "mean_ic nw_t10 full_ic full_ctrl_t10 partial_ic coverage days corr_log_float_mv corr_vol10 corr_rolling_beta60".split()},
                control_ic=e["challenge"]["mean_ic"],
                costs={k: e["backtest"][k] for k in "turnover excess_0x excess_1x excess_2x".split()},
                verdict=e["verdict"], fingerprint=e["receipt_fingerprint"],
                report_sha=digest(work / "reports" / f"{rid}_report.md"),
                review=raw["independent_review"]["passed"],
                claim_errors=[a["code"] for a in raw["claims_validation"]["errors"]])
        output.append(published)
    assert not chains
    public = dict(protocol=sha, mode="LIVE", billing=billing, summary=result["summary"], rows=output)
    (OUT / "live_results.json").write_bytes((json.dumps(public, indent=2, allow_nan=False)+"\n").encode())
    print(billing)


if __name__ == "__main__":
    main()
