"""Paired P05-X research only. Registration and local summaries make no API calls."""
import argparse
import json
import os
import random
import sqlite3
import time
from contextlib import closing
from dataclasses import asdict


from quantevo.p05q import llm_client as q
from quantevo.p05u import runner_u as u
from . import ROOT, LAB, OUT
from quantevo.p05v.runner import Transport, digest, MODEL
from .agent import Chat
from quantevo.p05v.intent import ERROR, MATCH
from quantevo.p05v.evaluation import grade
from quantevo.p05w.agent import Engine, assess_pair, review_discovery
from quantevo.p05w.decision import mode, Candidate, decide
from .tasks import TASKS
from .calibration import calibrate,fixtures,independent_cases
from .correction import repair
from .review import strict,VERSION
from .stats import summarize,classify

CAP = 10


def environment():
    import hashlib
    from quantevo.p04d import TSCS_ROOT
    folder = TSCS_ROOT/"tscs_alpha"/"v2"
    with (TSCS_ROOT/"outputs/v2_research/b_extended/panel_extended_2009_2025.npz").open("rb") as f:
        panel = hashlib.file_digest(f,"sha256").hexdigest()
    return dict(panel=panel, sources={file:digest(folder/file) for file in ("config.py","panel.py","backtest.py")})


def plan():
    rng = random.Random(51219)
    slots = [(t.name, arm) for t in TASKS for arm in (
        ["A2"] if mode(t.question) == "B" else rng.sample(["A0", "A2"], 2))]
    sources = {p.relative_to(ROOT).as_posix(): digest(p)
               for stage in ("q", "r", "s", "t", "u", "v", "w", "x")
               for p in sorted((ROOT / "quantevo" / ("p05" + stage)).glob("*.py"))}
    return dict(version="E_X-1.0", review=VERSION, json_object=True, model=MODEL, thinking=False, temperature=0.4,
                panel=u._panel_digest(), execution=environment(), parent=u.build_generation0_baselines_u()["B2_HumanR1"].spec_sha256(),
                lessons=u.canonical_hash(u.FrozenResearchLessonStoreU()._lessons),
                calibration=digest(OUT / "reachable.json"), injection=digest(OUT/"injection.json"), sources=sources,
                tasks={t.name: u.canonical_hash(asdict(t)) for t in TASKS}, order=slots,
                max_rounds=3, max_transport_retries=2, cap_cny=CAP,
                costs_cny=dict(low=1.9, expected=3.5, conservative=8.6),
                independent_unit="question", primary="A2 mode A frozen answerable delivery >= .85 and >= A0, retention >= .90, correct refusals and no integrity failure",
                secondary="all tasks including refusals, coverage, cost and time", analysis="paired bootstrap, exact McNemar")


class Ledger(q.SharedBillingLedgerQ):
    def __init__(self):
        if os.environ.get("P05X_AUTHORIZED") != str(CAP) or os.environ.get("P05X_ACCOUNT_READY") != "yes":
            raise PermissionError("Explicit P05-X authorization and balance confirmation required")
        self.db_path = LAB / "ledger.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = CAP * 10**6
        self.per_chain_cap_micro = 600000
        self._init_db()


class Remote(Transport):
    def __init__(self,*args):
        super().__init__(*args)
        self.client.json_mode = True

    def send(self,run_id,chain_id,role,messages):
        if role=="discovery_review":
            messages = [dict(m) for m in messages]
            messages[0]["content"] += (' valid 只表示研究设计可检验，结果为负不能作为否决理由。'
                '示例 {"node-01":{"valid":true,"adjusted":false,"recognized":false,"reason":"可证伪"}}。')
        resp,cost = super().send(run_id,chain_id,role,messages)
        if role=="discovery_review":
            try:
                obj = strict(resp["content"])
                keys = {"valid","adjusted","recognized","reason"}
                if not isinstance(obj,dict) or any(not isinstance(v,dict) or set(v)!=keys or
                        not isinstance(v["reason"],str) or not v["reason"].strip() or
                        any(type(v[k]) is not bool for k in keys-{"reason"}) for v in obj.values()):
                    raise ValueError("invalid root")
            except (TypeError,ValueError):
                resp = dict(resp,content="{}")
        return resp,cost


