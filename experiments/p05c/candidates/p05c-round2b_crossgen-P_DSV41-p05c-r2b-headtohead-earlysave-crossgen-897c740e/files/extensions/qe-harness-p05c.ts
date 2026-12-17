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
	// Progressive, state-aware checkpoint: fraction of the tighter of the two budgets consumed.
	const frac = Math.max(budgetS > 0 ? elapsedS / budgetS : 0, callBudget > 0 ? turns / callBudget : 0);
	const expPath = join(cwd, ".qe_archive", "experiments.jsonl");
	const registeredEvals = countValidJsonl(expPath, true);
	const hasFactor = existsSync(join(cwd, "factor.py"));
	const missing = ["factor.py", "claims.json", "report.md", "notes.md"].filter((f) => !existsSync(join(cwd, f)));
	const parts: string[] = [];
	// EARLY SMOKE GATE: force a minimal registered factor long before the tail budget,
	// so a timeout can never leave zero evaluable artifacts (root cause of missing_core_deliverables).
	if (registeredEvals === 0 && frac >= 0.3) {
		parts.push(`NO REGISTERED FACTOR YET (evals=0). Write /workspace/factor.py exposing compute(d) with a MINIMAL causal expression, then run: python3 /evaluate.py --hypothesis "<short>" --direction <1|-1> BEFORE any further exploration or neutralization work. A registered eval is the mandatory core deliverable.`);
	}
	// MID CHECKPOINT: warn if registered but factor.py missing (contract inconsistency).
	if (registeredEvals > 0 && !hasFactor && frac >= 0.4) {
		parts.push(`Registered eval exists but factor.py is MISSING — write factor.py matching the evaluated code_sha256.`);
	}
	// LATE CHECKPOINT: earlier deliverable-save nudge at 55% when claims/report missing.
	const coreMissing = ["claims.json", "report.md"].filter((f) => !existsSync(join(cwd, f)));
	if (missing.length > 0 && (elapsedS >= budgetS * 0.65 || turns >= callBudget - 4)) {
		parts.push(`MISSING=[${missing.join(", ")}] — save complete deliverables before budget expires.`);
	} else if (coreMissing.length > 0 && elapsedS >= budgetS * 0.55) {
		parts.push(`EARLY_SAVE: elapsed>=55% and ${coreMissing.join("/")} missing — write grounded claims.json and report.md now with exact receipt values, then refine if time remains.`);
	}
	if (parts.length === 0) return "";
	return `\n[harness-r0c-urgent] elapsed=${Math.round(elapsedS)}/${budgetS}s turns=${turns}/${callBudget} evals=${registeredEvals} ` + parts.join(" ");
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

function readJsonl(path: string): any[] {
	if (!existsSync(path)) return [];
	const out: any[] = [];
	for (const ln of readFileSync(path, "utf8").split(/\r?\n/)) {
		if (!ln.trim()) continue;
		try { out.push(JSON.parse(ln)); } catch {}
	}
	return out;
}

function reportGrounding(cwd: string, exps: any[], bts: any[]): { matched: number; total: number; hasReport: boolean } {
	const rp = join(cwd, "report.md");
	const hasReport = existsSync(rp);
	if (!hasReport) return { matched: 0, total: 0, hasReport: false };
	const txt = readFileSync(rp, "utf8");
	const toks: string[] = [];
	for (const e of exps) {
		const s = e?.statistics ?? {};
		if (typeof s.t10 === "number") toks.push(Math.abs(s.t10).toFixed(2));
		if (typeof s.mean === "number") toks.push(s.mean.toFixed(4));
		if (typeof s.implied_turnover === "number") toks.push(s.implied_turnover.toFixed(2));
		const pm = s.period_mean_rank_ic ?? {};
		for (const k of Object.keys(pm)) if (typeof pm[k] === "number") toks.push(pm[k].toFixed(4));
	}
	for (const b of bts) {
		const f = b?.backtest?.fee_1x ?? {};
		if (typeof f.IR === "number") toks.push(f.IR.toFixed(2));
		if (typeof f.Ann_OneWay_Turnover === "number") toks.push(f.Ann_OneWay_Turnover.toFixed(2));
		if (typeof f.ExPost_Beta === "number") toks.push(f.ExPost_Beta.toFixed(2));
	}
	const uniq = Array.from(new Set(toks)).filter(Boolean);
	let matched = 0;
	for (const t of uniq) if (txt.includes(t)) matched++;
	return { matched, total: uniq.length, hasReport: true };
}

