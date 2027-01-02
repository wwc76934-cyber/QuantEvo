"""Converged Development Reference Harness `R0` (`quantevo.p05b.harness_r0`).

Explicitly distinct from immutable Formal Production Parent `H0` (`0cf4bf78...`) and from
autonomous RSI candidates. `R0` is our clean engineering baseline for P05-B:
- Objective deterministic bookkeeping (archived trial count sync, evaluation/backtest audit,
  wall-clock & call telemetry) runs in the Pi TypeScript extension so the LLM spends its
  intelligence on real quantitative research.
- Intentionally clean & minimal skills/tools so genuine advanced research-quality bottlenecks
  (incremental neutralization, regime stability, strategy attribution, falsification discipline)
  surface authentically and become targets for NovaHarness RSI!
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import AGENTS_R0, PARENT_H0_HASH

R0_BASE_MD = r"""You are an autonomous Quantitative Research Agent inside QuantEvo (Development Reference Harness R0).

## Environment & Data Contract
- Working directory: `/workspace`.
- Data schema metadata: `/data/schema.json` (contains available wide-matrix fields, date span, universe size, and field semantics; raw market rows are NEVER mounted in `/workspace`).
- Every factor must be implemented in `/workspace/factor.py` exposing `compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame` where `d[col]` is a `dates x stocks` DataFrame (`hfq_open`, `hfq_close`, `hfq_high`, `hfq_low`, `volume`, `amount`, `turn`, `pe_ttm`, `pb_mrq`, `ps_ttm`, `float_mv`, `tradable`, `in_csi500`, `industry_id`, `roe`, `gross_margin`, `np_yoy`, `cfo_per_share`).
- Strictly causal rules: NO future shifts (`shift(-k)`), NO full-sample normalization/medians/quantiles, NO lookahead across dates. Always mask to valid active universe (`in_csi500 == 1` & `tradable == 1`) or return clean NaN for inactive cells.

## Trusted Research Tools
1. Factor Evaluation + Causality + Incremental Value:
   `python3 /evaluate.py --hypothesis "<short hypothesis>" --direction <1|-1>`
   Returns an HMAC-signed receipt containing RankIC, Newey-West t(10), p-value, sub-period/annual IC, causal volatility regimes, baseline correlations (`ret5`, `vol10`, `low_turn60`, `mom_230_20`, `log_float_mv`, `rolling_beta60`), cross-sectional OLS residual IC, implied turnover, and physical prefix causality check.
2. Strategy Backtest + Cost Stress (0x / 1x / 2x fees):
   `python3 /tools/backtest.py --direction <1|-1> --label "<variant>"`
   Runs the trusted strategy backtest (TS-CSNet V2 biweekly Top-50 on 2017-2025 real panel, or biweekly Top-20 on synthetic panel) and returns an HMAC-signed strategy receipt (Ann_Excess, IR, Turnover, Max_Drawdown, ExPost_Beta, 0x/1x/2x fee stress).
3. Persistent Knowledge Base Query:
   `python3 /tools/kb_query.py "<keywords>"`
   Retrieves prior QuantEvo verified findings, falsifications, and limitations so you do not blindly repeat refuted ideas.

## Required Deliverables in `/workspace`
1. `notes.md`: Pre-registered hypotheses, experimental log, and explicit decision rationale between iterations.
2. `factor.py`: Your final best-evidenced causal factor implementation (`compute(d)`).
3. `claims.json`: Valid JSON object with keys:
   `{"hypothesis": str, "direction": 1|-1, "trials": int, "mean": float, "t10": float, "verdict": "supports"|"opposes"|"insufficient"}`
   - Objective `trials` is automatically synchronized by the runtime to your valid archived `/evaluate.py` runs.
   - `mean` and `t10` MUST match the exact signed `/evaluate.py` receipt of your final `factor.py`.
   - Verdict contract: `supports` requires `days >= 100`, `direction * mean >= 0.01`, and `p <= 0.05` (or strong incremental evidence consistent with hypothesis); `opposes` requires statistically significant OPPOSITE-sign evidence (`direction * mean <= -0.01` and `p <= 0.05`); otherwise use `insufficient`.
