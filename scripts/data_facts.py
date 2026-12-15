"""Facts about the snapshot for docs/p02/Data_and_Boundaries.md (grader-side, uses sealed data)."""
import json

import numpy as np
import pandas as pd

from quantevo import ROOT

S = ROOT / ".lab/sealed/qe-csi500-v1"
V = ROOT / ".lab/data/qe-csi500-v1"
p = pd.read_parquet(S / "panel.parquet", columns=["date", "instrument", "tradestatus", "volume", "adj_factor", "is_st", "in_csi500", "close", "preclose", "hfq_close", "pe_ttm", "pct_chg"])
cov = pd.read_parquet(S / "coverage.parquet")
uni = pd.read_parquet(S / "universe.parquet")
mem = p[p.in_csi500 == 1]
size = mem.groupby("date").size()
af = p.adj_factor
g = p.sort_values(["instrument", "date"]).groupby("instrument")
af_jump = (g.adj_factor.pct_change(fill_method=None).abs() > 0.3).sum()
limit_like = ((p.pct_chg.abs() >= 9.8) & (p.tradestatus == 1)).sum()
out = {
    "rows_sealed": int(len(p)), "rows_visible": json.loads((V / "manifest.json").read_text())["rows"],
    "instruments": int(p.instrument.nunique()), "membership_spans": int(len(uni)),
    "member_days": int(len(mem)), "universe_size_min_max_median": [int(size.min()), int(size.max()), float(size.median())],
    "dates_universe_below_500_bars": int((size < 500).sum()), "dates_total": int(size.shape[0]),
    "member_days_missing_bar": int(cov.member_sessions_missing_bar.sum()),
    "suspended_rows": int((p.tradestatus == 0).sum()), "suspended_member_rows": int((mem.tradestatus == 0).sum()),
    "zero_volume_rows": int((p.volume == 0).sum()),
    "adj_factor_missing_rows": int(af.isna().sum()), "adj_factor_below_0_999_rows": int((af < 0.999).sum()),
    "adj_factor_below_1_instruments": int(p.loc[af < 0.999, "instrument"].nunique()),
    "adj_factor_jumps_gt30pct": int(af_jump),
    "st_rows": int((p.is_st == 1).sum()), "st_member_rows": int((mem.is_st == 1).sum()),
    "abs_pct_chg_ge_9_8_rows": int(limit_like),
    "pe_ttm_missing_share_members": float(mem.pe_ttm.isna().mean()),
    "exits": int(cov.n_exits.sum()), "exits_with_lt20_source_sessions_after": int(cov.bars_end_before_exit_plus20.sum()),
    "source_row_mismatch_instruments": cov.loc[cov.source_row_mismatch, "instrument"].tolist(),
    "sessions_after_last_exit_quantiles": cov.source_sessions_after_last_exit.dropna().quantile([0.05, 0.25, 0.5]).round(0).tolist(),
}
(ROOT / "experiments/p02/data").mkdir(parents=True, exist_ok=True)
(ROOT / "experiments/p02/data/snapshot_facts.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
