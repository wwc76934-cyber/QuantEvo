/**
 * QuantEvo harness v2 for Pi (added after run B-pi-20261214T142005Z-5096 timed out while one
 * bash call ran a heavy script for 25+ minutes with no timeout).
 *
 * - bash: a default timeout (QE_BASH_TIMEOUT_S, 600 s) when the model gives none; requested
 *   timeouts are capped at 1.5x the default.
 * - every bash result ends with the wall-clock used so far against QE_WALL_BUDGET_S.
 * Nothing else changes: same tools, same prompt, same skill.
 */
import { createBashTool, type ExtensionAPI } from "@earendil-works/pi-coding-agent";

const DEFAULT_S = Number(process.env.QE_BASH_TIMEOUT_S ?? "600");
const BUDGET_S = Number(process.env.QE_WALL_BUDGET_S ?? "0");
const T0 = Date.now();

export default function (pi: ExtensionAPI) {
	const base = createBashTool(process.cwd());
	pi.registerTool({
		...base,
		description: `${base.description} Commands without a timeout are stopped after ${DEFAULT_S} seconds.`,
		async execute(id, params, signal, onUpdate, ctx) {
			const requested = (params as { timeout?: number }).timeout;
			const timeout = requested ? Math.min(requested, DEFAULT_S * 1.5) : DEFAULT_S;
			const note = () => {
				const used = Math.round((Date.now() - T0) / 60000);
				return BUDGET_S ? `\n[harness] wall clock: ${used} of ${Math.round(BUDGET_S / 60)} minutes used.` : "";
			};
			try {
				const r = await base.execute(id, { ...params, timeout }, signal, onUpdate, ctx);
				if (BUDGET_S) r.content = [...r.content, { type: "text", text: note() }];
				return r;
			} catch (e) {
				const msg = e instanceof Error ? e.message : String(e);
				throw new Error(msg.startsWith("timeout") ? `Command stopped after ${timeout} s (harness timeout).${note()}` : `${msg}${note()}`);
			}
		},
	});
}
