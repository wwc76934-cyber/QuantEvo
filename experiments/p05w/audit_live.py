"""Read-only audit of the completed E_W-1.0 experiment. No model calls or split openings."""
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import asdict

from quantevo.p05u import canonical_hash
from quantevo.p05w.agent import assess_pair
from quantevo.p05w.decision import Candidate, decide
from quantevo.p05w.review import CHECKS, check, facts
from quantevo.p05w.runner import LAB, OUT, TASKS, MODEL, digest, plan, summarize
from quantevo.p05v.evaluation import receipt_valid



def read(p):
    return json.loads(p.read_bytes())


def checkpoint(path):
    item = read(path)
    assert canonical_hash(item["value"]) == item["digest"]
    assert canonical_hash(item["binding"]) == item["key"]
    return item["binding"], item["value"]


def review_diagnostic(audit):
    """Describe schema losses separately. Never alter the registered grade."""
    anchor, obj = audit["anchor"], audit["judgment"]
    assert audit["passed"] == check(obj, anchor)
    if not isinstance(obj, dict):
        obj = {}
    expected = dict(high=anchor["primary"]["high"], kind=anchor["primary"]["kind"],
                    **{k: anchor[k] for k in ("actual", "net", "verdict")})
    observed = {k: obj[k] for k in expected if k in obj}
    result = dict(missing=sorted(expected.keys()-observed.keys()),
                  conflicts=[k for k in observed if observed[k] != expected[k]],
                  rejected=[k for k in CHECKS if obj.get(k) is False],
                  invalid_flags=[k for k in CHECKS if type(obj.get(k)) is not bool],
                  issue_count=len(obj["issues"]) if isinstance(obj.get("issues"), list) else None)
    # Only describe unique, fully populated field sets. No inference from natural language.
    def find(item):
        if isinstance(item, dict):
            if expected.keys() <= item.keys():
                yield {k: item[k] for k in expected}
            for v in item.values():
                yield from find(v)
        if isinstance(item, list):
            for v in item:
                yield from find(v)
    groups = list(find(obj))
    result["nested_only"] = (not observed and groups == [expected]
                             and check({**obj, **groups[0]}, anchor))
    return result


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
    assert billing["total_micro"] == result["ledger"]["total_charged_micro"] <= cfg['cap_cny'] * 1_000_000
    for p in (folder / "calls").glob("*.json"):
        b, (response, cost) = checkpoint(p)
        assert canonical_hash(b["uid"]) == p.stem and b["protocol"] == sha
        attempts = calls.pop(b["uid"])
        assert all(t["chain_id"] == b["chain"] and t["role"] == b["role"] for t in attempts)
        assert response["settlement"]["attempt_index"] == len(attempts)
        assert response["status"] == "ok" and response["settlement"]["state"] == "settled"
        assert round(cost * 1e6) == sum(t["charged_micro"] for t in attempts)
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
        published["tickets"] = [
            dict(role=t["role"], attempt=t["attempt_index"], state=t["state"], micro=t["charged_micro"])
            for t in tickets if t["chain_id"] == rid]
        if row["status"] == "TRANSPORT_EXHAUSTED":
            incident = read(work / "transport_failure.json")
            attempts = calls.pop(incident["uid"])
            assert len(attempts) == incident["attempts"] == cfg["max_transport_retries"] + 1
            assert all(t["chain_id"] == rid and t["state"] == "uncertain_interrupted"
                       and "UNEXPECTED_EOF_WHILE_READING" in t["note"] for t in attempts)
            assert incident["micro"] == row["micro"] and not row["delivered"]
            assert not (folder / "vault" / (rid + "_sealed.json")).exists()
            published["incident"] = incident
            output.append(published)
            continue
        if row.get("error"):
            assert not row["delivered"]
            output.append(published)
            continue
        research = read(work / "research.json")
        tree = read(work / "trees" / f"{rid}_tree.json")
        assert tree["goal"] == task.question and tree["research_id"] == rid
        nodes = tree["nodes"]
        items = [Candidate.from_node(n) for n in nodes]
        assert row["judgments"] == {c.key: assess_pair(task, c.main, c.control) for c in items}
        assert row["ablations"] == {s: decide(task.question, items, s)[0] for s in ("S0","S1","S2")}
        assert row["shortlist"] == row["ablations"]["S2" if arm == "A2" else "S0"]
        assert [row["judgments"][k] for k in row["shortlist"]] == [q["w_screen"] for q in research["checks"]]
        assert row["lineage"] == decide(task.question, items, "S2" if arm == "A2" else "S0")[1]
        published["proposals"] = [
            {k: a[k] for k in ("round_index", "retry_index", "status", "parent_id", "linked_experiment_id")}
            for a in tree["attempts"]]
        published["checks"] = [{k:q[k] for k in ("verdict","computation_verified","w_screen")}
                               for q in research["checks"]]
        families = [c.family for c in items]
        published["nodes"] = [
            dict(id=c.key, family=families.index(c.family), main=c.main, control=c.control, score=c.score,
                 full_ic=n["main_result"].get("full_ic"), net=n["backtest_result"].get("excess_1x"))
            for n, c in zip(nodes, items)]
        published["normalizations"] = len(research["normalizations"])
        raw = research["record"]
        published["selected"] = raw.get("selected_experiment_id")
        sealed = folder / "vault" / (rid + "_sealed.json")
        e = research["evidence"]
        assert sealed.exists() == (task.split == "frozen" and e is not None)
        if e is not None:
            published["validation_full_ic"] = raw["validation_full_ic"]
            published["tools_complete"] = raw["tools_complete"]
            if research["discovery"]:
                published["discovery_review"] = {
                    k: {f: v[f] for f in ("valid", "recognized", "adjusted")}
                    for k,v in research["discovery"].items()}
            audit = research["audit"]
            assert facts(raw["selected_formula_main"], raw["selected_formula_challenge"], e) == audit["anchor"]
            published["review_diagnostic"] = review_diagnostic(audit)
            assert row["semantic"] == audit["passed"]
            assert row["delivered"] == (row["pre_review"] and row["semantic"])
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
    assert not chains and not calls
    result['summary']['discovery'] = [r for r in output if r['mode'] == 'B']
    public = dict(protocol=sha, mode="LIVE", billing=billing, summary=result["summary"], rows=output)
    (OUT / "live_results.json").write_bytes((json.dumps(public, indent=2, allow_nan=False)+"\n").encode())
    print(billing)


if __name__ == "__main__":
    main()
