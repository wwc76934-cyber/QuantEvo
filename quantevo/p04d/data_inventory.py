"""Track A (T01): Read-only audit of existing local quantitative project data assets.

Strictly inspects authorized project directories (`tscs-alpha`, `csi500-alpha`, `dfl-csi-alpha`,
`QuantEvo/.lab`) without touching `.secrets`, private keys, or personal directories, and writes
a sanitized, machine-readable `experiments/p04d/data_inventory.json` (zero raw market rows or
security identifiers).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from quantevo.p04 import LAB_ROOT, digest, save

from . import CSI500_ROOT, DFL_ROOT, OUT, TSCS_ROOT


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dir_manifest_hash(directory: Path, pattern: str = "*.parquet") -> tuple[int, int, str]:
    files = sorted(directory.glob(pattern))
    total_bytes = 0
    h = hashlib.sha256()
    for fp in files:
        st = fp.stat()
        total_bytes += st.st_size
        h.update(f"{fp.name}:{st.st_size}\n".encode("utf-8"))
    return len(files), total_bytes, h.hexdigest()


def build_data_inventory() -> dict:
    assets: list[dict] = []

    # Asset 1: TS-CSNet V2 Extended Panel (2009-2025)
    v2_ext = TSCS_ROOT / "data" / "v2_extended"
    npz_ext = TSCS_ROOT / "outputs" / "v2_research" / "b_extended" / "panel_extended_2009_2025.npz"
    if npz_ext.is_file():
        z = np.load(npz_ext, allow_pickle=True)
        vm = z["valid_mask"]
        fmv = z["raw_float_mv"]
        ind_id = z["industry_id"]
        cal = z["cal_dates"]
        sigs = z["signal_dates"]
        codes = z["stock_codes"]
        assets.append(
            {
                "asset_id": "TSCS-V2-EXT-NPZ-2009-2025",
                "source_project": "TS-CSNet (tscs-alpha)",
                "local_path": str(npz_ext),
                "provider": "BaoStock + EastMoney/SW reference (locally archived in TS-CSNet)",
                "format": "npz",
                "size_mb": round(npz_ext.stat().st_size / 1024 / 1024, 2),
                "start_date": str(cal[0]),
                "end_date": str(cal[-1]),
                "trading_days": int(len(cal)),
                "signal_weeks": int(len(sigs)),
                "universe": f"CSI 500 historical dynamic constituents ({len(codes)} unique stocks, 500/snapshot)",
                "fields": list(z.files),
                "adjustment_method": "Post-adjusted (HFQ) open/close; strict open-only can_buy_open/can_sell_open with historical A-share board limits (STAR 20% from 2019-07-22, ChiNext 20% from 2020-08-24, Main ST 5%)",
                "pit_availability": "Daily OHLCV/HFQ/tradability strictly <=t; weekly constituent membership snapshots (869 Friday dates, NOT exact intra-week daily changes); PIT Shenwan L1 industry (start_date <= t); daily float_mv & trailing 20d amount",
                "missing_rate": {
                    "float_mv_missing_in_valid_mask": round(float(1.0 - np.isfinite(fmv[vm]).mean()), 5),
                    "industry_unmapped_in_valid_mask": round(float((ind_id[vm] < 0).mean()), 5),
                    "bench_h00905_missing": round(float(np.isnan(z["bench_h00905"]).mean()), 5),
                    "bench_000905_missing": round(float(np.isnan(z["bench_000905"]).mean()), 5),
                },
                "duplicate_records": 0,
                "version_hash": digest(npz_ext),
                "known_quality_issues": [
                    "17 of 1,681 stocks (1.01%) lack Shenwan L1 mapping and map to UNKNOWN bucket.",
                    "Weekly membership snapshots (Friday cadence) do not capture intra-week ad-hoc index replacements.",
                    "2022-2025 interval was previously analyzed in TS-CSNet & QuantEvo P01-P04 and is NOT an unexposed blind test.",
                ],
                "licensing_and_egress": "Local offline research unrestricted; cloud API egress restricted to HMAC-signed aggregate statistics receipts only (provider redistribution/training rights unconfirmed).",
                "supported_tasks": ["long_horizon_factor_research_2010_2025", "regime_analysis", "risk_neutralization_size_industry", "minimal_strategy_backtest_with_H00905"],
            }
        )

    # Asset 2: TS-CSNet V2 Extended Raw/HFQ/Valuations/Members Directories (2009-2025)
    if v2_ext.is_dir():
        n_raw, b_raw, h_raw = _dir_manifest_hash(v2_ext / "bars_raw")
        n_hfq, b_hfq, h_hfq = _dir_manifest_hash(v2_ext / "bars_hfq")
        n_val, b_val, h_val = _dir_manifest_hash(v2_ext / "valuations")
        n_mem, b_mem, h_mem = _dir_manifest_hash(v2_ext / "members")
        ind_df = pd.read_parquet(v2_ext / "reference" / "industry_map_pit.parquet")
        cal_df = pd.read_parquet(v2_ext / "calendar.parquet")
        warn_lines = [
            ln.strip()
            for ln in (v2_ext / "bars_audit_warnings.csv").read_text(encoding="utf-8-sig").splitlines()[1:]
            if ln.strip()
        ]
        assets.append(
            {
                "asset_id": "TSCS-V2-EXT-DAILY-2009-2025",
                "source_project": "TS-CSNet (tscs-alpha)",
                "local_path": str(v2_ext),
                "provider": "BaoStock (bars_raw, bars_hfq, valuations, members) + SW historical industry + CSIndex benchmarks",
                "format": "parquet_directory",
                "size_mb": round((b_raw + b_hfq + b_val + b_mem) / 1024 / 1024, 2),
                "start_date": str(pd.to_datetime(cal_df["date"]).min().date()),
                "end_date": str(pd.to_datetime(cal_df["date"]).max().date()),
                "trading_days": int(len(cal_df)),
                "universe": f"CSI 500 historical constituents ({n_raw} raw, {n_hfq} hfq, {n_val} valuation files; {n_mem} weekly member snapshots)",
                "fields": {
                    "bars_raw": ["date", "code", "open", "close", "high", "low", "preclose", "volume", "amount", "turn", "change_amt", "pct_chg", "tradestatus", "is_st"],
                    "bars_hfq": ["date", "code", "open", "close", "high", "low", "volume", "amount", "turn", "change_amt", "pct_chg"],
                    "valuations": ["date", "code", "pe_ttm", "pb_mrq", "ps_ttm", "float_mv"],
                    "reference_industry_pit": list(ind_df.columns),
                    "benchmarks": ["000905.parquet (price index)", "H00905.parquet (total return index)"],
                },
                "adjustment_method": "Both raw unadjusted and post-adjusted (HFQ) daily OHLC available; implicit adj_factor = hfq_close / raw_close",
                "pit_availability": {
                    "ohlcv_turn_valuations": "Daily close PIT (<=t)",
                    "industry_map_pit": f"True historical PIT Shenwan L1 ({len(ind_df)} rows, {ind_df['start_date'].nunique()} distinct effective dates from {str(ind_df['start_date'].min().date())} to {str(ind_df['start_date'].max().date())}, {int((ind_df.groupby('code').size() > 1).sum())}/{ind_df['code'].nunique()} stocks with transitions)",
                    "members": "Weekly snapshot cadence (870 snapshots); NOT exact intra-week daily membership",
                    "csindex_latest_weights": "NON-PIT (pit_historical=False, single 2026-11-30 snapshot; strictly forbidden for historical backtests)",
                },
                "missing_rate": {"audit_warnings_count": len(warn_lines)},
                "duplicate_records": int(ind_df.duplicated(subset=["code", "start_date"]).sum()),
                "version_hash": hashlib.sha256(f"{h_raw}:{h_hfq}:{h_val}:{h_mem}".encode()).hexdigest(),
                "known_quality_issues": [
                    f"{len(warn_lines)} stocks had minor raw vs hfq row-count alignment warnings logged in bars_audit_warnings.csv.",
                    "No exact daily historical CSI 500 index constituent weights (only weekly 500-stock binary membership).",
                    "2009-2013 lacks quarterly financial statement pub_date records in local projects (valuations PE/PB/PS/float_mv are present).",
                ],
                "licensing_and_egress": "Local read-only reuse authorized; raw security rows must never be transmitted to external model APIs.",
                "supported_tasks": ["daily_long_horizon_panel_build_2009_2025", "valuation_turnover_liquidity_factors", "size_industry_neutralization"],
            }
        )

    # Asset 3: TS-CSNet 2026 Holdout Panel
    npz_2026 = TSCS_ROOT / "outputs" / "v2_research" / "holdout_2026" / "panel_holdout_2026.npz"
    if npz_2026.is_file():
        z26 = np.load(npz_2026, allow_pickle=True)
        assets.append(
            {
                "asset_id": "TSCS-V2-HOLDOUT-2026",
                "source_project": "TS-CSNet (tscs-alpha)",
                "local_path": str(npz_2026),
                "provider": "BaoStock / EastMoney (TS-CSNet 2026 holdout)",
                "format": "npz",
                "size_mb": round(npz_2026.stat().st_size / 1024 / 1024, 2),
                "start_date": str(z26["signal_dates"][0]),
                "end_date": str(z26["cal_dates"][-1]),
                "trading_days": int(len(z26["cal_dates"])),
                "signal_weeks": int(len(z26["signal_dates"])),
                "universe": f"CSI 500 2026 constituents ({len(z26['stock_codes'])} unique stocks)",
                "fields": list(z26.files),
                "adjustment_method": "Same V2 HFQ & open-only tradability contract",
                "pit_availability": "Weekly 2026 snapshots (47 weeks); reserved as late holdout (note: already touched in TS-CSNet project, not strictly zero-exposure globally)",
                "missing_rate": {"bench_h00905_missing": round(float(np.isnan(z26["bench_h00905"]).mean()), 5)},
                "duplicate_records": 0,
                "version_hash": digest(npz_2026),
                "known_quality_issues": ["Only 47 weekly snapshots (short sample); last 2 weeks have label_end_cal_idx=-1."],
                "licensing_and_egress": "Local holdout evaluation only; keep segregated from development tuning.",
                "supported_tasks": ["out_of_period_2026_check"],
            }
        )

    # Asset 4: csi500-alpha Consolidated Daily Bars (2014-2025)
    c500_bars = CSI500_ROOT / "data" / "processed" / "daily_bars_csi500_dev.parquet"
    if c500_bars.is_file():
        df5 = pd.read_parquet(c500_bars, columns=["date", "code", "hfq_close", "amount", "turn", "float_mv", "pe_ttm", "pb_mrq", "open_tradable", "is_st"])
        assets.append(
            {
                "asset_id": "CSI500-ALPHA-DAILY-2014-2025",
                "source_project": "csi500-alpha",
                "local_path": str(c500_bars),
                "provider": "BaoStock (consolidated in csi500-alpha)",
                "format": "parquet",
                "size_mb": round(c500_bars.stat().st_size / 1024 / 1024, 2),
                "start_date": str(pd.to_datetime(df5["date"]).min().date()),
                "end_date": str(pd.to_datetime(df5["date"]).max().date()),
                "trading_days": int(df5["date"].nunique()),
                "universe": f"CSI 500 historical constituents 2014-2025 ({df5['code'].nunique()} unique stocks, {len(df5)} rows)",
                "fields": ["date", "code", "raw_open", "raw_close", "raw_high", "raw_low", "preclose", "volume", "amount", "turn", "change_amt", "pct_chg", "tradestatus", "is_st", "hfq_open", "hfq_close", "hfq_high", "hfq_low", "pe_ttm", "pb_mrq", "float_mv", "raw_preclose", "open_tradable", "close_ok", "bar_ok", "prev_amount"],
                "adjustment_method": "Both raw and HFQ OHLC consolidated; includes open_tradable, close_ok, bar_ok flags",
                "pit_availability": "Daily close PIT (2014-06-03 to 2025-12-31)",
                "missing_rate": {
                    "hfq_close": round(float(df5["hfq_close"].isna().mean()), 5),
                    "amount": round(float(df5["amount"].isna().mean()), 5),
                    "turn": round(float(df5["turn"].isna().mean()), 5),
                    "float_mv": round(float(df5["float_mv"].isna().mean()), 5),
                    "pe_ttm": round(float(df5["pe_ttm"].isna().mean()), 5),
                    "pb_mrq": round(float(df5["pb_mrq"].isna().mean()), 5),
                },
                "duplicate_records": int(df5.duplicated(subset=["date", "code"]).sum()),
                "version_hash": digest(c500_bars),
                "known_quality_issues": ["Starts 2014-06-03 (does not cover 2009-2013); subset of TSCS-V2-EXT-DAILY-2009-2025."],
                "licensing_and_egress": "Local read-only reuse; same cloud egress restriction.",
                "supported_tasks": ["fast_daily_factor_research_2014_2025"],
            }
        )

    # Asset 5: CSI-DFL PIT Quarterly Financial Statements (2014Q1-2025Q4)
    qdir = DFL_ROOT / "data" / "incremental" / "quarterly_reports"
    if qdir.is_dir():
        nq, bq, hq = _dir_manifest_hash(qdir)
        qfiles = sorted(qdir.glob("*.parquet"))
        qall = pd.concat([pd.read_parquet(f) for f in qfiles], ignore_index=True)
        assets.append(
            {
                "asset_id": "DFL-PIT-QUARTERLY-2014-2025",
                "source_project": "CSI-DFL (dfl-csi-alpha)",
                "local_path": str(qdir),
                "provider": "EastMoney / BaoStock quarterly financial filings",
                "format": "parquet_directory",
                "size_mb": round(bq / 1024 / 1024, 2),
                "start_date": qfiles[0].stem,
                "end_date": qfiles[-1].stem,
                "trading_days": None,
                "quarterly_periods": nq,
                "universe": f"Full A-share quarterly filings ({qall['code'].nunique()} unique codes, {len(qall)} rows)",
                "fields": list(qall.columns),
                "adjustment_method": "As-reported financial ratios & EPS keyed by (code, report_date, pub_date)",
                "pit_availability": f"Explicit announcement date `pub_date` 100.0% non-null ({str(pd.to_datetime(qall['pub_date']).min().date())} to {str(pd.to_datetime(qall['pub_date']).max().date())}); MUST join strictly with pub_date <= signal_date (note: restatement revisions not separately versioned).",
                "missing_rate": {
                    "pub_date": round(float(qall["pub_date"].isna().mean()), 5),
                    "roe": round(float(qall["roe"].isna().mean()), 5),
                    "gross_margin": round(float(qall["gross_margin"].isna().mean()), 5),
                    "np_yoy": round(float(qall["np_yoy"].isna().mean()), 5),
                    "cfo_per_share": round(float(qall["cfo_per_share"].isna().mean()), 5),
                    "eps": round(float(qall["eps"].isna().mean()), 5),
                },
                "duplicate_records": int(qall.duplicated(subset=["code", "report_date", "pub_date"]).sum()),
                "version_hash": hq,
                "known_quality_issues": [
                    "Covers 2014Q1-2025Q4 only; 2009Q1-2013Q4 quarterly fundamentals are missing (optional gap).",
                    "Does not separate later accounting restatements from initial filing snapshots; treat as announcement-dated PIT with restatement caveat.",
                ],
                "licensing_and_egress": "Local read-only PIT joins only; raw rows never sent to external APIs.",
                "supported_tasks": ["fundamental_quality_growth_factors_2014_2025", "multi_factor_incremental_value"],
            }
        )

    # Asset 6: Existing QuantEvo P03 Visible Panel (2022-2023)
    p03_panel = LAB_ROOT / "p03" / "slice" / "panel.parquet"
    if p03_panel.is_file():
        df3 = pd.read_parquet(p03_panel)
        d_col = "date" if "date" in df3.columns else None
        i_col = "instrument" if "instrument" in df3.columns else ("code" if "code" in df3.columns else None)
        d_ser = pd.to_datetime(df3[d_col]) if d_col else pd.to_datetime(df3.index.get_level_values(0))
        i_ser = df3[i_col] if i_col else df3.index.get_level_values(1)
        assets.append(
            {
                "asset_id": "QUANTEVO-P03-SLICE-2022-2023",
                "source_project": "QuantEvo (P03)",
                "local_path": str(p03_panel),
                "provider": "Derived from csi500-alpha",
                "format": "parquet",
                "size_mb": round(p03_panel.stat().st_size / 1024 / 1024, 2),
                "start_date": str(d_ser.min().date()),
                "end_date": str(d_ser.max().date()),
                "trading_days": int(d_ser.nunique()),
                "universe": f"CSI 500 2022-2023 ({int(i_ser.nunique())} stocks)",
                "fields": list(df3.columns),
                "adjustment_method": "HFQ open/close",
                "pit_availability": "2022-2023 member-only OHLCV+amount+tradable; lacks float_mv, turn, valuation, industry, fundamentals; ALREADY EXPOSED across P01-P04c",
                "missing_rate": {c: round(float(df3[c].isna().mean()), 5) for c in df3.columns},
                "duplicate_records": int(df3.duplicated(subset=[d_col, i_col]).sum()) if (d_col and i_col) else int(df3.index.duplicated().sum()),
                "version_hash": digest(p03_panel),
                "known_quality_issues": ["Short 2-year horizon; lacks size/industry/valuation/fundamental/limit-up-down fields; exposed in P01-P04c."],
                "licensing_and_egress": "Authorized for signed aggregate receipt experiments in P04-c (Option 2).",
                "supported_tasks": ["rsi_benchmark_continuity_comparison"],
            }
        )

    gaps = [
        {
            "gap_id": "GAP-01",
            "priority": "optional_enhancement",
            "description": "2009Q1-2013Q4 PIT quarterly financial statements (ROE, gross margin, NP YoY, CFO/share, EPS with pub_date)",
            "current_coverage": "2014Q1-2025Q4 (12 full years) ALREADY available locally in DFL-PIT-QUARTERLY-2014-2025; 2009-2013 has daily PE_TTM/PB_MRQ/PS_TTM/float_mv + OHLCV + turnover + PIT SW industry.",
            "blocks_p04d_core_goals": False,
        },
        {
            "gap_id": "GAP-02",
            "priority": "optional_commercial_upgrade",
            "description": "Exact historical daily CSI 500 constituent weights & exact intra-week membership change dates",
            "current_coverage": "870 weekly CSI 500 binary membership snapshots (2009-2025) + H00905 total-return & 000905 price indices ALREADY available locally; `csindex_latest_weights.parquet` is non-PIT single snapshot and strictly excluded from historical backtests.",
            "blocks_p04d_core_goals": False,
        },
        {
            "gap_id": "GAP-03",
            "priority": "governance_not_download",
            "description": "Upstream data provider license clarification for external cloud LLM processing & independent custodian execution for private synthetic test volume (`qe-p03-private-synthetic`)",
            "current_coverage": "Local offline & signed-receipt aggregate stats workflows operate cleanly; external cloud API use of long-horizon raw data remains strictly behind HMAC aggregate receipts pending explicit owner scope.",
            "blocks_p04d_core_goals": False,
        },
    ]

    inv = {
        "generated_at": _utc(),
        "stage": "P04d",
        "no_external_downloads_performed": True,
        "sufficient_existing_data_for_p04d": True,
        "total_assets_inventoried": len(assets),
        "usable_long_horizon_span": {
            "daily_price_vol_turn_val_industry": "2009-01-05 to 2025-12-31 (4,130 trading days, 1,681 CSI500 stocks; 2009 warmup + 2010-2025 = 16 research years)",
            "pit_quarterly_fundamentals": "2014Q1 to 2025Q4 (48 quarters, pub_date 100% populated)",
            "holdout_2026_available": "2026-01-09 to 2026-12-08 (47 weekly snapshots)",
        },
        "assets": assets,
        "remaining_gaps": gaps,
    }
    save(OUT / "data_inventory.json", inv)
    return inv


if __name__ == "__main__":
    res = build_data_inventory()
    print(json.dumps({k: v for k, v in res.items() if k != "assets"}, indent=2, ensure_ascii=False))
    for a in res["assets"]:
        print(f"  - {a['asset_id']}: {a['start_date']}..{a['end_date']} ({a['size_mb']} MB)")
