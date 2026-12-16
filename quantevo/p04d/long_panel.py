"""Track A (T02): Unified read-only Long-Horizon (2009–2025) QuantEvo Data Adapter.

Reuses existing local assets strictly read-only without copying GBs into the git repo:
- `D:/QuantProjects/tscs-alpha/data/v2_extended/` (2009-01-05..2025-12-31, 4,130 trading days,
  1,681 historical CSI 500 stocks, 870 weekly member snapshots, PIT Shenwan L1 industry,
  daily raw+HFQ OHLCV, turnover, PE_TTM, PB_MRQ, PS_TTM, float_mv, H00905 & 000905 benchmarks)
- `D:/QuantProjects/dfl-csi-alpha/data/incremental/quarterly_reports/` (2014Q1..2025Q4 PIT
  quarterly financials joined strictly by `pub_date <= date`).

Produces a reproducible, SHA-256-manifested local snapshot under `.lab/p04d/` with explicit
historical period splits and PIT caveats.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from quantevo.p04 import digest, read, save

from . import DFL_ROOT, LAB, OUT, TSCS_ROOT

FROZEN_SPLITS = {
    "warmup": ("2009-01-05", "2009-12-31"),
    "early_research": ("2010-01-04", "2016-12-30"),
    "mid_validation": ("2017-01-03", "2021-12-31"),
    "late_robustness_exposed": ("2022-01-04", "2025-12-31"),
    "p03_legacy_window_exposed": ("2022-01-04", "2023-12-29"),
}


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_weekly_membership_map(members_dir: Path, cal_dates: pd.DatetimeIndex) -> dict[str, set[pd.Timestamp]]:
    """Map each weekly snapshot date forward causally to trading days until next snapshot."""
    snap_files = sorted(members_dir.glob("*.parquet"))
    snaps: list[tuple[pd.Timestamp, set[str]]] = []
    for fp in snap_files:
        sdate = pd.Timestamp(fp.stem)
        df = pd.read_parquet(fp, columns=["code"])
        snaps.append((sdate, set(df["code"].astype(str))))
    snaps.sort(key=lambda x: x[0])

    # Assign each calendar trading day the latest snapshot_date <= cal_date (strictly causal)
    snap_dates = np.array([s[0].value for s in snaps], dtype=np.int64)
    cal_vals = cal_dates.asi8
    idx = np.searchsorted(snap_dates, cal_vals, side="right") - 1

    stock_active_dates: dict[str, list[pd.Timestamp]] = {}
    for d_i, s_i in enumerate(idx):
        if s_i < 0:
            continue
        dt = cal_dates[d_i]
        for code in snaps[s_i][1]:
            stock_active_dates.setdefault(code, []).append(dt)
    return {k: set(v) for k, v in stock_active_dates.items()}


def _load_pit_industry(ind_path: Path) -> pd.DataFrame:
    ind = pd.read_parquet(ind_path)
    ind["start_date"] = pd.to_datetime(ind["start_date"]).astype("datetime64[ns]")
    ind = ind.sort_values(["code", "start_date"]).drop_duplicates(subset=["code", "start_date"], keep="last")
    return ind[["code", "start_date", "industry"]]


def _load_pit_quarterly(qdir: Path) -> pd.DataFrame:
    frames = []
    for fp in sorted(qdir.glob("*.parquet")):
        df = pd.read_parquet(fp, columns=["code", "report_date", "pub_date", "roe", "gross_margin", "np_yoy", "cfo_per_share"])
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["code", "pub_date", "roe", "gross_margin", "np_yoy", "cfo_per_share"])
    q = pd.concat(frames, ignore_index=True)
    q["pub_date"] = pd.to_datetime(q["pub_date"], errors="coerce").astype("datetime64[ns]")
    q["report_date"] = pd.to_datetime(q["report_date"], errors="coerce").astype("datetime64[ns]")
    q = q.dropna(subset=["pub_date"]).sort_values(["code", "pub_date", "report_date"])
    # On same pub_date, keep latest report_date
    q = q.drop_duplicates(subset=["code", "pub_date"], keep="last")
    return q[["code", "pub_date", "roe", "gross_margin", "np_yoy", "cfo_per_share"]]


def build_long_horizon_panel(force: bool = False) -> tuple[Path, dict]:
    """Build or load the standardized 2009-2025 CSI 500 daily research panel in `.lab/p04d/`."""
    LAB.mkdir(parents=True, exist_ok=True)
    out_parquet = LAB / "panel_long_2009_2025.parquet"
    bench_parquet = LAB / "benchmarks_2009_2025.parquet"
    manifest_path = OUT / "long_panel_manifest.json"
    if not force and out_parquet.is_file() and bench_parquet.is_file() and manifest_path.is_file():
        return out_parquet, read(manifest_path)

    v2 = TSCS_ROOT / "data" / "v2_extended"
    cal = pd.read_parquet(v2 / "calendar.parquet")
    cal_dates = pd.DatetimeIndex(sorted(pd.to_datetime(cal["date"]).unique()))
    cal_set = set(cal_dates)

    # Benchmarks (000905 price & H00905 total return)
    b_price = pd.read_parquet(v2 / "000905.parquet")[["date", "close"]].rename(columns={"close": "csi500_price"})
    b_tr = pd.read_parquet(v2 / "H00905.parquet")[["date", "close"]].rename(columns={"close": "csi500_total_return"})
    b_price["date"] = pd.to_datetime(b_price["date"])
    b_tr["date"] = pd.to_datetime(b_tr["date"])
    bench = pd.merge(b_price, b_tr, on="date", how="outer").sort_values("date").reset_index(drop=True)
    bench.to_parquet(bench_parquet, index=False)

    # Weekly dynamic CSI 500 membership (strictly causal forward-carry from weekly Friday snapshot)
    active_map = _load_weekly_membership_map(v2 / "members", cal_dates)
    ind_df = _load_pit_industry(v2 / "reference" / "industry_map_pit.parquet")
    ind_by_code = {c: g.sort_values("start_date") for c, g in ind_df.groupby("code")}
    q_df = _load_pit_quarterly(DFL_ROOT / "data" / "incremental" / "quarterly_reports")
    q_by_code = {c: g.sort_values("pub_date") for c, g in q_df.groupby("code")}

    # Map industry names to deterministic integer IDs (0 = UNKNOWN)
    ind_names = ["UNKNOWN"] + sorted(ind_df["industry"].dropna().unique().tolist())
    ind_to_id = {name: i for i, name in enumerate(ind_names)}

    raw_files = sorted((v2 / "bars_raw").glob("*.parquet"))
    chunks: list[pd.DataFrame] = []
    for fp in raw_files:
        code = fp.stem
        hfq_fp = v2 / "bars_hfq" / fp.name
        val_fp = v2 / "valuations" / fp.name
        if not hfq_fp.is_file():
            continue
        raw = pd.read_parquet(fp, columns=["date", "open", "close", "high", "low", "preclose", "volume", "amount", "turn", "tradestatus", "is_st"])
        hfq = pd.read_parquet(hfq_fp, columns=["date", "open", "close", "high", "low"]).rename(
            columns={"open": "hfq_open", "close": "hfq_close", "high": "hfq_high", "low": "hfq_low"}
        )
        raw["date"] = pd.to_datetime(raw["date"]).astype("datetime64[ns]")
        hfq["date"] = pd.to_datetime(hfq["date"]).astype("datetime64[ns]")
        df = pd.merge(raw, hfq, on="date", how="inner")
        df = df[df["date"].isin(cal_set)].sort_values("date").drop_duplicates(subset=["date"], keep="last")
        if df.empty:
            continue

        if val_fp.is_file():
            val = pd.read_parquet(val_fp, columns=["date", "pe_ttm", "pb_mrq", "ps_ttm", "float_mv"])
            val["date"] = pd.to_datetime(val["date"]).astype("datetime64[ns]")
            val = val.drop_duplicates(subset=["date"], keep="last")
            df = pd.merge(df, val, on="date", how="left")
        else:
            for col in ("pe_ttm", "pb_mrq", "ps_ttm", "float_mv"):
                df[col] = np.nan

        # Strict PIT Shenwan L1 industry as-of join (start_date <= date)
        if code in ind_by_code:
            ig = ind_by_code[code]
            m_ind = pd.merge_asof(
                df[["date"]].sort_values("date"),
                ig[["start_date", "industry"]].sort_values("start_date"),
                left_on="date",
                right_on="start_date",
                direction="backward",
            )
            df["industry_id"] = m_ind["industry"].map(ind_to_id).fillna(0).astype("int16").to_numpy()
        else:
            df["industry_id"] = np.int16(0)

        # Strict PIT quarterly fundamentals as-of join (pub_date <= date; 2014Q1-2025Q4 only)
        if code in q_by_code:
            qg = q_by_code[code]
            m_q = pd.merge_asof(
                df[["date"]].sort_values("date"),
                qg[["pub_date", "roe", "gross_margin", "np_yoy", "cfo_per_share"]].sort_values("pub_date"),
                left_on="date",
                right_on="pub_date",
                direction="backward",
            )
            for col in ("roe", "gross_margin", "np_yoy", "cfo_per_share"):
                df[col] = m_q[col].astype("float32").to_numpy()
        else:
            for col in ("roe", "gross_margin", "np_yoy", "cfo_per_share"):
                df[col] = np.float32(np.nan)

        act = active_map.get(code, set())
        df["in_csi500"] = df["date"].isin(act).astype("int8")

        # Exact open-only tradability (matches TS-CSNet V2 board price limit rules)
        date_ints = (df["date"].dt.year * 10000 + df["date"].dt.month * 100 + df["date"].dt.day).to_numpy()
        is_st = df["is_st"].fillna(0).astype("int8").to_numpy()
        lim = np.full(len(df), 0.10, dtype=np.float64)
        if code.startswith("sh.688"):
            lim[date_ints >= 20190722] = 0.20
        elif code.startswith(("sz.300", "sz.301")):
            lim[date_ints >= 20200824] = 0.20
            lim[(date_ints < 20200824) & (is_st == 1)] = 0.05
        else:
            lim[is_st == 1] = 0.05

        pre = df["preclose"].to_numpy(dtype=np.float64)
        opn = df["open"].to_numpy(dtype=np.float64)
        ts = df["tradestatus"].fillna(0).to_numpy()
        valid_op = (ts == 1) & np.isfinite(opn) & (opn > 0) & np.isfinite(pre) & (pre > 0)
        up_lim = pre * (1.0 + lim) - 1e-4
        dn_lim = pre * (1.0 - lim) + 1e-4
        df["can_buy_open"] = (valid_op & (opn < up_lim)).astype("int8")
        df["can_sell_open"] = (valid_op & (opn > dn_lim)).astype("int8")
        df["tradable"] = ((ts == 1) & (df["in_csi500"] == 1) & (df["amount"].fillna(0) > 0) & (df["hfq_close"].notna())).astype("int8")
        df["instrument"] = code

        keep_cols = [
            "date", "instrument", "hfq_open", "hfq_close", "hfq_high", "hfq_low",
            "open", "close", "preclose", "volume", "amount", "turn",
            "pe_ttm", "pb_mrq", "ps_ttm", "float_mv",
            "tradestatus", "is_st", "in_csi500", "tradable", "can_buy_open", "can_sell_open",
            "industry_id", "roe", "gross_margin", "np_yoy", "cfo_per_share",
        ]
        # Downcast floats for fast loading without losing precision needed for daily research
        out_df = df[keep_cols].copy()
        for fc in ("hfq_open", "hfq_close", "hfq_high", "hfq_low", "open", "close", "preclose", "volume", "amount", "turn", "pe_ttm", "pb_mrq", "ps_ttm"):
            out_df[fc] = out_df[fc].astype("float32")
        out_df["float_mv"] = out_df["float_mv"].astype("float64")
        out_df["tradestatus"] = out_df["tradestatus"].fillna(0).astype("int8")
        out_df["is_st"] = out_df["is_st"].fillna(0).astype("int8")
        chunks.append(out_df)

    full = pd.concat(chunks, ignore_index=True)
    full = full.sort_values(["date", "instrument"]).reset_index(drop=True)
    full.to_parquet(out_parquet, index=False)

    in_mem = full["in_csi500"] == 1
    manifest = {
        "generated_at": _utc(),
        "stage": "P04d",
        "panel_path": str(out_parquet),
        "panel_sha256": digest(out_parquet),
        "panel_size_mb": round(out_parquet.stat().st_size / 1024 / 1024, 2),
        "benchmarks_path": str(bench_parquet),
        "benchmarks_sha256": digest(bench_parquet),
        "rows_total": int(len(full)),
        "rows_in_csi500": int(in_mem.sum()),
        "start_date": str(full["date"].min().date()),
        "end_date": str(full["date"].max().date()),
        "trading_days": int(full["date"].nunique()),
        "instruments": int(full["instrument"].nunique()),
        "columns": list(full.columns),
        "industry_names_count": len(ind_names),
        "in_csi500_coverage": {
            "float_mv_non_null": round(float(full.loc[in_mem, "float_mv"].notna().mean()), 5),
            "turn_non_null": round(float(full.loc[in_mem, "turn"].notna().mean()), 5),
            "pe_ttm_non_null": round(float(full.loc[in_mem, "pe_ttm"].notna().mean()), 5),
            "industry_mapped_non_zero": round(float((full.loc[in_mem, "industry_id"] > 0).mean()), 5),
            "roe_2014_2025_non_null": round(float(full.loc[in_mem & (full["date"] >= "2014-05-01"), "roe"].notna().mean()), 5),
            "roe_2009_2013_non_null": round(float(full.loc[in_mem & (full["date"] < "2014-05-01"), "roe"].notna().mean()), 5),
        },
        "frozen_splits": FROZEN_SPLITS,
        "pit_and_lineage": {
            "ohlcv_hfq_turn_val": "D:/QuantProjects/tscs-alpha/data/v2_extended/ (read-only)",
            "industry_pit": "True historical SW L1 as-of join (start_date <= date)",
            "quarterly_fundamentals_pit": "D:/QuantProjects/dfl-csi-alpha/data/incremental/quarterly_reports/ as-of join (pub_date <= date; 2014Q1-2025Q4 only)",
            "membership": "Weekly CSI 500 constituent snapshots carried causally forward (NOT intra-week daily changes)",
            "exposed_history_warning": "2022-2025 was analyzed in TS-CSNet and QuantEvo P01-P04; treat as robustness check, NOT zero-exposure blind test.",
        },
    }
    save(manifest_path, manifest)
    return out_parquet, manifest


def load_long_wide(
    fields: list[str],
    *,
    start: str | None = None,
    end: str | None = None,
    member_only_mask: bool = True,
) -> dict[str, pd.DataFrame]:
    """Load wide (dates x instruments) DataFrames from the standardized 2009-2025 panel."""
    p_path, _ = build_long_horizon_panel(force=False)
    req_cols = list(dict.fromkeys(["date", "instrument", "in_csi500", "tradable", *fields]))
    df = pd.read_parquet(p_path, columns=req_cols)
    if start:
        df = df[df["date"] >= pd.Timestamp(start)]
    if end:
        df = df[df["date"] <= pd.Timestamp(end)]

    out: dict[str, pd.DataFrame] = {}
    for col in req_cols:
        if col in ("date", "instrument"):
            continue
        out[col] = df.pivot(index="date", columns="instrument", values=col).sort_index()
    if member_only_mask and "in_csi500" in out:
        mem = out["in_csi500"].eq(1)
        for col in list(out.keys()):
            if col not in ("in_csi500", "tradable", "can_buy_open", "can_sell_open", "hfq_open", "hfq_close"):
                out[col] = out[col].where(mem)
    return out


if __name__ == "__main__":
    path, man = build_long_horizon_panel(force=False)
    print(json.dumps({k: v for k, v in man.items() if k != "columns"}, indent=2, ensure_ascii=False))
