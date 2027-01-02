"""Optional Owner-Executed Data Collection & Verification Script (Stage 5 Handoff: GAP-01).

Collects 2009Q1-2013Q4 PIT quarterly financial statements (`pub_date`, `roe`, `np_yoy`,
`cfo_per_share`, `eps`) for the 1,681 historical CSI 500 constituents via BaoStock with:
- Quarter-level resumable checkpointing (skips already-completed quarter files)
- Rate limiting (`--sleep-s`) and exponential retry (`--retries`)
- Live progress display, log file (`fetch.log`), and structured failure list (`fetch_failures.jsonl`)
- `--verify-only` automatic data quality verifier

NOTE: Per QuantEvo P04-d T03, Coding Agent does NOT run online financial data collection;
this script is prepared strictly for the project owner to execute on demand if desired.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd


def _load_universe_codes() -> list[str]:
    npz = Path(r"D:\QuantProjects\tscs-alpha\outputs\v2_research\b_extended\panel_extended_2009_2025.npz")
    if not npz.is_file():
        raise FileNotFoundError(f"Universe source not found: {npz}")
    z = np.load(npz, allow_pickle=True)
    return sorted(str(c) for c in z["stock_codes"].tolist())


def _safe_float(val) -> float:
    try:
        if val is None or val == "":
            return float("nan")
        return float(val)
    except Exception:
        return float("nan")


def verify_output_dir(out_dir: Path, start_year: int, end_year: int) -> int:
    expected = [f"{y}{md}.parquet" for y in range(start_year, end_year + 1) for md in ("0331", "0630", "0930", "1231")]
    present = sorted(p.name for p in out_dir.glob("*.parquet"))
    missing = sorted(set(expected) - set(present))
    frames = [pd.read_parquet(out_dir / fn) for fn in present]
    if not frames:
        print(json.dumps({"verified": False, "reason": "no_parquet_files_found", "missing_quarters": missing}, indent=2))
        return 1
    df = pd.concat(frames, ignore_index=True)
    pub_non_null = float(pd.to_datetime(df["pub_date"], errors="coerce").notna().mean()) if "pub_date" in df.columns else 0.0
    dups = int(df.duplicated(subset=["code", "report_date", "pub_date"]).sum()) if {"code", "report_date", "pub_date"}.issubset(df.columns) else -1
    report = {
        "verified": bool(len(missing) == 0 and pub_non_null >= 0.99 and dups == 0),
        "expected_quarters": len(expected),
        "present_quarters": len(present),
        "missing_quarters": missing,
        "total_rows": int(len(df)),
        "unique_codes": int(df["code"].nunique()) if "code" in df.columns else 0,
        "pub_date_non_null_rate": round(pub_non_null, 5),
        "duplicate_rows": dups,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["verified"] else 1


def fetch_quarters(out_dir: Path, start_year: int, end_year: int, sleep_s: float, retries: int) -> int:
    import baostock as bs

    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "fetch.log"
    fail_path = out_dir / "fetch_failures.jsonl"
    codes = _load_universe_codes()

    lg = bs.login()
    if lg.error_code != "0":
        print(f"BaoStock login failed: {lg.error_msg}", file=sys.stderr)
        return 1
    try:
        q_ends = {1: "0331", 2: "0630", 3: "0930", 4: "1231"}
        for year in range(start_year, end_year + 1):
            for quarter in (1, 2, 3, 4):
                target = out_dir / f"{year}{q_ends[quarter]}.parquet"
                if target.is_file():
                    print(f"[SKIP] {target.name} already exists.", flush=True)
                    continue
                rows = []
                t0 = time.time()
                for idx, code in enumerate(codes, 1):
                    ok = False
                    for attempt in range(retries):
                        try:
                            rs_p = bs.query_profit_data(code=code, year=year, quarter=quarter)
                            p_rows = []
                            while rs_p.error_code == "0" and rs_p.next():
                                p_rows.append(dict(zip(rs_p.fields, rs_p.get_row_data())))
                            rs_g = bs.query_growth_data(code=code, year=year, quarter=quarter)
                            g_rows = []
                            while rs_g.error_code == "0" and rs_g.next():
                                g_rows.append(dict(zip(rs_g.fields, rs_g.get_row_data())))
                            rs_c = bs.query_cash_flow_data(code=code, year=year, quarter=quarter)
                            c_rows = []
                            while rs_c.error_code == "0" and rs_c.next():
                                c_rows.append(dict(zip(rs_c.fields, rs_c.get_row_data())))
                            if p_rows:
                                pr = p_rows[-1]
                                gr = g_rows[-1] if g_rows else {}
                                cr = c_rows[-1] if c_rows else {}
                                rows.append(
                                    {
                                        "code": code,
                                        "report_date": pr.get("statDate"),
                                        "pub_date": pr.get("pubDate"),
                                        "roe": _safe_float(pr.get("roeAvg")),
                                        "gross_margin": _safe_float(pr.get("gpMargin")),
                                        "np_yoy": _safe_float(gr.get("YOYNI")),
                                        "cfo_per_share": _safe_float(cr.get("CFOToOR")),
                                        "eps": _safe_float(pr.get("epsTTM")),
                                    }
                                )
                            ok = True
                            break
                        except Exception as exc:
                            time.sleep(min(5.0, sleep_s * (2 ** attempt)))
                            if attempt == retries - 1:
                                with fail_path.open("a", encoding="utf-8") as fh:
                                    fh.write(json.dumps({"year": year, "quarter": quarter, "code": code, "error": str(exc)}) + "\n")
                    if idx % 200 == 0 or idx == len(codes):
                        msg = f"[{year}Q{quarter}] {idx}/{len(codes)} codes processed, rows={len(rows)}, elapsed={time.time()-t0:.1f}s"
                        print(msg, flush=True)
                        with log_path.open("a", encoding="utf-8") as lf:
                            lf.write(msg + "\n")
                    if sleep_s > 0:
                        time.sleep(sleep_s)
                df = pd.DataFrame(rows)
                if not df.empty:
                    df = df.dropna(subset=["pub_date"]).drop_duplicates(subset=["code", "report_date", "pub_date"], keep="last")
                df.to_parquet(target, index=False)
                print(f"[SAVED] {target.name} ({len(df)} rows)", flush=True)
    finally:
        bs.logout()
    return verify_output_dir(out_dir, start_year, end_year)


def main() -> int:
    ap = argparse.ArgumentParser(description="Optional 2009-2013 PIT quarterly financials collector (Owner Handoff)")
    ap.add_argument("--start-year", type=int, default=2009)
    ap.add_argument("--end-year", type=int, default=2013)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--sleep-s", type=float, default=0.15)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    if args.verify_only:
        return verify_output_dir(args.out_dir, args.start_year, args.end_year)
    return fetch_quarters(args.out_dir, args.start_year, args.end_year, args.sleep_s, args.retries)


if __name__ == "__main__":
    raise SystemExit(main())
