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
let toolTurns = 0, modelTurns = 0;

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

export function currentFactorSha(cwd: string): string | null {
	try {
		const f = join(cwd, "factor.py");
		if (!existsSync(f)) return null;
		return createHash("sha256").update(readFileSync(f)).digest("hex");
	} catch { return null; }
}

export function staleEvidenceNotice(cwd: string): string {
	const sha = currentFactorSha(cwd);
	if (!sha) return "";
	const has = (p: string) => readJsonl(join(cwd, ".qe_archive", p)).some((x) => x?.code_sha256 === sha);
	const ev = has("experiments.jsonl");
	const bt = has("backtests.jsonl");
	if (ev && bt) return "";
	const need = !ev && !bt ? "evaluate.py AND backtest.py" : !ev ? "evaluate.py" : "backtest.py";
	return `\n[harness-r0c-STALE_EVIDENCE] factor.py sha=${sha.slice(0, 12)} has NO matching signed receipt (eval=${ev} bt=${bt}). Re-run ${need} on the CURRENT factor.py before finishing; do not edit factor.py again after the final receipt.`;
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
	// LATE CHECKPOINT: keep original missing-deliverable escalation.
	if (missing.length > 0 && (elapsedS >= budgetS * 0.65 || turns >= callBudget - 4)) {
		parts.push(`MISSING=[${missing.join(", ")}] — save complete deliverables before budget expires.`);
	}
	// FINALIZATION CHECKLIST: emit once the tail budget is in sight so the last calls
	// are spent on evidence/artifact consistency rather than new exploration.
	if (elapsedS >= budgetS * 0.65 || turns >= callBudget - 4) {
		parts.push(
			"FINALIZE ORDER: (1) freeze factor.py, (2) python3 /evaluate.py on the FINAL bytes, (3) python3 /tools/backtest.py on the FINAL bytes, (4) write claims.json with mean/t10 copied from that exact receipt, (5) write report.md containing: opposing/limitation evidence, risk-control & portfolio-exposure discussion, a control or falsification experiment, and a version-lineage note if >1 factor version was tried."
		);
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

// QE evidence v3. Archive projection is a display hint only, never a verification result.
export function renderEvidence(e: any, bt: any): string {
    const s=e?.statistics ?? {};
    const period=s.period_mean_rank_ic ?? {};
    const b=bt?.backtest ?? {};
    const values:Record<string,unknown>={
        mean_ic:s.mean_rank_ic ?? s.mean, nw_t10:s.nw_t10 ?? s.t10,
        full_ctrl_t10:s.incremental_ols?.resid_full_ctrl_nw_t10,
        implied_turnover:s.implied_biweekly_topK_ann_turnover ?? s.implied_turnover,
        low_turn_corr:s.baseline_rank_corrs?.low_turn60,
        early_ic:period.early_2010_2016?.mean_ic, mid_ic:period.mid_2017_2021?.mean_ic,
        late_ic:period.late_2022_2025?.mean_ic,
        excess_0x:b.fee_0x_ann_excess ?? b.fee_0x?.Ann_Excess,
        excess_1x:b.fee_1x?.Ann_Excess, excess_2x:b.fee_2x_ann_excess ?? b.fee_2x?.Ann_Excess,
        beta:b.fee_1x?.ExPost_Beta, turnover:b.fee_1x?.Ann_OneWay_Turnover, ir:b.fee_1x?.IR
    };
    const available=Object.entries(values).filter(([,v])=>Number.isFinite(v));
    const unknown=Object.keys(values).filter(k=>!Number.isFinite(values[k]));
    return "\n[evidence-v3 archive only] exp="+(e?.experiment_id ?? "?")+" bt="+(bt?.experiment_id ?? "?")+
        " "+available.map(([k,v])=>k+"="+v).join(" ")+" unavailable="+(unknown.join(",")||"none");
}

export function buildEvidenceDigest(cwd:string):string {
    const factor=join(cwd,"factor.py");
    if(!existsSync(factor)) return "";
    const sha=createHash("sha256").update(readFileSync(factor)).digest("hex");
    const latest=(path:string)=>readJsonl(join(cwd,".qe_archive",path)).filter(x=>x?.code_sha256===sha).at(-1);
    const e=latest("experiments.jsonl");
    const b=latest("backtests.jsonl");
    return e||b?renderEvidence(e,b):"\n[evidence-v3] current code has no matching archive";
}

export default function (pi: ExtensionAPI) {
	pi.on("turn_start",async()=>{modelTurns+=1;});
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
				const warn = buildBudgetWarning(cwd, usedS, modelTurns, BUDGET_S, CALL_BUDGET);
				const stale = staleEvidenceNotice(cwd);
				const digest = buildEvidenceDigest(cwd);
				return `\n[harness-r0c] wall: ${Math.round(usedS / 60)}/${Math.round(BUDGET_S / 60)}m | tool_steps: ${toolTurns} | model_turns_estimate: ${modelTurns}/${CALL_BUDGET} | evals: ${evals} | backtests: ${bts}${warn}${stale}${digest}`;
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
