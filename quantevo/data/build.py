"""Build the P02 research snapshot from the local CSI 500 cache.

Outputs (both outside git):
  visible/  what research agents may read (dates <= visible.end)
  sealed/   full range for the grader only; never mounted into an agent sandbox

Each output has panel.parquet, universe.parquet, calendar.parquet, index.parquet,
coverage.parquet, a Qlib provider, README.md (field semantics) and manifest.json.
Missing values stay missing. Nothing is filled with zero.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from quantevo import ROOT

PRICE_HFQ = ["open", "high", "low", "close"]
RAW_KEEP = ["open", "high", "low", "close", "preclose", "volume", "amount", "turn", "pct_chg", "tradestatus", "is_st"]
VAL_KEEP = ["pe_ttm", "pb_mrq", "ps_ttm", "float_mv"]
LOOKBACK_SESSIONS = 260   # history kept before first membership, for factor warm-up
TAIL_SESSIONS = 60        # kept after last membership, for labels and exits


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def instrument_id(code: str) -> str:
    """sh.600004 -> SH600004 (Qlib style)."""
    ex, num = code.split(".")
    return ex.upper() + num


def load_calendar(raw: Path, start: str, end: str) -> tuple[pd.DatetimeIndex, list[str]]:
    cal = pd.to_datetime(pd.read_parquet(raw / "calendar.parquet").date)
    cal = cal[(cal >= start) & (cal <= end)]
    weekend = cal[cal.dt.dayofweek >= 5]
    cal = pd.DatetimeIndex(cal[cal.dt.dayofweek < 5].sort_values().unique(), name="date")
    return cal, [d.strftime("%Y-%m-%d") for d in weekend]


def membership(raw: Path, cal: pd.DatetimeIndex) -> tuple[pd.DataFrame, dict]:
    """Return long table (instrument, start, end) of observed membership spans in session dates."""
    files = sorted((raw / "members").glob("*.parquet"))
    snaps = []
    issues = {"update_after_snapshot": 0, "snapshot_size": {}}
    for f in files:
        m = pd.read_parquet(f)
        sd = pd.Timestamp(m.snapshot_date.iloc[0])
        assert (pd.to_datetime(m.snapshot_date) == sd).all(), f
        issues["update_after_snapshot"] += int((pd.to_datetime(m.updateDate) > sd).sum())
        issues["snapshot_size"][sd.strftime("%Y-%m-%d")] = int(m.code.nunique())
        snaps.append((sd, set(m.code.map(instrument_id))))
    snaps.sort(key=lambda x: x[0])
    cal_np = cal.values
    per_stock: dict[str, list[list[int]]] = {}
    for i, (sd, members) in enumerate(snaps):
        a = int(np.searchsorted(cal_np, np.datetime64(sd), side="right"))  # next session after snapshot
        b = int(np.searchsorted(cal_np, np.datetime64(snaps[i + 1][0]), side="right")) - 1 if i + 1 < len(snaps) else len(cal) - 1
        if a > b or a >= len(cal):
            continue
        for s in members:
            lst = per_stock.setdefault(s, [])
            if lst and lst[-1][1] + 1 == a:
                lst[-1][1] = b
            else:
                lst.append([a, b])
    out = [(s, cal[a], cal[b]) for s, lst in per_stock.items() for a, b in lst]
    spans = pd.DataFrame(out, columns=["instrument", "start", "end"]).sort_values(["instrument", "start"]).reset_index(drop=True)
    issues["n_snapshots"] = len(snaps)
    issues["first_snapshot"] = snaps[0][0].strftime("%Y-%m-%d")
    issues["last_snapshot"] = snaps[-1][0].strftime("%Y-%m-%d")
    return spans, issues


def read_stock(raw: Path, code: str) -> pd.DataFrame | None:
    fr, fh, fv = raw / "bars_raw" / f"{code}.parquet", raw / "bars_hfq" / f"{code}.parquet", raw / "valuations" / f"{code}.parquet"
    if not fr.exists():
        return None
    r = pd.read_parquet(fr)
    r = r.assign(date=pd.to_datetime(r.date)).drop_duplicates("date").set_index("date")[RAW_KEEP]
    out = r.astype("float64")
    if fh.exists():
        h = pd.read_parquet(fh)
        h = h.assign(date=pd.to_datetime(h.date)).drop_duplicates("date").set_index("date")[PRICE_HFQ].astype("float64")
        out = out.join(h.add_prefix("hfq_"), how="left")
    else:
        for c in PRICE_HFQ:
            out["hfq_" + c] = np.nan
    if fv.exists():
        v = pd.read_parquet(fv)
        v = v.assign(date=pd.to_datetime(v.date)).drop_duplicates("date").set_index("date")[VAL_KEEP].astype("float64")
        out = out.join(v, how="left")
    else:
        for c in VAL_KEEP:
            out[c] = np.nan
    with np.errstate(divide="ignore", invalid="ignore"):
        f = out.hfq_close / out.close
    out["adj_factor"] = f.where(np.isfinite(f) & (out.close > 0))
    out["tradable"] = ((out.tradestatus == 1) & (out.volume > 0) & (out.close > 0)).astype("int8")
    return out


SCHEMA_DOC = """# qe-csi500-v1 ({part})

