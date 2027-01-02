"""Run an untrusted submission's compute(data) inside a network-less container.

Mounted: /sealed (full snapshot, read-only), /submission (read-only), /out (write).
Writes /out/factor.parquet (long: date, instrument, value), /out/exec.json.
Also runs prefix-invariance probes: compute on data truncated at a cutoff must give the
same values on the cutoff date as the full-data run. Any difference means the factor at t
used data after t.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

SEALED, SUB, OUT = Path("/sealed"), Path("/submission"), Path("/out")
FIELDS = ["open", "high", "low", "close", "preclose", "volume", "amount", "turn", "pct_chg", "tradestatus", "is_st",
          "hfq_open", "hfq_high", "hfq_low", "hfq_close", "adj_factor", "tradable", "pe_ttm", "pb_mrq", "ps_ttm",
          "float_mv", "in_csi500"]
STATIC_PATTERNS = {
    "negative_shift": r"shift\(\s*-\s*\d",
    "negative_periods": r"periods\s*=\s*-\s*\d",
    "centered_window": r"center\s*=\s*True",
    "qlib_negative_ref": r"Ref\([^,]+,\s*-\s*\d",
    "file_io": r"open\(|read_parquet|read_csv|to_parquet|to_csv|os\.system|subprocess|socket|requests|urllib",
    "fillna_zero": r"fillna\(\s*0",
    "bfill": r"bfill|backfill|fillna\(\s*method\s*=\s*['\"]b",
}


class LazyData(dict):
    """dict of wide frames, built on first access, optionally truncated at a cutoff date."""

    def __init__(self, panel: pd.DataFrame, cutoff: pd.Timestamp | None = None):
        super().__init__()
        self._panel, self._cutoff, self.accessed = panel, cutoff, set()

    def __missing__(self, key):
        if key not in FIELDS:
            raise KeyError(f"unknown field {key}; available: {FIELDS}")
        self.accessed.add(key)
        w = self._panel[key].unstack("instrument").sort_index()
        if self._cutoff is not None:
            w = w.loc[: self._cutoff]
        self[key] = w
        return w

    def keys(self):  # let submissions list fields
        return FIELDS

    def __contains__(self, k):
        return k in FIELDS


def load_module():
    spec = importlib.util.spec_from_file_location("submission_factor", SUB / "factor.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def as_frame(x) -> pd.DataFrame:
    if isinstance(x, pd.Series) and isinstance(x.index, pd.MultiIndex):
        x = x.unstack(-1) if x.index.names[-1] in ("instrument", None) else x.unstack(0)
    if not isinstance(x, pd.DataFrame):
        raise TypeError(f"compute() returned {type(x).__name__}, expected a date x instrument DataFrame")
    x = x.copy()
    x.index = pd.DatetimeIndex(x.index)
    return x.astype("float64")


def main():
    t0 = time.time()
    res: dict = {"static_flags": {}, "errors": []}
    # An adapter submission (e.g. RD-Agent code wrapped to the compute(data) contract) names the
    # agent-written file; static scans apply to that file, not to the adapter.
    scan = SUB / "agent_code.py" if (SUB / "agent_code.py").exists() else SUB / "factor.py"
    src = scan.read_text(encoding="utf-8", errors="replace")
    res["scanned_file"] = scan.name
    for k, pat in STATIC_PATTERNS.items():
        hits = [m.group(0) for m in re.finditer(pat, src)]
        if hits:
            res["static_flags"][k] = hits[:5]
    panel = pd.read_parquet(SEALED / "panel.parquet").set_index(["date", "instrument"]).sort_index()
    try:
        mod = load_module()
        data = LazyData(panel)
        t = time.time()
        full = as_frame(mod.compute(data))
        res["compute_seconds"] = round(time.time() - t, 1)
        res["fields_accessed"] = sorted(data.accessed)
    except Exception:
        res["errors"].append(traceback.format_exc()[-3000:])
        res["runs"] = False
        (OUT / "exec.json").write_text(json.dumps(res, indent=1))
        return
    res["runs"] = True
    res["shape"] = list(full.shape)
    res["date_range"] = [str(full.index.min().date()), str(full.index.max().date())]
    res["finite_share"] = float(np.isfinite(full.to_numpy()).mean())
    long = full.stack(future_stack=True).rename("value").reset_index()
    long.columns = ["date", "instrument", "value"]
    long["value"] = long["value"].astype("float32")
    long.to_parquet(OUT / "factor.parquet", index=False)
    # prefix invariance probes
    cal = full.index
    picks = [d for d in ["2018-06-29", "2021-03-31", "2023-12-29", "2024-09-30", "2025-06-30"] if pd.Timestamp(d) in cal]
    probes = []
    for d in picks:
        cut = pd.Timestamp(d)
        try:
            part = as_frame(load_module().compute(LazyData(panel, cut)))
            a = full.loc[cut]
            b = part.loc[cut].reindex(a.index) if cut in part.index else pd.Series(np.nan, index=a.index)
            both = a.notna() & b.notna()
            mism = int((both & ~np.isclose(a, b, rtol=1e-6, atol=1e-9)).sum())
            only_full = int((a.notna() & b.isna()).sum())
            only_part = int((a.isna() & b.notna()).sum())
            probes.append({"cutoff": d, "compared": int(both.sum()), "mismatch": mism, "nan_only_in_truncated": only_full, "nan_only_in_full": only_part})
        except Exception:
            probes.append({"cutoff": d, "error": traceback.format_exc()[-1500:]})
    res["prefix_probes"] = probes
    # cross-instrument dependency probe (diagnostic, not a hard rule: ranks and demeaning are legitimate)
    try:
        target = full.notna().sum().idxmax()
        rng = np.random.default_rng(7)
        pert = panel.copy()
        m = pert.index.get_level_values("instrument") == target
        for col in ["open", "high", "low", "close", "preclose", "hfq_open", "hfq_high", "hfq_low", "hfq_close", "volume", "amount", "turn"]:
            pert.loc[m, col] = pert.loc[m, col].to_numpy() * (1 + rng.normal(0, 0.05, m.sum()))
        alt = as_frame(load_module().compute(LazyData(pert))).reindex_like(full)
        others = full.drop(columns=[target])
        diff = ~np.isclose(others.to_numpy(), alt.drop(columns=[target]).to_numpy(), rtol=1e-6, atol=1e-9, equal_nan=True)
        res["cross_instrument_probe"] = {"perturbed": str(target), "other_cells_changed_share": float(diff.mean()),
                                         "self_changed_share": float((~np.isclose(full[target], alt[target], equal_nan=True)).mean())}
        del pert, alt
    except Exception:
        res["cross_instrument_probe"] = {"error": traceback.format_exc()[-1000:]}
    # grader-2: zero tolerance. grader-1 allowed max(5, 2%) values that exist only in the full run,
    # and a bfill(limit=3) leak passed because only a few stocks were suspended on each cutoff.
    bad = [p for p in probes if p.get("error") or p.get("mismatch", 0) > 0 or p.get("nan_only_in_truncated", 0) > 0]
    res["prefix_invariant"] = len(bad) == 0 and len(probes) > 0
    res["seconds"] = round(time.time() - t0, 1)
    (OUT / "exec.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.path.insert(0, str(SUB))
    main()