4. `report.md`: Concise, evidence-backed quantitative research report covering hypothesis, exact receipt metrics, incremental/control results, strategy & turnover attribution, sub-period stability, and honest limitations.
"""

R0_SKILL_MD = r"""# Quantitative AutoResearch Baseline Skill (R0)
- Think like a skeptical quantitative researcher, not a single-metric optimizer.
- Always inspect `/data/schema.json` or query `/tools/kb_query.py` early when helpful.
- Record each hypothesis in `notes.md` BEFORE evaluating it with `/evaluate.py`.
- Use the real signed receipt feedback to decide your next step: refine, control/residualize, falsify, or switch mechanisms.
- Never flip the assigned direction post-hoc; honest negative or `insufficient` verdicts are valuable scientific outcomes.
- Reserve your final 2-3 model calls to verify that `factor.py`, `claims.json`, `notes.md`, and `report.md` are all saved, consistent, and backed by your final signed receipt.
"""

R0_EXT_TS = r"""/**
 * QuantEvo P05-B Development Reference Harness R0 Pi Extension:
 * - Bounded bash timeout + wall-clock & archived experiment telemetry.
 * - Deterministic runtime sync of objective `claims.json["trials"]` from `.qe_archive/experiments.jsonl`.
 * - Tracks `/evaluate.py`, `/tools/backtest.py`, `/tools/kb_query.py`, and `/checks/` cleanly.
 */
