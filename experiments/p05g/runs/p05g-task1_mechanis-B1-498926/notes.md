# Research Notes — Low-Turnover × Momentum in CSI 500 (2009–2025)

## 0. Environment / data contract
- Panel: dynamic CSI 500, 2009–2025, wide matrices (`hfq_open/close/high/low`, `volume`, `amount`, `turn`,
  `pe_ttm`, `pb_mrq`, `ps_ttm`, `float_mv`, `tradable`, `in_csi500`, `industry_id`, `roe`, `gross_margin`,
  `np_yoy`, `cfo_per_share`). Panel sha256 `d7b0290ee57f048189beca7897abe72f974bad9c672da1fd45f4dc7c597b25b4`.
- Active universe mask: `in_csi500 == 1 & tradable == 1`. All signals strictly causal (no negative shifts,
  no full-sample statistics; rolling/expanding windows only, shifted by >=1 day where needed).
- Trusted tools: `/evaluate.py` (RankIC, NW t(10), sub-period IC, baseline correlations, cross-sectional OLS
  residual IC, implied turnover, prefix causality), `/tools/backtest.py` (biweekly Top-50, 0x/1x/2x fees).
- KB prior: one verified historical falsification (`fk-p05a-liquidity-instability-decay`) — a *liquidity
  instability* factor decayed post-2021 and failed after fees (17.1x turnover). That is a different
  construct (turnover volatility/instability), but it is a warning that high-turnover CSI500 signals die
  after costs. No prior asset on the low-turnover × momentum interaction itself.

## 1. Pre-registered hypotheses (written BEFORE first /evaluate.py call)

**H1 (low turnover, standalone).** Cross-sectional low turnover (average daily turnover over the trailing
60 trading days, sign-flipped so high score = low turnover) positively predicts next-period returns in the
CSI500 universe. Mechanism: illiquidity/neglected-stock premium + investor over-attention (Barber-Odean);
low-turnover stocks are under-owned and require a liquidity/attention premium.

**H2 (momentum, standalone).** 12-1 momentum (`close_{t-20}/close_{t-250} - 1`) positively predicts
returns. Mechanism: under-reaction / information diffusion.

**H3 (simple additive combination).** A z-scored equal-weight sum of low-turnover and momentum has higher
RankIC than either leg alone and is not dominated by one leg.

**H4 (interaction).** The *interaction* term (low turnover × momentum, i.e. "quiet winners": stocks that
went up on low turnover) carries incremental information beyond the additive combination. Mechanism:
low-turnover momentum is more likely to reflect persistent fundamental information (Hong-Stein
gradual information diffusion) rather than speculative high-turnover price pressure that reverses.

**H5 (independence after controls).** After controlling for industry, log float market cap, 60-day
rolling beta, 10-day volatility, 5-day reversal, and the other leg, the combined signal retains a
positive cross-sectional OLS residual IC. This is the key test of "independent predictive value".

**H6 (residualization vs. portfolio risk neutrality).** Factor-level residualization (cross-sectional OLS
of the signal on controls) is NOT the same as portfolio-level risk neutrality (industry/size/beta-neutral
construction). We will report both: (a) residual IC from the trusted evaluator, and (b) backtest
exposures (ExPost_Beta, industry/size tilt inferred from the factor's baseline correlations), and note
where they diverge.

## 2. Falsification criteria (pre-registered)
- H1/H2 rejected if `direction * mean_rank_ic < 0.01` or NW `p > 0.05` on the full sample.
- H4 rejected if the interaction's RankIC is not positive and significant, OR if its incremental
  (residual) IC after controls is <= 0 with |t| < 2.
- H5 rejected if the full-control residual IC is <= 0 or NW |t| < 2.
- Any variant is rejected economically if 1x-fee Ann_Excess <= 0 in the biweekly Top-50 backtest, or if
  annual one-way turnover is so high that 0x→1x fee stress removes the entire excess.
- Sub-period stability: a signal whose late-period (2022–2025) IC collapses to ~0 is reported as decayed
  even if the full-sample mean is significant.

## 3. Experimental log
(entries appended after each trusted call)
