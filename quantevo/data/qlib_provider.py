"""Derive a Qlib file provider from a snapshot part (visible or sealed).

Qlib cn_data convention: $open/$high/$low/$close/$vwap are adjusted prices, $volume is
raw volume divided by $factor, and $factor is the adjustment factor. Here the adjusted
prices are the source hfq prices, so $close = hfq_close and $factor = hfq_close / close.
Rows where the stock did not trade keep NaN prices, never zero.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from quantevo import ROOT


def build_provider(part_root: Path, out: Path | None = None) -> Path:
    out = out or part_root / "qlib"
    panel = pd.read_parquet(part_root / "panel.parquet")
    uni = pd.read_parquet(part_root / "universe.parquet")
    idx = pd.read_parquet(part_root / "index.parquet")
    man = json.loads((part_root / "manifest.json").read_text())
    end = pd.Timestamp(man["end"])
    dates = pd.DatetimeIndex(sorted(set(panel.date) | set(idx.date)))
    dates = dates[dates <= end]
    for d in ("calendars", "instruments", "features"):
        (out / d).mkdir(parents=True, exist_ok=True)
    (out / "calendars" / "day.txt").write_text("".join(f"{d:%Y-%m-%d}\n" for d in dates), encoding="ascii")
    pos = pd.Series(np.arange(len(dates)), index=dates)

    ok = panel.tradable == 1
    f = panel.adj_factor.where(ok)
    feats = pd.DataFrame({
        "instrument": panel.instrument, "date": panel.date,
        "open": panel.hfq_open.where(ok), "high": panel.hfq_high.where(ok),
        "low": panel.hfq_low.where(ok), "close": panel.hfq_close.where(ok),
        "volume": (panel.volume / f).where(ok), "factor": f,
        "amount": panel.amount.where(ok),
        "vwap": (panel.amount / panel.volume * f).where(ok & (panel.volume > 0)),
        "change": (panel.pct_chg / 100.0).where(ok),
    })
    spans_all = []
    for inst, g in feats.groupby("instrument", sort=True):
        g = g.set_index("date").sort_index()
        g = g[g.index <= end]
        if g.empty:
            continue
        p0, p1 = int(pos[g.index[0]]), int(pos[g.index[-1]])
        full = g.reindex(dates[p0:p1 + 1])
        folder = out / "features" / inst.lower()
        folder.mkdir(exist_ok=True)
        for col in ["open", "high", "low", "close", "volume", "factor", "amount", "vwap", "change"]:
            np.r_[p0, full[col].to_numpy(dtype="float64")].astype("<f4").tofile(folder / f"{col}.day.bin")
        spans_all.append((inst, dates[p0], dates[p1]))
    # benchmark
    b = idx.set_index("date").reindex(dates)
    p0 = int(np.argmax(b.csi500_close.notna().to_numpy()))
    folder = out / "features" / "sh000905"
    folder.mkdir(exist_ok=True)
    for col, src in [("open", "csi500_open"), ("high", "csi500_high"), ("low", "csi500_low"), ("close", "csi500_close")]:
        np.r_[p0, b[src].iloc[p0:].to_numpy(dtype="float64")].astype("<f4").tofile(folder / f"{col}.day.bin")
    np.r_[p0, np.ones(len(dates) - p0)].astype("<f4").tofile(folder / "factor.day.bin")
    np.r_[p0, b.csi500_close.iloc[p0:].pct_change().to_numpy()].astype("<f4").tofile(folder / "change.day.bin")
    (out / "instruments" / "all.txt").write_text(
        "".join(f"{i}\t{a:%Y-%m-%d}\t{z:%Y-%m-%d}\n" for i, a, z in spans_all), encoding="ascii")
    uni = uni[uni.start <= end]
    (out / "instruments" / "csi500.txt").write_text(
        "".join(f"{r.instrument}\t{r.start:%Y-%m-%d}\t{min(r.end, end):%Y-%m-%d}\n" for r in uni.itertuples()), encoding="ascii")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["visible", "sealed"])
    a = ap.parse_args()
    cfg = json.loads((ROOT / "configs/p02_data.json").read_text())
    root = ROOT / (cfg["visible_root"] if a.part == "visible" else cfg["sealed_root"])
    print(build_provider(root))
