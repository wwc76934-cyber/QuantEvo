/**
 * QuantEvo P05-C Engineering Reference Harness R0-C Pi Extension (Track A1 Fix).
 * Fixes all P05-B runtime defects (pre-execution guard, non-swallowed exceptions,
 * zero dead code, wall-clock & call-budget checkpoint warning, deterministic trial sync).
 */
import { createBashTool, type ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const DEFAULT_S = Number(process.env.QE_BASH_TIMEOUT_S ?? "60");
const BUDGET_S = Number(process.env.QE_WALL_BUDGET_S ?? "780");
const CALL_BUDGET = Number(process.env.QE_CALL_BUDGET ?? "24");
const T0 = Date.now();
let toolTurns = 0;

export function checkPreExecutionCommand(cmd: string): string | null {
	const text = String(cmd ?? "");
	const lower = text.toLowerCase();
	const truncating = /\b(?:head|tail)\s+-(?:c|bytes)\b|\bcut\s+-c\b/.test(lower);
	if (truncating) {
		const touchesReceipt =
			lower.includes("qe_trusted_receipt") ||
			lower.includes("/tmp/") ||
			lower.includes("evaluate.py") ||
			lower.includes("backtest.py") ||
			lower.includes("receipt") ||
			/\.json\b/.test(lower);
		if (touchesReceipt) {
			return "BLOCKED_PRE_EXEC: Do NOT truncate receipt/JSON outputs with head -c / tail -c / cut -c (truncated QE_TRUSTED_RECEIPT_JSON breaks verification). Run python3 /evaluate.py directly or inspect /workspace/.qe_archive/experiments.jsonl with python3.";
		}
	}
	return null;
}

export function countValidJsonl(path: string, requireStats: boolean): number {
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

export function syncObjectiveTrials(cwd: string = process.cwd()): boolean {
	try {
		const claimsPath = join(cwd, "claims.json");
		const logPath = join(cwd, ".qe_archive", "experiments.jsonl");
		if (!existsSync(claimsPath) || !existsSync(logPath)) return false;
		const validCount = countValidJsonl(logPath, true);
		if (validCount <= 0) return false;
		const claims = JSON.parse(readFileSync(claimsPath, "utf8"));
		if (claims && typeof claims === "object" && claims.trials !== validCount) {
			claims.trials = validCount;
			claims._runtime_trials_synced = true;
			writeFileSync(claimsPath, JSON.stringify(claims, null, 2) + "\n", "utf8");
			return true;
		}
	} catch {}
	return false;
}

export function buildBudgetWarning(cwd: string, elapsedS: number, turns: number, budgetS: number, callBudget: number): string {
	if (elapsedS < budgetS * 0.65 && turns < callBudget - 4) return "";
	const missing = ["factor.py", "claims.json", "report.md", "notes.md"].filter((f) => !existsSync(join(cwd, f)));
	if (missing.length === 0) return "";
	return `\n[harness-r0c-urgent] elapsed=${Math.round(elapsedS)}/${budgetS}s turns=${turns}/${callBudget} MISSING=[${missing.join(", ")}] — save complete deliverables before budget expires.`;
}

function auditBash(cwd: string, cmd: string, ok: boolean, elapsedMs: number, blockedPreExec: boolean) {
	try {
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
			blocked_pre_exec: blockedPreExec,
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
		syncObjectiveTrials(process.cwd());
	});
	pi.registerTool({
		...base,
		description: `${base.description} Commands without a timeout are stopped after ${DEFAULT_S} seconds.`,
		async execute(id, params, signal, onUpdate, ctx) {
			const cwd = process.cwd();
			const p = params as { command?: string; timeout?: number };
			const cmdStr = p.command ?? "";

			// PRE-EXECUTION GUARD (outside try/catch so error is NEVER swallowed!)
			const preErr = checkPreExecutionCommand(cmdStr);
			if (preErr !== null) {
				auditBash(cwd, cmdStr, false, 0, true);
				throw new Error(preErr);
			}

			const requested = p.timeout;
			const timeout = requested ? Math.min(requested, DEFAULT_S * 2.5) : DEFAULT_S;
			const telemetry = () => {
				const usedS = (Date.now() - T0) / 1000;
				const evals = countValidJsonl(join(cwd, ".qe_archive", "experiments.jsonl"), true);
				const bts = countValidJsonl(join(cwd, ".qe_archive", "backtests.jsonl"), false);
				const warn = buildBudgetWarning(cwd, usedS, toolTurns, BUDGET_S, CALL_BUDGET);
				return `\n[harness-r0c] wall: ${Math.round(usedS / 60)}/${Math.round(BUDGET_S / 60)}m | tool_steps: ${toolTurns}/${CALL_BUDGET} | evals: ${evals} | backtests: ${bts}${warn}`;
			};
			const start = Date.now();
			try {
				const r = await base.execute(id, { ...params, timeout }, signal, onUpdate, ctx);
				auditBash(cwd, cmdStr, true, Date.now() - start, false);
				syncObjectiveTrials(cwd);
				r.content = [...r.content, { type: "text", text: telemetry() }];
				return r;
			} catch (e) {
				auditBash(cwd, cmdStr, false, Date.now() - start, false);
				const msg = e instanceof Error ? e.message : String(e);
				throw new Error(msg.startsWith("timeout") ? `Command stopped after ${timeout}s.${telemetry()}` : `${msg}${telemetry()}`);
			}
		},
	});
}
