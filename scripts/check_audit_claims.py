"""Manually verify claims from the A_data_audit run against the visible snapshot."""
import json

import pandas as pd

from quantevo import ROOT

V = ROOT / ".lab/data/qe-csi500-v1"
p = pd.read_parquet(V / "panel.parquet")
u = pd.read_parquet(V / "universe.parquet")
cal = pd.read_parquet(V / "calendar.parquet").date
idx = pd.read_parquet(V / "index.parquet")
out = {}
r = p[(p.instrument == "SH601155") & (p.date == "2015-12-04")][["close", "preclose", "pct_chg", "tradestatus"]]
prev = p[(p.instrument == "SH601155") & (p.date < "2015-12-04")].date.max()
out["SH601155_2015-12-04"] = {"row": r.to_dict("records"), "previous_bar": str(prev)}
out["2018-06-18_in_calendar"] = bool((cal == "2018-06-18").any())
out["2018-06-18_panel_rows"] = int((p.date == "2018-06-18").sum())
out["2018-06-18_index"] = idx[idx.date == "2018-06-18"].to_dict("records")
mem = p[p.in_csi500 == 1].groupby("date").size()
out["member_rows_per_date"] = [int(mem.min()), int(mem.max())]
out["pct_chg_missing_share"] = float(p.pct_chg.isna().mean())
out["pct_chg_missing_share_tradable"] = float(p.loc[p.tradable == 1, "pct_chg"].isna().mean())
not_in_u = sorted(set(p.instrument) - set(u.instrument))
out["panel_not_in_visible_universe"] = len(not_in_u)
sealed_u = pd.read_parquet(ROOT / ".lab/sealed/qe-csi500-v1/universe.parquet")
first = sealed_u.groupby("instrument").start.min()
out["of_which_join_after_2023"] = int((first.reindex(not_in_u) > "2023-12-29").sum())
out["rows_of_future_joiners_in_visible"] = int(p.instrument.isin(not_in_u).sum())
print(json.dumps(out, indent=1, default=str))
(ROOT / "experiments/p02/data/audit_claim_check.json").write_text(json.dumps(out, indent=1, default=str))
