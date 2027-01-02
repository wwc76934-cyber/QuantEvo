"""Seal the existing incident row on a pre-tree exhausted transport failure. No ledger writes."""
import sqlite3
from contextlib import closing
from quantevo.p05x import runner as x


def seal():
    if not __debug__:
        raise RuntimeError("assertions required")
    cfg = x.plan()
    sha,reg = x.registered(cfg)
    home = x.LAB/"paired"/sha
    with closing(sqlite3.connect(x.LAB/"live.lock",timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        assert reg==x.read(x.OUT/"registration.json")
        incident = max(home.glob("incident-*.json"))
        row = x.read(incident)
        assert row["outcome"]=="TRANSPORT_ERROR" and row["reason"]=="ConnectionError"
        progress = x.read(home/"progress.json")
        rows = [r for r in progress["rows"] if r["outcome"]!="NOT_STARTED"]
        assert rows[-1]==row and [(r["task"],r["arm"]) for r in rows]==cfg["order"][:len(rows)]
        name,arm = row["task"],row["arm"]
        rid = name+"_"+arm+"_rep0"
        work = home/rid
        assert not list(work.iterdir())
        vault = home/"vault"/(rid+"_sealed.json")
        with closing(sqlite3.connect((x.LAB/"ledger.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
            db.row_factory = sqlite3.Row
            tickets = list(db.execute("SELECT * FROM tickets WHERE chain_id=? ORDER BY rowid",(rid,)))
            assert db.execute("SELECT SUM(charged_micro) FROM tickets").fetchone()[0]==progress["ledger"]["total_charged_micro"]
        last = tickets[-3:]
        uid = last[0]["run_id"]
        assert len(tickets)==row["calls"] and sum(t["charged_micro"] for t in tickets)==row["micro"]
        assert [t["attempt_index"] for t in last]==[1,2,3]
        assert all(t["state"]=="rejected_http_429" and t["role"] in ("live_x_propose","live_x_claims")
                   and t["charged_micro"]==0 and t["run_id"]==uid for t in last)
        assert not (home/"calls"/(x.u.canonical_hash(uid)+".json")).exists()
        elapsed = row.pop("seconds")
        row.pop("calls")
        row.pop("micro")
        row.update(artifacts={incident.name:x.digest(incident)},reason="HTTP_429_EXHAUSTED",failed_uid=uid)
        if last[0]["role"]=="live_x_claims":
            assert row["mode"]=="B" and vault.exists()
            pack = x.read(vault)
            assert pack["integrity_meta"]["protocol_sha256"]==sha and pack["lock"]["research_id"]==rid
            assert pack["lock"]["question"]==next(t.question for t in x.TASKS if t.name==name)
            row["artifacts"][str(vault.relative_to(home))]=x.digest(vault)
            row.update(stage="claims",selected=pack["lock"]["selected_experiment_id"],
                       receipt=pack["result"]["receipt_fingerprint"])
        else:
            assert not vault.exists()
        bind = dict(task=cfg["tasks"][name],protocol=sha,arm=arm,parent=cfg["parent"])
        x.u.checkpoint_u(work/"elapsed.json",dict(rid=rid,protocol=sha),lambda:elapsed)
        x.u.checkpoint_u(work/"completed.json",bind,lambda:row)
        print(rid,row["reason"])


if __name__=="__main__":
    seal()
