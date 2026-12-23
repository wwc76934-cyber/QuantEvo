import numpy as np
import pandas as pd


def reference(d):
    fields = ["hfq_close", "hfq_open"]
    lookback = 11
    min_names = 40

    dates = sorted(set().union(*[set(df.index) for df in d.values()]))
    dates = pd.DatetimeIndex(dates)

    def get_col(name):
        out = pd.DataFrame(index=dates, columns=d.keys(), dtype="float64")
        for k, df in d.items():
            if name in df.columns:
                s = pd.to_numeric(df[name], errors="coerce").astype("float64")
                out[k] = s.reindex(dates)
        return out

    hfq_open = get_col("hfq_open")
    hfq_close = get_col("hfq_close")
    tradable = get_col("tradable")
    in_csi500 = get_col("in_csi500")

    active = (in_csi500 == 1) & (tradable == 1)

    gap = hfq_open / hfq_close.shift(1) - 1.0

    def rolling_mean_10(x):
        arr = x.to_numpy(dtype="float64")
        n, m = arr.shape
        res = np.full((n, m), np.nan, dtype="float64")
        for i in range(10, n):
            win = arr[i - 9:i + 1, :]
            valid = np.all(np.isfinite(win), axis=0)
            s = np.zeros(m, dtype="float64")
            for j in range(10):
                s = s + win[j, :]
            mean = s / 10.0
            res[i, valid] = mean[valid]
        return pd.DataFrame(res, index=x.index, columns=x.columns)

    mean_gap = rolling_mean_10(gap)

    def rank_pct(df):
        arr = df.to_numpy(dtype="float64")
        n, m = arr.shape
        out = np.full((n, m), np.nan, dtype="float64")
        for i in range(n):
            row = arr[i, :]
            valid = np.isfinite(row)
            cnt = int(valid.sum())
            if cnt == 0:
                continue
            vals = row[valid]
            order = np.argsort(vals, kind="mergesort")
            ranks = np.empty(cnt, dtype="float64")
            sorted_vals = vals[order]
            k = 0
            while k < cnt:
                j = k
                while j + 1 < cnt and sorted_vals[j + 1] == sorted_vals[k]:
                    j += 1
                avg_rank = (k + j) / 2.0 + 1.0
                ranks[order[k:j + 1]] = avg_rank
                k = j + 1
            out[i, valid] = ranks / cnt
        return pd.DataFrame(out, index=df.index, columns=df.columns)

    main_raw = -mean_gap
    challenge_raw = -mean_gap.abs()

    main = rank_pct(main_raw)
    challenge = rank_pct(challenge_raw)

    hist_ok = pd.DataFrame(True, index=dates, columns=d.keys())
    for i in range(len(dates)):
        if i < lookback - 1:
            hist_ok.iloc[i, :] = False
        else:
            window = active.iloc[i - lookback + 1:i + 1, :]
            hist_ok.iloc[i, :] = window.all(axis=0).to_numpy()

    finite_main = np.isfinite(main.to_numpy(dtype="float64"))
    finite_challenge = np.isfinite(challenge.to_numpy(dtype="float64"))
    finite_gap = np.isfinite(gap.to_numpy(dtype="float64"))

    common = (
        active.to_numpy(dtype="float64") == 1
    ) & hist_ok.to_numpy(dtype=bool) & finite_main & finite_challenge

    for i in range(len(dates)):
        if i < lookback - 1:
            common[i, :] = False
        else:
            win_gap = finite_gap[i - 9:i + 1, :]
            common[i, :] = common[i, :] & np.all(win_gap, axis=0)

    counts = common.sum(axis=1)
    enough = counts >= min_names

    mask = common & enough[:, None]

    main_arr = main.to_numpy(dtype="float64")
    challenge_arr = challenge.to_numpy(dtype="float64")
    main_arr = np.where(mask, main_arr, np.nan)
    challenge_arr = np.where(mask, challenge_arr, np.nan)

    main_out = pd.DataFrame(main_arr, index=dates, columns=d.keys())
    challenge_out = pd.DataFrame(challenge_arr, index=dates, columns=d.keys())

    return main_out, challenge_out
