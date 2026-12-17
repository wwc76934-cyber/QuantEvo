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
