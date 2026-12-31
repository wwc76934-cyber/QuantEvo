"""Post-run read-only checks and aggregate export. No model and no holdout opening."""
import json
import sqlite3
from contextlib import closing
from quantevo.p05x import runner as x
from quantevo.p05x.review import decode
from quantevo.p05x.recompute import verify
from quantevo.p05v.evaluation import receipt_valid

read = x.read
hash_value = x.u.canonical_hash


def checked(path):
    record = read(path)
    assert record["key"]==hash_value(record["binding"])
    assert record["digest"]==hash_value(record["value"])
    return record["binding"],record["value"]


def audit():
    if not __debug__:
        raise RuntimeError("assertions required")
    cfg = x.plan()
    sha,reg = x.registered(cfg)
    assert reg==read(x.OUT/"registration.json")
    home = x.LAB/"paired"/sha
    binding,probe = checked(home/"probe.json")
    assert binding==dict(protocol=sha) and probe["passed"]
    assert read(home/"acceptance.json")==dict(protocol=sha,probe=x.digest(home/"probe.json"))
    _,corrections = checked(home/"repairs.json")
    results = read(home/"results.json")
    rows = results["rows"]
    assert results["protocol"]==sha and results["summary"]==x.summarize(rows)
    assert [(r["task"],r["arm"]) for r in rows]==cfg["order"]
    with closing(sqlite3.connect((x.LAB/"ledger.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory = sqlite3.Row
        tickets = list(db.execute("SELECT * FROM tickets ORDER BY rowid"))
    assert sum(t["charged_micro"] for t in tickets)==results["ledger"]["total_charged_micro"]<=x.CAP*1000000
    requests = {}
    for t in tickets:
        assert t["model"]==x.MODEL and not t["enable_thinking"] and not t["reasoning_tokens"]
        assert (t["state"]=="settled" and t["observed_model"]==x.MODEL or
                t["state"]=="uncertain_interrupted" and t["charged_micro"]==t["reserved_micro"])
        requests.setdefault(t["run_id"],[]).append(t)
    for uid,items in requests.items():
        if uid.startswith("v-"+sha[:12]+"-"):
            folder = home
        else:
            assert items[0]["chain_id"].startswith("probe_")
            folders = list(home.parent.glob(uid.split("-")[1]+"*"))
            assert len(folders)==1
            folder = folders[0]
        b,(resp,cost) = checked(folder/"calls"/(hash_value(uid)+".json"))
        assert b["uid"]==uid and b["protocol"]==folder.name and items[-1]["state"]=="settled"
        assert all(t["chain_id"]==b["chain"] and t["role"]==b["role"] for t in items)
        assert sum(t["charged_micro"] for t in items)==round(cost*1e6)
        assert resp["settlement"]["attempt_index"]==len(items)
    exports = []
    tasks = {t.name:t for t in x.TASKS}
    independent = None
    for row in rows:
        task = tasks[row["task"]]
        arm = row["arm"]
        rid = f"{task.name}_{arm}_rep0"
        work = home/rid
        binding,original = checked(work/"completed.json")
        assert binding==dict(task=cfg["tasks"][task.name],protocol=sha,arm=arm,parent=cfg["parent"])
        assert all(row[k]==v for k,v in original.items())
        assert checked(work/"elapsed.json")[1]==row["seconds"]
        assert all(x.digest(home/k)==v for k,v in row["artifacts"].items())
        local = [t for t in tickets if t["chain_id"]==rid]
        assert len(local)==row["calls"] and sum(t["charged_micro"] for t in local)==row["micro"]
        pub = {k:v for k,v in row.items() if k!="artifacts"}
        pub["checkpoint"] = hash_value(original)
        pub["tickets"] = [dict(role=t["role"],state=t["state"],micro=t["charged_micro"]) for t in local]
        exports.append(pub)
        if not (work/"research.json").exists():
            assert not row["delivered"] and row["outcome"]=="EVAL_ERROR"
            continue
        f = read(work/"research.json")
        tree = read(work/"trees"/(rid+"_tree.json"))
        assert tree["goal"]==task.question
        pub["candidates"] = [dict(id=n["experiment_id"],parent=n["parent_id"],main=n["formula_main"],
                                 control=n["formula_challenge"],explore=n["main_result"].get("full_ic"))
                             for n in tree["nodes"]]
        e,log,raw = f["evidence"],f["audit"],f["record"]
        sealed = home/"vault"/(rid+"_sealed.json")
        assert sealed.exists()==(e is not None and task.split=="frozen")
        if e is None:
            assert not row["delivered"]
            continue
        assert decode(log["raw"])==log
        if row["delivered"]:
            assert receipt_valid(e) and log["outcome"]=="PASS" and row["supported"]
        pub["review"] = dict(outcome=log["outcome"],errors=log["errors"],steps=log["steps"])
        pub["report_sha"] = x.digest(work/"reports"/(rid+"_report.md"))
        if sealed.exists():
            packet = read(sealed)
            assert e==packet["result"] and packet["integrity_meta"]["protocol_sha256"]==sha
            lock = packet["lock"]
            assert lock["question"]==task.question and lock["main_expr"]==raw["selected_formula_main"]
            assert lock["challenge_expr"]==raw["selected_formula_challenge"]
            pub["stats"] = {k:e["main"][k] for k in "mean_ic nw_t10 full_ic full_ctrl_t10 days coverage".split()}
            pub["control_ic"] = e["challenge"]["mean_ic"]
            pub["costs"] = {k:e["backtest"][k] for k in "turnover excess_0x excess_1x excess_2x".split()}
    # First available A2 measurement by fixed task order, independent of returns or final review.
    for task in x.TASKS:
        if task.split!="frozen" or task.contract.main is None:
            continue
        file = home/"vault"/(task.name+"_A2_rep0_sealed.json")
        if file.exists():
            pack = read(file)
            lock = pack["lock"]
            independent = verify(x.Engine(vault_dir=home/"vault",repo_root=x.ROOT),task,pack["result"],
                                 lock["main_expr"],lock["challenge_expr"],lock["history"],lock["min_names"])
            break
    return dict(protocol=sha,probe=probe["metrics"],corrections=corrections,summary=results["summary"],
                costs=results["ledger"]["total_charged_micro"],independent=independent,rows=exports)


if __name__=="__main__":
    x.u._write_json(x.OUT/"live_results.json",audit())
