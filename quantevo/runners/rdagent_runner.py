"""Run RD-Agent(Q) fin_factor natively in the isolated container.

python -m quantevo.runners.rdagent_runner --loops 2 [--repeat 1]

Native behaviour is kept: RD-Agent proposes hypotheses, writes factor code with CoSTEER,
runs Qlib (LightGBM + TopkDropout) and writes feedback. Adaptations, all recorded:
  * Qlib provider = QuantEvo visible snapshot (CSI 500, 2014-06..2023-12), mounted read-only
  * market csi500 / benchmark SH000905 in the yaml templates (image build step)
  * a conda shim so QlibCondaEnv runs Qlib in the image's own Python
  * LLM traffic goes through the budget gateway with a per-run tag
Segments: train 2016-2020, valid 2021, test 2022-2023 (all inside the visible window).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from quantevo import ROOT
from quantevo.contract import LAB_RUNS, Run, collect_artifacts, docker_image_id, git_state, ledger_usage, new_run_id, sha256_file
from quantevo.runners.common import NET, VISIBLE, archive, gateway_health, hardening, ledger_rows, run_container, utc

IMAGE = "quantevo/rdagent:p02"
MODEL = "deepseek-ai/DeepSeek-V3.2"
SEGMENTS = {"train_start": "2016-01-01", "train_end": "2020-12-31", "valid_start": "2021-01-01",
            "valid_end": "2021-12-31", "test_start": "2022-01-01", "test_end": "2023-12-26"}
# test_end must leave sessions after it: Qlib's backtest reads the next calendar day, and the
# label Ref($close,-2) needs two more. Run rdagent-C-20261214T151150Z-393d used 2023-12-29 (the
# last visible session) and every Qlib backtest failed with IndexError 2336.


def main(loops: int, repeat: int | None, wall: int) -> str:
    run_id = new_run_id("rdagent", "C")
    tag = run_id
    base = LAB_RUNS / run_id
    work, trace = base / "work", base / "trace"
    work.mkdir(parents=True)
    trace.mkdir(parents=True)
    import secrets as _s
    signing_key = _s.token_hex(32)  # RD-Agent signs its log pickles; keep the key so the log can be read later
    (base / "signing_key").write_text(signing_key)
    env = {
        "ARTIFACT_SIGNING_KEY": signing_key,
        "OPENAI_API_KEY": f"qe-{tag}", "OPENAI_API_BASE": "http://qe-gateway:8080/v1",
        "CHAT_MODEL": f"openai/{MODEL}", "EMBEDDING_MODEL": "openai/BAAI/bge-m3",
        "CHAT_TEMPERATURE": "0.5", "LITELLM_LOCAL_MODEL_COST_MAP": "True",
        "LOG_TRACE_PATH": "/work/log", "MODEL_COSTEER_env_type": "conda",
        "HOME": "/home/agent", "PYTHONWARNINGS": "ignore", "CONDA_DEFAULT_ENV": "rdagent4qlib",
        **{f"QLIB_FACTOR_{k}": v for k, v in SEGMENTS.items()},
    }
    run = Run(run_id=run_id, task_id="C_open_explore_rdagent_native", repeat_index=repeat,
              agent={"name": "rdagent", "source": "microsoft/RD-Agent@484776c211e4fbbeef03e0ec00d6bbee7362a4f4",
                     "entry": "rdagent.app.qlib_rd_loop.factor (fin_factor)", "loops": loops, "model": MODEL,
                     "embedding": "BAAI/bge-m3", "temperature": 0.5, "segments": SEGMENTS,
                     "adaptations": ["visible Qlib provider", "csi300->csi500, SH000300->SH000905 in templates", "conda shim", "budget gateway"],
                     "memory": "fresh knowledge base, no prior runs"},
              environment={"image": IMAGE, "image_id": docker_image_id(IMAGE), "network": NET,
                           "data_manifest_sha256": sha256_file(VISIBLE / "manifest.json"), "git": git_state(),
                           "gateway_before": gateway_health()})
    run.started_utc = utc()
    run.save()
    args = ["--network", NET, *hardening(memory="4g", cpus="2"), "--shm-size", "512m"]
    for k, v in env.items():
        args += ["-e", f"{k}={v}"]
    args += ["-v", f"{VISIBLE / 'qlib'}:/home/agent/.qlib/qlib_data/cn_data:ro", "-v", f"{work}:/work",
             "-v", f"{ROOT / 'agents' / 'rdagent' / 'prepare_and_run.sh'}:/opt/qe/prepare_and_run.sh:ro",
             "-v", f"{ROOT / 'agents' / 'rdagent' / 'generate_qe.py'}:/opt/qe/generate_qe.py:ro",
             "-v", f"{ROOT / 'agents' / 'rdagent' / 'extract_trace.py'}:/opt/qe/extract_trace.py:ro",
             IMAGE, "bash", "/opt/qe/prepare_and_run.sh", str(loops)]
    code, timed_out, w = run_container(args, "qe-" + run_id[-24:].lower(), trace / "stdout.log", trace / "stderr.log", wall)
    run.ended_utc, run.wall_seconds = utc(), w
    rows = ledger_rows(tag)
    run.llm_usage = ledger_usage(tag)
    refused = any(r.get("refused") and not r["refused"].startswith("provider") for r in rows)
    provider_fail = any(r["status"] in (401, 402, 403) or str(r.get("refused", "")).startswith("provider") for r in rows)
    if timed_out:
        run.status, run.status_detail = "timeout", f"wall {wall}s"
    elif provider_fail:
        run.status, run.status_detail = "infra_error", "model provider refused calls (401/402/403), e.g. empty account balance"
    elif refused:
        run.status, run.status_detail = "budget_exhausted", next(r["refused"] for r in rows if r.get("refused"))
    elif code == 0:
        run.status = "completed"
    elif not rows:
        run.status, run.status_detail = "infra_error", f"exit={code} before any model call"
    else:
        run.status, run.status_detail = "agent_error", f"exit={code}"
    (trace / "llm_ledger.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    run.save()
    run.append_index()
    print(json.dumps({"run_id": run_id, "status": run.status, "wall_s": w, "usage": run.llm_usage}, indent=1))
    return run_id


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--loops", type=int, default=2)
    ap.add_argument("--repeat", type=int)
    ap.add_argument("--wall", type=int, default=7200)
    a = ap.parse_args()
    main(a.loops, a.repeat, a.wall)