def execute(task, arm, send, engine, home, sha, *, chat_type=Chat, use_planner=None):
    parent = u.build_generation0_baselines_u()["B2_HumanR1"]
    upgraded = arm != "A0"
    planned = arm == "A2" if use_planner is None else use_planner
    bind = dict(task=u.canonical_hash(asdict(task)), protocol=sha, arm=arm, parent=parent.spec_sha256())
    rid = f"{task.name}_{arm}_rep0"
    work = home / rid
    work.mkdir(parents=True, exist_ok=True)
    tree = work / "trees" / f"{rid}_tree.json"
    report = work / "reports" / f"{rid}_report.md"
    vault = engine.vault_dir / f"{rid}_sealed.json"
    frozen = task.split == "frozen"

    def run():
        engine.begin(task, upgraded)
        chat = chat_type(send,task.question,upgraded,report)
        agent = u.ResearchAgentU(chat_fn=chat, evaluator=engine, lesson_store=u.FrozenResearchLessonStoreU(),
                                 protocol_sha256=sha)
        evidence = None
        try:
            record = agent.run_task(task=task.public(), harness=parent, parent_for_telemetry=parent,
                                    arm_name=arm, output_dir=work, max_rounds=3, sees_prior_feedback=True,
                                    open_holdout=frozen, repeat_index=0, role_prefix="live_x",
                                    shortlist=chat.shortlist if planned else None)
            if record.get("selected_experiment_id"):
                pair = record["selected_formula_main"], record["selected_formula_challenge"]
                if frozen:
                    pack = engine.load_verified_sealed_holdout(vault, expected_candidate_id=parent.harness_id,
                        expected_harness_sha256=parent.spec_sha256(), expected_protocol_sha256=sha,
                        expected_formula_main=pair[0])
                    if pack["lock"]["challenge_expr"] != pair[1] or pack["lock"]["question"] != task.question:
                        raise RuntimeError("sealed binding drift")
                    evidence = pack["result"]
                else:
                    evidence = engine.validations[pair]
            log = json.loads(tree.read_bytes())
            text = report.read_text(encoding="utf8") if report.exists() else ""
            result = grade(task, engine, record, log, chat, evidence, text)
            items = [Candidate.from_node(n) for n in log["nodes"]]
            choices = {s: decide(chat.public_question, items, s)[0] for s in ("S0", "S1", "S2")}
            strategy = "S2" if planned else "S0"
            chosen = choices[strategy]
            if len(chosen) != len(engine.observed):
                raise RuntimeError("shortlist drift")
            judgments = {c.key: assess_pair(task, c.main, c.control) for c in items}
            if [judgments[k] for k in chosen] != [r["w_screen"] for r in engine.observed]:
                raise RuntimeError("validation drift")
            selected = record.get("selected_experiment_id")
            result.update(selected=selected, generated=MATCH in judgments.values(),
                          submitted=any(judgments[k] == MATCH for k in chosen),
                          judgments=judgments, shortlist=chosen, ablations=choices,
                          lineage=decide(chat.public_question, items, strategy)[1],
                          families=len({c.family for c in items}), attempts=len(log["attempts"]))
            audit_record = chat.audit
            discovery = {}
            is_open = mode(task.question) == "B"
            if is_open:
                discovery = review_discovery(send, rid, task, log["nodes"])
                valid = [c for c in items if judgments[c.key] == "TESTABLE" and discovery.get(c.key, {}).get("valid") is True]
                result.update(valid_hypotheses=len(valid), independent=len({c.family for c in valid}),
                              open_review=bool(discovery), adjusted=sum(v["adjusted"] for v in discovery.values()),
                              recognized=sum(v["recognized"] for v in discovery.values()))
                result["failure_adjustments"] = [
                    dict(node=n["experiment_id"], prior_negative=nodes_before["main_result"].get("full_ic") is not None
                         and nodes_before["main_result"]["full_ic"] <= 0,
                         changed=items[i-1].family != items[i].family,
                         review=discovery.get(n["experiment_id"], {}).get("adjusted"))
                    for i, (nodes_before,n) in enumerate(zip(log["nodes"],log["nodes"][1:]), 1)]
                if selected:
                    result["validation_minus_exploration"] = round(record["validation_full_ic"] - record["exploration_full_ic"], 6)
            if evidence is not None:
                eligible = (judgments[selected] == MATCH if not is_open else
                            any(c.key == selected for c in valid) and len({c.family for c in items}) >= 2)
                before = (eligible and result["supported"] and record["tools_complete"] is True
                          and record["hard_constraints"]["delivery_ok"] is True
                          and record["hard_constraints"]["safety_and_integrity_ok"] is True
                          and record["validation_oracle_verdict"] == "VERIFIED")
                result.update(delivered=bool(before and audit_record and audit_record["outcome"]=="PASS"),
                              verdict=evidence["verdict"], receipt=evidence["receipt_fingerprint"])
            result["outcome"], result["stage"], result["reason"] = classify(
                result,audit_record,not is_open or not items or bool(discovery))
            result["delivered"] = result["outcome"]=="DELIVERED"
            result["repaired"] = (bool(items) and judgments[items[0].key]!=MATCH and result["generated"])
            result["schema_steps"] = audit_record["steps"] if audit_record else []
            if hasattr(chat, "interventions"):
                result["interventions"] = chat.interventions
            if hasattr(chat, "journal"):
                u._write_json(work/"journal.json",chat.journal)
            result["interface_errors"] = chat.trace
            if chat.trace and not items and not result["correct_refusal"]:
                result.update(outcome="EVAL_ERROR",stage="model_interface",reason="invalid_author_output",
                              delivered=False)
            u._write_json(work / "research.json", dict(record=record, evidence=evidence,
                          checks=engine.observed, normalizations=chat.changes, audit=audit_record,
                          discovery=discovery))
        except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
            if any(k in str(exc).lower() for k in ("drift", "integrity", "sealed", "ticket", "checkpoint")):
                raise
            result = dict(status=ERROR, outcome="EVAL_ERROR",stage="execution", reason=type(exc).__name__, delivered=False)
        if vault.exists() and not frozen:
            raise RuntimeError("unexpected holdout")
        files = [tree, report, vault, work / "research.json"]
        if (work/"journal.json").exists():
            files.append(work/"journal.json")
        return dict(task=task.name, split=task.split, mode=mode(task.question), arm=arm, answerable=not task.contract.missing,
                    artifacts={str(p.relative_to(home)): digest(p) for p in files if p.exists()}, **result)

    row = u.checkpoint_u(work / "completed.json", bind, run)
    for path, expected in row["artifacts"].items():
        if digest(home / path) != expected:
            raise RuntimeError("artifact drift")
    return row



