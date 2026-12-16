"""Strictly Post-Freeze 2026 Extra Observation Panel Evaluation (`quantevo.p05b.obs_2026`).

Evaluates ALREADY-FROZEN signals (zero parameter tuning or selection on 2026!) on the
read-only `D:\QuantProjects\tscs-alpha\data\v2_holdout_2026` panel (`2025-01-01` warmup +
`2026-01-01..2026-12-08` observation) and `panel_holdout_2026.npz` TS-CSNet V2 backtest.

Explicit epistemic notice (per Section 6 & holdout_manifest.json):
- Previously touched for calendar/schema integrity in TS-CSNet & P05-A; dates >= 2026-11-24
  were acted upon by TS-CSNet V1.0 paper trading.
- Therefore reported strictly as a **frozen-protocol 2026 extra observation check**, NEVER
  as an organizationally independent blind test!
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm

from quantevo.p04 import LAB_ROOT, ROOT, save
from quantevo.p04d import TSCS_ROOT
from quantevo.p04d.strategy_bridge import _load_tscs_v2_modules, align_daily_factor_to_v2_schedule
from quantevo.p05a.slices import physical as build_physical_slice
from quantevo.tools.research import newey_west_t

from . import LAB, OUT
from .research_service import run_isolated_factor_worker


def _build_2026_long_panel() -> tuple[pd.DataFrame, str]:
    root = TSCS_ROOT / "data" / "v2_holdout_2026"
    cache = LAB / "panel_obs_2026.parquet"
    if cache.is_file():
        return pd.read_parquet(cache), hashlib.sha256(cache.read_bytes()).hexdigest()

    hfq_frames = []
    for p in sorted((root / "bars_hfq").glob("*.parquet")):
        df = pd.read_parquet(p, columns=["date", "code", "open", "close", "high", "low", "volume", "amount", "turn"])
        hfq_frames.append(df)
    hfq = pd.concat(hfq_frames, ignore_index=True)
    hfq["date"] = pd.to_datetime(hfq["date"]).astype("datetime64[ns]")
    hfq = hfq.rename(
        columns={
            "code": "instrument",
            "open": "hfq_open",
            "close": "hfq_close",
            "high": "hfq_high",
            "low": "hfq_low",
        }
    )

    raw_frames = []
    for p in sorted((root / "bars_raw").glob("*.parquet")):
        df = pd.read_parquet(p, columns=["date", "code", "tradestatus", "volume"])
        raw_frames.append(df)
    raw = pd.concat(raw_frames, ignore_index=True)
    raw["date"] = pd.to_datetime(raw["date"]).astype("datetime64[ns]")
    raw["tradable"] = ((raw["tradestatus"].astype(str) == "1") & (raw["volume"] > 0)).astype(np.float32)
    raw = raw.rename(columns={"code": "instrument"})[["date", "instrument", "tradable"]]

    val_frames = []
    for p in sorted((root / "valuations").glob("*.parquet")):
        df = pd.read_parquet(p, columns=["date", "code", "pe_ttm", "pb_mrq", "ps_ttm", "float_mv"])
        val_frames.append(df)
    val = pd.concat(val_frames, ignore_index=True)
    val["date"] = pd.to_datetime(val["date"]).astype("datetime64[ns]")
    val = val.rename(columns={"code": "instrument"})

    # Build dynamic CSI500 membership from weekly snapshots (forward-filled strictly causally <= date)
    mem_snaps = []
    for p in sorted((root / "members").glob("*.parquet")):
        m = pd.read_parquet(p)
        sdate = pd.to_datetime(m["snapshot_date"].iloc[0])
        mem_snaps.append((sdate, set(m["code"].astype(str).tolist())))
    mem_snaps.sort(key=lambda x: x[0])

    cal = sorted(hfq["date"].unique())
    mem_rows = []
    snap_idx = 0
    active_set: set[str] = set()
    for d in cal:
        while snap_idx < len(mem_snaps) and mem_snaps[snap_idx][0] <= d:
            active_set = mem_snaps[snap_idx][1]
            snap_idx += 1
        for c in active_set:
            mem_rows.append((d, c, 1.0))
    mem_df = pd.DataFrame(mem_rows, columns=["date", "instrument", "in_csi500"])
    mem_df["date"] = pd.to_datetime(mem_df["date"]).astype("datetime64[ns]")

    df = hfq.merge(raw, on=["date", "instrument"], how="left")
    df = df.merge(val, on=["date", "instrument"], how="left")
    df = df.merge(mem_df, on=["date", "instrument"], how="left")
    df["tradable"] = df["tradable"].fillna(0.0).astype(np.float32)
    df["in_csi500"] = df["in_csi500"].fillna(0.0).astype(np.float32)
    df = df.drop_duplicates(["date", "instrument"]).sort_values(["date", "instrument"]).reset_index(drop=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, index=False)
    return df, hashlib.sha256(cache.read_bytes()).hexdigest()


def run_frozen_2026_observation() -> dict[str, Any]:
    df, sha = _build_2026_long_panel()
    fields = ("hfq_open", "hfq_close", "hfq_high", "hfq_low", "volume", "amount", "turn", "pe_ttm", "pb_mrq", "ps_ttm", "float_mv", "tradable", "in_csi500")
    npz_p, dates, codes = build_physical_slice(df, fields, snapshot=sha[:16], perturbation="obs2026_full", root=LAB / "physical")

    with np.load(npz_p, allow_pickle=False) as z:
        open_p = pd.DataFrame(z["hfq_open"].astype(np.float64), index=dates, columns=codes)
        trad = pd.DataFrame(z["tradable"].astype(np.float64), index=dates, columns=codes)
        mem = pd.DataFrame(z["in_csi500"].astype(np.float64), index=dates, columns=codes)
    tr_ok = (trad == 1) & (open_p > 0)
    fwd5 = (open_p.shift(-6) / open_p.shift(-1) - 1.0).where(tr_ok.shift(-1) & tr_ok.shift(-6))
    active = (mem == 1) & (trad == 1)

    # Load TS-CSNet V2 2026 holdout panel for read-only biweekly Top-50 backtest
    cfg_mod, pnl_mod, bt_mod = _load_tscs_v2_modules()
    holdout_npz = TSCS_ROOT / "outputs" / "v2_research" / "holdout_2026" / "panel_holdout_2026.npz"
    p26 = pnl_mod.load_v2_panel(holdout_npz)
    v2_cfg = cfg_mod.V2ResearchConfig(
        test_years=(2026,),
        rebalance_stride=2,
        top_k=50,
        buy_fee_rate=0.0010,
        sell_fee_before_stamp_cut=0.0020,
        sell_fee_after_stamp_cut=0.0015,
    )

    # Frozen signals ONLY (zero tuning on 2026!)
    frozen_signals: dict[str, bytes] = {
        "standalone_skip_momentum": (
            b"def compute(d):\n"
            b"    c = d['hfq_close']\n"
            b"    return (c.shift(20) / c.shift(230) - 1.0).where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
        "standalone_low_turn60": (
            b"def compute(d):\n"
            b"    return (-d['turn'].rolling(60, min_periods=40).mean()).where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
        "b25ee50d_composite": (
            b"def compute(d):\n"
            b"    c = d['hfq_close']\n"
            b"    mom = (c / c.shift(230) - 1.0) - (c / c.shift(20) - 1.0)\n"
            b"    tr = d['turn'].rolling(60, min_periods=40).mean().rank(axis=1, pct=True)\n"
            b"    sig = (mom.rank(axis=1, pct=True) * (1.5 - tr)).rolling(20, min_periods=20).mean()\n"
            b"    return sig.where(d['in_csi500'] > 0)\n"
        ),
        "ew_lowturn_plus_skipmom_smooth20": (
            b"def compute(d):\n"
            b"    c = d['hfq_close']\n"
            b"    m = (c.shift(20) / c.shift(230) - 1.0).rank(axis=1, pct=True)\n"
            b"    lt = (-d['turn'].rolling(60, min_periods=40).mean()).rank(axis=1, pct=True)\n"
            b"    return (0.5 * lt + 0.5 * m).rolling(20, min_periods=10).mean().where((d['in_csi500']==1) & (d['tradable']==1))\n"
        ),
    }

    # Include Stage 2 autonomous discoveries if present on disk (frozen code hashes)
    v_rp = LAB_ROOT / "p05b" / "runs" / "p05b-s2-adv16y-real_lowturn_mom_16y-R0-M1_FLASH-28133edd" / "workspace" / "v_rank_product.py"
    if v_rp.is_file():
        frozen_signals["agent_s2_28133edd_v_rank_product"] = v_rp.read_bytes()
    s2_rfb = OUT / "runs_stage2_research" / "p05b-s2-adv16y-real_turnover_falsify_16y-R0-M1_FLASH-rfb107722" / "factor.py"
    if s2_rfb.is_file():
        frozen_signals["agent_s2_rfb107722_lowvol_lowturn"] = s2_rfb.read_bytes()

    results: dict[str, Any] = {}
    for name, code in frozen_signals.items():
        try:
            f_wide = run_isolated_factor_worker(code, npz_p, dates, codes)
        except Exception as exc:
            results[name] = {"error": str(exc)}
            continue

        # Window A: 2026-01-01 .. 2026-11-23 (pre-paper-trading window)
        # Window B: 2026-01-01 .. 2026-12-08 (all available 2026 valid labels)
        def _ic_window(d0: str, d1: str) -> dict[str, Any]:
            wmask = active & pd.Series((dates >= pd.Timestamp(d0)) & (dates <= pd.Timestamp(d1)), index=dates).to_numpy()[:, None]
            f = f_wide.where(wmask)
            y = fwd5.where(wmask)
            m = f.notna() & y.notna()
            ic = f.where(m).rank(axis=1).corrwith(y.where(m).rank(axis=1), axis=1)[m.sum(axis=1) >= 30].dropna()
            if len(ic) < 10:
                return {"days": int(len(ic))}
            t = float(newey_west_t(ic, lags=10))
            p = float(2.0 * (1.0 - norm.cdf(abs(t)))) if np.isfinite(t) else 1.0
            return {"days": int(len(ic)), "mean_rank_ic": round(float(ic.mean()), 5), "nw_t10": round(t, 3), "p": round(p, 5)}

        # Biweekly Top-50 TS-CSNet V2 2026 observation backtest
        bt_res: dict[str, Any] = {}
        try:
            oos_scores = align_daily_factor_to_v2_schedule(f_wide, p26)

            def _wfn(k_sched, signal_date, pnl, prev_w, state):
                elig = pnl.sig_eligible[k_sched] & np.isfinite(oos_scores[k_sched])
                idxs = np.where(elig)[0]
                if len(idxs) < 25:
                    return {}
                sc = oos_scores[k_sched, idxs]
                order = idxs[np.argsort(-sc)[:50]]
                w = 1.0 / len(order)
                return {int(pnl.member_idx[k_sched, m]): float(w) for m in order if int(pnl.member_idx[k_sched, m]) >= 0}

            bt = bt_mod.run_v2_backtest(f"obs2026_{name}", p26, _wfn, v2_cfg)
            bt_res = {k: (round(float(v), 4) if isinstance(v, (int, float)) and np.isfinite(v) else None) for k, v in bt.metrics.items()}
        except Exception as exc:
            bt_res = {"error": f"{type(exc).__name__}: {exc}"}

        results[name] = {
            "code_sha256": hashlib.sha256(code).hexdigest()[:16],
            "ic_2026_pre_paper_20260101_20261123": _ic_window("2026-01-01", "2026-11-23"),
            "ic_2026_full_valid": _ic_window("2026-01-01", "2026-12-08"),
            "ts_csnet_v2_2026_top50_biweekly": bt_res,
        }

    out = {
        "stage": "P05b-Frozen-2026-Extra-Observation",
        "epistemic_label": "frozen_protocol_2026_observation_NOT_independent_blind_test",
        "panel_span": f"{dates.min().date()}..{dates.max().date()}",
        "panel_sha256": sha,
        "paper_trading_notice": "Dates >= 2026-11-24 were previously touched by TS-CSNet V1.0 paper trading; 2026-01-01..2026-11-23 is reported separately.",
        "results": results,
    }
    save(OUT / "frozen_2026_observation.json", out)
    return out


if __name__ == "__main__":
    r = run_frozen_2026_observation()
    print(json.dumps(r["results"], indent=2))
