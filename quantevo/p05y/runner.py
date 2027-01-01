"""X versus Y. Use the same X1.2 reviewer, engine, evidence gates, temperature and billing controls."""
import argparse
import json
import os
import random
import sqlite3
import time
from contextlib import closing
from dataclasses import asdict

from quantevo.p05x import runner as x
from quantevo.p05x.stats import group
from quantevo.p05x.calibration import fixtures
from quantevo.p05x.review import decode, messages
from quantevo.p05w.stats import paired
from . import LAB, ROOT, OUT
from functools import partial
from .state import Aware, safe_messages
from .experience import snapshot, extract
from .tasks import TASKS, SEEDS

u = x.u
CAP = 12
ARMS = ["Y0","Y1","Y2","Y3","Y4","Y5"]


def plan():
    rng = random.Random(51301)
    order = []
    for t in TASKS:
        arms = ARMS if t.contract.main and t.split=="frozen" else ARMS[:4]
        order.extend((t.name,a) for a in rng.sample(arms,len(arms)))
    src = {p.relative_to(ROOT).as_posix():x.digest(p)
           for stage in "qrstuvwxy" for p in sorted((ROOT/"quantevo"/("p05"+stage)).glob("*.py"))}
    return dict(version="E_Y-1.0",memory=x.digest(OUT/"memory.json"),fixed=True,
                arms=ARMS,primary_pair=["Y2","Y3"],baseline="X A2 with uniform removal of private author fields",review=x.VERSION,model=x.MODEL,temperature=.4,thinking=False,
                cap=CAP,per_chain=.6,order=order,sources=src,panel=u._panel_digest(),execution=x.environment(),
                tasks={t.name:u.canonical_hash(asdict(t)) for t in TASKS},
                reachability=x.digest(OUT/"reachable.json"),seeds=u.canonical_hash(SEEDS),
                lessons=u.canonical_hash(u.FrozenResearchLessonStoreU()._lessons),
                parent=u.build_generation0_baselines_u()["B2_HumanR1"].spec_sha256(),
                rounds=3,validation_slots=2,transport_retries=2,
                primary="frozen answerable Y3 delivery >= .85 and >= Y0, retain >= .90, correct refusals",
                statistics="task-paired bootstrap 10000, exact McNemar; injected cases separate")


class Ledger(x.q.SharedBillingLedgerQ):
    def __init__(self):
        if os.getenv("P05Y_AUTHORIZED")!=str(CAP) or os.getenv("P05Y_ACCOUNT_READY")!="yes":
            raise PermissionError("P05-Y authorization required")
        self.db_path = LAB/"ledger.sqlite3"
        LAB.mkdir(exist_ok=True,parents=True)
        self.global_cap_micro = CAP*10**6
        self.per_chain_cap_micro = 600000
        self._init_db()


class Remote(x.Remote):
    after = 0.

    def chat(self,**kw):
        time.sleep(max(0.,self.after-time.monotonic()))
        res = super().chat(**kw)
        seconds = (90 if kw["attempt_index"]==1 else 300) if res["status"]=="http_429" else 6
        self.after = time.monotonic()+seconds
        return res


def execute(task,arm,send,engine,home,sha):
    seed = SEEDS.get(task.name)
    if seed and task.split!="dev":
        raise RuntimeError("seed outside controlled experiment")
    def dispatch(run,chain,role,msgs):
        nonlocal seed
        if seed and role.endswith("_propose"):
            a,b = seed
            seed = None
            proposal = dict(stop=False,action_kind="injected_initial",formula_main=a,formula_challenge=b,
                            hypothesis="交易行为离散度增加可能反映新信息到达，高值预测更高收益。对照检验均值效应。",
                            method="controlled initial proposal",countertest_purpose="competition",
                            countertest_expected="positive")
            return dict(content=json.dumps(proposal,ensure_ascii=False)),0.
        return send(run,chain,role,safe_messages(role,msgs))
    book = OUT/"memory.json"
    if x.digest(book)!=x.read(OUT/"registration.json")["plan"]["memory"]:
        raise RuntimeError("memory drift")
    data = x.read(book)
    fixed = x.read(home/"induction.json")["value"]
    disabled = {r["lesson_id"] for r in data["rules"]}-set(fixed["accepted"])
    chat = x.Chat if arm=="Y0" else partial(Aware,arm=arm,store=snapshot(data,disabled))
    return x.execute(task,arm,dispatch,engine,home,sha,chat_type=chat,use_planner=True)


