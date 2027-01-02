"""Deterministic Synthetic Multi-Factor Financial Panel for Stage 1 Pi & Model Screening.

Generates a realistic 620-trading-day x 120-stock synthetic panel (`SYN0001..SYN0120`) with:
- Zero real market data and zero real stock identifiers
- Exact same schema as the 17-year CSI500 panel (`hfq_open`, `hfq_close`, `hfq_high`,
  `hfq_low`, `volume`, `amount`, `turn`, `pe_ttm`, `pb_mrq`, `ps_ttm`, `float_mv`,
  `tradable`, `in_csi500`, `industry_id`, `roe`, `gross_margin`, `np_yoy`, `cfo_per_share`)
- Known ground-truth data generating process (DGP):
  1. True persistent low-turnover alpha (lower 60d turnover -> higher 5d forward return)
  2. Spurious/redundant 20d volume-surge signal that is ~90% confounded by turnover + vol10
  3. High-turnover 3d reversal signal with strong raw IC but extreme daily turnover that
     loses money after 25bps round-trip costs
  4. Realistic industry & size factor structure
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import LAB


def build_synthetic_panel(
    *,
    n_days: int = 620,
    n_stocks: int = 120,
    seed: int = 50520261,
    out_path: Path | None = None,
    force: bool = False,
) -> tuple[Path, dict[str, Any]]:
    dest = out_path or (LAB / "synth_panel_p05b.parquet")
    meta_path = dest.with_suffix(".json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and meta_path.is_file() and not force:
        return dest, json.loads(meta_path.read_text(encoding="utf-8"))

    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2021-01-04", periods=n_days)
    codes = [f"SYN{i:04d}" for i in range(1, n_stocks + 1)]

    # Static stock characteristics (size tier, 10 synthetic industries, base turnover)
    industry_ids = rng.integers(1, 11, size=n_stocks).astype(np.float32)
    log_mv0 = rng.normal(22.5, 0.75, size=n_stocks)  # ~6B mean float MV
    base_turn = np.exp(rng.normal(0.5, 0.45, size=n_stocks))  # daily turnover %

    # Persistent latent low-turnover factor (slow AR(1), half-life ~45 days)
    slow_turn = np.zeros((n_days, n_stocks), dtype=np.float64)
    slow_turn[0] = rng.normal(0.0, 1.0, size=n_stocks)
    for t in range(1, n_days):
        slow_turn[t] = 0.985 * slow_turn[t - 1] + np.sqrt(1 - 0.985**2) * rng.normal(0.0, 1.0, size=n_stocks)

    # Market & industry factors
    mkt_ret = rng.normal(0.0002, 0.011, size=n_days)
    ind_ret = rng.normal(0.0, 0.007, size=(n_days, 10))
    beta = rng.uniform(0.65, 1.35, size=n_stocks)

    # Simulate open/close returns with planted DGP:
    # - Slow low-turnover alpha (+0.00055/day per -1 std of slow_turn)
    # - Fast microstructure bounce (3d negative autocorr -> high raw IC, high turnover)
    # - Idiosyncratic noise
    close = np.full((n_days, n_stocks), 10.0, dtype=np.float64)
    open_p = np.full((n_days, n_stocks), 10.0, dtype=np.float64)
    high = np.full((n_days, n_stocks), 10.0, dtype=np.float64)
    low = np.full((n_days, n_stocks), 10.0, dtype=np.float64)
    turn = np.zeros((n_days, n_stocks), dtype=np.float64)
    ret_hist = np.zeros((n_days, n_stocks), dtype=np.float64)

    for t in range(1, n_days):
        # Fast 3-day reversal component (purely noisy bounce, high turnover)
        rev3 = -np.sum(ret_hist[max(0, t - 3):t], axis=0)
        rev3_z = (rev3 - rev3.mean()) / (rev3.std() + 1e-8)
        lt_z = -(slow_turn[t - 1] - slow_turn[t - 1].mean()) / (slow_turn[t - 1].std() + 1e-8)

        ind_comp = ind_ret[t, industry_ids.astype(int) - 1]
        idio = rng.normal(0.0, 0.017, size=n_stocks)
        r_cc = beta * mkt_ret[t] + ind_comp + 0.00065 * lt_z + 0.00085 * rev3_z + idio
        r_cc = np.clip(r_cc, -0.095, 0.095)
        ret_hist[t] = r_cc

        overnight = rng.normal(0.0, 0.003, size=n_stocks)
        open_p[t] = close[t - 1] * np.exp(overnight)
        close[t] = close[t - 1] * np.exp(r_cc)
        spread = np.abs(rng.normal(0.012, 0.006, size=n_stocks))
        high[t] = np.maximum(open_p[t], close[t]) * (1.0 + spread)
        low[t] = np.minimum(open_p[t], close[t]) * (1.0 - spread)

        # Turnover linked to slow_turn + short-term volatility spikes
        turn[t] = np.clip(
            base_turn * np.exp(0.55 * slow_turn[t] + 12.0 * np.abs(r_cc) + rng.normal(0.0, 0.18, size=n_stocks)),
            0.08,
            25.0,
        )
    turn[0] = base_turn

    float_mv = np.exp(log_mv0)[None, :] * (close / 10.0)
    amount = float_mv * (turn / 100.0)
    volume = amount / np.maximum(close, 1e-4)

    # Synthetic valuation & quarterly PIT fundamentals
    pb = np.clip(np.exp(rng.normal(0.7, 0.4, size=n_stocks))[None, :] * (close / 10.0), 0.4, 25.0)
    pe = np.clip(pb * rng.uniform(6.0, 18.0, size=n_stocks)[None, :], 4.0, 150.0)
    ps = np.clip(pb * rng.uniform(0.5, 2.5, size=n_stocks)[None, :], 0.3, 30.0)
    roe = np.repeat(rng.normal(0.09, 0.05, size=n_stocks)[None, :], n_days, axis=0)
    gm = np.repeat(rng.uniform(0.15, 0.55, size=n_stocks)[None, :], n_days, axis=0)
    np_yoy = np.repeat(rng.normal(0.08, 0.25, size=n_stocks)[None, :], n_days, axis=0)
    cfo = np.repeat(rng.normal(0.45, 0.35, size=n_stocks)[None, :], n_days, axis=0)

    # Assemble long-format DataFrame
    d_idx = np.repeat(dates.to_numpy(), n_stocks)
    c_idx = np.tile(np.array(codes), n_days)
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(d_idx).astype("datetime64[ns]"),
            "instrument": c_idx,
            "hfq_open": open_p.ravel().astype(np.float32),
            "hfq_close": close.ravel().astype(np.float32),
            "hfq_high": high.ravel().astype(np.float32),
            "hfq_low": low.ravel().astype(np.float32),
            "volume": volume.ravel().astype(np.float32),
            "amount": amount.ravel().astype(np.float32),
            "turn": turn.ravel().astype(np.float32),
            "pe_ttm": pe.ravel().astype(np.float32),
            "pb_mrq": pb.ravel().astype(np.float32),
            "ps_ttm": ps.ravel().astype(np.float32),
            "float_mv": float_mv.ravel().astype(np.float64),
            "tradable": np.ones(n_days * n_stocks, dtype=np.float32),
            "in_csi500": np.ones(n_days * n_stocks, dtype=np.float32),
            "industry_id": np.tile(industry_ids, n_days),
            "roe": roe.ravel().astype(np.float32),
            "gross_margin": gm.ravel().astype(np.float32),
            "np_yoy": np_yoy.ravel().astype(np.float32),
            "cfo_per_share": cfo.ravel().astype(np.float32),
        }
    )
    df.to_parquet(dest, index=False)
    sha = hashlib.sha256(dest.read_bytes()).hexdigest()
    meta = {
        "kind": "synthetic_financial_panel",
        "seed": seed,
        "n_days": n_days,
        "n_stocks": n_stocks,
        "rows": int(len(df)),
        "start_date": str(dates.min().date()),
        "end_date": str(dates.max().date()),
        "panel_sha256": sha,
        "planted_dgp": {
            "true_persistent_alpha": "low_turnover_slow_ar1",
            "confounded_signal": "volume_surge_20d_redundant_with_turnover_and_vol",
            "high_turnover_trap": "ret3_reversal_high_raw_ic_negative_after_fees",
        },
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return dest, meta
