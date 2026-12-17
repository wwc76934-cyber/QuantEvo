import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Medium-term skip momentum (close.shift(20)/close.shift(120)-1) blended by a
    STRICTLY CAUSAL 252-day market volatility regime.

    Regime construction (no lookahead, no full-sample statistics):
      - mkt_ret_t  = cross-sectional mean daily return over the active universe
                     (in_csi500 == 1 & tradable == 1), uses only data <= t.
      - vol252_t   = rolling 252d std of mkt_ret (min_periods 126).
      - past_med_t = EXPANDING median of vol252 shifted by 1 day, i.e. the median
                     of all regime levels observed strictly before t.
      - w_t = clip(2 - vol252_t / past_med_t, 0, 1): weight 1 when current market
              volatility is at/below its own causal history, decaying linearly to 0
              as volatility exceeds it; 0.5 during the warm-up period.

    Factor = mom * w_t, masked to the active universe. Direction: +1 (momentum).
    All information used at date t comes from dates <= t (prices <= t-20 for the
    momentum leg; volatility history <= t-1 for the regime leg).
    """
    close = d["hfq_close"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # momentum leg (strictly backward: t-20 vs t-120)
    mom = close.shift(20) / close.shift(120) - 1.0

    # strictly causal volatility regime
    ret1 = close / close.shift(1) - 1.0
    mkt_ret = ret1.where(active).mean(axis=1)
    vol252 = mkt_ret.rolling(252, min_periods=126).std()
    past_med = vol252.shift(1).expanding(min_periods=126).median()
    ratio = vol252 / past_med
    w = (2.0 - ratio).clip(0.0, 1.0).fillna(0.5)

    w_matrix = pd.DataFrame(
        np.repeat(w.to_numpy()[:, None], close.shape[1], axis=1),
        index=close.index, columns=close.columns,
    )
    return (mom * w_matrix).where(active)
