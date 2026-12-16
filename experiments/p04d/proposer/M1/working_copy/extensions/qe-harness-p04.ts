/**
 * QuantEvo P04 H0 Pi extension:
 * - Inherits P02/P03 bounded bash timeout + wall-clock budget notice.
 * - Passively observes bash calls to archive `factor.py` snapshots and flag any custom
 *   python scripts executed outside `/evaluate.py` as `untracked_bash_execution` in
 *   `/workspace/.qe_archive/bash_audit.jsonl`, without restricting open-ended research.
 */
import { createBashTool, type ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const DEFAULT_S = Number(process.env.QE_BASH_TIMEOUT_S ?? "45");
const BUDGET_S = Number(process.env.QE_WALL_BUDGET_S ?? "600");
const T0 = Date.now();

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
		const usesEvaluate = /\/evaluate\.py\b/.test(cmd);
		const runsPython = /\bpython3?\b/.test(cmd);
		const rec = {
			ts: new Date().toISOString(),
			cmd_head: cmd.split("\n")[0].slice(0, 160),
			ok,
			elapsed_ms: elapsedMs,
			factor_sha256: factorSha,
			uses_evaluate_py: usesEvaluate,
			untracked_python_exec: runsPython && !usesEvaluate,
		};
		appendFileSync(join(dir, "bash_audit.jsonl"), JSON.stringify(rec) + "\n", "utf8");
	} catch {
		// Never break agent tool execution due to passive archival
	}
}

export default function (pi: ExtensionAPI) {
	const base = createBashTool(process.cwd());
	pi.registerTool({
		...base,
		description: `${base.description} Commands without a timeout are stopped after ${DEFAULT_S} seconds.`,
		async execute(id, params, signal, onUpdate, ctx) {
			const p = params as { command?: string; timeout?: number };
			const requested = p.timeout;
			const timeout = requested ? Math.min(requested, DEFAULT_S * 1.5) : DEFAULT_S;
			const note = () => {
				const used = Math.round((Date.now() - T0) / 60000);
				return BUDGET_S ? `\n[harness] wall clock: ${used} of ${Math.round(BUDGET_S / 60)} minutes used.` : "";
			};
			const start = Date.now();
			try {
				const r = await base.execute(id, { ...params, timeout }, signal, onUpdate, ctx);
				auditBash(p.command ?? "", true, Date.now() - start);
				if (BUDGET_S) r.content = [...r.content, { type: "text", text: note() }];
				return r;
			} catch (e) {
				auditBash(p.command ?? "", false, Date.now() - start);
				const msg = e instanceof Error ? e.message : String(e);
				throw new Error(msg.startsWith("timeout") ? `Command stopped after ${timeout} s (harness timeout).${note()}` : `${msg}${note()}`);
			}
		},
	});
}
