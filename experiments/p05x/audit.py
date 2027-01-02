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


def audit(*, interim=False):
    if not __debug__:
        raise RuntimeError("assertions required")
    cfg = x.plan()
    sha,reg = x.registered(cfg)
    assert reg==read(x.OUT/"registration.json")
    home = x.LAB/"paired"/sha
    binding,probe = checked(home/"probe.json")
    assert binding==dict(protocol=sha) and probe["passed"]
    assert checked(home/"acceptance.json")[1]==dict(protocol=sha,probe=x.digest(home/"probe.json"))
    _,corrections = checked(home/"repairs.json")
    return check_runs(x,cfg,sha,probe["metrics"],corrections,"A2",interim)


def check_runs(x,cfg,sha,probe,corrections,trial_arm,interim,*,interruption=None):
    """Read-only common ticket, receipt, report and independent computation audit."""
    if not __debug__:
        raise RuntimeError("assertions required")
    home = x.LAB/"paired"/sha
    results = read(home/("progress.json" if interim else "results.json"))
    if interim:
        assert not (home/"results.json").exists()
        results["protocol"] = sha
    rows = results["rows"]
    if interim:
        for r in rows:
            if interruption and r==interruption:
                continue
            if r["outcome"]=="TRANSPORT_ERROR" and "failed_uid" not in r:
                saved = home/(r["task"]+"_"+r["arm"]+"_rep0")/"completed.json"
                _,record = checked(saved)
                assert (record["task"],record["arm"],record["outcome"])==(r["task"],r["arm"],r["outcome"])
                r.update(record)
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
                t["state"]=="rejected_http_429" and t["charged_micro"]==0 or
                interruption and t["state"]=="uncertain_http_402" and t["charged_micro"]==t["reserved_micro"] or
                t["state"]=="uncertain_interrupted" and t["charged_micro"]==t["reserved_micro"])
        requests.setdefault(t["run_id"],[]).append(t)
    for uid,items in requests.items():
        if interruption and items[-1]["state"]=="uncertain_http_402":
            assert len(items)==1 and items[0]["chain_id"]==interruption["task"]+"_"+interruption["arm"]+"_rep0"
            assert items[0]["role"]=="live_x_propose" and items[0]["attempt_index"]==1
            assert not (home/"calls"/(hash_value(uid)+".json")).exists()
            continue
        if items[-1]["state"]=="rejected_http_429":
            assert len(items)==3 and all(t["state"]=="rejected_http_429" for t in items)
            assert any(row.get("failed_uid")==uid and row["outcome"]=="TRANSPORT_ERROR" for row in rows)
            assert not (home/"calls"/(hash_value(uid)+".json")).exists()
            continue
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
        if interim and row["outcome"]=="NOT_STARTED":
            exports.append(row)
            continue
        if interruption and row==interruption:
            local=[t for t in tickets if t["chain_id"]==rid]
            assert len(local)==row["calls"] and sum(t["charged_micro"] for t in local)==row["micro"]
            assert local[-1]["state"]=="uncertain_http_402" and not (work/"completed.json").exists()
            assert not (home/"vault"/(rid+"_sealed.json")).exists()
            exports.append(dict(row,tickets=[dict(role=t["role"],state=t["state"],micro=t["charged_micro"]) for t in local]))
            continue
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
            assert not row["delivered"] and row["outcome"] in {"EVAL_ERROR","TRANSPORT_ERROR"}
            if row["stage"]=="claims":
                packet = read(home/"vault"/(rid+"_sealed.json"))
                assert packet["lock"]["research_id"]==rid and packet["lock"]["question"]==task.question
                assert packet["integrity_meta"]["protocol_sha256"]==sha
                result = packet["result"]
                assert result["receipt_fingerprint"]==row["receipt"] and receipt_valid(result)
                pub["interrupted_main"] = packet["lock"]["main_expr"]
                pub["interrupted_control"] = packet["lock"]["challenge_expr"]
                pub["stats"] = {k:result["main"][k] for k in "mean_ic nw_t10 full_ic full_ctrl_t10 days coverage".split()}
                pub["costs"] = {k:result["backtest"][k] for k in "turnover excess_0x excess_1x excess_2x".split()}
            continue
        f = read(work/"research.json")
        tree = read(work/"trees"/(rid+"_tree.json"))
        assert tree["goal"]==task.question
        pub["attempt_log"] = [{k:a.get(k) for k in ("round_index","retry_index","status","linked_experiment_id")}
                              for a in tree["attempts"]]
        pub["checks"] = [{k:q.get(k) for k in ("verdict","computation_verified","w_screen")} for q in f["checks"]]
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
        pub["validation_ic"] = raw["validation_full_ic"]
        pub["claim_codes"] = [m["code"] for m in raw["claims_validation"]["errors"]]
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
    # First available treatment measurement by fixed task order, independent of returns or final review.
    for task in x.TASKS:
        if task.split!="frozen" or task.contract.main is None:
            continue
        file = home/"vault"/(task.name+f"_{trial_arm}_rep0_sealed.json")
        if file.exists():
            pack = read(file)
            lock = pack["lock"]
            independent = verify(x.Engine(vault_dir=home/"vault",repo_root=x.ROOT),task,pack["result"],
                                 lock["main_expr"],lock["challenge_expr"],lock["history"],lock["min_names"])
            break
    states = sorted({t["state"] for t in tickets})
    billing = {state:dict(count=sum(t["state"]==state for t in tickets),
                          micro=sum(t["charged_micro"] for t in tickets if t["state"]==state))
               for state in states}
    return dict(protocol=sha,interim=interim,billing=billing,probe=probe,corrections=corrections,summary=results["summary"],
                costs=results["ledger"]["total_charged_micro"],independent=independent,rows=exports)


if __name__=="__main__":
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument("--interim",action="store_true")
    result = audit(interim=cli.parse_args().interim)
    (x.OUT/"live_results.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
    print(result["billing"],"interim",result["interim"])
