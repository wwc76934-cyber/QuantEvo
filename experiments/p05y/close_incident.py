"""After operator account recovery only. Close the interrupted pre-validation run as failed.
Does not send requests, alter the billing database, replay any attempt or fabricate a study.
"""
import sqlite3
from contextlib import closing
from experiments.p05y.audit import y, read, checked


def close_incident():
    if not __debug__:
        raise RuntimeError("assertions required")
    reg=y.registration()
    assert reg==read(y.OUT/"registration.json")
    sha=reg["sha"]
    home=y.LAB/"paired"/sha
    with closing(sqlite3.connect(y.LAB/"live.lock",timeout=0)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        progress=read(home/"progress.json")
        incident,=home.glob("incident-*.json")
        row=read(incident)
        started=[r for r in progress["rows"] if r["outcome"]!="NOT_STARTED"]
        assert started[-1]==row and progress["protocol"]==sha
        assert [(r["task"],r["arm"]) for r in started]==y.plan()["order"][:len(started)]
        assert row["outcome"]=="TRANSPORT_ERROR" and row["reason"]=="FatalAccountBalanceError"
        assert row["mode"]=="B" and row["arm"]=="Y0" and not row["delivered"]
        rid=row["task"]+"_"+row["arm"]+"_rep0"
        work=home/rid
        assert not list(work.iterdir()) and not (home/"vault"/(rid+"_sealed.json")).exists()
        with closing(sqlite3.connect((y.LAB/"ledger.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
            db.row_factory=sqlite3.Row
            tickets=db.execute("select * from tickets where chain_id=? order by rowid",(rid,)).fetchall()
            assert db.execute("select sum(charged_micro) from tickets").fetchone()[0]==progress["ledger"]["total_charged_micro"]
            assert not db.execute("select 1 from tickets where state='reserved'").fetchone()
        assert len(tickets)==row["calls"]==2 and sum(t["charged_micro"] for t in tickets)==row["micro"]
        first,last=tickets
        assert first["state"]=="settled" and last["state"]=="uncertain_http_402"
        assert all(t["attempt_index"]==1 and t["role"]=="live_x_propose" for t in tickets)
        assert last["charged_micro"]==last["reserved_micro"]
        for i,t in enumerate(tickets,1):
            uid=f"v-{sha[:12]}-{rid}-r{i}-1"
            assert t["run_id"]==uid
            path=home/"calls"/(y.u.canonical_hash(uid)+".json")
            if i==1:
                binding,(_,cost)=checked(path)
                assert binding["uid"]==uid and binding["protocol"]==sha and round(cost*1e6)==t["charged_micro"]
            else:
                assert not path.exists()
        failed={k:v for k,v in row.items() if k not in ("calls","micro","seconds")}
        failed.update(reason="HTTP_402_STOP",stage=last["role"],failed_uid=last["run_id"],
                      artifacts={incident.name:y.x.digest(incident)})
        cfg=reg["plan"]
        bind=dict(task=cfg["tasks"][row["task"]],protocol=sha,arm=row["arm"],parent=cfg["parent"])
        y.u.checkpoint_u(work/"elapsed.json",dict(rid=rid,protocol=sha),lambda:row["seconds"])
        y.u.checkpoint_u(work/"completed.json",bind,lambda:failed)
        print(rid,failed["reason"],row["micro"])


if __name__=="__main__":
    close_incident()
