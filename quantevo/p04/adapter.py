"""QuantEvo Domain Adapter implementing upstream NovaHarness `minibatch.adapters.Adapter` (Track C/D/E).

Makes QuantEvo a genuine domain environment of NovaHarness (`quantevo.p04.adapter:QuantEvoAdapter`)
while enforcing QuantEvo's compute/verdict separation, SQLite budget reservation, immutable harness
boundaries, and Human Review Gate.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import subprocess
import time
from pathlib import Path

from quantevo.runners.common import hardening, run_container, utc
from quantevo.trace.normalize import pi_steps, pi_summary

from . import AGENTS_H0, LAB_P03, LAB_P04, OUT, ROOT, digest, read, save
from .attribution import run_automated_diagnosis
from .experience_ledger import QuantExperienceLedger
from .gateway_book import classify_run_outcome
from .judge import BlockProbeStore, grade_run_p04, load_visible_slice
from .nova_bridge import ensure_nova_on_path, load_nova_modules
from .proposer import check_candidate_static, pack_harness_dir, run_proposer_round
from .trajectory import load_workspace_archive

ensure_nova_on_path(verify=False)
from minibatch.adapters import Adapter as NovaAdapter  # noqa: E402


def _docker(*args: str, env: dict | None = None) -> str:
    return subprocess.check_output(["docker", *args], env=env, text=True).strip()


def run_pi_harness_session(
    *,
    cfg: dict,
    harness_dir: Path,
    task: dict,
    block_id: str,
    arm_name: str,
    on_switches: list[str],
    gateway_container: str,
    gateway_rt,
    out_runs_dir: Path,
    lab_runs_dir: Path,
    probe_store: BlockProbeStore,
    panel=None,
) -> dict:
    """Execute one isolated containerized Pi research session against a frozen harness directory."""
    run_id = f"p04-{block_id}-{task['id']}-{arm_name}-{secrets.token_hex(4)}"
    base = lab_runs_dir / run_id
    out = out_runs_dir / run_id
    ws, trace, ad = base / "workspace", base / "trace", base / "agent"
    for d in (ws, trace):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "agents" / "pi" / "agent-dir", ad)
    b = cfg.get("stage") == "P04b"
    if b:
        models=json.loads((ad/"models.json").read_text("utf8"))
        spec=models["providers"]["qe"]["models"][0]
        spec.update(id=cfg["model"],name=cfg["model"],contextWindow=131072,
                    maxTokens=cfg["strict"]["visible_output"],cost=dict(input=0,output=0,cacheRead=0,cacheWrite=0))
        save(ad/"models.json",models)

    base_md = (harness_dir / "base.md").read_text(encoding="utf-8")
    if b:
        base_md=base_md.replace("14 model requests maximum",str(cfg["strict"]["run"]["calls"])+" model requests maximum")
    skill_texts = []
    skills_dir = harness_dir / "skills"
    if skills_dir.is_dir():
        for sp in sorted(skills_dir.glob("*.md")):
            txt = sp.read_text(encoding="utf-8").strip()
            if txt and "no extra heuristic rules beyond" not in txt:
                skill_texts.append(f"\n--- Skill: {sp.name} ---\n{txt}")

    checks_dir = harness_dir / "checks"
    extra_mounts: list[str] = []
    check_hints: list[str] = []
    if checks_dir.is_dir():
        for cp in sorted(checks_dir.glob("*.py")):
            extra_mounts.extend(["-v", f"{cp}:/checks/{cp.name}:ro"])
            check_hints.append(f"/checks/{cp.name}")
    tools_dir = harness_dir / "tools"
    if tools_dir.is_dir():
        for tp in sorted(tools_dir.glob("*.py")):
            extra_mounts.extend(["-v", f"{tp}:/tools/{tp.name}:ro"])
            check_hints.append(f"/tools/{tp.name}")

    prompt = (
        f"{task['goal']}\nAssigned direction: {task['direction']}\n{base_md}"
        + "".join(skill_texts)
        + (f"\nAvailable helper check scripts: {', '.join(check_hints)}" if check_hints else "")
    )

    ext_file = harness_dir / "extensions" / "qe-harness-p04.ts"
    if not ext_file.is_file():
        ext_file = AGENTS_H0 / "extensions" / "qe-harness-p04.ts"
    eval_file = harness_dir / "evaluate.py"
    if not eval_file.is_file():
        eval_file = AGENTS_H0 / "evaluate.py"

    token = "qe-" + secrets.token_hex(32)
    deadline = time.time() + float(cfg["wall_s"])
    gateway_rt.issue_grant(token, run=run_id, task=task["id"], block=block_id, deadline=deadline, role="research")

    net = "qep4-" + run_id.lower()[:48]
    _docker("network", "create", "--internal", net)
    slice_dir = LAB_P03 / "slice"
    try:
        _docker("network", "connect", "--alias", "qe-gateway", net, gateway_container)
        args = [
            "--network", net,
            *hardening(),
            "-e", "QE_RUN_KEY=" + token,
            "-e", "QE_DATA=/data",
            "-e", "HOME=/home/agent",
            "-e", f"QE_WALL_BUDGET_S={cfg['wall_s']}",
            "-e", f"QE_BASH_TIMEOUT_S={cfg['bash_timeout_s']}",
            "-v", f"{eval_file}:/evaluate.py:ro",
            "-v", f"{slice_dir}:/data:ro",
            "-v", f"{ROOT / 'quantevo' / 'tools'}:/opt/quantevo/quantevo/tools:ro",
            "-v", f"{ext_file}:/opt/ext/qe-harness-p04.ts:ro",
            "-v", f"{ws}:/workspace",
            "-v", f"{trace}:/trace",
            "-v", f"{ad}:/home/agent/.pi/agent",
            *extra_mounts,
            cfg["pi_image"],
            "pi", "--mode", "json", "--session-dir", "/trace/sessions",
            "--provider", "qe", "--model", cfg["model"],
            "--tools", "read,bash,edit,write", "-ns", "-nc", "--no-mcp", "--offline",
            "-e", "/opt/ext/qe-harness-p04.ts",
            prompt,
        ]
        capture = base if b else trace
        rc, timed_out, seconds = run_container(args, net, capture / "events.jsonl", capture / "stderr.log", int(cfg["wall_s"]))
    finally:
        gateway_rt.revoke_grant(token)
        try:
            _docker("network", "disconnect", net, gateway_container)
        except Exception:
            pass
        try:
            _docker("network", "rm", net)
        except Exception:
            pass

    time.sleep(0.5)
    rows = []
    if gateway_rt.ledger_jsonl.is_file():
        for line in gateway_rt.ledger_jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("run") == run_id:
                rows.append(r)

    sessions = list(trace.rglob("*.jsonl"))
    sess = next((s for s in sessions if s.name != "events.jsonl"), None)
    if b:
        sess=base/"normalized.jsonl"
        with sess.open("w",encoding="utf8") as dst:
            for line in (base/"events.jsonl").read_text("utf8",errors="replace").splitlines():
                try:
                    event=json.loads(line)
                except ValueError:
                    continue
                if event.get("type")=="message_end":
                    m=event["message"]
                    dst.write(json.dumps(dict(type="message",timestamp=m.get("timestamp"),message=m))+"\n")
    steps = pi_steps(sess) if sess else []
    tsum = pi_summary(steps)
    delivered = all((ws / f).is_file() for f in ("factor.py", "report.md", "claims.json"))
    outcome_class = classify_run_outcome(rows, delivered=delivered, rc=rc, timed_out=timed_out, errors=tsum["errors"])
    archive = load_workspace_archive(ws)

    # Copy sanitized public artifacts into `experiments/p04/runs/<run_id>/`
    out.mkdir(parents=True, exist_ok=True)
    for f in ("factor.py", "claims.json", "report.md", "notes.md"):
        src = ws / f
        if src.is_file() and not src.is_symlink() and src.stat().st_size < 60000 and token.encode() not in src.read_bytes():
            (out / f).write_bytes(src.read_bytes())
    save(out / "archive.json", archive)
    save(out / "usage.json", rows)
    save(out / "events.json", [{k: v for k, v in s.items() if k in ("i", "ts", "kind", "tool", "id", "ok")} for s in steps])

    run_meta = {
        "id": run_id,
        "block": block_id,
        "task": task["id"],
        "arm": arm_name,
        "on": list(on_switches),
        "harness_dir": harness_dir.name if b else str(harness_dir),
        "start_utc": utc(),
        "wall": seconds,
        "rc": rc,
        "timed_out": timed_out,
        "calls": len(rows),
        "cost": round(sum(float(r.get("cost_cny", 0.0)) for r in rows), 6),
        "tokens": sum(int(r.get("total_tokens", 0)) for r in rows),
        "delivered": delivered,
        "status": outcome_class["category"],
        "outcome_class": outcome_class,
        "trace": tsum,
    }
    save(out / "run.json", run_meta)
    if b:
        from quantevo.p04b.evidence import capture_run
        capture_run(out,base,steps,cfg,run_meta)

    grade = grade_run_p04(
        out,
        task,
        block_id=block_id,
        probe_store=probe_store,
        panel=panel,
        observed_trials=archive["tracked_count"],
        untracked_bash_scripts=archive["untracked_count"],
        run_meta=run_meta,
        use_docker_worker=True,
    )
    if b:
        from quantevo.p04b.evidence import process_audit
        process_audit(out,grade,run_meta)
    save(out / "grade.json", grade)

    valid_complete = bool(delivered and grade["execution"]["passed"] and grade["process"].get("passed"))
    invalid_impl = bool((out / "factor.py").is_file() and not grade["execution"]["passed"])
    return {
        "run_id": run_id,
        "block": block_id,
        "task": task["id"],
        "arm": arm_name,
        "on": list(on_switches),
        "delivered": delivered,
        "valid_complete": valid_complete,
        "invalid_impl": invalid_impl,
        "cost_cny": run_meta["cost"],
        "tokens": run_meta["tokens"],
        "wall_s": seconds,
        "outcome_class": outcome_class,
        "grade": grade,
        "archive": archive,
        "run_dir": str(out),
    }


class QuantEvoAdapter(NovaAdapter):
    """Official NovaHarness `Adapter` subclass for QuantEvo P04."""

    name = "quantevo_p04"
    PARTIAL_CREDIT = False

    def __init__(self, cfg: dict, trainer=None, *, transport=None, ledger: QuantExperienceLedger | None = None):
        super().__init__(cfg, trainer)
        self.transport = transport
        self.ledger = ledger or QuantExperienceLedger()
        self.probe_store = BlockProbeStore()
        self._mods = load_nova_modules(verify=False)

    def questions(self) -> dict[str, list[str]]:
        dev = [k for k, v in self.cfg["tasks"].items() if v["split"] == "development"]
        val = [k for k, v in self.cfg["tasks"].items() if v["split"] == "validation"]
        return {"train": dev, "val": val}

    def initial_harness(self) -> str:
        bundle_text, _ = pack_harness_dir(AGENTS_H0)
        return bundle_text

    def check(self, source: str) -> str | None:
        base = self.initial_harness()
        res = check_candidate_static(base, source, self.cfg.get("proposer_policy"))
        return None if res["passed"] else "; ".join(res["errors"])

    def attribute(self, q: str, category: str, cases: list[dict], out: Path) -> dict:
        if self.transport is None:
            raise RuntimeError("QuantEvoAdapter.attribute requires a configured GatewayTransport")
        focal = next((c for c in cases if not c.get("pass")), cases[0])
        contrast = next((c for c in cases if c.get("pass")), None)
        return run_automated_diagnosis(
            transport=self.transport,
            model=self.cfg["model"],
            failure_id=f"fail-{q}-{Path(focal['case']).name}",
            task_id=q,
            run_id=Path(focal["case"]).name,
            observed_failure=f"category={category}; focal run did not pass",
            focal_run_dir=Path(focal["case"]),
            contrast_run_dir=Path(contrast["case"]) if contrast else None,
            out_dir=Path(out),
            harness_source=self.initial_harness(),
        )

    def propose(self, out: Path, batch: dict) -> list[dict]:
        if self.transport is None:
            raise RuntimeError("QuantEvoAdapter.propose requires a configured GatewayTransport")
        res = run_proposer_round(
            transport=self.transport,
            model=self.cfg["model"],
            round_id=str(batch.get("id", "round1")),
            parent_harness_dir=Path(batch.get("base_path") or AGENTS_H0),
            diagnoses=list(batch.get("diagnoses") or []),
            experience_text=self.ledger.render_for_proposer(),
            out_dir=Path(out),
            policy=self.cfg.get("proposer_policy"),
        )
        if res.get("outcome") != "proposed":
            return []
        cand = res["candidate"]
        bundle_txt = (ROOT / cand["candidate_dir"] / "harness.bundle").read_text(encoding="utf-8")
        return [
            {
                "proposal_id": cand["candidate_id"],
                "source": bundle_txt,
                "form": "freeform",
                "hook": "harness_files",
                "title": cand["title"],
                "metadata": cand,
            }
        ]

    def distill(self, decisions: list[dict], out: Path) -> list[dict]:
        for d in decisions:
            self.ledger.append(d)
        loaded = self._mods["experience"].load(self.ledger.nova_store_path)
        return loaded.get("rules") or []
