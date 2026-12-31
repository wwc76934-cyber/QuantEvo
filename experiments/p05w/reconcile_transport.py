"""Terminalize only exhausted pre-tree TLS failures. Offline, no retries, no ledger writes."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime

from quantevo.p05w import runner as w
from quantevo.p05u import runner_u as u


def require(ok):
    if not ok:
        raise RuntimeError("incident inconsistent, no automatic recovery")


def read(path):
    return json.loads(path.read_bytes())


def record_failure():
    cfg = w.plan()
    sha = u.canonical_hash(cfg)
    require(read(w.OUT / "registration.json") == json.loads(json.dumps(dict(sha=sha, plan=cfg))))
    home = w.LAB / "paired" / sha
    with closing(sqlite3.connect(w.LAB / "live.lock", timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        rows = read(home / "progress.json")["rows"]
        require([(r["task"], r["arm"]) for r in rows] == cfg["order"][:len(rows)])
        name, arm = cfg["order"][len(rows)]
        task = next(t for t in w.TASKS if t.name == name)
        event = max(home.glob("interrupted-*.json"))
        err = read(event)
        require((err["task"], err["arm"], err["error"]) == (name, arm, "ConnectionError"))
        rid = f"{name}_{arm}_rep0"
        work = home / rid
        require(work.is_dir() and not (home / "vault" / (rid + "_sealed.json")).exists())
        require(all(p.name in ("elapsed.json", "transport_failure.json") for p in work.iterdir()))
        with closing(sqlite3.connect((w.LAB / "ledger.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            tickets = list(db.execute("SELECT * FROM tickets WHERE chain_id=? ORDER BY rowid", (rid,)))
            total = db.execute("SELECT sum(charged_micro) FROM tickets").fetchone()[0]
        micro = sum(t["charged_micro"] for t in tickets)
        require(total == sum(r["micro"] for r in rows) + micro == err["ledger"]["total_charged_micro"])
        n = 1 + cfg["max_transport_retries"]
        last = tickets[-n:]
        require([t["attempt_index"] for t in last] == list(range(1,n+1)))
        uid = last[0]["run_id"]
        require(not (home / "calls" / (u.canonical_hash(uid) + ".json")).exists())
        require(all(t["state"] == "uncertain_interrupted" and t["run_id"] == uid
                    and "UNEXPECTED_EOF_WHILE_READING" in t["note"]
                    and t["charged_micro"] == t["reserved_micro"] > 0 for t in last))
        require(all(t["state"] == "settled" for t in tickets[:-n]))
        start, end = tickets[0]["created_utc"], tickets[-1]["settled_utc"]
        seconds = (datetime.fromisoformat(end.replace("Z","+00:00")) -
                   datetime.fromisoformat(start.replace("Z","+00:00"))).total_seconds()
        file = work / "transport_failure.json"
        incident = dict(uid=uid, start=start, end=end, attempts=n, micro=micro,
                        error="TLS_UNEXPECTED_EOF", interruption=w.digest(event))
        if file.exists():
            require(read(file) == incident)
        else:
            u._write_json(file, incident)
        row = dict(task=name, split=task.split, arm=arm, mode=w.mode(task.question),
                   answerable=not task.contract.missing, artifacts={str(file.relative_to(home)): w.digest(file)},
                   delivered=False, status="TRANSPORT_EXHAUSTED", error=incident["error"])
        bind = dict(task=cfg["tasks"][name], protocol=sha, arm=arm, parent=cfg["parent"])
        require(u.checkpoint_u(work / "elapsed.json", dict(rid=rid, protocol=sha), lambda: seconds) == seconds)
        u.checkpoint_u(work / "completed.json", bind, lambda: row)
        print(incident)


if __name__ == "__main__":
    record_failure()