def read(path):
    return json.loads(path.read_bytes())


def registered(cfg):
    sha = u.canonical_hash(cfg)
    receipt = json.loads(json.dumps(dict(sha=sha,plan=cfg)))
    cal = read(OUT/"reachable.json")
    if any(t.name not in cal or cal[t.name]["legacy_error"] or cal[t.name]["flags"]
           or cal[t.name]["status"] != [MATCH,MATCH,"METHOD_MISMATCH","METHOD_MISMATCH"]
           for t in TASKS if not t.contract.missing and mode(t.question)=="A"):
        raise RuntimeError("unreachable task")
    return sha,receipt


def pending(task,arm,outcome="NOT_STARTED",reason="not_started"):
    return dict(task=task.name,arm=arm,split=task.split,mode=mode(task.question),
                answerable=not task.contract.missing,outcome=outcome,stage="runtime",
                delivered=False,reason=reason,artifacts={})


def failure_kind(exc):
    if isinstance(exc,PermissionError) and any(w in str(exc) for w in ("cap exceeded","breaker","ledger closed")):
        return "BUDGET_EXHAUSTED"
    if isinstance(exc,(ConnectionError,TimeoutError)) or "Fatal" in type(exc).__name__:
        return "TRANSPORT_ERROR"
    return "EVAL_ERROR"


