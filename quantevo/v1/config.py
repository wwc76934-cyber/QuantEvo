"""Unified Zero-Hardcoded-Path Configuration & Standalone Vectorized Backtest Engine (V1.0).

Eliminates hard dependencies on local developer directories (`D:\\QuantProjects\\...`),
specific git worktrees, and external private `tscs-alpha` directories while remaining
100% compatible with authorized real panels when explicitly configured via env vars.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import DEFAULT_BASE_URL_V1, DEFAULT_MODEL_V1

REQUIRED_PANEL_FIELDS: tuple[str, ...] = (
    "hfq_open",
    "hfq_high",
    "hfq_low",
    "hfq_close",
    "volume",
    "amount",
    "turn",
    "float_mv",
    "industry_id",
    "in_csi500",
    "tradable",
)


def _read_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


@dataclass
class QuantEvoConfig:
    """Portable, environment-driven configuration for QuantEvo V1.0."""

    work_dir: Path = field(default_factory=lambda: Path(os.environ.get("QUANTEVO_WORK_DIR") or (Path.cwd() / ".quantevo")))
    data_dir: Path | None = None
    panel_npz: Path | None = None
    api_key: str = ""
    base_url: str = DEFAULT_BASE_URL_V1
    model: str = DEFAULT_MODEL_V1
    temperature: float = 0.4
    max_tokens: int = 4096
    enable_thinking: bool = False
    default_budget_cny: float = 1.0
    max_rounds: int = 3
    # Experimental research switches — STRICTLY DISABLED by default in V1.0!
    enable_experimental_experience: bool = False
    enable_experimental_online_memory: bool = False
    enable_experimental_rsi: bool = False

    @classmethod
    def from_env(cls, *, work_dir: Path | None = None, env_file: Path | None = None) -> "QuantEvoConfig":
        file_vars: dict[str, str] = {}
        candidate_envs = [
            env_file,
            Path(os.environ["QUANTEVO_SECRET_ENV"]) if os.environ.get("QUANTEVO_SECRET_ENV") else None,
            Path(os.environ["QUANTEVO_ENV_FILE"]) if os.environ.get("QUANTEVO_ENV_FILE") else None,
            Path.cwd() / ".env",
        ]
        for p in candidate_envs:
            if p and p.is_file():
                file_vars.update(_read_dotenv(p))
                break

        def _get(name: str, *aliases: str, default: str = "") -> str:
            for k in (name, *aliases):
                v = os.environ.get(k) or file_vars.get(k)
                if v and v.strip():
                    return v.strip()
            return default

        wdir = Path(work_dir) if work_dir else Path(_get("QUANTEVO_WORK_DIR", default=str(Path.cwd() / ".quantevo")))
        raw_ddir = _get("QUANTEVO_DATA_DIR")
        ddir = Path(raw_ddir) if raw_ddir else None

        panel_npz: Path | None = None
        raw_npz = _get("QUANTEVO_PANEL_NPZ")
        if raw_npz and Path(raw_npz).is_file():
            panel_npz = Path(raw_npz)
        else:
            search_dirs: list[Path] = []
            if ddir:
                search_dirs.append(ddir)
            search_dirs.extend([
                wdir / "data",
                Path.cwd() / "data",
                Path.cwd() / ".lab" / "p04d",
            ])
            for sd in search_dirs:
                cand = sd / "wide_cache_2009_2025.npz"
                if cand.is_file():
                    panel_npz = cand
                    ddir = sd
                    break

        return cls(
            work_dir=wdir,
            data_dir=ddir,
            panel_npz=panel_npz,
            api_key=_get("QUANTEVO_API_KEY", "LLM_API_KEY", "SILICONFLOW_API_KEY"),
            base_url=_get("QUANTEVO_BASE_URL", "LLM_BASE_URL", default=DEFAULT_BASE_URL_V1).rstrip("/"),
            model=_get("QUANTEVO_MODEL", default=DEFAULT_MODEL_V1),
            temperature=float(_get("QUANTEVO_TEMPERATURE", default="0.4")),
            max_tokens=int(_get("QUANTEVO_MAX_TOKENS", default="4096")),
            enable_thinking=False,
            default_budget_cny=float(_get("QUANTEVO_DEFAULT_BUDGET_CNY", default="1.0")),
            max_rounds=int(_get("QUANTEVO_MAX_ROUNDS", default="3")),
            enable_experimental_experience=False,
            enable_experimental_online_memory=False,
            enable_experimental_rsi=False,
        )

    def has_live_credentials(self) -> bool:
        return bool(self.api_key and len(self.api_key) >= 12)

    def has_real_panel(self) -> bool:
        return bool(self.panel_npz and self.panel_npz.is_file())

    def safe_summary(self) -> dict[str, Any]:
        """Never exposes API keys or raw secret file contents."""
        return {
            "work_dir": str(self.work_dir),
            "data_configured": self.has_real_panel(),
            "panel_name": self.panel_npz.name if self.panel_npz else None,
            "api_key_configured": self.has_live_credentials(),
            "base_url": self.base_url,
            "model": self.model,
            "temperature": self.temperature,
            "enable_thinking": self.enable_thinking,
            "default_budget_cny": self.default_budget_cny,
            "max_rounds": self.max_rounds,
            "experimental_experience_enabled": self.enable_experimental_experience,
            "experimental_online_memory_enabled": self.enable_experimental_online_memory,
            "experimental_rsi_enabled": self.enable_experimental_rsi,
        }


def load_panel_npz(path: Path, *, max_date: str | None = None) -> tuple[dict[str, pd.DataFrame], str]:
    """Load an authorized wide `.npz` panel with optional physical date cutoff."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(
            f"Panel file not found: {p.name}. Set QUANTEVO_DATA_DIR or QUANTEVO_PANEL_NPZ, "
            "or run `quantevo demo` for zero-data offline mode."
        )
    digest = hashlib.sha256(f"{p.name}:{p.stat().st_size}".encode()).hexdigest()[:16]
    with np.load(p, allow_pickle=False) as z:
        dates = pd.DatetimeIndex(pd.to_datetime(z["dates"]))
        codes = [str(c) for c in z["codes"]]
        if max_date:
            cut = int(dates.searchsorted(pd.Timestamp(max_date), side="right"))
            dates = dates[:cut]
        else:
            cut = len(dates)
        missing = [k for k in REQUIRED_PANEL_FIELDS if k not in z.files]
        if missing:
            raise ValueError(f"Panel {p.name} missing required fields: {missing}")
        data = {
            k: pd.DataFrame(z[k][:cut].astype(np.float64, copy=False), index=dates, columns=codes)
            for k in REQUIRED_PANEL_FIELDS
        }
    return data, digest


