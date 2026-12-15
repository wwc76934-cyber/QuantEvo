import json
import pandas as pd
from quantevo import ROOT
j = json.loads((ROOT / "research/results/20261214T121054Z-coverage/coverage.json").read_text())
codes = [r["code"].replace(".", "").upper() for r in j["rows"]]
cov = pd.read_parquet(ROOT / ".lab/sealed/qe-csi500-v1/coverage.parquet").set_index("instrument")
uni = pd.read_parquet(ROOT / ".lab/sealed/qe-csi500-v1/universe.parquet")
c = cov.loc[[x for x in codes if x in cov.index], ["source_bars_end", "last_member", "n_exits", "bars_end_before_exit_plus20", "member_sessions_missing_bar", "source_sessions_after_last_exit"]]
print(c.to_string())
print(uni[uni.instrument == codes[0]])
raw = pd.read_parquet(ROOT.parent / "csi500-alpha/data/raw/bars_raw/sz.002705.parquet")
print(raw.date.min(), raw.date.max(), len(raw))
