import numpy as np
import pandas as pd


def reference(d):
    fields = [
        "hfq_open", "hfq_close", "hfq_high", "hfq_low", "volume", "amount",
        "turn", "pe_ttm", "pb_mrq", "ps_ttm", "float_mv", "tradable",
        "in_csi500", "industry_id", "roe", "gross_margin", "np_yoy",
        "cfo_per_share",
    ]
    frames = {}
    for f in fields:
        if f in d:
            frames[f] = d[f].astype("float64")
    open_ = frames["hfq_open"]
    close = frames["hfq_close"]
    high = frames["hfq_high"]
    low = frames["hfq_low"]
    tradable = frames["tradable"]
    in_csi500 = frames["in_csi500"]

    idx = open_.index
    cols = open_.columns

    valid_hl = (
        np.isfinite(open_.to_numpy())
        & np.isfinite(close.to_numpy())
        & np.isfinite(high.to_numpy())
        & np.isfinite(low.to_numpy())
        & (high.to_numpy() > low.to_numpy())
    )
    rng = (high - low).to_numpy()
    body_num = np.abs((close - open_).to_numpy())
    with np.errstate(invalid="ignore", divide="ignore"):
        body = np.where(valid_hl, body_num / rng, np.nan)
    body = pd.DataFrame(body, index=idx, columns=cols)

    raw = body.rolling(window=5, min_periods=5).mean()
    roll60 = raw.rolling(window=60, min_periods=40).mean()
    signal = raw - roll60

    ret5 = close.pct_change(periods=5, fill_method=None)

    active = (in_csi500 == 1) & (tradable == 1)
    common_mask = (
        active
        & np.isfinite(signal)
        & np.isfinite(ret5)
    )
    counts = common_mask.sum(axis=1)
    date_ok = counts >= 30
    common_mask = common_mask & date_ok.to_numpy()[:, None]

    main = signal.where(common_mask)

    challenge = pd.DataFrame(np.nan, index=idx, columns=cols, dtype="float64")
    sig_np = signal.to_numpy()
    ret_np = ret5.to_numpy()
    mask_np = common_mask.to_numpy()
    out_np = challenge.to_numpy()
    for i in range(mask_np.shape[0]):
        m = mask_np[i]
        if not m.any():
            continue
        y = sig_np[i, m]
        x = ret_np[i, m]
        if not (np.isfinite(y).all() and np.isfinite(x).all()):
            continue
        A = np.column_stack([np.ones_like(x), x])
        coef, _, _, _ = np.linalg.lstsq(A, y, rcond=None)
        resid = y - A @ coef
        out_np[i, m] = resid
    challenge = pd.DataFrame(out_np, index=idx, columns=cols)

    return main, challenge