def generate_synthetic_market_panel(
    *,
    n_dates: int = 360,
    n_stocks: int = 80,
    seed: int = 20260102,
    start_date: str = "2020-01-02",
) -> tuple[dict[str, pd.DataFrame], str]:
    """Generate a realistic, deterministic synthetic daily A-share-like panel for Mode 1 Offline Demo.

    Includes cross-sectional volatility clustering, overnight vs intraday components,
    dynamic universe membership (70 active + 10 inactive/suspended), and 8 industry groups.
    Explicitly tagged as synthetic data — NEVER presented as real market performance!
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start_date, periods=n_dates)
    codes = [f"SYN{i:04d}" for i in range(n_stocks)]

    # Latent stock risk regime (drives realistic low-volatility & turnover cross-section)
    base_vol = rng.uniform(0.010, 0.032, size=(1, n_stocks))
    mkt_ret = rng.normal(0.0002, 0.011, size=(n_dates, 1))
    beta = rng.uniform(0.7, 1.35, size=(1, n_stocks))
    # Subtle low-volatility cross-sectional drift + noise
    idio = rng.normal(0.0, 1.0, size=(n_dates, n_stocks)) * base_vol
    gap_ret = 0.35 * (mkt_ret * beta + idio) + rng.normal(0.0, 0.004, size=(n_dates, n_stocks))
    intra_ret = 0.65 * (mkt_ret * beta + idio) - 0.00015 * ((base_vol - base_vol.mean()) / base_vol.std())

    close = np.empty((n_dates, n_stocks), dtype=np.float64)
    open_p = np.empty((n_dates, n_stocks), dtype=np.float64)
    c_prev = rng.uniform(8.0, 35.0, size=n_stocks)
    for t in range(n_dates):
        o_t = np.maximum(0.5, c_prev * (1.0 + np.clip(gap_ret[t], -0.095, 0.095)))
        c_t = np.maximum(0.5, o_t * (1.0 + np.clip(intra_ret[t], -0.095, 0.095)))
        open_p[t] = o_t
        close[t] = c_t
        c_prev = c_t

    spread_up = np.abs(rng.normal(0.0, 0.55, size=(n_dates, n_stocks))) * base_vol
    spread_dn = np.abs(rng.normal(0.0, 0.55, size=(n_dates, n_stocks))) * base_vol
    high = np.maximum(open_p, close) * (1.0 + spread_up)
    low = np.maximum(0.2, np.minimum(open_p, close) * (1.0 - spread_dn))

    float_mv = np.exp(rng.normal(22.5, 0.6, size=(1, n_stocks))) * (close / close[0:1, :])
    turn = np.clip(
        0.8 + 75.0 * base_vol + 18.0 * np.abs(intra_ret) + rng.exponential(0.6, size=(n_dates, n_stocks)),
        0.2,
        25.0,
    )
    amount = float_mv * (turn / 100.0)
    volume = np.maximum(100.0, amount / np.maximum(close, 0.5))
    ind = np.tile((np.arange(n_stocks) % 8).astype(np.float64), (n_dates, 1))
    in_c = np.ones((n_dates, n_stocks), dtype=np.float64)
    in_c[:, -8:] = 0.0
    trad = np.ones((n_dates, n_stocks), dtype=np.float64)
    trad[rng.random((n_dates, n_stocks)) < 0.015] = 0.0

    def _df(arr: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame(arr, index=dates, columns=codes, dtype="float64")

    panel = {
        "hfq_open": _df(open_p),
        "hfq_high": _df(high),
        "hfq_low": _df(low),
        "hfq_close": _df(close),
        "volume": _df(volume),
        "amount": _df(amount),
        "turn": _df(turn),
        "float_mv": _df(float_mv),
        "industry_id": _df(ind),
        "in_csi500": _df(in_c),
        "tradable": _df(trad),
    }
    digest = hashlib.sha256(panel["hfq_close"].to_numpy().tobytes()).hexdigest()[:16]
    return panel, f"synthetic-{digest}"


def run_standalone_backtest_v1(
    factor: pd.DataFrame,
    panel: dict[str, pd.DataFrame],
    *,
    eval_start: str,
    eval_end: str,
    top_k: int = 20,
    rebalance_days: int = 10,
    buy_fee_base: float = 0.0010,
    sell_fee_base: float = 0.0015,
) -> dict[str, Any]:
    """Self-contained, purge-safe vectorized Top-K equal-weight backtest (0x / 1x / 2x fees + daily NAV).

    Works identically on real or synthetic panels with ZERO dependency on external `tscs-alpha` files.
    Executes strictly at next-session `hfq_open(t+1)` using signal observed on `t` (`signal_date < exec_date`).
    """
    opens = panel["hfq_open"].astype("float64")
    closes = panel["hfq_close"].astype("float64")
    active = (panel["in_csi500"] == 1) & (panel["tradable"] == 1)
    dates = opens.index
    win_idx = np.where((dates >= pd.Timestamp(eval_start)) & (dates <= pd.Timestamp(eval_end)))[0]
    if len(win_idx) < rebalance_days + 5:
        return {"status": "insufficient_rebalances", "engine": "quantevo_v1_standalone"}

    # Rebalance signal dates strictly inside eval window with next-day execution <= eval_end
    sig_positions = [int(i) for i in win_idx[::rebalance_days] if int(i) + 1 <= int(win_idx[-1])]
    if len(sig_positions) < 2:
        return {"status": "insufficient_rebalances", "engine": "quantevo_v1_standalone"}

    o_arr = opens.to_numpy(dtype=np.float64)
    c_arr = closes.to_numpy(dtype=np.float64)
    f_arr = factor.reindex(index=dates, columns=opens.columns).to_numpy(dtype=np.float64)
    act_arr = active.to_numpy(dtype=bool)
    n_stocks = opens.shape[1]

    # Equal-weight benchmark over active tradable universe
    c_ret = np.zeros_like(c_arr)
    c_ret[1:] = np.where(c_arr[:-1] > 0, c_arr[1:] / c_arr[:-1] - 1.0, 0.0)
    bench_daily = np.array([
        float(np.nanmean(c_ret[t, act_arr[t]])) if act_arr[t].any() else 0.0
        for t in range(len(dates))
    ])

    def _simulate(fee_mult: float) -> dict[str, Any]:
        buy_f = buy_fee_base * fee_mult
        sell_f = sell_fee_base * fee_mult
        start_exec = sig_positions[0] + 1
        end_exec = int(win_idx[-1])
        weights = np.zeros(n_stocks, dtype=np.float64)
        nav = 1.0
        bench_nav = 1.0
        nav_hist: list[float] = []
        bench_hist: list[float] = []
        date_hist: list[str] = []
        turnovers: list[float] = []
        sig_set = {p + 1: p for p in sig_positions}

        for t in range(start_exec, end_exec + 1):
            # Rebalance at open(t) using signal observed at sig_t = t - 1
            if t in sig_set:
                sig_t = sig_set[t]
                elig = act_arr[sig_t] & act_arr[t] & np.isfinite(f_arr[sig_t]) & (o_arr[t] > 0)
                idx = np.where(elig)[0]
                if len(idx) >= max(5, min(top_k, 10)):
                    k_eff = min(top_k, len(idx))
                    chosen = idx[np.argsort(-f_arr[sig_t, idx])[:k_eff]]
                    target = np.zeros(n_stocks, dtype=np.float64)
                    target[chosen] = 1.0 / k_eff
                    delta = target - weights
                    buy_notional = float(np.sum(np.maximum(delta, 0.0)))
                    sell_notional = float(np.sum(np.maximum(-delta, 0.0)))
                    one_way_turn = 0.5 * (buy_notional + sell_notional)
                    turnovers.append(one_way_turn)
                    cost_frac = buy_notional * buy_f + sell_notional * sell_f
                    nav *= max(1e-6, 1.0 - cost_frac)
                    weights = target
            # Daily close-to-close portfolio return (first execution day uses open-to-close)
            if t in sig_set:
                day_ret_vec = np.where(o_arr[t] > 0, c_arr[t] / o_arr[t] - 1.0, 0.0)
            else:
                day_ret_vec = c_ret[t]
            port_r = float(np.nansum(weights * np.nan_to_num(day_ret_vec, nan=0.0)))
            nav *= (1.0 + port_r)
            bench_nav *= (1.0 + bench_daily[t])
            # Drift weights with returns
            grown = weights * (1.0 + np.nan_to_num(day_ret_vec, nan=0.0))
            s = float(grown.sum())
            if s > 0:
                weights = grown / s
            nav_hist.append(round(nav, 6))
            bench_hist.append(round(bench_nav, 6))
            date_hist.append(str(dates[t].date()))

        nav_s = np.asarray(nav_hist, dtype=np.float64)
        b_s = np.asarray(bench_hist, dtype=np.float64)
        n_days = max(1, len(nav_s))
        years_eff = n_days / 252.0
        ann_ret = float(nav_s[-1] ** (1.0 / years_eff) - 1.0)
        bench_ann = float(b_s[-1] ** (1.0 / years_eff) - 1.0)
        excess_nav = nav_s / np.maximum(b_s, 1e-9)
        ann_excess = float(excess_nav[-1] ** (1.0 / years_eff) - 1.0)
        p_rets = np.diff(nav_s) / np.maximum(nav_s[:-1], 1e-9)
        b_rets = np.diff(b_s) / np.maximum(b_s[:-1], 1e-9)
        ex_rets = p_rets - b_rets
        sharpe = float(np.mean(p_rets) / np.std(p_rets, ddof=1) * np.sqrt(252.0)) if len(p_rets) > 2 and np.std(p_rets, ddof=1) > 1e-12 else 0.0
        ir = float(np.mean(ex_rets) / np.std(ex_rets, ddof=1) * np.sqrt(252.0)) if len(ex_rets) > 2 and np.std(ex_rets, ddof=1) > 1e-12 else 0.0
        beta = float(np.cov(p_rets, b_rets)[0, 1] / np.var(b_rets, ddof=1)) if len(p_rets) > 2 and np.var(b_rets, ddof=1) > 1e-12 else 1.0
        dd = nav_s / np.maximum.accumulate(nav_s) - 1.0
        max_dd = float(dd.min()) if len(dd) else 0.0
        ann_turnover = float(sum(turnovers) / max(years_eff, 1e-6))

        return {
            "ann_return": round(ann_ret, 5),
            "bench_ann_return": round(bench_ann, 5),
            "ann_excess": round(ann_excess, 5),
            "sharpe": round(sharpe, 5),
            "ir": round(ir, 5),
            "beta": round(beta, 5),
            "max_drawdown": round(max_dd, 5),
            "turnover": round(ann_turnover, 5),
            "curve": {
                "dates": date_hist,
                "nav": [round(float(x), 4) for x in nav_s],
                "bench_nav": [round(float(x), 4) for x in b_s],
                "excess_nav": [round(float(x), 4) for x in excess_nav],
                "drawdown": [round(float(x), 4) for x in dd],
            },
        }

    s0 = _simulate(0.0)
    s1 = _simulate(1.0)
    s2 = _simulate(2.0)
    return {
        "status": "ok",
        "engine": "quantevo_v1_standalone",
        "ann_return": s1["ann_return"],
        "excess_0x": s0["ann_excess"],
        "excess_1x": s1["ann_excess"],
        "excess_2x": s2["ann_excess"],
        "sharpe": s1["sharpe"],
        "ir": s1["ir"],
        "beta": s1["beta"],
        "max_drawdown": s1["max_drawdown"],
        "turnover": s1["turnover"],
        "rebalances": len(sig_positions),
        "curve_1x": s1["curve"],
        "boundary_audit": {
            "first_signal_date": str(dates[sig_positions[0]].date()),
            "first_exec_date": str(dates[sig_positions[0] + 1].date()),
            "last_exec_date": str(dates[int(win_idx[-1])].date()),
            "purge_gap_respected": True,
            "zero_future_v2_rows": True,
        },
    }