One row per (date, instrument). Dates are SSE/SZSE sessions in Asia/Shanghai. Prices are CNY per share.

| Field | Meaning | Notes |
|---|---|---|
| date | session date | `{start}` to `{end}` in this part |
| instrument | `SH600004` style id | from source code `sh.600004` |
| open, high, low, close | raw (unadjusted) prices | as traded that day |
| preclose | raw previous close as published | |
| volume | shares traded, raw | 0 on suspension days |
| amount | CNY traded | |
| turn | turnover % reported by source | |
| pct_chg | source daily % change | |
| tradestatus | 1 normal, 0 suspended | from source |
| is_st | 1 if ST that day | source flag, not verified |
| hfq_open, hfq_high, hfq_low, hfq_close | back-adjusted (hfq) prices from source | use for returns |
| adj_factor | hfq_close / close | diagnostic, no independent corporate-action table |
| tradable | 1 if tradestatus==1 and volume>0 and close>0 | a day without trade is still a row |
| pe_ttm, pb_mrq, ps_ttm, float_mv | source valuation fields | **point-in-time not verified**; financial restatements unknown |
| in_csi500 | 1 if the stock was in the observed CSI 500 set that day | weekly snapshot applied from the next session |

Known limits (do not ignore):
- Rows are kept from {lb} sessions before a stock first enters the index to {tail} sessions after its last exit, when the source has them.
- Many stocks have no bars after they leave the index (collector stopped). See coverage.parquet: `bars_end_before_exit_plus20`.
- Membership timing is observed weekly. Exact effective dates and intra-week changes are unknown.
- No delisting, merger or corporate-action table. Missing rows are missing, not zero returns.
- Index: `index.parquet` has CSI 500 price index (000905) and total-return index (H00905, close only).
"""


def build(cfg: dict, out_root: Path | None = None) -> dict:
    t0 = time.time()
    raw = (ROOT / cfg["source_root"]).resolve()
    vis_end = pd.Timestamp(cfg["visible"]["end"])
    full_start, full_end = cfg["visible"]["start"], cfg["sealed"]["end"]
    cal, weekend = load_calendar(raw, "2013-06-01", full_end)
    research_cal = cal[cal >= full_start]
    spans, mem_issues = membership(raw, research_cal)
    codes = sorted({p.stem for p in (raw / "bars_raw").glob("*.parquet")})
    src_hash = {}
    for sub in ["bars_raw", "bars_hfq", "valuations", "members"]:
        for p in sorted((raw / sub).glob("*.parquet")):
            src_hash[f"{sub}/{p.name}"] = sha256_file(p)
    for name in ["calendar.parquet", "000905.parquet", "H00905.parquet", "schedule.parquet", "bars_errors.csv"]:
        src_hash[name] = sha256_file(raw / name)
    errors = pd.read_csv(raw / "bars_errors.csv")

    vis_root = Path(out_root or ROOT / cfg["visible_root"])
    sea_root = Path(out_root.parent / "sealed" if out_root else ROOT / cfg["sealed_root"])
    for d in (vis_root, sea_root):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    writers = {}
    cov_rows = []
    pos = {d: i for i, d in enumerate(cal)}
    n_rows = {"visible": 0, "sealed": 0}
    span_by = {s: g for s, g in spans.groupby("instrument")}
    for code in codes:
        inst = instrument_id(code)
        g = span_by.get(inst)
        if g is None:
            continue
        d = read_stock(raw, code)
        if d is None or d.empty:
            cov_rows.append(dict(instrument=inst, has_bars=False))
            continue
        d = d[d.index.isin(cal)]
        source_bars_end = d.index.max()
        first_in, last_out = g.start.min(), g.end.max()
        lo = cal[max(0, pos[first_in] - LOOKBACK_SESSIONS)]
        hi = cal[min(len(cal) - 1, pos[last_out] + TAIL_SESSIONS)]
        d = d.loc[lo:hi].copy()
        member = pd.Series(0, index=d.index, dtype="int8")
        missing_in_universe = 0
        for _, sp in g.iterrows():
            member.loc[sp.start:sp.end] = 1
            sess = research_cal[(research_cal >= sp.start) & (research_cal <= sp.end)]
            missing_in_universe += int((~sess.isin(d.index)).sum())
        d["in_csi500"] = member
        d.index.name = "date"
        d.insert(0, "instrument", inst)
        d = d.reset_index()
        bars_end = d.date.max() if len(d) else pd.NaT
        exits = [e for e in g.end if e < research_cal[-1]]
        trunc = 0
        after_last_exit = None
        for e in exits:
            after = research_cal[research_cal > e][:20]
            if len(after) == 20 and source_bars_end < after[-1]:
                trunc += 1
        if exits:
            after_last_exit = int(((research_cal > max(exits)) & (research_cal <= source_bars_end)).sum())
        cov_rows.append(dict(
            instrument=inst, has_bars=True, bars_start=d.date.min(), bars_end=bars_end,
            first_member=first_in, last_member=last_out, n_spans=len(g), n_exits=len(exits),
            member_sessions_missing_bar=missing_in_universe, bars_end_before_exit_plus20=trunc,
            source_bars_end=source_bars_end, source_sessions_after_last_exit=after_last_exit,
            suspended_rows=int((d.tradestatus == 0).sum()), adj_factor_missing=int(d.adj_factor.isna().sum()),
            source_row_mismatch=bool(code in set(errors.code)),
        ))
        for part, frame in (("visible", d[d.date <= vis_end]), ("sealed", d)):
            if frame.empty:
                continue
            tbl = pa.Table.from_pandas(frame, preserve_index=False)
            root = vis_root if part == "visible" else sea_root
            if part not in writers:
                writers[part] = pq.ParquetWriter(root / "panel.parquet", tbl.schema, compression="zstd")
            writers[part].write_table(tbl)
            n_rows[part] += len(frame)
    for w in writers.values():
        w.close()

    cov = pd.DataFrame(cov_rows)
    idx = pd.read_parquet(raw / "000905.parquet").assign(date=lambda x: pd.to_datetime(x.date)).set_index("date")
    tr = pd.read_parquet(raw / "H00905.parquet").assign(date=lambda x: pd.to_datetime(x.date)).set_index("date")
    index = idx[["open", "high", "low", "close"]].add_prefix("csi500_").join(tr[["close"]].rename(columns={"close": "csi500tr_close"}))
    index = index[index.index.isin(research_cal)].reset_index()
    manifests = {}
    for part, root, end in (("visible", vis_root, vis_end), ("sealed", sea_root, pd.Timestamp(full_end))):
        c = research_cal[research_cal <= end]
        pd.DataFrame({"date": c}).to_parquet(root / "calendar.parquet", index=False)
        sp = spans[spans.start <= end].copy()
        sp["end"] = sp.end.clip(upper=c[-1])
        sp.to_parquet(root / "universe.parquet", index=False)
        index[index.date <= end].to_parquet(root / "index.parquet", index=False)
        if part == "sealed":
            # Coverage uses post-visible facts and is the answer key for the data-audit task.
            cov.to_parquet(root / "coverage.parquet", index=False)
        (root / "README.md").write_text(SCHEMA_DOC.format(part=part, start=c[0].date(), end=c[-1].date(), lb=LOOKBACK_SESSIONS, tail=TAIL_SESSIONS), encoding="utf-8")
        files = {p.name: sha256_file(p) for p in sorted(root.glob("*.parquet"))}
        man = dict(snapshot_id=cfg["snapshot_id"], part=part, start=str(c[0].date()), end=str(c[-1].date()),
                   sessions=len(c), rows=n_rows[part], instruments=int(cov.has_bars.sum()),
                   files=files, source_root=str(cfg["source_root"]), source_files=len(src_hash),
                   source_digest=hashlib.sha256(json.dumps(src_hash, sort_keys=True).encode()).hexdigest(),
                   calendar_weekend_rows_dropped=weekend, membership=dict(mem_issues, snapshot_size=None))
        (root / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
        manifests[part] = man
    (sea_root / "source_hashes.json").write_text(json.dumps(src_hash, indent=1), encoding="utf-8")
    (sea_root / "membership_issues.json").write_text(json.dumps(mem_issues, indent=1), encoding="utf-8")
    summary = dict(seconds=round(time.time() - t0, 1), rows=n_rows, spans=len(spans),
                   instruments=int(cov.has_bars.sum()),
                   stocks_with_truncated_exit=int((cov.get("bars_end_before_exit_plus20", pd.Series(dtype=int)) > 0).sum()),
                   exits=int(cov.get("n_exits", pd.Series(dtype=int)).sum()),
                   truncated_exits=int(cov.get("bars_end_before_exit_plus20", pd.Series(dtype=int)).sum()),
                   member_sessions_missing_bar=int(cov.get("member_sessions_missing_bar", pd.Series(dtype=int)).sum()),
                   update_after_snapshot=mem_issues["update_after_snapshot"])
    return dict(summary=summary, manifests=manifests)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "configs/p02_data.json"))
    a = ap.parse_args()
    res = build(json.loads(Path(a.config).read_text(encoding="utf-8")))
    print(json.dumps(res["summary"], indent=1))
