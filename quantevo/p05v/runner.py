"""Paired P05-V research only. Registration and local summaries make no API calls."""
import argparse
import hashlib
import json
import os
import random
import sqlite3
import time
from collections import Counter
from contextlib import closing
from dataclasses import asdict
from urllib.parse import urlparse

from quantevo.p05q import llm_client as q
from quantevo.p05r.live_runner_r import _chat_with_transient_retry
from quantevo.p05t.live_runner_t import check_fatal_provider_status
from quantevo.p05u import runner_u as u
from . import ROOT, LAB, OUT
from .benchmark import TASKS
from .evaluation import Evaluator, grade
from .harness import ResearchChat
from .intent import ERROR
from .stats import summarize

CAP = 4
MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan():
    rng = random.Random(51217)
    slots = [(t.name, arm) for t in TASKS for arm in rng.sample(["A0", "A1"], 2)]
    sources = {p.relative_to(ROOT).as_posix(): digest(p)
               for stage in ("q", "r", "s", "t", "u", "v")
               for p in sorted((ROOT / "quantevo" / ("p05" + stage)).glob("*.py"))}
    return dict(version="E_V-1.0", model=MODEL, thinking=False, temperature=0.4,
                panel=u._panel_digest(), parent=u.build_generation0_baselines_u()["B2_HumanR1"].spec_sha256(),
                lessons=u.canonical_hash(u.FrozenResearchLessonStoreU()._lessons),
                calibration=digest(OUT / "calibration.json"), sources=sources,
                tasks={t.name: u.canonical_hash(asdict(t)) for t in TASKS}, order=slots,
                max_rounds=3, max_transport_retries=2, cap_cny=CAP,
                costs_cny=dict(low=1.24, expected=1.81, conservative=3.36),
                independent_unit="question", primary="frozen answerable delivery >= .85 and >= A0",
                secondary="all tasks including refusals, coverage, cost and time", analysis="paired bootstrap, exact McNemar")


class Ledger(q.SharedBillingLedgerQ):
    def __init__(self):
        if os.environ.get("P05V_AUTHORIZED") != str(CAP) or os.environ.get("P05V_ACCOUNT_READY") != "yes":
            raise PermissionError("Explicit P05-V authorization and balance confirmation required")
        self.db_path = LAB / "ledger.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.global_cap_micro = CAP * 10**6
        self.per_chain_cap_micro = 600000
        self._init_db()


class Transport:
    def __init__(self, ledger, home, sha):
        self.ledger, self.home, self.sha = ledger, home, sha
        if q.PRIMARY_MODEL != MODEL:
            raise RuntimeError("model drift")
        self.client = q.DeepSeekQClient(ledger=ledger, temperature=0.4)
        url = urlparse(self.client.base_url)
        if url.scheme != "https" or url.hostname not in {"api.siliconflow.cn", "api.siliconflow.com"}:
            raise PermissionError("unexpected endpoint")
        self.seq = Counter()

    def chat(self, **kw):
        resp = self.client.chat(**kw)
        check_fatal_provider_status(resp)
        if resp["status"] == "stream_truncated":
            resp["status"] = "transport_error"
        return resp

    def send(self, run_id, chain_id, role, messages):
        self.seq[run_id] += 1
        uid = f"v-{self.sha[:12]}-{run_id}-{self.seq[run_id]}"
        path = self.home / "calls" / (u.canonical_hash(uid) + ".json")
        binding = dict(uid=uid, chain=chain_id, role=role, protocol=self.sha, messages=u.canonical_hash(messages))

        def request():
            if self.ledger.next_attempt_index(uid) != 1:
                raise RuntimeError("unreconciled ticket, refusing automatic replay")
            resp, cost = _chat_with_transient_retry(self, run_id=uid, chain_id=chain_id,
                                                   role=role, messages=messages, max_transport_retries=2)
            if resp["status"] != "ok" or resp["settlement"]["state"] != "settled":
                raise ConnectionError(resp["status"])
            return [resp, round(cost, 6)]

        resp, cost = u.checkpoint_u(path, binding, request)
        with closing(sqlite3.connect(self.ledger.db_path)) as db:
            total, n = db.execute("SELECT sum(charged_micro),count(*) FROM tickets WHERE run_id=? "
                                  "AND chain_id=? AND model=? AND enable_thinking=0",
                                  (uid, chain_id, MODEL)).fetchone()
        if total != round(cost * 1e6) or n != resp["settlement"]["attempt_index"]:
            raise RuntimeError("ledger drift")
        return resp, cost


def execute(task, arm, send, engine, home, sha):
    parent = u.build_generation0_baselines_u()["B2_HumanR1"]
    upgraded = arm == "A1"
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
        chat = ResearchChat(send, upgraded)
        agent = u.ResearchAgentU(chat_fn=chat, evaluator=engine, lesson_store=u.FrozenResearchLessonStoreU(),
                                 protocol_sha256=sha)
        evidence = None
        try:
            record = agent.run_task(task=task.public(), harness=parent, parent_for_telemetry=parent,
                                    arm_name=arm, output_dir=work, max_rounds=3, sees_prior_feedback=True,
                                    open_holdout=frozen, repeat_index=0, role_prefix="live_v")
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
            result = grade(task, engine, record, json.loads(tree.read_bytes()), chat, evidence,
                           report.read_text(encoding="utf8") if report.exists() else "")
            u._write_json(work / "research.json", dict(record=record, evidence=evidence,
                          checks=engine.observed, normalizations=chat.changes))
        except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
            if any(k in str(exc).lower() for k in ("drift", "integrity", "sealed", "ticket", "checkpoint")):
                raise
            result = dict(status=ERROR, delivered=False, error=type(exc).__name__)
        if vault.exists() and not frozen:
            raise RuntimeError("unexpected holdout")
        files = [tree, report, vault, work / "research.json"]
        return dict(task=task.name, split=task.split, arm=arm, answerable=not task.contract.missing,
                    artifacts={str(p.relative_to(home)): digest(p) for p in files if p.exists()}, **result)

    row = u.checkpoint_u(work / "completed.json", bind, run)
    for path, expected in row["artifacts"].items():
        if digest(home / path) != expected:
            raise RuntimeError("artifact drift")
    return row


def run_live():
    ledger = Ledger()
    cfg = plan()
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
        engine = Evaluator(vault_dir=home / "vault", repo_root=ROOT)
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