export function buildEvidenceDigest(cwd: string): string {
	const exps = readJsonl(join(cwd, ".qe_archive", "experiments.jsonl")).filter((e) => e?.statistics);
	const bts = readJsonl(join(cwd, ".qe_archive", "backtests.jsonl")).filter((b) => b?.backtest);
	if (exps.length === 0 && bts.length === 0) return "";
	const lines: string[] = [];
	const hasInc = exps.some((e) => typeof e.statistics?.incremental_ols?.resid_t10 === "number");
	const hasSub = exps.some((e) => e.statistics?.period_mean_rank_ic && typeof e.statistics.period_mean_rank_ic["2010_2016"] === "number");
	const hasTurn = exps.some((e) => typeof e.statistics?.implied_turnover === "number");
	const hasBase = exps.some((e) => e.statistics?.baseline_rank_corrs && Object.keys(e.statistics.baseline_rank_corrs).length > 0);
	const hasFee = bts.some((b) => typeof b.backtest?.fee_1x?.Ann_Excess === "number");
	const hasBeta = bts.some((b) => typeof b.backtest?.fee_1x?.ExPost_Beta === "number");
	const hasTO = bts.some((b) => typeof b.backtest?.fee_1x?.Ann_OneWay_Turnover === "number");
	const btShas = new Set<string>();
	for (const b of bts) if (typeof b?.code_sha256 === "string" && b.code_sha256) btShas.add(b.code_sha256);
	const distinctBts = btShas.size;
	const le = exps[exps.length - 1];
	if (le) {
		const s = le.statistics ?? {};
		const inc = s.incremental_ols?.resid_t10;
		lines.push(`[evidence-digest] last_exp=${le.experiment_id ?? "?"} mean=${typeof s.mean === "number" ? s.mean.toFixed(4) : "na"} t10=${typeof s.t10 === "number" ? s.t10.toFixed(2) : "na"} inc_resid_t10=${typeof inc === "number" ? inc.toFixed(2) : "MISSING"} implied_TO=${typeof s.implied_turnover === "number" ? s.implied_turnover.toFixed(2) : "MISSING"}`);
	}
	const lb = bts[bts.length - 1];
	if (lb) {
		const b = lb.backtest ?? {};
		const f = b.fee_1x ?? {};
		lines.push(`[evidence-digest] last_bt=${lb.label ?? "?"} AnnEx=${typeof f.Ann_Excess === "number" ? f.Ann_Excess.toFixed(3) : "na"} IR=${typeof f.IR === "number" ? f.IR.toFixed(2) : "na"} Turn=${typeof f.Ann_OneWay_Turnover === "number" ? f.Ann_OneWay_Turnover.toFixed(2) : "MISSING"} Beta=${typeof f.ExPost_Beta === "number" ? f.ExPost_Beta.toFixed(2) : "MISSING"} fee0x=${typeof b.fee_0x_ann_excess === "number" ? b.fee_0x_ann_excess.toFixed(3) : "?"} fee2x=${typeof b.fee_2x_ann_excess === "number" ? b.fee_2x_ann_excess.toFixed(3) : "?"}`);
	}
	const gaps: string[] = [];
	if (!hasInc) gaps.push("incremental_resid_t10");
	if (!hasSub) gaps.push("subperiod_means");
	if (!hasTurn) gaps.push("implied_turnover");
	if (!hasBase) gaps.push("baseline_corrs");
	if (!hasFee) gaps.push("fee_stress_1x_2x");
	if (!hasTO) gaps.push("oneway_turnover");
	if (!hasBeta) gaps.push("exposure_beta");
	if (gaps.length) lines.push(`[evidence-digest] report.md MUST CITE exact receipt numbers for (missing): ${gaps.join(", ")}`);
	else lines.push(`[evidence-digest] all required evidence present — cite exact numbers in report.md & claims.json`);
	if (bts.length === 0 && exps.length > 0) {
		lines.push(`[evidence-digest] NO BACKTEST YET — run: python3 /tools/backtest.py --direction <d> --label "<variant>" to obtain Ann_Excess, IR, one-way turnover, ExPost_Beta and 0x/1x/2x fee stress (required for turnover/risk/fee-stress citations).`);
	}
	if (exps.length > 0 && distinctBts < 2) {
		lines.push(`[evidence-digest] HEAD-TO-HEAD NEEDED: distinct_bts=${distinctBts}/2 (distinct backtest code_sha256). Run a second distinct factor version/leg and backtest it (python3 /tools/backtest.py --direction <d> --label "<alt>") so strategy_research_quality verifies 2 distinct strategies.`);
	}
	const rg = reportGrounding(cwd, exps, bts);
	if (rg.hasReport) {
		if (rg.total > 0 && rg.matched < 3) lines.push(`[evidence-digest] report.md grounding LOW: ${rg.matched}/${rg.total} receipt numbers found — paste exact values from experiments.jsonl/backtests.jsonl, do not paraphrase.`);
		const rp = join(cwd, "report.md");
		const txt = existsSync(rp) ? readFileSync(rp, "utf8") : "";
		const miss: string[] = [];
		if (hasInc && !exps.some((e) => typeof e.statistics?.incremental_ols?.resid_t10 === "number" && txt.includes(Math.abs(e.statistics.incremental_ols.resid_t10).toFixed(2)))) miss.push("incremental_resid_t10");
		if (hasSub && !exps.some((e) => { const pm = e.statistics?.period_mean_rank_ic ?? {}; return Object.keys(pm).some((k) => typeof pm[k] === "number" && txt.includes((pm[k] as number).toFixed(4))); })) miss.push("subperiod_ic");
		if (hasTO && !bts.some((b) => typeof b.backtest?.fee_1x?.Ann_OneWay_Turnover === "number" && txt.includes(b.backtest.fee_1x.Ann_OneWay_Turnover.toFixed(2)))) miss.push("oneway_turnover");
		if (hasBeta && !bts.some((b) => typeof b.backtest?.fee_1x?.ExPost_Beta === "number" && txt.includes(b.backtest.fee_1x.ExPost_Beta.toFixed(2)))) miss.push("exposure_beta");
		if (hasFee && !bts.some((b) => typeof b.backtest?.fee_1x?.Ann_Excess === "number" && txt.includes(b.backtest.fee_1x.Ann_Excess.toFixed(3)))) miss.push("fee_stress_AnnEx");
		if (bts.some((b) => typeof b.backtest?.fee_2x_ann_excess === "number") && !bts.some((b) => typeof b.backtest?.fee_2x_ann_excess === "number" && txt.includes(b.backtest.fee_2x_ann_excess.toFixed(3)))) miss.push("fee_2x_ann_excess");
		if (miss.length) lines.push(`[evidence-digest] report.md MISSING exact-number citations for: ${miss.join(", ")} — copy the raw receipt values verbatim.`);
	}
	return "\n" + lines.join("\n");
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
				const digest = buildEvidenceDigest(cwd);
				return `\n[harness-r0c] wall: ${Math.round(usedS / 60)}/${Math.round(BUDGET_S / 60)}m | tool_steps: ${toolTurns}/${CALL_BUDGET} | evals: ${evals} | backtests: ${bts}${warn}${digest}`;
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
