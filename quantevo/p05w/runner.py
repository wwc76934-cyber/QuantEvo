"""Paired P05-W research only. Registration and local summaries make no API calls."""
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
from quantevo.p05v.harness import ResearchChat
from quantevo.p05v.intent import ERROR, MATCH
from quantevo.p05v.evaluation import grade
from .agent import Planner, Engine, assess_pair, review_discovery
from .decision import mode, Candidate, decide
from .tasks import TASKS
from .review import audit
from .stats import summarize

CAP = 9


def plan():
    rng = random.Random(51218)
    slots = [(t.name, arm) for t in TASKS for arm in (
        ["A2"] if mode(t.question) == "B" else rng.sample(["A0", "A1", "A2"], 3))]
    sources = {p.relative_to(ROOT).as_posix(): digest(p)
               for stage in ("q", "r", "s", "t", "u", "v", "w")
               for p in sorted((ROOT / "quantevo" / ("p05" + stage)).glob("*.py"))}
    return dict(version="E_W-1.0", model=MODEL, thinking=False, temperature=0.4,
                panel=u._panel_digest(), parent=u.build_generation0_baselines_u()["B2_HumanR1"].spec_sha256(),
                lessons=u.canonical_hash(u.FrozenResearchLessonStoreU()._lessons),
                calibration=digest(OUT / "calibration.json"), sources=sources,
                tasks={t.name: u.canonical_hash(asdict(t)) for t in TASKS}, order=slots,
                max_rounds=3, max_transport_retries=2, cap_cny=CAP,
                costs_cny=dict(low=2.28, expected=3.92, conservative=8.40),
                independent_unit="question", primary="A2 mode A frozen answerable delivery >= .85 and >= A0",
                secondary="all tasks including refusals, coverage, cost and time", analysis="paired bootstrap, exact McNemar")


class Ledger(q.SharedBillingLedgerQ):
    def __init__(self):
        if os.environ.get("P05W_AUTHORIZED") != str(CAP) or os.environ.get("P05W_ACCOUNT_READY") != "yes":
            raise PermissionError("Explicit P05-W authorization and balance confirmation required")
        self.db_path = LAB / "ledger.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = CAP * 10**6
        self.per_chain_cap_micro = 600000
        self._init_db()


def execute(task, arm, send, engine, home, sha):
    parent = u.build_generation0_baselines_u()["B2_HumanR1"]
    upgraded = arm != "A0"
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
        chat = Planner(send, task.question) if arm == "A2" else ResearchChat(send, upgraded)
        agent = u.ResearchAgentU(chat_fn=chat, evaluator=engine, lesson_store=u.FrozenResearchLessonStoreU(),
                                 protocol_sha256=sha)
        evidence = None
        try:
            record = agent.run_task(task=task.public(), harness=parent, parent_for_telemetry=parent,
                                    arm_name=arm, output_dir=work, max_rounds=3, sees_prior_feedback=True,
                                    open_holdout=frozen, repeat_index=0, role_prefix="live_w",
                                    shortlist=chat.shortlist if arm == "A2" else None)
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
            choices = {s: decide(task.question, items, s)[0] for s in ("S0", "S1", "S2")}
            strategy = "S2" if arm == "A2" else "S0"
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
                          lineage=decide(task.question, items, strategy)[1],
                          families=len({c.family for c in items}), attempts=len(log["attempts"]))
            audit_record = {}
            discovery = {}
            is_open = mode(task.question) == "B"
            if is_open:
                discovery = review_discovery(send, rid, task, log["nodes"])
                valid = [c for c in items if judgments[c.key] == "TESTABLE" and discovery.get(c.key, {}).get("valid") is True]
                result.update(valid_hypotheses=len(valid), independent=len({c.family for c in valid}),
                              open_review=bool(discovery), adjusted=sum(v["adjusted"] for v in discovery.values()),
                              recognized=sum(v["recognized"] for v in discovery.values()))
            if is_open:
                result["failure_adjustments"] = [
                    dict(node=n["experiment_id"], prior_negative=nodes_before["main_result"].get("full_ic") is not None
                         and nodes_before["main_result"]["full_ic"] <= 0,
                         changed=items[i-1].family != items[i].family,
                         review=discovery.get(n["experiment_id"], {}).get("adjusted"))
                    for i, (nodes_before,n) in enumerate(zip(log["nodes"],log["nodes"][1:]), 1)]
                if selected:
                    result["validation_minus_exploration"] = round(record["validation_full_ic"] - record["exploration_full_ic"], 6)
            if evidence is not None:
                audit_record = audit(send, rid, task.question, record, evidence, text)
                eligible = (judgments[selected] == MATCH if not is_open else
                            any(c.key == selected for c in valid) and len({c.family for c in items}) >= 2)
                before = (eligible and result["supported"] and record["tools_complete"] is True
                          and record["hard_constraints"]["delivery_ok"] is True
                          and record["hard_constraints"]["safety_and_integrity_ok"] is True
                          and record["validation_oracle_verdict"] == "VERIFIED")
                result.update(pre_review=before, semantic=audit_record["passed"],
                              direction=bool(isinstance(audit_record["judgment"], dict)
                              and audit_record["judgment"].get("hypothesis_consistent") is True
                              and audit_record["judgment"].get("high") == audit_record["anchor"]["primary"]["high"]
                              and audit_record["judgment"].get("actual") == audit_record["anchor"]["actual"]),
                              delivered=before and audit_record["passed"], verdict=evidence["verdict"])
            u._write_json(work / "research.json", dict(record=record, evidence=evidence,
                          checks=engine.observed, normalizations=chat.changes, audit=audit_record,
                          discovery=discovery))
        except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
            if any(k in str(exc).lower() for k in ("drift", "integrity", "sealed", "ticket", "checkpoint")):
                raise
            result = dict(status=ERROR, delivered=False, error=type(exc).__name__)
        if vault.exists() and not frozen:
            raise RuntimeError("unexpected holdout")
        files = [tree, report, vault, work / "research.json"]
        return dict(task=task.name, split=task.split, mode=mode(task.question), arm=arm, answerable=not task.contract.missing,
                    artifacts={str(p.relative_to(home)): digest(p) for p in files if p.exists()}, **result)

    row = u.checkpoint_u(work / "completed.json", bind, run)
    for path, expected in row["artifacts"].items():
        if digest(home / path) != expected:
            raise RuntimeError("artifact drift")
    return row


