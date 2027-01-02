# Research Notes — sel_downside_beta_16y (Tier 2, Downside Semi-Volatility Incremental Study)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**Assigned direction: +1** (lower 60-day downside semi-volatility ⇒ higher 5-day forward returns).

- **H1 (raw level effect):** `dsv60_raw = -std(negative daily hfq_close returns, trailing 60d)`.
  Prediction: positive RankIC vs ret5 label, since downside semi-deviation is a cleaner
  crash-risk / lottery-demand proxy than symmetric total vol. Expected to correlate
  positively with `vol10`-type measures (same sign family) and negatively with `low_turn60`.
- **H2 (neutralized level effect):** industry-demeaned + log_float_mv-residualized version.
  Prediction: IC survives but shrinks; part of the raw effect may be a small-cap / industry mix.
- **H3 (incremental value — the core Tier-2 question):** residualize `dsv60` against
  `vol10`, `low_turn60`, `log_float_mv` AND PIT `industry_id` (cross-sectional OLS per date).
  Prediction (skeptical): incremental IC will be small. `vol10` (total vol) and downside
  semi-vol share most variance; the KB (fk-p05a) warns that controlled liquidity/vol
  factors decayed to ~0 by 2022-2025. Success bar: incremental OLS residual IC ≥ ~0.005
  with NW t ≥ 2, stable sign across 2010-2016 / 2017-2021 / 2022-2025.

**Falsification criteria (pre-registered):**
- If H3 incremental |IC| < 0.003 or t < 1.5 ⇒ verdict `insufficient` (no incremental value
  beyond vol10/low_turn60/size/industry), regardless of raw IC strength.
- If H3 incremental IC is significantly NEGATIVE ⇒ verdict `opposes`.
- Sub-period sign flip in 2022-2025 ⇒ flag decay, prefer `insufficient`.

## Experimental log

| # | Variant | File | Direction | Key receipt numbers | Decision |
|---|---------|------|-----------|---------------------|----------|
| (planned) E1 | dsv60 raw | factor.py | +1 | — | run first |
| (planned) E2 | industry+size neutralized | factor_neut.py | +1 | — | compare vs E1 |
| (planned) E3 | incremental residual vs vol10+low_turn60+size+industry | factor_inc.py | +1 | — | core test |
| (planned) E4 | best variant → backtest.py | — | +1 | — | turnover/fee impact |

## Decision rationale template
- E1→E2: if neutralization kills IC ⇒ effect is mostly style exposure, not idiosyncratic.
- E2→E3: incremental residual IC is the decisive Tier-2 metric.
- E3→E4: only backtest the variant with the best risk-adjusted incremental evidence;
  check 2x-fee stress and turnover vs the low_turn60 baseline (~3.6x ann. per KB).

## KB priors consulted (before runs)
- fk-p05a: controlled liquidity-instability factor decayed 2022-2025 (t=-0.69), 17x turnover kills net excess.
- fk-p05b: low_turn60 standalone IC ≈ 0.042, but low Beta (~0.68) hurts Top50 excess.
- Implication: a downside-vol factor must show *incremental* value over low_turn60/vol10, not just raw IC.
