"""Historical ablation. Read the exploration projection only, never load a vault file."""
from collections import Counter, defaultdict
import hashlib
import json
import sqlite3
from contextlib import closing

from quantevo.p05u import canonical_hash
from . import OUT, ROOT, PREVIOUS
from .decision import Candidate, decide


def read(path):
    return json.loads(path.read_bytes())


def replay():
    archive = ROOT / "experiments/p05v"
    public = read(archive / "live_results.json")
    cfg = read(archive / "registration.json")["plan"]
    assert canonical_hash(cfg) == public["protocol"]
    home = PREVIOUS / "paired" / public["protocol"]
    with closing(sqlite3.connect((PREVIOUS / "ledger.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
        tickets = db.execute("SELECT chain_id,count(*),sum(charged_micro) FROM tickets GROUP BY chain_id").fetchall()
    billed = {k: (n, m) for k, n, m in tickets}
    assert len(public["rows"]) == len(billed) == 28
    assert sum(m for _, _, m in tickets) == public["billing"]["total_micro"]
    output = []
    stats = defaultdict(Counter)
    for row in public["rows"]:
        rid = f"{row['task']}_{row['arm']}_rep0"
        assert billed.pop(rid) == (row["calls"], row["micro"])
        checked = read(home / rid / "completed.json")
        assert canonical_hash(checked["value"]) == row["checkpoint"]
        assert checked["binding"]["protocol"] == public["protocol"]
        assert all(row[k] == v for k, v in checked["value"].items() if k != "artifacts")
        f = home / rid / "trees" / (rid + "_tree.json")
        assert hashlib.sha256(f.read_bytes()).hexdigest() in checked["value"]["artifacts"].values()
        tree = read(f)
        candidates = [Candidate.from_node(n) for n in tree["nodes"]]
        assert len(candidates) == len(row["node_intent"])
        if not row["answerable"]:
            assert row["correct_refusal"] and not candidates
            continue
        choices = {s: decide(tree["goal"], candidates, s)[0] for s in ("S0", "S1", "S2")}
        assert choices["S0"] == row["shortlist"]
        # Only now consult the original V grades.
        good = {k for k, v in row["node_intent"].items() if v == "RESEARCH_INTENT_MATCHED"}
        output.append(dict(id=rid, split=row["split"], generated=sorted(good), choices=choices, historic=row["delivered"]))
        for s, ids in choices.items():
            assert len(ids) == min(2, len(candidates))
            families = {c.family for c in candidates if c.key in ids}
            for scope in ("all", row["split"]):
                stats[scope+"_"+s].update(runs=1, generated_runs=int(bool(good)), generated=len(good),
                    kept=len(good.intersection(ids)), covered=int(bool(good.intersection(ids))),
                    slots=len(ids), wrong=len(set(ids)-good), selected_families=len(families),
                    candidates=len(candidates), repeated_family=len(candidates)-len({c.family for c in candidates}))
    assert not billed
    audit = dict(protocol=public["protocol"], attempts=sum(n for _, n, _ in tickets),
                 cost_micro=sum(m for _, _, m in tickets), stats=stats, rows=output)
    (OUT / "replay.json").write_bytes((json.dumps(audit, indent=2)+"\n").encode())
    print({k: dict(v) for k, v in stats.items() if k.startswith(("all","frozen"))})


if __name__ == "__main__":
    replay()
