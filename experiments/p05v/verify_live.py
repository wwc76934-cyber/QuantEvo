"""Post-run audit of live case ICs with no DSL, engine receipts as inputs or new research selections."""
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from quantevo.p05q.holdout import find_wide_cache_npz, MIN_CS
from quantevo.p05v import OUT, ROOT


def verify():
    path = find_wide_cache_npz(ROOT)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != json.loads((OUT / "registration.json").read_bytes())["plan"]["panel"]:
            raise RuntimeError("data drift")
    with np.load(path, allow_pickle=False) as z:
        dates = pd.to_datetime(z["dates"])
        window = (dates >= "2022-10-01") & (dates <= "2025-12-31")
        o, h, l, c, t, v, a, ind, member, trade = [
            pd.DataFrame(z[k][window].astype(float), index=dates[window]) for k in (
                "hfq_open", "hfq_high", "hfq_low", "hfq_close", "turn", "volume", "amount",
                "industry_id", "in_csi500", "tradable")]
    y = o.shift(-6) / o.shift(-1) - 1
    intra = (c - o) / o
    gap = (o - c.shift(1)) / c.shift(1)
    low, high = l.rolling(37).min(), h.rolling(37).max()
    pairs = {
        "worst": (gap.rolling(18).min(), intra.rolling(18).min()),
        "channel": ((c - low) / (high - low), ((c - l) / (h - l)).rolling(37).mean()),
        "expansion": tuple(x.rolling(5).sum() * 28 / (5 * x.rolling(28).sum()) for x in (t, a)),
        "dispersion": (-intra.rolling(13).std(), -gap.rolling(13).std()),
        "participation": (t.diff().rolling(17).mean(), t.rolling(17).mean()),
    }
    published = json.loads((OUT / "live_results.json").read_bytes())["rows"]
    check = []
    for case, (main, control) in pairs.items():
        sample = (member == 1) & (trade == 1) & np.isfinite(ind) & np.isfinite(main) & np.isfinite(control)
        series = [[], []]
        for dt in main.loc["2023-01-09":"2025-12-23"].index:
            valid = sample.loc[dt]
            if valid.sum() < 40:
                continue
            for out, x in zip(series, (main, control)):
                row = x.loc[dt, valid]
                residual = row - row.groupby(ind.loc[dt, valid]).transform("mean")
                label = y.loc[dt, valid]
                ok = np.isfinite(label)
                if ok.sum() >= MIN_CS:
                    out.append(spearmanr(residual[ok], label[ok]).statistic)
        values = [round(float(np.nanmean(s)), 5) for s in series]
        for row in published:
            if row["task"] == case and "held_out" in row:
                ref = row["held_out"]
                check.append(dict(case=case, arm=row["arm"], days=[len(s) for s in series], mean_ic=values,
                                  matches=values == [ref["stats"]["mean_ic"], ref["control_ic"]]))
    if len(check) != 6 or len(check) != sum("held_out" in r for r in published):
        raise RuntimeError("incomplete audit")
    print(check)
    (OUT / "live_ic_check.json").write_bytes((json.dumps(check, indent=2) + "\n").encode())
    if not all(r["matches"] for r in check):
        raise RuntimeError("rank IC mismatch")


if __name__ == "__main__":
    verify()
