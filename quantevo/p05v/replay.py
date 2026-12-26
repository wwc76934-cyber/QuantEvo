"""Matched tool-only comparisons. These are not model or delivery estimates."""
from collections import Counter
import ast
import hashlib
import csv
import json
from pathlib import Path
import sys

from quantevo.p05q.grammar import compile_graph_q
from quantevo.p05u import canonical_hash
from . import ROOT, OUT
from .calibrate import FIXTURES, wrap
from .benchmark import TASKS
from .intent import inspect_pair, MATCH
from .harness import positional, preflight, WINDOWS


def passed(pair, improved, contract=None):
    try:
        if improved:
            pair = tuple(map(positional, pair))
            preflight(*pair)
        else:
            compile_graph_q(*pair)
        return contract is None or inspect_pair(contract, *pair) == MATCH
    except (TypeError, SyntaxError, KeyError, ValueError):
        return False


def audit(source):
    history = Counter()
    exhausted = Counter()
    for row in csv.DictReader((ROOT / "experiments/p05u/acceptance/tasks.csv").read_text().splitlines()):
        rid = f"{row['task']}_{row['arm']}_rep0"
        ck = json.loads((source / "task_ckpts" / (rid + ".json")).read_bytes())
        assert canonical_hash(ck["value"]) == row["checkpoint"]
        tree = source / "trees" / (rid + "_tree.json")
        assert hashlib.sha256(tree.read_bytes()).hexdigest() in ck["value"]["artifacts"].values()
        for a in json.loads(tree.read_bytes())["attempts"]:
            pair = a.get("formula_main"), a.get("formula_challenge")
            if all(pair):
                history["pairs"] += 1
                for arm in ("A0", "A1"):
                    history[arm] += passed(pair, arm == "A1")
            if row["status"] == "exhausted":
                why = a.get("rejection_reason", "")
                cat = next((key for key in ("outermost", "syntax error", "positional", "Identical") if key in why), "other")
                exhausted[cat] += 1
    controls = {}
    for task in TASKS:
        if task.contract.missing:
            continue
        a, b, _, bad = FIXTURES[task.name]
        controls[task.name] = {}
        for name, pair in dict(clean=(wrap(a), wrap(b)), wrong=(wrap(bad), wrap(b)),
                nested=(wrap("rank(" + a + ")"), wrap(b)),
                keyword=(wrap(a), wrap(b))).items():
            if name == "keyword":
                root = ast.parse(pair[0], mode="eval")
                call = next(t for t in ast.walk(root) if isinstance(t, ast.Call) and t.func.id in WINDOWS)
                call.keywords.append(ast.keyword(arg="window", value=call.args.pop()))
                pair = (ast.unparse(root), pair[1])
            controls[task.name][name] = [passed(pair, i, task.contract) for i in (False, True)]
    return dict(mode="OFFLINE_TOOL_REPLAY", historical_compilation=history, exhausted=exhausted, controls=controls)


if __name__ == "__main__":
    data = audit(Path(sys.argv[1]))
    (OUT / "replay.json").write_bytes((json.dumps(data, indent=2) + "\n").encode())
    print(data["historical_compilation"], data["exhausted"])
