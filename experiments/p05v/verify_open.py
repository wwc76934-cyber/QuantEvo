"""Post-run audit of open case ICs with no DSL, engine receipts as inputs or new research selections."""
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
        if hashlib.file_digest(f, "sha256").hexdigest() != json.loads((OUT / "open_plan.json").read_bytes())["plan"]["data"]:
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
    pairs = [
        tuple(-x.rolling(5).sum() * 22 / (5 * x.rolling(22).sum()) for x in (a, v)),
        ((intra - gap).rolling(12).mean(), intra.rolling(12).mean()),
        (-t.rolling(15).std() / t.rolling(15).mean(), -((h - l) / o).rolling(15).std()),
    ]
    published = json.loads((OUT / "open_results.json").read_bytes())["rows"]
    check = []
    for case, (main, control) in enumerate(pairs, 1):
        ref = next(r for r in published if r["case"] == case and r["split"] == "sealed_holdout")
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
        check.append(dict(case=case, days=[len(s) for s in series], mean_ic=values,
                          matches=values == [ref["main"]["mean_ic"], ref["challenge_ic"]]))
    print(check)
    (OUT / "ic_check.json").write_bytes((json.dumps(check, indent=2) + "\n").encode())
    if not all(r["matches"] for r in check):
        raise RuntimeError("rank IC mismatch")


if __name__ == "__main__":
    verify()
