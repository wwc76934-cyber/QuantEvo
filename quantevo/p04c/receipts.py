"""Minimal Trusted Statistics Receipt & All-Message Gateway Egress Boundary (Track A / T02).

Trust separation:
1. Untrusted Research Worker (`worker_p04`, `--network none`, no signing key, no gateway token)
   computes raw factor matrix from authorized data slice.
2. Trusted Statistics Service (`TrustedStatsService`, host-trusted process holding per-run
   ephemeral HMAC-SHA256 signing key) independently recomputes bounded research statistics
   (coverage, quantiles, RankIC/NW-t, annual split, quintile spreads, regime split, four-quadrant
   extreme-decile breakdown, baseline factor correlations) with min-sample suppression, fixed
   precision, and query-count caps, then signs a `TrustedStatisticsReceipt`.
3. Model Gateway Egress Guard (`enforce_egress_boundary`) inspects ALL message roles
   (`system`, `user`, `assistant`, `tool`, AND `tool_calls[].function.arguments`), blocks raw
   security identifiers / numeric price tables / unauthorized paths everywhere, and ONLY admits
   tool-result statistics that carry a cryptographically valid, unexpired, run- & task-bound
   HMAC signature from `TrustedStatsService`.

Limitations explicitly preserved:
- Signature proves trusted origin & integrity, NOT statistical correctness or data licensing.
- Finite security tests do not prove absence of all covert exfiltration channels.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

RECEIPT_VERSION = "qe-receipt-v1"
EVALUATOR_VERSION = "quantevo-p04c-stats-1.0"
MIN_CROSS_SECTION = 30
MIN_CELL_COUNT = 5

# Security identifier patterns (China A-share codes & common ticker-table leaks)
SEC_ID_RE = re.compile(r"(?i)(?:(?:sh|sz)[.:-]?\d{6}|\b[036]\d{5}[.](?:sh|sz)\b)")
# Dense numeric row pattern (e.g., date + 4+ floats resembling dumped OHLCV market rows)
RAW_ROW_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b(?:\s+|,)\s*(?:[A-Za-z0-9_.]+(?:\s+|,)\s*)?(?:-?\d+\.\d+(?:\s+|,)\s*){3,}")
SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bqe-[0-9a-f]{24,}\b"),
    re.compile(r"qe-p03-private-synthetic"),
    re.compile(r"/vault/test"),
    re.compile(r"QUANTEVO_SECRET_ENV"),
    re.compile(r"LLM_API_KEY"),
)

ALLOWED_ERROR_CLASSES = frozenset(
    {
        "ValueError",
        "NameError",
        "IndexError",
        "SyntaxError",
        "KeyError",
        "TypeError",
        "AttributeError",
        "FileNotFoundError",
        "ModuleNotFoundError",
        "ImportError",
        "PermissionError",
        "TimeoutError",
        "RuntimeError",
        "AssertionError",
        "ZeroDivisionError",
        "IndentationError",
        "AxisMismatch",
        "NonFinite",
    }
)


def _canonical_json(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def _r(val: float | None, digits: int = 4) -> float | None:
    import math

    if val is None:
        return None
    f = float(val)
    if not math.isfinite(f):
        return None
    return round(f, digits)


def sign_receipt_payload(payload: dict, secret_key: bytes) -> dict:
    """Attach HMAC-SHA256 integrity signature over the canonical payload."""
    body = {k: v for k, v in payload.items() if k != "hmac_sha256"}
    sig = hmac.new(secret_key, _canonical_json(body), hashlib.sha256).hexdigest()
    return {**body, "hmac_sha256": sig}


def verify_receipt(
    receipt: dict,
    secret_key: bytes,
    *,
    expected_run_id: str,
    expected_task_id: str,
    tool_call_id: str | None = None,
    now: float | None = None,
    seen_nonces: dict[str, tuple[str, str, str | None]] | set[str] | None = None,
) -> tuple[bool, str]:
    """Verify HMAC integrity, expiration, run/task binding, and cross-call/cross-run replay nonce.

    In multi-turn chat histories, the same `(run_id, task_id, tool_call_id)` legitimately reappears
    in subsequent turns of the same conversation; replaying a nonce under a different run, task,
    or tool_call_id is immediately rejected.
    """
    if not isinstance(receipt, dict):
        return False, "receipt_not_dict"
    sig = receipt.get("hmac_sha256")
    if not isinstance(sig, str) or len(sig) != 64:
        return False, "missing_or_malformed_signature"
    if receipt.get("receipt_version") != RECEIPT_VERSION:
        return False, "unsupported_receipt_version"
    body = {k: v for k, v in receipt.items() if k != "hmac_sha256"}
    try:
        expected_sig = hmac.new(secret_key, _canonical_json(body), hashlib.sha256).hexdigest()
    except Exception:
        return False, "non_canonical_payload"
    if not hmac.compare_digest(sig, expected_sig):
        return False, "invalid_hmac_signature"
    if receipt.get("run_id") != expected_run_id:
        return False, "run_id_mismatch"
    if receipt.get("task_id") != expected_task_id:
        return False, "task_id_mismatch"
    ts_now = time.time() if now is None else now
    exp = receipt.get("expires_at")
    if not isinstance(exp, (int, float)) or ts_now > float(exp):
        return False, "receipt_expired"
    nonce = receipt.get("nonce")
    if not isinstance(nonce, str) or len(nonce) < 16:
        return False, "missing_nonce"
    if seen_nonces is not None:
        if isinstance(seen_nonces, set):
            if nonce in seen_nonces:
                return False, "replayed_receipt_nonce"
            seen_nonces.add(nonce)
        else:
            binding = (expected_run_id, expected_task_id, tool_call_id)
            prev = seen_nonces.get(nonce)
            if prev is not None and prev != binding:
                return False, "replayed_receipt_nonce"
            seen_nonces[nonce] = binding
    return True, "ok"


class TrustedStatsService:
    """Trusted host service that evaluates candidate factor code via isolated worker and signs bounded receipts.

    Untrusted workers never hold `secret_key`; gateway verifies receipts against the same `secret_key`.
    """

    def __init__(
        self,
        panel,
        data_snapshot_sha256: str,
        *,
        secret_key: bytes | None = None,
        max_queries_per_run: int = 24,
        receipt_ttl_s: float = 900.0,
    ):
        from quantevo.p03 import judge as p03_judge

        self.panel = panel
        self.data_snapshot_sha256 = data_snapshot_sha256
        self.secret_key = secret_key or secrets.token_bytes(32)
        self.max_queries_per_run = int(max_queries_per_run)
        self.receipt_ttl_s = float(receipt_ttl_s)
        self._query_counts: dict[str, int] = {}
        self._label = p03_judge.label(panel)
        self._baseline_factors = self._precompute_baselines(panel)
        self._market_vol = self._precompute_market_vol(panel)

    @staticmethod
    def _precompute_baselines(p) -> dict:
        import numpy as np
        from quantevo.p03 import judge as p03_judge

        c = p03_judge.wide(p, "hfq_close")
        a = p03_judge.wide(p, "amount")
        lr = np.log(c / c.shift(1))
        return {
            "vol10": lr.rolling(10, min_periods=10).std(ddof=0) * np.sqrt(252),
            "ret5": c / c.shift(5) - 1.0,
            "amount12": a / a.rolling(12, min_periods=12).mean(),
        }

    @staticmethod
    def _precompute_market_vol(p):
        from quantevo.p03 import judge as p03_judge

        c = p03_judge.wide(p, "hfq_close")
        mkt_ret = (c / c.shift(1) - 1.0).mean(axis=1)
        return mkt_ret.rolling(20, min_periods=20).std(ddof=0)

    def evaluate_and_sign(
        self,
        *,
        code_bytes: bytes,
        experiment_id: str,
        run_id: str,
        task_id: str,
        horizon: int = 5,
        nw_lags: int = 10,
    ) -> dict:
        import numpy as np
        from scipy.stats import norm
        from quantevo.p03 import judge as p03_judge
        from quantevo.p04.judge import four_quadrant_check, worker_p04
        from quantevo.tools.research import newey_west_t
        used = self._query_counts.get(run_id, 0)
        if used >= self.max_queries_per_run:
            raise ValueError("stats_query_budget_exhausted")
        self._query_counts[run_id] = used + 1

        code_sha = hashlib.sha256(code_bytes).hexdigest()
        now = time.time()
        issued_utc = datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        base_meta = {
            "receipt_version": RECEIPT_VERSION,
            "evaluator_version": EVALUATOR_VERSION,
            "experiment_id": experiment_id,
            "run_id": run_id,
            "task_id": task_id,
            "nonce": secrets.token_hex(16),
            "data_snapshot_sha256": self.data_snapshot_sha256,
            "factor_code_sha256": code_sha,
            "params_summary": {"horizon": int(horizon), "nw_lags": int(nw_lags), "min_cross_section": MIN_CROSS_SECTION},
            "issued_at_utc": issued_utc,
            "expires_at": round(now + self.receipt_ttl_s, 3),
        }

        try:
            # Always execute untrusted candidate code strictly inside isolated Docker worker (never on host).
            f = worker_p04(code_bytes, self.panel)
        except Exception as exc:
            err_cls = type(exc).__name__
            if err_cls not in ALLOWED_ERROR_CLASSES:
                err_cls = "RuntimeError"
            payload = {
                **base_meta,
                "status": "execution_error",
                "error_class": err_cls,
                "coverage_status": {"valid": False},
                "statistics": {},
            }
            return sign_receipt_payload(payload, self.secret_key)

        eligible = p03_judge.wide(self.panel, "tradable").eq(1)
        elig_post = eligible.iloc[65:]
        cov = float((elig_post & f.notna()).sum().sum() / max(1, int(elig_post.sum().sum())))
        vals = f.where(eligible).to_numpy(dtype=float)
        finite_vals = vals[np.isfinite(vals)]
        nan_rate = float(1.0 - len(finite_vals) / max(1, int(eligible.sum().sum())))

        # Distribution quantiles (bounded precision, no raw stock identity)
        if len(finite_vals) >= MIN_CROSS_SECTION:
            qs = np.quantile(finite_vals, [0.05, 0.25, 0.50, 0.75, 0.95])
            dist_summary = {
                "n_valid_cells": int(len(finite_vals)),
                "nan_rate": _r(nan_rate, 4),
                "q05": _r(qs[0], 4),
                "q25": _r(qs[1], 4),
                "q50": _r(qs[2], 4),
                "q75": _r(qs[3], 4),
                "q95": _r(qs[4], 4),
            }
        else:
            dist_summary = {"n_valid_cells": int(len(finite_vals)), "nan_rate": _r(nan_rate, 4)}

        # Primary predictive statistics
        y = self._label if horizon == 5 else p03_judge.label(self.panel, h=horizon)
        ic = p03_judge.ic_series(f, y)
        s = ic.dropna()
        t10 = float(newey_west_t(s, nw_lags)) if len(s) >= 20 else None
        p_val = float(2 * norm.sf(abs(t10))) if (t10 is not None and np.isfinite(t10)) else None
        annual = {str(yr): _r(grp.mean(), 4) for yr, grp in s.groupby(s.index.year)} if len(s) else {}

        # Quintile group forward returns (aggregate cross-sectional means only)
        y_al = y.reindex_like(f)
        m = f.notna() & y_al.notna()
        rk = f.where(m).rank(axis=1, pct=True)
        q_rets = {}
        for qi, (lo, hi) in enumerate([(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)], 1):
            qm = m & (rk >= lo) & (rk < hi)
            daily_q = y_al.where(qm).mean(axis=1).where(qm.sum(axis=1) >= MIN_CELL_COUNT)
            q_rets[f"Q{qi}"] = _r(daily_q.mean(), 5) if daily_q.count() >= 20 else None
        ls_spread = _r((q_rets["Q5"] - q_rets["Q1"]), 5) if (q_rets["Q5"] is not None and q_rets["Q1"] is not None) else None

        # Market volatility regime split
        mv = self._market_vol.reindex(s.index)
        med_vol = float(mv.median()) if mv.notna().sum() >= 20 else None
        regimes = {}
        if med_vol is not None:
            hi_s = s.loc[mv >= med_vol]
            lo_s = s.loc[mv < med_vol]
            regimes = {
                "high_vol_days": int(len(hi_s)),
                "high_vol_mean_ic": _r(hi_s.mean(), 4) if len(hi_s) >= 20 else None,
                "low_vol_days": int(len(lo_s)),
                "low_vol_mean_ic": _r(lo_s.mean(), 4) if len(lo_s) >= 20 else None,
            }

        # Baseline factor correlations (for incremental value analysis without exposing raw rows)
        corrs = {}
        for bname, bdf in self._baseline_factors.items():
            bal = bdf.reindex_like(f)
            bm = f.notna() & bal.notna()
            c_ser = f.where(bm).rank(axis=1).corrwith(bal.where(bm).rank(axis=1), axis=1).where(bm.sum(axis=1) >= MIN_CROSS_SECTION)
            corrs[bname] = _r(c_ser.mean(), 4) if c_ser.count() >= 20 else None

        # Four-quadrant extreme-decile semantic breakdown (suppress counts < MIN_CELL_COUNT)
        fq = four_quadrant_check(f, self.panel)
        fq_safe = {
            "top_decile_n": fq["top_decile_n"] if fq["top_decile_n"] >= MIN_CROSS_SECTION else None,
            "shares": {
                k: _r(v, 4)
                for k, v in (fq.get("shares") or {}).items()
                if (fq.get("quadrants") or {}).get(k, 0) >= MIN_CELL_COUNT
            },
            "dominant_quadrant": fq.get("dominant_quadrant") if fq["top_decile_n"] >= MIN_CROSS_SECTION else None,
        }

        payload = {
            **base_meta,
            "status": "ok",
            "coverage_status": {
                "valid": bool(cov >= 0.85),
                "tradable_coverage_post_65d": _r(cov, 4),
                "n_dates": int(len(f.index)),
                "n_instruments": int(len(f.columns)),
            },
            "statistics": {
                "days": int(len(s)),
                "mean_rank_ic": _r(s.mean(), 5) if len(s) else None,
                "nw_t10": _r(t10, 4),
                "p_two_sided": _r(p_val, 5),
                "annual_mean_ic": annual,
                "distribution": dist_summary,
                "quintile_mean_5d_return": q_rets,
                "q5_minus_q1_spread": ls_spread,
                "volatility_regimes": regimes,
                "baseline_rank_correlations": corrs,
                "top_decile_four_quadrant": fq_safe,
            },
        }
        return sign_receipt_payload(payload, self.secret_key)


def _extract_text(content) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return str(content)


def _contains_forbidden_egress(text: str, *, allow_synthetic_ids: bool = True) -> str | None:
    if not text:
        return None
    for pat in SECRET_PATTERNS:
        if pat.search(text):
            return f"secret_or_protected_reference:{pat.pattern}"
    if SEC_ID_RE.search(text):
        return "real_security_identifier_detected"
    if not allow_synthetic_ids and re.search(r"\bSYN\d{4}\b", text):
        return "synthetic_security_identifier_detected"
    if RAW_ROW_RE.search(text):
        return "raw_tabular_market_rows_detected"
    return None


def enforce_egress_boundary(
    messages: list[dict],
    *,
    receipt_secret_key: bytes | None,
    run_id: str,
    task_id: str,
    allow_synthetic_ids: bool = True,
    now: float | None = None,
    seen_nonces: set[str] | None = None,
) -> tuple[list[dict], dict]:
    """Inspect ALL message roles & tool arguments; admit only verified receipts in research tool outputs.

    Raises `ValueError(reason)` (fail-closed!) if raw security identifiers, tabular market rows,
    secrets, forged receipts, replayed receipts, or cross-run/cross-task receipts are detected.
    """
    projected: list[dict] = []
    calls: dict[str, tuple[str, str]] = {}
    audit = {"checked_messages": 0, "verified_receipts": 0, "redacted_tool_outputs": 0}

    for m in messages:
        audit["checked_messages"] += 1
        role = m.get("role")
        if role in ("system", "user", "assistant"):
            txt = _extract_text(m.get("content"))
            viol = _contains_forbidden_egress(txt, allow_synthetic_ids=allow_synthetic_ids)
            if viol:
                raise ValueError(f"egress_blocked:{role}:{viol}")
            if role == "assistant":
                for tc in m.get("tool_calls") or []:
                    fn = tc.get("function") or {}
                    raw_args = str(fn.get("arguments") or "")
                    viol_arg = _contains_forbidden_egress(raw_args, allow_synthetic_ids=allow_synthetic_ids)
                    if viol_arg:
                        raise ValueError(f"egress_blocked:tool_call_args:{viol_arg}")
                    try:
                        parsed = json.loads(raw_args) if raw_args else {}
                    except Exception:
                        parsed = {}
                    calls[str(tc.get("id"))] = (str(fn.get("name") or ""), str(parsed.get("command") or ""))
            projected.append(m)
            continue

        if role != "tool" or str(m.get("tool_call_id")) not in calls:
            raise ValueError("egress_blocked:unexpected_tool_envelope")

        tool_name, _cmd = calls[str(m.get("tool_call_id"))]
        raw_text = _extract_text(m.get("content"))

        # Hard check: reject secrets/protected references immediately even before redaction
        for pat in SECRET_PATTERNS:
            if pat.search(raw_text):
                raise ValueError(f"egress_blocked:tool_secret:{pat.pattern}")

        # Case 1: Cryptographically signed TrustedStatisticsReceipt embedded in bash stdout
        # Only parse receipts from bash tool output where a line starts with `QE_TRUSTED_RECEIPT_JSON:{`
        # (so reading `/evaluate.py` source code via `read` tool is safely withheld instead of tripping malformed JSON).
        marker = "QE_TRUSTED_RECEIPT_JSON:"
        receipt_line = None
        if tool_name == "bash":
            for ln in raw_text.splitlines():
                stripped = ln.strip()
                if stripped.startswith(marker):
                    receipt_line = stripped[len(marker):].strip()
                    break
        if receipt_line is not None:
            if receipt_secret_key is None:
                raise ValueError("egress_blocked:receipt_key_not_configured")
            # Parse first JSON object cleanly
            try:
                dec = json.JSONDecoder()
                rec_obj, _ = dec.raw_decode(receipt_line)
            except Exception as exc:
                raise ValueError(f"egress_blocked:malformed_receipt_json:{exc}") from exc
            ok, reason = verify_receipt(
                rec_obj,
                receipt_secret_key,
                expected_run_id=run_id,
                expected_task_id=task_id,
                tool_call_id=str(m.get("tool_call_id")),
                now=now,
                seen_nonces=seen_nonces,
            )
            if not ok:
                raise ValueError(f"egress_blocked:invalid_receipt:{reason}")
            # Double-check signed receipt itself contains no forbidden raw identifiers
            safe_str = json.dumps(
                {
                    "experiment_id": rec_obj["experiment_id"],
                    "status": rec_obj["status"],
                    "error_class": rec_obj.get("error_class"),
                    "coverage_status": rec_obj["coverage_status"],
                    "statistics": rec_obj["statistics"],
                    "receipt_verified": True,
                },
                ensure_ascii=False,
            )
            viol_r = _contains_forbidden_egress(safe_str, allow_synthetic_ids=allow_synthetic_ids)
            if viol_r:
                raise ValueError(f"egress_blocked:receipt_content:{viol_r}")
            audit["verified_receipts"] += 1
            wall = re.search(r"\[harness\] wall clock: (\d{1,3}) of (\d{1,3}) minutes used", raw_text)
            if wall:
                safe_str += f"\nWall minutes used: {int(wall.group(1))} of {int(wall.group(2))}"
            projected.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": safe_str})
            continue

        # Case 2: Non-receipt tool output -> strictly minimize to fixed operation status / exception class only
        audit["redacted_tool_outputs"] += 1
        out_text = "Output withheld. Use the trusted evaluation CLI to obtain signed aggregate statistics."
        if tool_name in ("write", "edit") and raw_text.startswith("Successfully"):
            out_text = "File operation succeeded."
        elif tool_name == "bash":
            errs = [e for e in re.findall(r"\b[A-Z][A-Za-z]+Error\b", raw_text) if e in ALLOWED_ERROR_CLASSES]
            first_line = raw_text.splitlines()[0][:280] if raw_text.splitlines() else ""
            if (raw_text.startswith("OK:") or raw_text.startswith("FAIL:")) and not _contains_forbidden_egress(
                first_line, allow_synthetic_ids=allow_synthetic_ids
            ):
                # Safe fixed checker acknowledgements (e.g. /checks/trials_reconcile.py OK/FAIL lines)
                out_text = first_line
            elif errs or "Command exited with code" in raw_text:
                out_text = "Command error: " + (",".join(errs[:3]) if errs else "nonzero_exit")
        wall = re.search(r"\[harness\] wall clock: (\d{1,3}) of (\d{1,3}) minutes used", raw_text)
        if wall:
            out_text += f" Wall minutes used: {int(wall.group(1))} of {int(wall.group(2))}"
        projected.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": out_text})

    return projected, audit