def summarize(rows):
    def keep(arm,split,answer=True):
        return [r for r in rows if r["arm"]==arm and r["mode"]=="A"
                and r["split"]==split and r["answerable"]==answer]
    normal = {a:keep(a,"frozen") for a in ARMS}
    out = {a:dict(normal=group(g),injected=group(keep(a,"dev")),
                  refusals=[sum(r.get("correct_refusal") is True for r in keep(a,"frozen",False)),
                            len(keep(a,"frozen",False))],
                  discovery=group([r for r in rows if r["arm"]==a and r["mode"]=="B"]))
           for a,g in normal.items()}
    out["paired"] = {}
    for i,j in ((0,1),(1,2),(2,3),(4,3),(5,3),(0,3)):
        a,b = ARMS[i],ARMS[j]
        if normal[a] and normal[b]:
            p = paired(normal[a],normal[b])
            p.pop("bonferroni_two")
            p["bonferroni_six"] = min(1,p["exact_mcnemar"]*6)
            out["paired"][a+"_"+b] = p
    return out


def probe(send):
    rows = []
    for i,(name,good,packet) in enumerate(fixtures()[:3]):
        rid = f"probe_y{i}"
        response,cost = send(rid,rid,"semantic_x",messages(packet))
        log = decode(response["content"])
        rows.append(dict(case=name,cost=cost,**log))
        if log["outcome"]!=("PASS" if good else "SEMANTIC_REJECTED"):
            break
    return rows


def registration():
    cfg = plan()
    cal = x.read(OUT/"reachable.json")
    for t in TASKS:
        if t.contract.main:
            a = cal[t.name]
            if a["legacy_error"] or a["flags"] or a["status"]!=[x.MATCH,x.MATCH,"METHOD_MISMATCH","METHOD_MISMATCH"]:
                raise RuntimeError("reachability check failed")
    return json.loads(json.dumps(dict(sha=u.canonical_hash(cfg),plan=cfg)))


def seal_rate_limit(db,home,reg,rid,row,incident):
    """Close only an exhausted, zero-charge request. Never call the model or reopen the vault."""
    last = db.execute("select run_id,role,state,attempt_index,charged_micro from tickets "
                      "where chain_id=? order by rowid desc limit 3",(rid,)).fetchall()
    if len(last)!=3 or [v[3] for v in last]!=[3,2,1]:
        return False
    uid,role = last[0][:2]
    if not all(v[:3]==(uid,role,"rejected_http_429") and v[4]==0 for v in last):
        return False
    if (home/"calls"/(u.canonical_hash(uid)+".json")).exists():
        raise RuntimeError("inconsistent failed request")
    work = home/rid
    if (work/"completed.json").exists():
        raise RuntimeError("already closed")
    failed = {k:v for k,v in row.items() if k not in ("seconds","calls","micro")}
    failed.update(failed_uid=uid,stage=role,reason="HTTP_429_EXHAUSTED")
    files = [incident,*[f for f in work.rglob("*") if f.is_file()]]
    vault = home/"vault"/(rid+"_sealed.json")
    if vault.exists():
        files.append(vault)
        packet = x.read(vault)
        if packet["lock"]["research_id"]!=rid or packet["integrity_meta"]["protocol_sha256"]!=reg["sha"]:
            raise RuntimeError("sealed binding drift")
        failed.update(receipt=packet["result"]["receipt_fingerprint"])
    failed["artifacts"]={str(f.relative_to(home)):x.digest(f) for f in files}
    cfg=reg["plan"]
    bind=dict(task=cfg["tasks"][row["task"]],protocol=reg["sha"],arm=row["arm"],parent=cfg["parent"])
    u.checkpoint_u(work/"elapsed.json",dict(rid=rid,protocol=reg["sha"]),lambda:row["seconds"])
    u.checkpoint_u(work/"completed.json",bind,lambda:failed)
    return True