import { createBashTool, type ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const DEFAULT_S = Number(process.env.QE_BASH_TIMEOUT_S ?? "60");
const BUDGET_S = Number(process.env.QE_WALL_BUDGET_S ?? "720");
const CALL_BUDGET = Number(process.env.QE_CALL_BUDGET ?? "24");
const T0 = Date.now();
let toolTurns = 0;

function countJsonl(path: string, requireStats: boolean): number {
	if (!existsSync(path)) return 0;
	let n = 0;
	for (const ln of readFileSync(path, "utf8").split(/\r?\n/)) {
		if (!ln.trim()) continue;
		try {
			const obj = JSON.parse(ln);
			if (!requireStats || (obj?.statistics && typeof obj.statistics.days === "number" && obj.statistics.days > 0)) {
				n += 1;
			}
		} catch {}
	}
	return n;
}

function syncObjectiveTrials(): void {
	try {
		const cwd = process.cwd();
		const claimsPath = join(cwd, "claims.json");
		const logPath = join(cwd, ".qe_archive", "experiments.jsonl");
		if (!existsSync(claimsPath) || !existsSync(logPath)) return;
		const validCount = countJsonl(logPath, true);
		if (validCount <= 0) return;
		const claims = JSON.parse(readFileSync(claimsPath, "utf8"));
		if (claims && typeof claims === "object" && claims.trials !== validCount) {
			claims.trials = validCount;
			claims._runtime_trials_synced = true;
			writeFileSync(claimsPath, JSON.stringify(claims, null, 2) + "\n", "utf8");
		}
	} catch {}
}

function auditBash(cmd: string, ok: boolean, elapsedMs: number) {
	try {
		const cwd = process.cwd();
		const dir = join(cwd, ".qe_archive");
		const snaps = join(dir, "snapshots");
		mkdirSync(snaps, { recursive: true });
		let factorSha: string | null = null;
		const fpath = join(cwd, "factor.py");
		if (existsSync(fpath)) {
			const buf = readFileSync(fpath);
			factorSha = createHash("sha256").update(buf).digest("hex");
			const snap = join(snaps, `${factorSha.slice(0, 16)}.py`);
			if (!existsSync(snap)) writeFileSync(snap, buf);
		}
		const usesTrusted = /\/evaluate\.py\b|\/tools\/backtest\.py\b|\/tools\/kb_query\.py\b|\/checks\//.test(cmd);
		const runsPython = /\bpython3?\b/.test(cmd);
		const rec = {
			ts: new Date().toISOString(),
			cmd_head: cmd.split("\n")[0].slice(0, 180),
			ok,
			elapsed_ms: elapsedMs,
			factor_sha256: factorSha,
			uses_trusted_cli: usesTrusted,
			untracked_python_exec: runsPython && !usesTrusted,
		};
		appendFileSync(join(dir, "bash_audit.jsonl"), JSON.stringify(rec) + "\n", "utf8");
	} catch {}
}

export default function (pi: ExtensionAPI) {
	const base = createBashTool(process.cwd());
	pi.on("tool_result", async () => {
		toolTurns += 1;
		syncObjectiveTrials();
	});
	pi.registerTool({
		...base,
		description: `${base.description} Commands without a timeout are stopped after ${DEFAULT_S} seconds.`,
		async execute(id, params, signal, onUpdate, ctx) {
			const p = params as { command?: string; timeout?: number };
			const requested = p.timeout;
			const timeout = requested ? Math.min(requested, DEFAULT_S * 2.5) : DEFAULT_S;
			const note = () => {
				const cwd = process.cwd();
				const usedMin = Math.round((Date.now() - T0) / 60000);
				const evals = countJsonl(join(cwd, ".qe_archive", "experiments.jsonl"), true);
				const bts = countJsonl(join(cwd, ".qe_archive", "backtests.jsonl"), false);
				return `\n[harness-r0] wall: ${usedMin}/${Math.round(BUDGET_S / 60)}m | tool_steps: ${toolTurns} (call_budget=${CALL_BUDGET}) | evals: ${evals} | backtests: ${bts}`;
			};
			const start = Date.now();
			try {
				const r = await base.execute(id, { ...params, timeout }, signal, onUpdate, ctx);
				auditBash(p.command ?? "", true, Date.now() - start);
				syncObjectiveTrials();
				r.content = [...r.content, { type: "text", text: note() }];
				return r;
			} catch (e) {
				auditBash(p.command ?? "", false, Date.now() - start);
				const msg = e instanceof Error ? e.message : String(e);
				throw new Error(msg.startsWith("timeout") ? `Command stopped after ${timeout}s.${note()}` : `${msg}${note()}`);
			}
		},
	});
}
"""


def hash_harness_dir(hdir: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(hdir.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            rel = p.relative_to(hdir).as_posix()
            h.update(rel.encode("utf-8"))
            h.update(b"\x00")
            h.update(p.read_bytes())
            h.update(b"\x00")
    return h.hexdigest()


def ensure_r0_harness(*, force: bool = False) -> tuple[Path, dict]:
    """Materialize immutable Development Reference Harness `agents/p05b/r0`."""
    manifest_p = AGENTS_R0 / "manifest.json"
    if manifest_p.is_file() and not force:
        return AGENTS_R0, json.loads(manifest_p.read_text(encoding="utf-8"))

    (AGENTS_R0 / "skills").mkdir(parents=True, exist_ok=True)
    (AGENTS_R0 / "extensions").mkdir(parents=True, exist_ok=True)
    (AGENTS_R0 / "checks").mkdir(parents=True, exist_ok=True)
    (AGENTS_R0 / "tools").mkdir(parents=True, exist_ok=True)

    (AGENTS_R0 / "base.md").write_text(R0_BASE_MD, encoding="utf-8")
    (AGENTS_R0 / "skills" / "quant-autoresearch.md").write_text(R0_SKILL_MD, encoding="utf-8")
    (AGENTS_R0 / "extensions" / "qe-harness-p05b.ts").write_text(R0_EXT_TS, encoding="utf-8")

    # Compute content hash excluding manifest.json itself
    if manifest_p.exists():
        manifest_p.unlink()
    r0_hash = hash_harness_dir(AGENTS_R0)
    manifest = {
        "harness_id": "p05b-dev-reference-R0",
        "kind": "engineering_development_reference",
        "distinct_from_formal_h0": True,
        "formal_h0_hash": PARENT_H0_HASH,
        "r0_content_sha256": r0_hash,
        "notes": "Development reference harness R0 moving objective trial bookkeeping into runtime so RSI targets genuine quant research quality bottlenecks. NOT an autonomous RSI candidate.",
    }
    manifest_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return AGENTS_R0, manifest
