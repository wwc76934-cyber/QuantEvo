import numpy as np
import pandas as pd


def reference(d):
    fields = [
        "hfq_open", "hfq_close", "hfq_high", "hfq_low", "volume", "amount",
        "turn", "pe_ttm", "pb_mrq", "ps_ttm", "float_mv", "tradable",
        "in_csi500", "industry_id", "roe", "gross_margin", "np_yoy",
        "cfo_per_share",
    ]
    required = ["hfq_close", "tradable", "in_csi500", "industry_id"]
    for f in required:
        if f not in d:
            return (pd.DataFrame(), pd.DataFrame())
    frames = {}
    for f in fields:
        if f in d:
            frames[f] = d[f].astype(np.float64)
    close = frames["hfq_close"]
    tradable = frames["tradable"]
    in_csi = frames["in_csi500"]
    industry = frames["industry_id"]

    dates = close.index
    cols = close.columns

    r1 = close.pct_change(fill_method=None)
    mom20 = close / close.shift(20) - 1.0
    vol20 = r1.rolling(window=20, min_periods=20).std(ddof=1)

    with np.errstate(divide="ignore", invalid="ignore"):
        factor = mom20 / vol20

    finite_factor = np.isfinite(factor)
    finite_mom = np.isfinite(mom20)
    finite_vol = np.isfinite(vol20) & (vol20 != 0.0)
    finite_close = np.isfinite(close)
    finite_close_lag1 = np.isfinite(close.shift(1))
    finite_close_lag20 = np.isfinite(close.shift(20))
    finite_r1 = np.isfinite(r1)

    hist_ok = (
        finite_close
        & finite_close_lag1
        & finite_close_lag20
        & finite_r1
        & finite_mom
        & finite_vol
    )
    hist_ok = hist_ok.rolling(window=20, min_periods=20).min().fillna(0.0) > 0.5

    base_mask = (
        (in_csi == 1.0)
        & (tradable == 1.0)
        & finite_factor
        & hist_ok
    )

    main = factor.where(base_mask)

    industry_series = industry.stack(dropna=False)
    mom_stack = mom20.stack(dropna=False)
    mask_stack = base_mask.stack(dropna=False)

    df_stack = pd.DataFrame({
        "industry": industry_series,
        "mom": mom_stack,
        "mask": mask_stack,
    })
    df_stack = df_stack[df_stack["mask"] & np.isfinite(df_stack["mom"]) & df_stack["industry"].notna()]

    if len(df_stack) > 0:
        ind_mean = df_stack.groupby([df_stack.index.get_level_values(0), "industry"])["mom"].transform("mean")
        resid = df_stack["mom"] - ind_mean
        resid_series = resid.reindex(pd.MultiIndex.from_arrays([dates.repeat(len(cols)), np.tile(cols, len(dates))]))
        resid_series.index = pd.MultiIndex.from_product([dates, cols])
        resid_df = resid_series.unstack()
    else:
        resid_df = pd.DataFrame(np.nan, index=dates, columns=cols)

    with np.errstate(divide="ignore", invalid="ignore"):
        challenge_factor = resid_df / vol20

    challenge_mask = base_mask & np.isfinite(challenge_factor)
    challenge = challenge_factor.where(challenge_mask)

    main = main.astype(np.float64)
    challenge = challenge.astype(np.float64)
    return (main, challenge)
