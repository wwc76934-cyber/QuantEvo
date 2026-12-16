"""Authorized Synthetic Financial Panel Generator (Track A / T01 & Track E / T14).

Generates a realistic multi-regime daily panel (`SYN0001..SYN0080`, 2022–2023 business days)
with:
- Zero real market data, zero real security identifiers (100% authorized for cloud API research)
- Multi-regime volatility & liquidity instability dynamics, short-term reversal conditioned on
  liquidity/volatility, missing suspensions, late listings, and realistic noise-to-signal ratios
- Same schema as `qe-csi500-v2` (`date`, `instrument`, `hfq_open`, `hfq_close`, `volume`,
  `amount`, `tradable`, `in_csi500`) so all existing Qlib/QuantEvo research tools & Judge work identically.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import LAB, digest, save


def generate_synthetic_panel(
    out_dir: Path | None = None,
    *,
    seed: int = 20260403,
    n_days: int = 485,
    n_stocks: int = 80,
) -> tuple[Path, dict]:
    """Deterministically generate an authorized synthetic daily research panel."""
    dest = Path(out_dir or (LAB / "synth_panel"))
    dest.mkdir(parents=True, exist_ok=True)
    panel_path = dest / "panel.parquet"

    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2022-01-04", periods=n_days)
    instruments = [f"SYN{i:04d}" for i in range(1, n_stocks + 1)]

    # Latent market volatility regime (Markov-like switching between calm and stressed regimes)
    regime = np.zeros(n_days, dtype=int)
    for t in range(1, n_days):
        if regime[t - 1] == 0:
            regime[t] = 1 if rng.random() < 0.03 else 0
        else:
            regime[t] = 0 if rng.random() < 0.06 else 1

    mkt_vol = np.where(regime == 1, 0.018, 0.009)
    mkt_ret = rng.normal(0.0002, mkt_vol)

    # Stock-level base liquidity and volatility sensitivity
    base_log_vol = rng.normal(13.5, 0.8, size=n_stocks)
    beta = rng.normal(1.0, 0.25, size=n_stocks)
    listing_start = np.where(rng.random(n_stocks) < 0.12, rng.integers(20, 120, size=n_stocks), 0)

    log_close = np.zeros((n_days, n_stocks), dtype=float)
    log_open = np.zeros((n_days, n_stocks), dtype=float)
    volume = np.zeros((n_days, n_stocks), dtype=float)
    tradable = np.ones((n_days, n_stocks), dtype=int)

    log_close[0] = np.log(rng.uniform(8.0, 60.0, size=n_stocks))
    log_open[0] = log_close[0] + rng.normal(0.0, 0.003, size=n_stocks)

    # Latent liquidity instability process (AR(1) log-volume shock variance)
    liq_instab = np.abs(rng.normal(0.2, 0.15, size=(n_days, n_stocks)))
    for t in range(1, n_days):
        liq_instab[t] = 0.88 * liq_instab[t - 1] + 0.12 * np.abs(rng.normal(0.25 + 0.25 * regime[t], 0.18, size=n_stocks))

    for t in range(n_days):
        vol_shock = rng.normal(0.0, liq_instab[t])
        volume[t] = np.exp(base_log_vol + vol_shock)
        if t == 0:
            continue
        # Economic dynamics embedded with realistic weak signal-to-noise:
        # 1) Short-term 5-day reversal stronger under higher volatility / liquidity instability
        ret5_lag = (log_close[t - 1] - log_close[max(0, t - 6)]) if t >= 6 else np.zeros(n_stocks)
        # 2) Mild negative drift for elevated liquidity instability (falsifiable across regimes)
        instab_z = (liq_instab[t - 1] - liq_instab[t - 1].mean()) / (liq_instab[t - 1].std() + 1e-8)
        rev_signal = -0.012 * ret5_lag * (1.0 + 0.5 * np.maximum(0.0, instab_z))
        instab_drift = -0.00055 * instab_z
        idio_vol = 0.014 + 0.010 * regime[t] + 0.006 * np.clip(liq_instab[t], 0, 1.5)
        r_t = beta * mkt_ret[t] + rev_signal + instab_drift + rng.normal(0.0, idio_vol)
        log_open[t] = log_close[t - 1] + 0.35 * r_t + rng.normal(0.0, 0.002, size=n_stocks)
        log_close[t] = log_close[t - 1] + r_t

    close = np.exp(log_close)
    open_p = np.exp(log_open)
    amount = close * volume

    # Random suspension gaps (~1.2%) and late listings
    susp = rng.random((n_days, n_stocks)) < 0.012
    for j in range(n_stocks):
        if listing_start[j] > 0:
            tradable[: listing_start[j], j] = 0
            close[: listing_start[j], j] = np.nan
            open_p[: listing_start[j], j] = np.nan
            volume[: listing_start[j], j] = np.nan
            amount[: listing_start[j], j] = np.nan
    tradable[susp] = 0
    close[susp] = np.nan
    open_p[susp] = np.nan
    volume[susp] = np.nan
    amount[susp] = np.nan

    # Long format matching qe-csi500-v2/visible/panel.parquet
    records = []
    for t, d in enumerate(dates):
        for j, inst in enumerate(instruments):
            if listing_start[j] > t:
                continue
            records.append(
                {
                    "date": d,
                    "instrument": inst,
                    "hfq_open": float(open_p[t, j]) if np.isfinite(open_p[t, j]) else np.nan,
                    "hfq_close": float(close[t, j]) if np.isfinite(close[t, j]) else np.nan,
                    "volume": float(volume[t, j]) if np.isfinite(volume[t, j]) else np.nan,
                    "amount": float(amount[t, j]) if np.isfinite(amount[t, j]) else np.nan,
                    "tradable": int(tradable[t, j]),
                    "in_csi500": 1,
                }
            )
    df = pd.DataFrame(records)
    df.to_parquet(panel_path, index=False)
    manifest = {
        "kind": "authorized_synthetic_panel",
        "seed": seed,
        "n_days": n_days,
        "n_stocks": n_stocks,
        "rows": int(len(df)),
        "start_date": str(dates[0].date()),
        "end_date": str(dates[-1].date()),
        "sha256": digest(panel_path),
        "contains_real_market_data": False,
        "egress_authorized": True,
    }
    save(dest / "manifest.json", manifest)
    return panel_path, manifest