def run():
    ledger = Ledger()
    reg = registration()
    if reg!=x.read(OUT/"registration.json"):
        raise RuntimeError("registration drift")
    sha = reg["sha"]
    home = LAB/"paired"/sha
    home.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(LAB/"live.lock",timeout=0)) as lock, closing(sqlite3.connect(ledger.db_path)) as db:
        lock.execute("BEGIN EXCLUSIVE")
        u.pin_u(LAB/"protocol.json",dict(sha=sha))
        if ledger.summary()["breaker_tripped"] or db.execute("select count(*) from tickets where state='reserved'").fetchone()[0]:
            raise PermissionError("ledger requires reconciliation")
        remote = Remote(ledger,home,sha)
        pre = u.checkpoint_u(home/"probe.json",dict(protocol=sha),lambda:probe(remote.send))
        if [p["outcome"] for p in pre]!=["PASS","PASS","SEMANTIC_REJECTED"]:
            raise RuntimeError("probe failed")
        book = x.read(OUT/"memory.json")
        memory = u.checkpoint_u(home/"induction.json",dict(protocol=sha),
                                lambda:extract(book,remote.send))
        if not memory["accepted"]:
            raise RuntimeError("no independent validation support for proposed experiences")
        u.pin_u(home/"memory-lock.json",memory)
        engine = x.Engine(vault_dir=home/"vault",repo_root=ROOT)
        tasks = {t.name:t for t in TASKS}
        rows = []
        order = reg["plan"]["order"]
        for name,arm in order:
            task = tasks[name]
            rid = f"{name}_{arm}_rep0"
            print(name,arm,flush=True)
            start = time.monotonic()
            error = None
            try:
                row = execute(task,arm,remote.send,engine,home,sha)
            except Exception as exc:
                error = exc
                row = x.pending(task,arm,x.failure_kind(exc),type(exc).__name__)
            calls,micro = db.execute("select count(*),coalesce(sum(charged_micro),0) from tickets where chain_id=?",(rid,)).fetchone()
            elapsed = round(time.monotonic()-start,3)
            if error is None:
                elapsed = u.checkpoint_u(home/rid/"elapsed.json",dict(rid=rid,protocol=sha),lambda:elapsed)
            rows.append(dict(row,calls=calls,micro=micro,seconds=elapsed))
            all_rows = rows+[x.pending(tasks[n],a) for n,a in order[len(rows):]]
            result = dict(protocol=sha,rows=all_rows,ledger=ledger.summary(),summary=summarize(all_rows))
            u._write_json(home/"progress.json",result)
            if error:
                incident = home/f"incident-{time.time_ns()}.json"
                u._write_json(incident,rows[-1])
                if isinstance(error,ConnectionError):
                    seal_rate_limit(db,home,reg,rid,rows[-1],incident)
                raise error
            if len(rows)>=2 and all(r["outcome"]=="EVAL_ERROR" for r in rows[-2:]):
                raise RuntimeError("repeated evaluation error")
        if reg!=registration() or sum(r["micro"] for r in rows)+round((memory["cost"]+sum(p["cost"] for p in pre))*1e6)!=result["ledger"]["total_charged_micro"]:
            raise RuntimeError("protocol or billing drift")
        u._write_json(home/"results.json",result)
        return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    if parser.parse_args().live:
        print(run()["summary"])
    else:
        if (LAB/"protocol.json").exists():
            raise RuntimeError("study locked")
        reg = registration()
        (OUT/"registration.json").write_bytes((json.dumps(reg,indent=2)+"\n").encode())
        print(reg["sha"])
