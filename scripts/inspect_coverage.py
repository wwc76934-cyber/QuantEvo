"""Coverage facts on the sealed snapshot (grader side). Prints a JSON summary."""
import json
import pandas as pd
from quantevo import ROOT

sea = ROOT / ".lab/sealed/qe-csi500-v1"
cov = pd.read_parquet(sea / "coverage.parquet")
uni = pd.read_parquet(sea / "universe.parquet")
cal = pd.read_parquet(sea / "calendar.parquet").date
pos = {d: i for i, d in enumerate(cal)}
cov = cov[cov.has_bars]
be = cov.set_index("instrument").bars_end
gaps = []
for _, r in uni.iterrows():
    if r.end >= cal.iloc[-1]:
        continue
    gaps.append(pos.get(be[r.instrument], -1) - pos[r.end] if r.instrument in be else None)
g = pd.Series(gaps, dtype="float")
p01 = json.loads((ROOT / "research/results/20261214T121054Z-coverage/coverage.json").read_text())
out = dict(
    exits=int(len(g)),
    sessions_of_bars_after_exit=g.describe(percentiles=[.01, .05, .5]).round(1).to_dict(),
    exits_with_lt5_sessions_after=int((g < 5).sum()),
    exits_with_lt20_sessions_after=int((g < 20).sum()),
    worst=cov.sort_values("member_sessions_missing_bar", ascending=False).head(8)[["instrument", "bars_start", "bars_end", "member_sessions_missing_bar", "source_row_mismatch"]].astype(str).to_dict("records"),
    p01_keys=list(p01)[:10],
)
print(json.dumps(out, indent=1, default=str))