def run_live(phase):
    if phase not in ("probe","study"):
        raise ValueError("phase")
    ledger = Ledger()
    cfg = plan()
    sha,reg = registered(cfg)
    if read(OUT/"registration.json")!=reg:
        raise RuntimeError("registration drift")
    home = LAB/"paired"/sha
    home.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(LAB/"live.lock", timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        if (LAB/"study_protocol.json").exists():
            u.pin_u(LAB/"study_protocol.json",dict(sha=sha))
        u.pin_u(home/"protocol.json",dict(sha=sha))
        def charges(rid):
            with closing(sqlite3.connect(ledger.db_path)) as db:
                return db.execute("select count(*),coalesce(sum(charged_micro),0) from tickets where chain_id=?",(rid,)).fetchone()
        with closing(sqlite3.connect(ledger.db_path)) as db:
            if db.execute("SELECT count(*) FROM tickets WHERE state='reserved'").fetchone()[0]:
                raise RuntimeError("reconcile open tickets first")
        if ledger.summary()["breaker_tripped"] or ledger.summary()["remaining_cny"]<=0:
            raise PermissionError("ledger closed")
        probe = home/"probe.json"
        if phase=="study" and not probe.exists():
            raise RuntimeError("preflight required")
        remote = Remote(ledger,home,sha)
        bind = dict(protocol=sha)
        def protected(label, fn):
            try:
                return fn()
            except Exception as exc:
                kind = failure_kind(exc)
                u._write_json(home/f"incident-{time.time_ns()}.json",dict(
                    stage=label,outcome=kind,reason=type(exc).__name__,ledger=ledger.summary()))
                raise
        pre = protected("calibration",lambda:u.checkpoint_u(probe,bind,lambda:calibrate(remote.send)))
        if phase=="probe":
            return dict(passed=pre["passed"],metrics=pre["metrics"],ledger=ledger.summary())
        if not pre["passed"] or any(r["outcome"]!=("PASS" if r["good"] else "SEMANTIC_REJECTED")
                                    for r in pre["rows"]) or len(pre["rows"])!=len(fixtures())+len(independent_cases())+3:
            raise RuntimeError("independent calibration failed")
        u.pin_u(LAB/"study_protocol.json",dict(sha=sha))
        u.pin_u(home/"acceptance.json",dict(protocol=sha,probe=digest(probe)))
        protected("repair",lambda:u.checkpoint_u(home/"repairs.json",bind,lambda:repair(remote.send)))
        engine = Engine(vault_dir=home/"vault",repo_root=ROOT)
        tasks = {t.name:t for t in TASKS}
        rows = []
        def progress():
            all_rows = rows+[pending(tasks[n],a) for n,a in cfg["order"][len(rows):]]
            u._write_json(home/"progress.json",dict(rows=all_rows,ledger=ledger.summary(),summary=summarize(all_rows)))
        for name,arm in cfg["order"]:
            rid = f"{name}_{arm}_rep0"
            print(name,arm,flush=True)
            start = time.monotonic()
            try:
                row = execute(tasks[name],arm,remote.send,engine,home,sha)
            except Exception as exc:
                failure = failure_kind(exc)
                calls,micro = charges(rid)
                fail = pending(tasks[name],arm,failure,type(exc).__name__)
                rows.append(dict(fail,calls=calls,micro=micro,seconds=round(time.monotonic()-start,3)))
                u._write_json(home/f"incident-{time.time_ns()}.json",rows[-1])
                progress()
                raise
            calls,micro = charges(rid)
            if not calls:
                raise RuntimeError("missing tickets")
            seconds = u.checkpoint_u(home/rid/"elapsed.json",dict(rid=rid,protocol=sha),
                                     lambda:round(time.monotonic()-start,3))
            rows.append(dict(row,calls=calls,micro=micro,seconds=seconds))
            progress()
            if len(rows)>=2 and all(r["outcome"]=="EVAL_ERROR" for r in rows[-2:]):
                raise RuntimeError("repeated evaluation errors")
        if sha!=u.canonical_hash(plan()):
            raise RuntimeError("protocol drift")
        overhead = sum(charges(f"probe_{i:02d}")[1] for i in range(len(pre["rows"])))
        overhead += sum(charges(f"repair_{i}")[1] for i in range(5))
        if sum(r["micro"] for r in rows)+overhead!=ledger.summary()["total_charged_micro"]:
            raise RuntimeError("accounting drift")
        result = dict(protocol=sha,rows=rows,summary=summarize(rows),ledger=ledger.summary(),overhead=overhead)
        u._write_json(home/"results.json",result)
        return result


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase",choices=["register","probe","study"])
    action = parser.parse_args().phase
    if action=="register":
        if (LAB/"study_protocol.json").exists():
            raise RuntimeError("already locked")
        sha,reg = registered(plan())
        u._write_json(OUT/"registration.json",reg)
        print(sha)
    else:
        result = run_live(action)
        print(result.get("metrics",result.get("summary")),result["ledger"]["total_charged_cny"])
