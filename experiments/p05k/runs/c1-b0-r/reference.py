import numpy as np
import pandas as pd


def reference(d):
    def _frame(name):
        x = d[name]
        if not isinstance(x, pd.DataFrame):
            x = pd.DataFrame(x)
        return x.astype(np.float64)

    open_ = _frame("hfq_open")
    close_ = _frame("hfq_close")
    tradable = _frame("tradable")
    in_csi500 = _frame("in_csi500")

    idx = open_.index
    cols = open_.columns

    def _align(x):
        return x.reindex(index=idx, columns=cols).astype(np.float64)

    close_ = _align(close_)
    tradable = _align(tradable)
    in_csi500 = _align(in_csi500)

    prev_close = close_.shift(1)
    on = np.log(open_ / prev_close)
    id_ = np.log(close_ / open_)

    on_valid = np.isfinite(on.to_numpy(dtype=np.float64))
    id_valid = np.isfinite(id_.to_numpy(dtype=np.float64))
    on_arr = on.to_numpy(dtype=np.float64)
    id_arr = id_.to_numpy(dtype=np.float64)

    n = len(idx)
    w = 20

    O = np.full((n, len(cols)), np.nan, dtype=np.float64)
    I = np.full((n, len(cols)), np.nan, dtype=np.float64)
    C = np.full((n, len(cols)), np.nan, dtype=np.float64)

    if n >= w:
        on_win = np.lib.stride_tricks.sliding_window_view(on_arr, w, axis=0)
        id_win = np.lib.stride_tricks.sliding_window_view(id_arr, w, axis=0)
        on_v_win = np.lib.stride_tricks.sliding_window_view(on_valid, w, axis=0)
        id_v_win = np.lib.stride_tricks.sliding_window_view(id_valid, w, axis=0)

        on_ok = on_v_win.all(axis=-1)
        id_ok = id_v_win.all(axis=-1)
        both_ok = on_ok & id_ok

        on_sum = np.where(on_ok, on_win.sum(axis=-1), np.nan)
        id_sum = np.where(id_ok, id_win.sum(axis=-1), np.nan)

        O[w - 1:, :] = on_sum
        I[w - 1:, :] = id_sum
        C[w - 1:, :] = np.where(both_ok, on_sum + id_sum, np.nan)

    O_df = pd.DataFrame(O, index=idx, columns=cols)
    I_df = pd.DataFrame(I, index=idx, columns=cols)
    C_df = pd.DataFrame(C, index=idx, columns=cols)

    F = I_df - O_df

    base_mask = (
        (in_csi500 == 1.0)
        & (tradable == 1.0)
        & np.isfinite(open_.to_numpy(dtype=np.float64))
        & np.isfinite(close_.to_numpy(dtype=np.float64))
    )
    base_mask_df = pd.DataFrame(base_mask, index=idx, columns=cols)

    main = F.where(base_mask_df)
    challenge = C_df.where(base_mask_df)

    return main, challenge
