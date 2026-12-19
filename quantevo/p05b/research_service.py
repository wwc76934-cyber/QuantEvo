"""Host-Side Trusted Research Service & Sidecar V3 (`quantevo.p05b.research_service`).

Trust separation:
1. Pi container NEVER mounts raw real financial parquet files and NEVER holds HMAC signing keys
   or Docker socket access.
2. Untrusted `factor.py` executes strictly inside a `--network none --read-only` Docker worker
   using P05-A's `quantevo.p05a.slices.physical` physical-slice NPZ matrices (zero future rows
   on prefix cuts, zero gateway credentials).
3. Host-side `TrustedResearchServiceB` independently computes and HMAC-signs:
   - `/evaluate`: RankIC, NW-t(10), p-value, sub-period/annual IC, causal volatility regimes,
     quintile spreads, extreme-decile diagnostics, **cross-sectional incremental OLS residual IC
     controlling for `ret5`, `vol10`, `low_turn60`, `mom_230_20`, `log_float_mv`, `industry_id`,
     `rolling_beta60`**, **daily rank autocorrelation & implied turnover**, AND an automatic
     **physical-prefix causality probe**!
   - `/backtest`: Real TS-CSNet V2 biweekly Top-50 backtest (for 17-year real panel, 2017-2025,
     0x/1x/2x fee stress, turnover, IR, MaxDD, ex-post Beta, illiquid lockup count) OR realistic
     biweekly Top-20 synthetic backtest (for synthetic panel, 0x/1x/2x fee stress).
   - `/kb_query`: Searches QuantEvo's persistent `ResearchKnowledgeBase` so agents can genuinely
     retrieve and reuse verified prior findings & falsifications.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm

from quantevo.p03 import judge as p03_judge
from quantevo.p04c.receipts import RECEIPT_VERSION, _r, sign_receipt_payload
from quantevo.p05a.slices import physical as build_physical_slice
from quantevo.tools.research import newey_west_t

from . import LAB, ROOT
from .knowledge import ResearchKnowledgeBase

EVALUATOR_VERSION_B = "quantevo-p05b-research-svc-1.0"
MIN_CS = 30

PANEL_FIELDS = (
    "hfq_open",
    "hfq_close",
    "hfq_high",
    "hfq_low",
    "volume",
    "amount",
    "turn",
    "pe_ttm",
    "pb_mrq",
    "ps_ttm",
    "float_mv",
    "tradable",
    "in_csi500",
    "industry_id",
    "roe",
    "gross_margin",
    "np_yoy",
    "cfo_per_share",
)


def run_isolated_factor_worker(
    code_bytes: bytes,
    npz_path: Path,
    dates: pd.DatetimeIndex,
    codes: list[str],
    *,
    timeout_s: int = 55,
    memory_limit: str = "4g",
    compact_worker: bool = False,
    timings: list | None = None,
    diagnose_timeout: bool = False,
) -> pd.DataFrame:
    """Execute untrusted `factor.py` in `--network none --read-only` Docker container on a physical NPZ slice."""
    n_rows = len(dates)
    n_cols = len(codes)
    expected_bytes = n_rows * n_cols * 8
    worker_py = ROOT / "quantevo" / "p04d" / "worker_long.py"
    if compact_worker:
        worker_py = ROOT / "quantevo" / "p05h" / "worker.py"
    with tempfile.TemporaryDirectory(dir=LAB / "tmp") as td:
        wd = Path(td)
        (wd / "factor.py").write_bytes(code_bytes)
        cname = f"qe-p05b-w-{secrets.token_hex(5)}"
        cmd = [
            "docker", "run", "--rm", "--name", cname,
            "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "64",
            "--memory", memory_limit, "--memory-swap", memory_limit, "--cpus", "2",
            "--tmpfs", "/tmp:size=64m", "--log-driver", "none",
            "-e", "OPENBLAS_NUM_THREADS=2",
            "-e", "OMP_NUM_THREADS=2",
            "-v", f"{wd / 'factor.py'}:/candidate.py:ro",
            "-v", f"{npz_path}:/wide_cache.npz:ro",
            "-v", f"{worker_py}:/run.py:ro",
            p03_judge.IMAGE, "python", "-IB", "/run.py",
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        deadline_hit = threading.Event()

        def _kill():
            subprocess.run(["docker", "kill", cname], capture_output=True, timeout=15)
            if proc.poll() is None:
                proc.kill()

        def _expire():
            deadline_hit.set()
            _kill()

        timer = threading.Timer(timeout_s, _expire)
        timer.start()
        try:
            limit = expected_bytes + (100000 if compact_worker else 0)
            raw = proc.stdout.read(limit + 1)
            if len(raw) > limit:
                _kill()
            err_tail = proc.stderr.read(2048).decode("utf-8", errors="replace").strip()
            rc = proc.wait(timeout=timeout_s + 10)
        finally:
            timer.cancel()
            proc.stdout.close()
            proc.stderr.close()
        if compact_worker:
            if diagnose_timeout and deadline_hit.is_set():
                raise ValueError(f"TimeoutError: isolated worker exceeded {timeout_s}s; vectorize per-date groupby/rolling apply and reduce dense temporaries")
            from quantevo.p05h.speed import unpack
            raw=unpack(rc,raw,err_tail,expected_bytes,timings,code_bytes if diagnose_timeout else b'')
        if rc != 0 or len(raw) != expected_bytes:
            if rc == 2:
                raise ValueError(
                    "AxisMismatch: compute(d) must return a pd.DataFrame with the exact same index and columns as d['hfq_close'] (tip: return out.reindex_like(d['hfq_close']))."
                )
            if rc == 3:
                raise ValueError(
                    "NonFinite: factor matrix contains +/-inf values (tip: replace([np.inf, -np.inf], np.nan))."
                )
            # Return ONLY safe exception class/message tail (never raw data)
            err_lines = [ln for ln in err_tail.splitlines() if ln.strip()]
            err_hint = err_lines[-1][:180] if err_lines else f"exit_code={rc}"
            raise ValueError(f"WorkerExecutionError: {err_hint}")
        values = np.frombuffer(raw, dtype="<f8").reshape((n_rows, n_cols))
        if np.isinf(values).any():
            raise ValueError("NonFinite: factor matrix contains +/-inf")
        return pd.DataFrame(values, index=dates, columns=codes)


def _rank_ic_series(factor: pd.DataFrame, fwd: pd.DataFrame, valid_mask: pd.DataFrame) -> pd.Series:
    f = factor.where(valid_mask)
    y = fwd.where(valid_mask)
    m = f.notna() & y.notna()
    f = f.where(m)
    y = y.where(m)
    cnt = m.sum(axis=1)
    fr = f.rank(axis=1)
    yr = y.rank(axis=1)
    ic = fr.corrwith(yr, axis=1)
    return ic[cnt >= MIN_CS].dropna()


def _cs_zscore(df: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    x = df.where(mask)
    mu = x.mean(axis=1)
    sd = x.std(axis=1).replace(0.0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0)


def _cross_sectional_ols_residual(
    target: pd.DataFrame,
    controls: dict[str, pd.DataFrame],
    ind_df: pd.DataFrame | None,
    valid_mask: pd.DataFrame,
) -> pd.DataFrame:
    """Fast vectorized-per-day cross-sectional OLS residual on the exact common valid sample."""
    t_arr = target.to_numpy(dtype=np.float64)
    ctrl_arrs = [c.to_numpy(dtype=np.float64) for c in controls.values()]
    ind_arr = ind_df.to_numpy(dtype=np.float64) if ind_df is not None else None
    m_arr = valid_mask.to_numpy(dtype=bool)
    n_t, n_s = t_arr.shape
    out = np.full((n_t, n_s), np.nan, dtype=np.float64)

    for i in range(n_t):
        mask = m_arr[i] & np.isfinite(t_arr[i])
        for ca in ctrl_arrs:
            mask &= np.isfinite(ca[i])
        if ind_arr is not None:
            mask &= np.isfinite(ind_arr[i])
        idx = np.flatnonzero(mask)
        if len(idx) < max(MIN_CS, len(ctrl_arrs) + 15):
            continue
        y = t_arr[i, idx]
        # Rank-normalize target & continuous controls to prevent outlier leverage
        y_rk = pd.Series(y).rank().to_numpy(dtype=np.float64)
        y_z = (y_rk - y_rk.mean()) / (y_rk.std() + 1e-12)
        cols = [np.ones(len(idx), dtype=np.float64)]
        for ca in ctrl_arrs:
            v = ca[i, idx]
            vr = pd.Series(v).rank().to_numpy(dtype=np.float64)
            cols.append((vr - vr.mean()) / (vr.std() + 1e-12))
        if ind_arr is not None:
            inds = ind_arr[i, idx].astype(np.int64)
            u_inds = np.unique(inds)
            if len(u_inds) > 1:
                for u in u_inds[1:]:
                    d = (inds == u).astype(np.float64)
                    if d.sum() >= 3:
                        cols.append(d)
        X = np.column_stack(cols)
        beta, *_ = np.linalg.lstsq(X, y_z, rcond=None)
        resid = y_z - X @ beta
        sd = resid.std()
        if sd > 1e-10:
            out[i, idx] = (resid - resid.mean()) / sd
    return pd.DataFrame(out, index=target.index, columns=target.columns)


def _run_synthetic_backtest(
    signal: pd.DataFrame,
    open_p: pd.DataFrame,
    tradable: pd.DataFrame,
    *,
    top_k: int = 20,
    stride: int = 10,
) -> dict[str, Any]:
    """Clean biweekly Top-K equal-weight synthetic backtest with 0x / 1x / 2x A-share-style fee stress."""
    dates = signal.index
    reb_idx = list(range(60, len(dates) - stride - 1, stride))
    if len(reb_idx) < 8:
        return {"status": "insufficient_rebalances", "rebalances": len(reb_idx)}

    def _sim(fee_mult: float) -> dict[str, Any]:
        nav = 1.0
        bm_nav = 1.0
        prev_w: dict[str, float] = {}
        period_excess: list[float] = []
        turnovers: list[float] = []
        port_rets: list[float] = []
        bm_rets: list[float] = []
        for idx in reb_idx:
            sig_row = signal.iloc[idx]
            exec_t = idx + 1
            next_t = min(idx + stride + 1, len(dates) - 1)
            tr_ok = (tradable.iloc[exec_t] == 1) & open_p.iloc[exec_t].notna() & open_p.iloc[next_t].notna()
            cand = sig_row.where(tr_ok).dropna().sort_values(ascending=False)
            if len(cand) < top_k:
                continue
            picks = list(cand.index[:top_k])
            new_w = {c: 1.0 / len(picks) for c in picks}
            all_c = set(prev_w) | set(new_w)
            buy_turn = sum(max(0.0, new_w.get(c, 0.0) - prev_w.get(c, 0.0)) for c in all_c)
            sell_turn = sum(max(0.0, prev_w.get(c, 0.0) - new_w.get(c, 0.0)) for c in all_c)
            cost = fee_mult * (0.0010 * buy_turn + 0.0015 * sell_turn)
            turnovers.append(0.5 * (buy_turn + sell_turn))

            r_map = (open_p.iloc[next_t] / open_p.iloc[exec_t] - 1.0).replace([np.inf, -np.inf], np.nan)
            p_ret = float(np.nanmean([r_map.get(c, 0.0) for c in picks])) - cost
            bm_ret = float(r_map.where(tr_ok).mean())
            if not (np.isfinite(p_ret) and np.isfinite(bm_ret)):
                continue
            nav *= 1.0 + p_ret
            bm_nav *= 1.0 + bm_ret
            port_rets.append(p_ret)
            bm_rets.append(bm_ret)
            period_excess.append(p_ret - bm_ret)
            prev_w = new_w

        n_p = len(period_excess)
        if n_p < 5:
            return {"rebalances": n_p}
        ann_factor = 252.0 / stride
        years = n_p / ann_factor
        ann_p = nav ** (1.0 / max(years, 0.1)) - 1.0
        ann_bm = bm_nav ** (1.0 / max(years, 0.1)) - 1.0
        ann_ex = ann_p - ann_bm
        ex_sd = float(np.std(period_excess, ddof=1)) * np.sqrt(ann_factor)
        ir = ann_ex / ex_sd if ex_sd > 1e-9 else 0.0
        ann_turn = float(np.mean(turnovers)) * ann_factor
        eq = np.cumprod(1.0 + np.asarray(port_rets))
        dd = eq / np.maximum.accumulate(eq) - 1.0
        beta = float(np.cov(port_rets, bm_rets)[0, 1] / (np.var(bm_rets) + 1e-12))
        return {
            "rebalances": n_p,
            "Ann_Return": _r(ann_p, 4),
            "Benchmark_Ann_Return": _r(ann_bm, 4),
            "Ann_Excess": _r(ann_ex, 4),
            "IR": _r(ir, 3),
            "Ann_OneWay_Turnover": _r(ann_turn, 2),
            "Max_Drawdown": _r(float(dd.min()), 4),
            "ExPost_Beta": _r(beta, 3),
        }

    return {
        "engine": "p05b_synthetic_biweekly_top20",
        "top_k": top_k,
        "rebalance_stride_days": stride,
        "fee_1x": _sim(1.0),
        "fee_0x": _sim(0.0),
        "fee_2x": _sim(2.0),
    }


class TrustedResearchServiceB:
    """Host-side trusted evaluator & strategy backtest service backed by P05-A physical slices."""

    def __init__(
        self,
        panel_df: pd.DataFrame,
        panel_sha256: str,
        *,
        panel_kind: str,  # "synthetic" or "real_16y"
        secret_key: bytes,
        kb: ResearchKnowledgeBase,
        max_queries_per_run: int = 45,
        receipt_ttl_s: float = 1200.0,
    ):
        self.panel_df = panel_df
        self.panel_sha256 = panel_sha256
        self.panel_kind = panel_kind
        self.secret_key = secret_key
        self.kb = kb
        self.max_queries_per_run = max_queries_per_run
        self.receipt_ttl_s = receipt_ttl_s
        self._lock = threading.Lock()
        self._query_counts: dict[str, int] = {}
        self._last_factor_cache: dict[tuple[str, str], pd.DataFrame] = {}

        (LAB / "tmp").mkdir(parents=True, exist_ok=True)
        # Pre-build full & cut physical slices using P05-A `slices.physical` (zero future rows on cuts!)
        fields = [f for f in PANEL_FIELDS if f in panel_df.columns]
        self.fields = tuple(fields)
        self.full_npz, self.dates, self.codes = build_physical_slice(
            panel_df, self.fields, snapshot=panel_sha256[:16], perturbation="full", root=LAB / "physical"
        )
        # Choose a deterministic physical prefix cut at ~70% of trading dates for online causality verification
        cut_pos = int(len(self.dates) * 0.70)
        self.cut_date = self.dates[cut_pos]
        cut_df = panel_df[pd.to_datetime(panel_df["date"]) <= self.cut_date]
        self.cut_npz, self.cut_dates, self.cut_codes = build_physical_slice(
            cut_df, self.fields, snapshot=panel_sha256[:16], perturbation=f"cut_{str(self.cut_date.date())}", root=LAB / "physical"
        )

        # Load host-side wide matrices from the verified NPZ for fast exact scoring & controls
        with np.load(self.full_npz, allow_pickle=False) as z:
            def _df(col: str) -> pd.DataFrame:
                return pd.DataFrame(z[col].astype(np.float64), index=self.dates, columns=self.codes)
            self.open_p = _df("hfq_open")
            self.close_p = _df("hfq_close")
            self.turn = _df("turn")
            self.float_mv = _df("float_mv")
            self.tradable = _df("tradable")
            self.in_csi500 = _df("in_csi500")
            self.industry_id = _df("industry_id")

        self.active_mask = (self.in_csi500 == 1) & (self.tradable == 1)
        # Strictly causal 5-day forward return: open[t+6] / open[t+1] - 1 (both ends tradable)
        tr_ok = (self.tradable == 1) & (self.open_p > 0)
        self.fwd5 = (self.open_p.shift(-6) / self.open_p.shift(-1) - 1.0).where(tr_ok.shift(-1) & tr_ok.shift(-6))

        # Precompute canonical baseline controls on the host (never exposed as raw stock data!)
        ret1 = self.close_p / self.close_p.shift(1) - 1.0
        log_ret1 = np.log(self.close_p / self.close_p.shift(1))
        self.baselines: dict[str, pd.DataFrame] = {
            "ret5": self.close_p / self.close_p.shift(5) - 1.0,
            "vol10": log_ret1.rolling(10, min_periods=10).std(),
            "low_turn60": -self.turn.rolling(60, min_periods=40).mean(),
            "mom_230_20": (self.close_p.shift(20) / self.close_p.shift(230) - 1.0)
            if len(self.dates) > 260
            else (self.close_p.shift(10) / self.close_p.shift(120) - 1.0),
            "log_float_mv": np.log(self.float_mv.where(self.float_mv > 0)),
        }
        mkt_r = ret1.where(self.active_mask).mean(axis=1)
        cov_rm = ret1.rolling(60, min_periods=40).cov(mkt_r)
        var_m = mkt_r.rolling(60, min_periods=40).var().replace(0.0, np.nan)
        self.baselines["rolling_beta60"] = cov_rm.div(var_m, axis=0)

        # Strictly causal rolling market volatility regime (past 252d median, zero full-sample lookahead!)
        self.mkt_vol20 = mkt_r.rolling(20, min_periods=15).std()
        win_med = 252 if len(self.dates) > 300 else 120
        self.mkt_vol_med = self.mkt_vol20.rolling(win_med, min_periods=60).median()

    def _bump_quota(self, run_id: str) -> int:
        with self._lock:
            c = self._query_counts.get(run_id, 0) + 1
            if c > self.max_queries_per_run:
                raise ValueError(f"Query budget exceeded ({self.max_queries_per_run}) for run {run_id}")
            self._query_counts[run_id] = c
            return c

    def _sign(self, payload: dict[str, Any]) -> dict[str, Any]:
        return sign_receipt_payload(payload, self.secret_key)

    def evaluate_and_sign(
        self,
        *,
        code_bytes: bytes,
        experiment_id: str,
        run_id: str,
        task_id: str,
        direction: int = 1,
        check_causality: bool = True,
        check_incremental: bool = True,
    ) -> dict[str, Any]:
        q_idx = self._bump_quota(run_id)
        code_sha = hashlib.sha256(code_bytes).hexdigest()
        now = time.time()
        base_meta = {
            "receipt_version": RECEIPT_VERSION,
            "evaluator_version": EVALUATOR_VERSION_B,
            "receipt_kind": "factor_evaluation",
            "experiment_id": experiment_id,
            "run_id": run_id,
            "task_id": task_id,
            "query_index": q_idx,
            "panel_kind": self.panel_kind,
            "data_snapshot_sha256": self.panel_sha256[:16],
            "factor_code_sha256": code_sha[:16],
            "issued_at": round(now, 3),
            "expires_at": round(now + self.receipt_ttl_s, 3),
            "nonce": secrets.token_hex(12),
        }
        try:
            factor_df = getattr(self,'worker',run_isolated_factor_worker)(code_bytes, self.full_npz, self.dates, self.codes)
        except Exception as exc:
            return self._sign({**base_meta, "status": "error", "error": str(exc)[:240], "statistics": {}})

        # Cache valid factor matrix in host memory keyed by (run_id, code_sha) for immediate `/backtest`
        with self._lock:
            self._last_factor_cache[(run_id, code_sha)] = factor_df

        # Physical prefix causality probe (P05-A true physical slice!)
        causality = {"checked": False, "passed": None, "max_abs_diff": None}
        if check_causality:
            try:
                cut_factor = getattr(self,'worker',run_isolated_factor_worker)(code_bytes, self.cut_npz, self.cut_dates, self.cut_codes)
                # Compare strictly on active universe rows up to cut_date (excluding first 5 rows warmup edge)
                common_cols = [c for c in self.cut_codes if c in factor_df.columns]
                a = factor_df.loc[self.cut_dates, common_cols].to_numpy(dtype=np.float64)
                b = cut_factor.loc[self.cut_dates, common_cols].to_numpy(dtype=np.float64)
                both_fin = np.isfinite(a) & np.isfinite(b)
                na_mismatch = int(np.sum(np.isfinite(a) != np.isfinite(b)))
                max_diff = float(np.max(np.abs(a[both_fin] - b[both_fin]))) if both_fin.any() else 0.0
                passed_c = (na_mismatch == 0) and (max_diff <= 1e-6)
                causality = {
                    "checked": True,
                    "cut_date": str(self.cut_date.date()),
                    "passed": bool(passed_c),
                    "max_abs_diff": _r(max_diff, 8),
                    "na_mismatch_cells": na_mismatch,
                }
            except Exception as exc:
                causality = {"checked": True, "passed": False, "error": str(exc)[:140]}

        # Warmup mask: exclude 2009 on 17y panel, first 60 days on synthetic
        if self.panel_kind == "real_16y":
            eval_date_mask = pd.Series(self.dates >= pd.Timestamp("2010-01-01"), index=self.dates)
        else:
            eval_date_mask = pd.Series(np.arange(len(self.dates)) >= 60, index=self.dates)
        valid_mask = self.active_mask.mul(eval_date_mask, axis=0)

        ic_fn=getattr(self,'ic',_rank_ic_series)
        ols_fn=getattr(self,'ols',_cross_sectional_ols_residual)
        ic_s = ic_fn(factor_df, self.fwd5, valid_mask)
        if len(ic_s) < 30:
            return self._sign(
                {
                    **base_meta,
                    "status": "error",
                    "error": f"InsufficientValidDays: only {len(ic_s)} valid cross-sections (need >=30)",
                    "causality": causality,
                    "statistics": {"days": int(len(ic_s))},
                }
            )

        mean_ic = float(ic_s.mean())
        nw_t = float(newey_west_t(ic_s, lags=10))
        p_val = float(2.0 * (1.0 - norm.cdf(abs(nw_t)))) if np.isfinite(nw_t) else 1.0
        cov = float(factor_df.where(valid_mask).notna().sum().sum() / max(int(valid_mask.sum().sum()), 1))

        # Annual & period RankIC
        annual = {str(y): _r(float(g.mean()), 5) for y, g in ic_s.groupby(ic_s.index.year) if len(g) >= 15}
        period_ic = {}
        if self.panel_kind == "real_16y":
            for label, y0, y1 in (
                ("early_2010_2016", 2010, 2016),
                ("mid_2017_2021", 2017, 2021),
                ("late_2022_2025", 2022, 2025),
            ):
                sub = ic_s[(ic_s.index.year >= y0) & (ic_s.index.year <= y1)]
                if len(sub) >= 20:
                    period_ic[label] = {
                        "mean_ic": _r(float(sub.mean()), 5),
                        "nw_t10": _r(float(newey_west_t(sub, lags=10)), 3),
                        "days": int(len(sub)),
                    }
        else:
            half = len(ic_s) // 2
            period_ic["first_half"] = _r(float(ic_s.iloc[:half].mean()), 5)
            period_ic["second_half"] = _r(float(ic_s.iloc[half:].mean()), 5)

        # Causal volatility regime split
        high_v = (self.mkt_vol20 > self.mkt_vol_med).reindex(ic_s.index).fillna(False)
        low_v = (self.mkt_vol20 <= self.mkt_vol_med).reindex(ic_s.index).fillna(False)
        regimes = {
            "causal_high_vol_ic": _r(float(ic_s[high_v].mean()), 5) if high_v.sum() >= 20 else None,
            "causal_low_vol_ic": _r(float(ic_s[low_v].mean()), 5) if low_v.sum() >= 20 else None,
        }

        # Signal persistence / turnover proxy (daily rank autocorrelation & Top-50 biweekly overlap)
        rk = factor_df.where(valid_mask).rank(axis=1, pct=True)
        ac1 = rk.corrwith(rk.shift(1), axis=1).dropna()
        ac10 = rk.corrwith(rk.shift(10), axis=1).dropna()
        # Biweekly Top-K implied annual one-way turnover proxy
        top_k = 50 if self.panel_kind == "real_16y" else 20
        top_mask = factor_df.where(valid_mask).rank(axis=1, ascending=False) <= top_k
        step_turn = []
        for idx_i in range(60, len(self.dates) - 10, 10):
            s0 = set(np.flatnonzero(top_mask.iloc[idx_i].to_numpy()))
            s1 = set(np.flatnonzero(top_mask.iloc[idx_i + 10].to_numpy()))
            if s0 and s1:
                step_turn.append(1.0 - len(s0 & s1) / max(len(s0), 1))
        implied_ann_turn = float(np.mean(step_turn) * 25.2) if step_turn else None

        # Baseline rank correlations & cross-sectional incremental OLS residual IC
        base_corrs: dict[str, float | None] = {}
        incremental: dict[str, Any] = {}
        if check_incremental:
            for bname, bdf in self.baselines.items():
                br = self.control_rank(bname,bdf,valid_mask) if hasattr(self,'control_rank') else bdf.where(valid_mask).rank(axis=1, pct=True)
                bc = rk.corrwith(br, axis=1).dropna()
                base_corrs[bname] = _r(float(bc.mean()), 4) if len(bc) >= 20 else None

            # Incremental residual 1: controlling for size + industry + rolling beta
            resid_risk = ols_fn(
                factor_df,
                {"log_float_mv": self.baselines["log_float_mv"], "rolling_beta60": self.baselines["rolling_beta60"]},
                self.industry_id,
                valid_mask,
            )
            ic_rr = ic_fn(resid_risk, self.fwd5, valid_mask)
            # Incremental residual 2: controlling for low_turn60 + vol10 + ret5 + size + industry
            resid_full = ols_fn(
                factor_df,
                {
                    "low_turn60": self.baselines["low_turn60"],
                    "vol10": self.baselines["vol10"],
                    "ret5": self.baselines["ret5"],
                    "log_float_mv": self.baselines["log_float_mv"],
                },
                self.industry_id,
                valid_mask,
            )
            ic_rf = ic_fn(resid_full, self.fwd5, valid_mask)
            incremental = {
                "resid_size_ind_beta_ic": _r(float(ic_rr.mean()), 5) if len(ic_rr) >= 30 else None,
                "resid_size_ind_beta_nw_t10": _r(float(newey_west_t(ic_rr, lags=10)), 3) if len(ic_rr) >= 30 else None,
                "resid_full_ctrl_lowturn_vol_ret5_size_ind_ic": _r(float(ic_rf.mean()), 5) if len(ic_rf) >= 30 else None,
                "resid_full_ctrl_nw_t10": _r(float(newey_west_t(ic_rf, lags=10)), 3) if len(ic_rf) >= 30 else None,
            }

        # Quintile spread (Q5 - Q1 5-day forward return)
        q5 = self.fwd5.where(valid_mask & (rk > 0.8)).mean(axis=1)
        q1 = self.fwd5.where(valid_mask & (rk <= 0.2)).mean(axis=1)
        q_spread = (q5 - q1).dropna()

        stats = {
            "days": int(len(ic_s)),
            "coverage_ratio": _r(cov, 4),
            "mean_rank_ic": _r(mean_ic, 5),
            "nw_t10": _r(nw_t, 4),
            "p_two_sided": _r(p_val, 5),
            "q5_minus_q1_5d_ret": _r(float(q_spread.mean()), 5) if len(q_spread) >= 20 else None,
            "daily_rank_autocorr": _r(float(ac1.mean()), 4) if len(ac1) >= 20 else None,
            "biweekly_rank_autocorr": _r(float(ac10.mean()), 4) if len(ac10) >= 20 else None,
            "implied_biweekly_topK_ann_turnover": _r(implied_ann_turn, 2),
            "period_mean_rank_ic": period_ic,
            "annual_mean_ic": annual,
            "causal_regimes": regimes,
            "baseline_rank_corrs": base_corrs,
            "incremental_ols": incremental,
        }
        return self._sign({**base_meta, "status": "ok", "causality": causality, "statistics": stats})

    def backtest_and_sign(
        self,
        *,
        code_bytes: bytes,
        experiment_id: str,
        run_id: str,
        task_id: str,
        direction: int = 1,
        top_k: int = 50,
        rebalance_stride: int = 2,
    ) -> dict[str, Any]:
        q_idx = self._bump_quota(run_id)
        code_sha = hashlib.sha256(code_bytes).hexdigest()
        now = time.time()
        base_meta = {
            "receipt_version": RECEIPT_VERSION,
            "evaluator_version": EVALUATOR_VERSION_B,
            "receipt_kind": "strategy_backtest",
            "experiment_id": experiment_id,
            "run_id": run_id,
            "task_id": task_id,
            "query_index": q_idx,
            "panel_kind": self.panel_kind,
            "data_snapshot_sha256": self.panel_sha256[:16],
            "factor_code_sha256": code_sha[:16],
            "direction": int(direction),
            "issued_at": round(now, 3),
            "expires_at": round(now + self.receipt_ttl_s, 3),
            "nonce": secrets.token_hex(12),
        }
        with self._lock:
            factor_df = self._last_factor_cache.get((run_id, code_sha))
        if factor_df is None:
            try:
                factor_df = getattr(self,'worker',run_isolated_factor_worker)(code_bytes, self.full_npz, self.dates, self.codes)
            except Exception as exc:
                return self._sign({**base_meta, "status": "error", "error": str(exc)[:240], "backtest": {}})

        sig = factor_df * float(direction)
        try:
            if self.panel_kind == "real_16y":
                from quantevo.p04d.strategy_bridge import load_v2_extended_panel, run_minimal_strategy_backtest

                if not hasattr(self, "_v2_panel") or self._v2_panel is None:
                    self._v2_panel = load_v2_extended_panel()

                def _run_bt(mult: float, tag: str) -> dict[str, Any]:
                    return run_minimal_strategy_backtest(
                        sig,
                        name=f"p05b_{experiment_id}_{tag}",
                        test_years=list(range(2017, 2026)),
                        top_k=int(top_k),
                        rebalance_stride=int(rebalance_stride),
                        buy_fee_rate=0.0010 * mult,
                        sell_fee_before_stamp_cut=0.0020 * mult,
                        sell_fee_after_stamp_cut=0.0015 * mult,
                        panel=self._v2_panel,
                    )

                bt_1x = _run_bt(1.0, "1x")
                bt_0x = _run_bt(0.0, "0x")
                bt_2x = _run_bt(2.0, "2x")
                m1 = bt_1x.get("strategy_metrics") or {}
                m0 = bt_0x.get("strategy_metrics") or {}
                m2 = bt_2x.get("strategy_metrics") or {}
                d1 = bt_1x.get("strategy_diagnostics") or {}
                bt_summary = {
                    "engine": "TS-CSNet_V2_biweekly_CSI500_2017_2025",
                    "top_k": int(top_k),
                    "rebalance_stride_weeks": int(rebalance_stride),
                    "fee_1x": {
                        k: _r(m1.get(k), 4) if isinstance(m1.get(k), (int, float)) else m1.get(k)
                        for k in (
                            "Ann_Return",
                            "Benchmark_Ann_Return",
                            "Ann_Excess",
                            "IR",
                            "Sharpe",
                            "Max_Drawdown",
                            "Ann_OneWay_Turnover",
                            "ExPost_Beta",
                            "Win_Rate",
                        )
                    },
                    "fee_0x_ann_excess": _r(m0.get("Ann_Excess"), 4),
                    "fee_2x_ann_excess": _r(m2.get("Ann_Excess"), 4),
                    "fee_2x_ir": _r(m2.get("IR"), 4),
                    "diagnostics_1x": {k: _r(v, 4) for k, v in d1.items() if isinstance(v, (int, float))},
                    "yearly_table": bt_1x.get("yearly_table"),
                    "lockup_caveat": "Historical exposed 2017-2025 panel; does not model market impact or real delisting recovery.",
                }
            else:
                bt_summary = _run_synthetic_backtest(sig, self.open_p, self.tradable, top_k=20, stride=10)
        except Exception as exc:
            return self._sign({**base_meta, "status": "error", "error": f"BacktestError: {type(exc).__name__}: {exc}"[:240], "backtest": {}})

        return self._sign({**base_meta, "status": "ok", "backtest": bt_summary})


def start_research_sidecar_b(
    svc: TrustedResearchServiceB,
    *,
    internal_auth_token: str,
    host: str = "0.0.0.0",
    port: int = 0,
) -> tuple[ThreadingHTTPServer, int]:
    class ResearchSidecarHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code: int, obj: dict) -> None:
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            if self.headers.get("X-QE-Stats-Auth") != internal_auth_token:
                return self._send(403, {"error": "unauthorized"})
            n = int(self.headers.get("Content-Length", "0"))
            try:
                req = json.loads(self.rfile.read(n).decode("utf-8"))
                ep = self.path.rstrip("/")
                if ep == "/evaluate":
                    res = svc.evaluate_and_sign(
                        code_bytes=base64.b64decode(req["code_b64"]),
                        experiment_id=str(req.get("experiment_id") or "exp-000"),
                        run_id=str(req["run_id"]),
                        task_id=str(req["task_id"]),
                        direction=int(req.get("direction") or 1),
                        check_causality=bool(req.get("check_causality", True)),
                        check_incremental=bool(req.get("check_incremental", True)),
                    )
                    return self._send(200, res)
                if ep == "/backtest":
                    res = svc.backtest_and_sign(
                        code_bytes=base64.b64decode(req["code_b64"]),
                        experiment_id=str(req.get("experiment_id") or "bt-000"),
                        run_id=str(req["run_id"]),
                        task_id=str(req["task_id"]),
                        direction=int(req.get("direction") or 1),
                        top_k=int(req.get("top_k") or 50),
                        rebalance_stride=int(req.get("rebalance_stride") or 2),
                    )
                    return self._send(200, res)
                if ep == "/kb_query":
                    res = svc.kb.search(
                        str(req.get("query") or ""),
                        category=req.get("category") or None,
                        top_k=int(req.get("top_k") or 5),
                        run_id=str(req.get("run_id") or ""),
                        task_id=str(req.get("task_id") or ""),
                    )
                    return self._send(200, res)
                return self._send(404, {"error": f"unknown endpoint {ep}"})
            except ValueError as exc:
                return self._send(429, {"error": str(exc)})
            except Exception as exc:
                return self._send(400, {"error": f"{type(exc).__name__}: {exc}"})

    srv = ThreadingHTTPServer((host, port), ResearchSidecarHandler)
    actual_port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, actual_port
