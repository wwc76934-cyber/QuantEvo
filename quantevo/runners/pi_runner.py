"""Run one Pi research session on a task inside the isolated container.

python -m quantevo.runners.pi_runner --task B_reversal [--repeat 1]

The container joins only the internal network (gateway reachable, nothing else),
mounts visible data and the toolkit read-only, and has no real credential.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from quantevo import ROOT
from quantevo.contract import LAB_RUNS, Run, collect_artifacts, docker_image_id, git_state, ledger_usage, new_run_id, sha256_file
from quantevo.runners.common import NET, VISIBLE, archive, gateway_health, hardening, ledger_rows, run_container, sandbox_mounts, utc

IMAGE = "quantevo/pi:p02"
PI_DIR = ROOT / "agents" / "pi"
TASKS = json.loads((ROOT / "tasks" / "tasks.json").read_text(encoding="utf-8"))
FIXTURES = ROOT / "tasks" / "fixtures"


def main(task_id: str, repeat: int | None, parent: str | None, harness: str) -> str:
    task = TASKS["tasks"][task_id]
    run_id = new_run_id(task_id.split("_")[0], "pi")
    tag = run_id  # the gateway run tag
    base = LAB_RUNS / run_id
    ws, trace, agent_dir = base / "workspace", base / "trace", base / "agent"
    for d in (ws, trace):
        d.mkdir(parents=True)
    shutil.copytree(PI_DIR / "agent-dir", agent_dir)
    fx = FIXTURES / task_id
    if fx.exists():
        shutil.copytree(fx, ws, dirs_exist_ok=True)
    fixture_names = {p.name for p in fx.rglob("*")} if fx.exists() else set()
    (ws / "TASK.md").write_text(task["prompt"] + "\n", encoding="utf-8")
    health = gateway_health()
    run = Run(run_id=run_id, task_id=task_id, parent_run_id=parent, repeat_index=repeat,
              agent={"name": "pi", "package": "@earendil-works/pi-coding-agent@1.10.0", "harness": harness,
                     "model": TASKS["model"], "temperature": 0.5, "tools": ["read", "bash", "edit", "write"],
                     "skills": ["quant-research"], "system_prompt": "pi default", "memory": "fresh session, no prior runs visible"},
              environment={"image": IMAGE, "image_id": docker_image_id(IMAGE), "network": NET,
                           "data_manifest_sha256": sha256_file(VISIBLE / "manifest.json"), "git": git_state(),
                           "skill_sha256": sha256_file(PI_DIR / "skills" / "quant-research" / "SKILL.md"),
                           "toolkit_sha256": sha256_file(ROOT / "quantevo" / "tools" / "research.py"),
                           "budget": task["budget"], "gateway_before": health})
    run.started_utc = utc()
    run.save()
    budget_s = int(task["budget"]["wall_seconds"])
    prompt = task["prompt"]
    ext_args, ext_mounts = [], []
    if harness == "pi-qe-v2":
        # v2 = v1 + bash default timeout + wall-clock note on bash results + budget sentence in the prompt
        ext_mounts = ["-v", f"{PI_DIR / 'extensions'}:/opt/pi-ext:ro", "-e", f"QE_WALL_BUDGET_S={budget_s}", "-e", "QE_BASH_TIMEOUT_S=600"]
        ext_args = ["-e", "/opt/pi-ext/qe-harness.ts"]
        prompt += (f"\n\nBudget: about {budget_s // 60} minutes of wall-clock time and a fixed model-call budget. "
                   "Write your deliverables early and update them as you learn more.")
        run.environment["extension_sha256"] = sha256_file(PI_DIR / "extensions" / "qe-harness.ts")
    run.environment["prompt"] = prompt
    run.save()
    args = [
        "--network", NET, *hardening(),
        "-e", f"QE_RUN_KEY=qe-{tag}", "-e", "QE_DATA=/data", "-e", "HOME=/home/agent",
        *sandbox_mounts(), *ext_mounts,
        "-v", f"{PI_DIR / 'skills'}:/opt/skills:ro",
        "-v", f"{ws}:/workspace", "-v", f"{trace}:/trace", "-v", f"{agent_dir}:/home/agent/.pi/agent",
        IMAGE, "pi", "--mode", "json", "--session-dir", "/trace/sessions",
        "--provider", "qe", "--model", TASKS["model"], "--tools", "read,bash,edit,write",
        "-ns", "--skill", "/opt/skills/quant-research", "-nc", "--no-mcp", "--offline", *ext_args,
        prompt,
    ]
    code, timed_out, wall = run_container(args, "qe-" + run_id[-24:].lower(), trace / "events.jsonl", trace / "stderr.log", budget_s)
    run.ended_utc, run.wall_seconds = utc(), wall
    rows = ledger_rows(tag)
    run.llm_usage = ledger_usage(tag)
    refused = any(r.get("refused") and not r["refused"].startswith("provider") for r in rows)
    provider_fail = any(r["status"] in (401, 402, 403) or str(r.get("refused", "")).startswith("provider") for r in rows)
    deliverable = (ws / "report.md").exists() or (ws / "review.json").exists()
    if timed_out:
        run.status, run.status_detail = "timeout", f"wall budget {budget_s}s"
    elif provider_fail:
        run.status, run.status_detail = "infra_error", "model provider refused calls (401/402/403), e.g. empty account balance"
    elif refused:
        run.status, run.status_detail = "budget_exhausted", next(r["refused"] for r in rows if r.get("refused"))
    elif code == 0 and deliverable:
        run.status = "completed"
    else:
        run.status, run.status_detail = "agent_error", f"exit={code}, deliverable={deliverable}"
    (trace / "llm_ledger.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    ev = trace / "events.jsonl"
    if ev.exists():  # the streaming event log is large; keep it compressed, the session file is the readable trace
        import gzip
        with open(ev, "rb") as fi, gzip.open(str(ev) + ".gz", "wb") as fo:
            fo.write(fi.read())
        ev.unlink()
    dest = archive(run_id, {"workspace": ws, "trace": trace})
    run.artifacts = collect_artifacts(dest / "workspace", dest) if (dest / "workspace").exists() else []
    run.notes.append({"fixture_files": sorted(fixture_names)})
    run.save()
    run.append_index()
    print(json.dumps({"run_id": run_id, "status": run.status, "wall_s": wall, "usage": run.llm_usage}, indent=1))
    return run_id


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--repeat", type=int)
    ap.add_argument("--parent")
    ap.add_argument("--harness", default="pi-qe-v2", choices=["pi-qe-v1", "pi-qe-v2"])
    a = ap.parse_args()
    main(a.task, a.repeat, a.parent, a.harness)
