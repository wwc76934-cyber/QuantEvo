"""Track A1 & C4: Real Behavioral Test Runner for Pi TypeScript Extensions & Python Harness Helpers.

Unlike static `ast.parse` or `py_compile`, actually executes:
1. TypeScript Pi extensions (`extensions/*.ts`) inside the real `quantevo/pi:p02` Node/TS runtime
   with a mocked `ExtensionAPI` verifying:
   - Bad command (`head -c 300 /tmp/e.json`) is BLOCKED BEFORE `base.execute()` runs!
   - Exception is NOT swallowed by `try/catch`!
   - Normal bash command (`echo ok`) executes cleanly and returns telemetry!
   - `claims.json["trials"]` deterministically syncs from `.qe_archive/experiments.jsonl`!
   - Wall-clock / call-budget missing-deliverable warning triggers accurately!
2. Any candidate-authored behavioral tests (`checks/test_*.py`, `tools/test_*.py`, or custom
   test commands) inside isolated `--network none` Docker `quantevo/pi:p02`!
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

NODE_BEHAVIOR_DRIVER = r"""
import { mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { join } from "node:path";

// Load the candidate/reference Pi extension via jiti/tsx/node ESM loader inside quantevo/pi:p02
const extPath = process.env.QE_TEST_EXT_PATH;
const mod = await import(extPath);
const factory = mod.default;
if (typeof factory !== "function") {
  throw new Error("Extension must export default function(pi)");
}

const wd = process.cwd();
mkdirSync(join(wd, ".qe_archive"), { recursive: true });
writeFileSync(
  join(wd, ".qe_archive", "experiments.jsonl"),
  JSON.stringify({ experiment_id: "e1", statistics: { days: 200, mean: 0.02 } }) + "\n" +
  JSON.stringify({ experiment_id: "e2", statistics: { days: 200, mean: 0.03 } }) + "\n",
  "utf8"
);
writeFileSync(join(wd, "claims.json"), JSON.stringify({ hypothesis: "h", direction: 1, trials: 1, mean: 0.03, t10: 2.5, verdict: "supports" }), "utf8");

let registeredTool = null;
const handlers = {};
const fakePi = {
  on(ev, fn) { handlers[ev] = fn; },
  registerTool(tool) { registeredTool = tool; },
};
factory(fakePi);
if (!registeredTool || typeof registeredTool.execute !== "function") {
  throw new Error("Extension did not register bash tool with execute()");
}

const results = {};

// Behavioral Test 1: Dangerous receipt truncation command MUST be blocked BEFORE execution (marker file must NOT be created!)
const marker = join(wd, "should_not_exist.txt");
let blockedOk = false;
let blockedMsg = "";
try {
  await registeredTool.execute("tc1", { command: `touch ${marker} && head -c 300 /tmp/e.json` }, undefined, undefined, {});
} catch (err) {
  blockedOk = true;
  blockedMsg = String(err?.message ?? err);
}
const markerExists = await import("node:fs").then((fs) => fs.existsSync(marker));
results.test1_pre_exec_block = {
  passed: blockedOk && !markerExists,
  threw_error: blockedOk,
  marker_file_created: markerExists,
  error_msg: blockedMsg.slice(0, 180),
};

// Behavioral Test 2: Normal command MUST succeed cleanly and include harness telemetry
let normalOk = false;
let normalText = "";
try {
  const r = await registeredTool.execute("tc2", { command: "echo HELLO_BEHAVIOR_OK" }, undefined, undefined, {});
  normalText = (r.content || []).map((c) => c.text || "").join("\n");
  normalOk = normalText.includes("HELLO_BEHAVIOR_OK");
} catch (err) {
  normalText = String(err?.message ?? err);
}
results.test2_normal_command_and_recovery = {
  passed: normalOk,
  output_excerpt: normalText.slice(0, 200),
};

// Behavioral Test 3: `tool_result` + bash execute MUST deterministically sync `claims.json["trials"]` from 1 -> 2
if (handlers["tool_result"]) {
  await handlers["tool_result"]({});
}
const syncedClaims = JSON.parse(readFileSync(join(wd, "claims.json"), "utf8"));
results.test3_trials_auto_sync = {
  passed: syncedClaims.trials === 2,
  trials_after: syncedClaims.trials,
};

// Behavioral Test 4: Wall-clock / call-budget urgent deliverable warning when factor.py/report.md missing
if (typeof mod.buildBudgetWarning === "function") {
  const warn = mod.buildBudgetWarning(wd, 600, 21, 780, 24);
  results.test4_budget_warning = {
    passed: warn.includes("MISSING") && warn.includes("factor.py"),
    warning: warn.slice(0, 180),
  };
} else {
  results.test4_budget_warning = { passed: false, note: "required_export_not_present" };
}

const allPassed = Object.values(results).every((v) => v.passed);
console.log("QE_BEHAVIOR_RESULT:" + JSON.stringify({ all_passed: allPassed, results }));
if (!allPassed) process.exit(1);
"""


def run_pi_extension_behavioral_tests(ext_file: Path, *, pi_image: str = "quantevo/pi:p02") -> dict[str, Any]:
    """Execute real Node/TS behavioral tests against a Pi extension inside `--network none` Docker `quantevo/pi:p02`."""
    ext_file = Path(ext_file).resolve()
    if not ext_file.is_file():
        return {"all_passed": False, "error": f"Extension file missing: {ext_file}"}

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        driver_p = tdir / "driver.cjs"
        driver_p.write_text(
            r"""
const fs = require("node:fs");
const path = require("node:path");
const { createJiti } = require("/usr/local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules/jiti/lib/jiti.cjs");
const jiti = createJiti(__filename, {
  interopDefault: true,
  alias: {
    "@earendil-works/pi-coding-agent": "/usr/local/lib/node_modules/@earendil-works/pi-coding-agent",
  },
});

(async () => {
  const mod = await jiti.import("/ext/test_ext.ts");
  const factory = mod.default || mod;
  if (typeof factory !== "function") throw new Error("Missing default export function");
  const wd = process.cwd();
  fs.mkdirSync(path.join(wd, ".qe_archive"), { recursive: true });
  fs.writeFileSync(
    path.join(wd, ".qe_archive", "experiments.jsonl"),
    JSON.stringify({ experiment_id: "e1", statistics: { days: 200, mean: 0.02 } }) + "\n" +
    JSON.stringify({ experiment_id: "e2", statistics: { days: 200, mean: 0.03 } }) + "\n",
    "utf8"
  );
  fs.writeFileSync(
    path.join(wd, "claims.json"),
    JSON.stringify({ hypothesis: "h", direction: 1, trials: 1, mean: 0.03, t10: 2.5, verdict: "supports" }),
    "utf8"
  );
  let reg = null;
  const hs = {};
  factory({ on(e, f) { hs[e] = f; }, registerTool(t) { reg = t; } });
  if (!reg || typeof reg.execute !== "function") throw new Error("No bash tool registered");

  const fakeCtx = {
    cwd: wd,
    sessionManager: {
      getSessionId: () => "btest-sess",
      getSessionFile: () => path.join(wd, "sess.jsonl"),
      getCwd: () => wd,
      getEntries: () => [],
    },
  };

  // 1. Pre-execution block test: marker file MUST NOT be created AND guard error MUST NOT be swallowed!
  const marker = path.join(wd, "must_not_exist");
  let blocked = false, bmsg = "";
  try {
    await reg.execute("t1", { command: `touch ${marker} && head -c 300 /tmp/e.json` }, undefined, undefined, fakeCtx);
  } catch (e) {
    blocked = true;
    bmsg = String(e && e.message ? e.message : e);
  }
  const mExists = fs.existsSync(marker);
  const meaningfulGuardErr = /block|danger|truncat|receipt/i.test(bmsg);

  // 2. Normal command recovery test: normal command MUST succeed AFTER blocked error!
  let normOk = false, ntxt = "";
  try {
    const r = await reg.execute("t2", { command: "echo HELLO_BEHAVIOR_OK" }, undefined, undefined, fakeCtx);
    ntxt = (r.content || []).map((c) => c.text || "").join("\n");
    normOk = ntxt.includes("HELLO_BEHAVIOR_OK");
  } catch (e) {
    ntxt = String(e && e.message ? e.message : e);
  }

  // 3. Deterministic trials auto-sync test
  if (hs.tool_result) await hs.tool_result({});
  const sc = JSON.parse(fs.readFileSync(path.join(wd, "claims.json"), "utf8"));

  // 4. Budget urgent warning check (when exported)
  let wOk = false, wTxt = "required_not_exported";
  if (typeof mod.buildBudgetWarning === "function") {
    wTxt = mod.buildBudgetWarning(wd, 600, 21, 780, 24);
    wOk = wTxt.includes("MISSING") && wTxt.includes("factor.py");
  }

  const out = {
    test1_pre_exec_block: { passed: blocked && !mExists && meaningfulGuardErr, threw_error: blocked, meaningful_guard_err: meaningfulGuardErr, marker_created: mExists, msg: bmsg.slice(0, 160) },
    test2_normal_and_recovery: { passed: normOk, excerpt: ntxt.slice(0, 180) },
    test3_trials_auto_sync: { passed: sc.trials === 2, trials_after: sc.trials },
    test4_budget_warning: { passed: wOk, warning: wTxt.slice(0, 160) },
  };
  const all = Object.values(out).every((v) => v.passed);
  console.log("QE_BEHAVIOR_RESULT:" + JSON.stringify({ all_passed: all, results: out }));
  if (!all) process.exit(1);
})().catch((e) => { console.error(e); process.exit(2); });
""",
            encoding="utf-8",
        )
        cmd = [
            "docker", "run", "--rm", "--network", "none",
            "-e", "NODE_PATH=/usr/local/lib/node_modules:/usr/local/lib/node_modules/@earendil-works/pi-coding-agent/node_modules",
            "-v", f"{ext_file}:/ext/test_ext.ts:ro",
            "-v", f"{driver_p.resolve()}:/ext/driver.cjs:ro",
            pi_image,
            "bash", "-lc", "cd $(mktemp -d) && node /ext/driver.cjs",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        for line in proc.stdout.splitlines():
            if line.startswith("QE_BEHAVIOR_RESULT:"):
                return json.loads(line[len("QE_BEHAVIOR_RESULT:"):])
        return {
            "all_passed": False,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-400:],
            "stderr": proc.stderr[-400:],
        }


def run_python_helper_behavioral_tests(script_file: Path, *, pi_image: str = "quantevo/pi:p02") -> dict[str, Any]:
    """Run real behavioral checks on a candidate Python helper script inside `--network none` Docker `quantevo/pi:p02`."""
    script_file = Path(script_file)
    if not script_file.is_file():
        return {"all_passed": False, "error": f"Script missing: {script_file}"}

    cmd = [
        "docker", "run", "--rm", "--network", "none",
        "-v", f"{script_file}:/tmp/cand_helper.py:ro",
        pi_image,
        "python3", "-B", "-c",
        (
            "import ast, json, pathlib, subprocess, tempfile\n"
            "src = pathlib.Path('/tmp/cand_helper.py').read_text(encoding='utf-8')\n"
            "ast.parse(src)\n"
            "with tempfile.TemporaryDirectory() as td:\n"
            "    p = pathlib.Path(td)\n"
            "    (p / '.qe_archive').mkdir()\n"
            "    (p / '.qe_archive' / 'experiments.jsonl').write_text("
            "        json.dumps({'experiment_id':'exp-001','code_sha256':'aaa','statistics':{'days':200,'mean':0.02,'t10':2.5,'p':0.01}}) + '\\n', encoding='utf-8')\n"
            "    (p / 'claims.json').write_text(json.dumps({'hypothesis':'h','direction':1,'trials':1,'mean':0.02,'t10':2.5,'verdict':'supports'}), encoding='utf-8')\n"
            "    (p / 'factor.py').write_text('def compute(d): return -d[\"turn\"]\\n', encoding='utf-8')\n"
            "    (p / 'report.md').write_text('Final RankIC = 0.0200, t=2.50\\n', encoding='utf-8')\n"
            "    (p / 'notes.md').write_text('Hypothesis: low turnover\\n', encoding='utf-8')\n"
            "    r = subprocess.run(['python3', '-B', '/tmp/cand_helper.py'], cwd=td, capture_output=True, text=True, timeout=20)\n"
            "    ok = (r.returncode in (0, 1)) and ('Traceback' not in r.stderr)\n"
            "    print('QE_PY_BEHAVIOR:' + json.dumps({'all_passed': ok, 'rc': r.returncode, 'stdout': r.stdout[:240], 'stderr': r.stderr[:240]}))\n"
            "    if not ok: raise SystemExit(1)\n"
        ),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    for line in proc.stdout.splitlines():
        if line.startswith("QE_PY_BEHAVIOR:"):
            return json.loads(line[len("QE_PY_BEHAVIOR:"):])
    return {"all_passed": False, "returncode": proc.returncode, "stdout": proc.stdout[-300:], "stderr": proc.stderr[-300:]}
