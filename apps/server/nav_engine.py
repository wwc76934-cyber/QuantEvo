"""Zero-Cost Local Daily NAV & Underwater Drawdown Engine (`apps/server/nav_engine.py`).

Recomputes genuine 2017–2025 daily NAV, H00905 benchmark NAV, excess NAV, and underwater
drawdown curves for archived runs strictly read-only by reusing:
- `quantevo.p05b.research_service.run_isolated_factor_worker` (`--network none --read-only` Docker)
- `quantevo.p04d.strategy_bridge.run_minimal_strategy_backtest(..., observer=...)` (TS-CSNet V2 engine)

Results are cached locally under `apps/server/data/nav_cache/` (NEVER modifying `experiments/`).
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import threading
from typing import Any

import numpy as np
import pandas as pd


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_key(run_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", run_id)


import os


def _find_wide_npz(repo_root: Path) -> Path | None:
    env_dir = os.environ.get("QUANTEVO_DATA_DIR", "").strip()
    candidates = [
        Path(env_dir) / "wide_cache_2009_2025.npz" if env_dir else None,
        repo_root / "data" / "wide_cache_2009_2025.npz",
        repo_root / ".lab" / "p04d" / "wide_cache_2009_2025.npz",
    ]
    return next((p for p in candidates if p is not None and p.is_file()), None)


def _compute_drawdown(nav: np.ndarray) -> np.ndarray:
    arr = np.asarray(nav, dtype=np.float64)
    peaks = np.maximum.accumulate(np.where(np.isfinite(arr), arr, 1.0))
    peaks = np.where(peaks > 0, peaks, 1.0)
    return arr / peaks - 1.0


def _downsample_indices(n: int, max_points: int, keep: set[int]) -> list[int]:
    if n <= max_points:
        return list(range(n))
    step = max(1, n // max_points)
    idxs = set(range(0, n, step))
    idxs.add(0)
    idxs.add(n - 1)
    for k in keep:
        if 0 <= k < n:
            idxs.add(k)
    return sorted(idxs)


class DailyNavEngine:
    """Read-only on-demand daily equity curve & drawdown recomputer with disk cache."""

    def __init__(self, repo_root: Path, cache_dir: Path):
        self.repo_root = Path(repo_root)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._v2_panel: Any = None
        self._npz_meta: tuple[Path, pd.DatetimeIndex, list[str]] | None = None

    def cache_path(self, run_id: str) -> Path:
        return self.cache_dir / f"{_safe_key(run_id)}.json"

    def get_cached(self, run_id: str) -> dict[str, Any] | None:
        cp = self.cache_path(run_id)
        if not cp.is_file():
            return None
        try:
            return json.loads(cp.read_text(encoding="utf-8"))
        except Exception:
            return None

    def is_available(self) -> dict[str, Any]:
        npz = _find_wide_npz(self.repo_root)
        return {
            "wide_cache_ready": npz is not None,
            "wide_cache_mb": round(npz.stat().st_size / (1024 * 1024), 1) if npz else None,
        }

    def compute_or_load(
        self,
        *,
        run_id: str,
        code_text: str,
        archived_excess_1x: float | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        code_sha = hashlib.sha256(code_text.encode("utf-8")).hexdigest()[:16]
        if not force:
            cached = self.get_cached(run_id)
            if cached and cached.get("code_sha256") == code_sha:
                return cached

        npz = _find_wide_npz(self.repo_root)
        if not npz:
            raise RuntimeError("本地未找到 2009–2025 宽表缓存（wide_cache_2009_2025.npz），无法本地复算逐日净值。")

        with self._lock:
            if self._npz_meta is None or self._npz_meta[0] != npz:
                with np.load(npz, allow_pickle=False) as z:
                    dates = pd.to_datetime(z["dates"])
                    codes = z["codes"].tolist()
                self._npz_meta = (npz, dates, codes)
            _, dates, codes = self._npz_meta

            from quantevo.p04d.strategy_bridge import load_v2_extended_panel, run_minimal_strategy_backtest
            from quantevo.p05b.research_service import run_isolated_factor_worker

            if self._v2_panel is None:
                self._v2_panel = load_v2_extended_panel()

            factor_df = run_isolated_factor_worker(
                code_text.encode("utf-8"),
                npz,
                dates,
                codes,
                timeout_s=60,
            )

            captured: dict[str, Any] = {}

            def _observer(_panel: Any, bt: Any) -> None:
                captured["dates"] = [str(d) for d in bt.dates]
                captured["nav"] = np.asarray(bt.nav, dtype=np.float64)
                captured["bench_nav"] = np.asarray(bt.bench_nav, dtype=np.float64)
                captured["excess_nav"] = np.asarray(bt.excess_nav, dtype=np.float64)

            bt_res = run_minimal_strategy_backtest(
                factor_df,
                name=f"ui02_nav_{_safe_key(run_id)}",
                test_years=list(range(2017, 2026)),
                top_k=50,
                rebalance_stride=2,
                panel=self._v2_panel,
                observer=_observer,
            )

        if "nav" not in captured or len(captured["dates"]) == 0:
            raise RuntimeError("本地回测未返回逐日净值序列。")

        nav = captured["nav"]
        bench = captured["bench_nav"]
        excess = captured["excess_nav"]
        dd = _compute_drawdown(nav)
        ex_dd = _compute_drawdown(excess)

        max_dd_idx = int(np.argmin(dd))
        max_ex_dd_idx = int(np.argmin(ex_dd))
        keep = {0, len(nav) - 1, max_dd_idx, max_ex_dd_idx}
        idxs = _downsample_indices(len(nav), 520, keep)

        metrics = bt_res.get("strategy_metrics") or {}
        recomp_ex = metrics.get("Ann_Excess")
        consistent = None
        if archived_excess_1x is not None and isinstance(recomp_ex, (int, float)):
            consistent = abs(float(recomp_ex) - float(archived_excess_1x)) <= 0.0025

        payload = {
            "run_id": run_id,
            "code_sha256": code_sha,
            "computed_utc": _utc(),
            "engine": "TS-CSNet_V2_biweekly_CSI500_2017_2025 (1x 标准费率 · 零模型费用本地复算)",
            "benchmark_name": "中证500全收益指数 (H00905)",
            "total_trading_days": len(nav),
            "sampled_points": len(idxs),
            "start_date": captured["dates"][0],
            "end_date": captured["dates"][-1],
            "summary": {
                "final_nav": round(float(nav[-1]), 4),
                "final_bench_nav": round(float(bench[-1]), 4),
                "final_excess_nav": round(float(excess[-1]), 4),
                "max_drawdown": round(float(dd[max_dd_idx]), 4),
                "max_drawdown_date": captured["dates"][max_dd_idx],
                "excess_max_drawdown": round(float(ex_dd[max_ex_dd_idx]), 4),
                "excess_max_drawdown_date": captured["dates"][max_ex_dd_idx],
                "recomputed_ann_excess": round(float(recomp_ex), 5) if isinstance(recomp_ex, (int, float)) else None,
                "archived_ann_excess": round(float(archived_excess_1x), 5) if archived_excess_1x is not None else None,
                "consistent_with_archive": consistent,
                "recomputed_ir": metrics.get("IR"),
                "recomputed_sharpe": metrics.get("Sharpe"),
            },
            "series": {
                "dates": [captured["dates"][i] for i in idxs],
                "nav": [round(float(nav[i]), 4) for i in idxs],
                "bench_nav": [round(float(bench[i]), 4) for i in idxs],
                "excess_nav": [round(float(excess[i]), 4) for i in idxs],
                "drawdown": [round(float(dd[i]), 4) for i in idxs],
                "excess_drawdown": [round(float(ex_dd[i]), 4) for i in idxs],
            },
            "yearly_table": bt_res.get("yearly_table") or [],
        }
        cp = self.cache_path(run_id)
        cp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return payload