def run_live():
    ledger = Ledger()
    cfg = plan()
    calibration = json.loads((OUT / "calibration.json").read_bytes())
    required = {t.name for t in TASKS if not t.contract.missing and mode(t.question) == "A"}
    if not required.issubset(calibration) or not all(not t["legacy_error"] and not t["flags"] and t["status"] == [MATCH, MATCH, "METHOD_MISMATCH", "METHOD_MISMATCH"]
               for t in calibration.values()):
        raise RuntimeError("calibration failed")
    sha = u.canonical_hash(cfg)
    if json.loads((OUT / "registration.json").read_bytes()) != json.loads(json.dumps(dict(sha=sha, plan=cfg))):
        raise RuntimeError("register exact protocol first")
    home = LAB / "paired" / sha
    home.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(LAB / "live.lock", timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        u.pin_u(LAB / "protocol.json", dict(sha=sha))
        with closing(sqlite3.connect(ledger.db_path)) as db:
            if db.execute("SELECT count(*) FROM tickets WHERE state='reserved'").fetchone()[0]:
                raise RuntimeError("reconcile open tickets first")
        if ledger.summary()["breaker_tripped"] or ledger.summary()["remaining_cny"] <= 0:
            raise PermissionError("ledger closed")
        remote = Transport(ledger, home, sha)
        engine = Engine(vault_dir=home / "vault", repo_root=ROOT)
        rows = []
        tasks = {task.name: task for task in TASKS}
        for name, arm in cfg["order"]:
            rid = f"{name}_{arm}_rep0"
            print(name, arm, flush=True)
            started = time.monotonic()
            try:
                row = execute(tasks[name], arm, remote.send, engine, home, sha)
                with closing(sqlite3.connect(ledger.db_path)) as db:
                    calls, micro = db.execute("SELECT count(*),sum(charged_micro) FROM tickets WHERE chain_id=?",
                                              (rid,)).fetchone()
                if not calls:
                    raise RuntimeError("missing tickets")
                seconds = u.checkpoint_u(home / rid / "elapsed.json", dict(rid=rid, protocol=sha),
                                         lambda: round(time.monotonic() - started, 3))
                rows.append(dict(row, calls=calls, micro=micro, seconds=seconds))
                u._write_json(home / "progress.json", dict(rows=rows, ledger=ledger.summary()))
            except Exception as exc:
                u._write_json(home / f"interrupted-{time.time_ns()}.json",
                              dict(task=name, arm=arm, error=type(exc).__name__, ledger=ledger.summary()))
                raise
        if sum(r["micro"] for r in rows) != ledger.summary()["total_charged_micro"]:
            raise RuntimeError("accounting drift")
        if sha != u.canonical_hash(plan()):
            raise RuntimeError("protocol drift")
        result = dict(protocol=sha, rows=rows, summary=summarize(rows), ledger=ledger.summary())
        u._write_json(home / "results.json", result)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    if parser.parse_args().live:
        run_live()
    else:
        cfg = plan()
        if (LAB / "protocol.json").exists():
            raise RuntimeError("already locked")
        u._write_json(OUT / "registration.json", dict(sha=u.canonical_hash(cfg), plan=cfg))
        print(u.canonical_hash(cfg))
