/**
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

/**
 * Pre-execution guard (MUST run synchronously BEFORE base.execute() and
 * OUTSIDE any swallowing try/catch). Blocks commands that would byte-truncate
 * a QE_TRUSTED_RECEIPT_JSON receipt via `head -c` / `tail -c` / `cut -c`,
 * which otherwise produces egress_blocked:malformed_receipt_json.
 */
function assertNoReceiptTruncation(cmd: string): void {
	const lower = cmd.toLowerCase();
	const usesByteTruncation =
		lower.includes("head -c") ||
		lower.includes("tail -c") ||
		lower.includes("cut -c") ||
		(/\b(head|tail|cut)\b/.test(lower) && /(^|\s)-c\b/.test(lower));
	if (!usesByteTruncation) return;
	if (lower.includes("qe_trusted_receipt_json") || lower.includes("/tmp/e.json")) {
		throw new Error(
			"BLOCKED: refusing to truncate receipt (head -c / tail -c / cut -c against QE_TRUSTED_RECEIPT_JSON). " +
				"Byte-truncating the receipt causes egress_blocked:malformed_receipt_json. " +
				"Use `cat` or `python -m json.tool` to inspect the receipt instead.",
		);
	}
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
			// Pre-execution truncation guard: BLOCK dangerous commands BEFORE they
			// run. Deliberately placed OUTSIDE the try/catch so the Error is thrown
			// (not swallowed) and the command never executes. Normal commands are
			// unaffected and continue to work after a block.
			assertNoReceiptTruncation(p.command ?? "");
			try {
				const r = await base.execute(id, { ...params, timeout }, signal, onUpdate, ctx);
				auditBash(p.command ?? "", true, Date.now() - start);
				syncObjectiveTrials();
				r.content = [...r.content, { type: "text", text: note() }];
				// Urgent delivery warning if wall clock >= 65% and core deliverables missing
				const usedS = (Date.now() - T0) / 1000;
				if (usedS >= BUDGET_S * 0.65 || toolTurns >= CALL_BUDGET - 4) {
					const cwd = process.cwd();
					const missing = [];
					if (!existsSync(join(cwd, "factor.py"))) missing.push("factor.py");
					if (!existsSync(join(cwd, "claims.json"))) missing.push("claims.json");
					if (!existsSync(join(cwd, "report.md"))) missing.push("report.md");
					if (missing.length > 0) {
						r.content.push({ type: "text", text: `\n[URGENT] Wall ${Math.round(usedS/60)}/${Math.round(BUDGET_S/60)}m, tool turns ${toolTurns}/${CALL_BUDGET}. MISSING: ${missing.join(", ")}. Save deliverables NOW!` });
					}
				}
				return r;
			} catch (e) {
				auditBash(p.command ?? "", false, Date.now() - start);
				const msg = e instanceof Error ? e.message : String(e);
				throw new Error(msg.startsWith("timeout") ? `Command stopped after ${timeout}s.${note()}` : `${msg}${note()}`);
			}
		},
	});
}
