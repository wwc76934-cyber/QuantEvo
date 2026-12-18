# Pre-registration — Low-turnover × Momentum in dynamic CSI500 (2009–2025)

Written BEFORE the first `/evaluate.py` call. No results have been inspected.

## 1. Research question
Do low-turnover (illiquidity/attention) and momentum carry independent predictive value for
cross-sectional CSI500 returns after controlling for industry, size, beta and liquidity?
And does a *combination* (additive or interaction) add anything beyond the two single factors?

## 2. Hypotheses (pre-registered, direction fixed +1 in code)

- **H1 (low turnover standalone).** A negative-turnover factor (low `turn` = high score) has
  positive Rank IC vs forward 5-day returns, because low-turnover stocks are neglected /
  under-attended and earn an attention premium (and/or are illiquid and earn an illiquidity
  premium).
- **H2 (momentum standalone).** 12-1 style momentum (skip most recent month) has positive
  Rank IC in CSI500.
- **H3 (additive combination).** A simple z-score sum of low-turnover + momentum has higher
  Rank IC than either single factor and is not dominated by either.
- **H4 (interaction).** The interaction term (low-turnover × momentum) adds incremental
  predictive power beyond the additive combination — i.e. the two signals are complementary
  rather than redundant.
- **H5 (independence).** After residualising each factor on industry dummies, log float
  market cap, beta (60d), and liquidity (log amount / Amihud), the residual factor still has
  positive Rank IC. This is the *factor-level* test — distinct from *portfolio-level* risk
  neutrality (see §5).

## 3. Economic mechanism (candidate channels)
1. **Attention/neglect channel**: low turnover → low investor attention → slower information
   diffusion → subsequent positive drift (Merton 1987 neglected-firm effect; Barber-Odean
   attention).
2. **Illiquidity premium**: low turnover proxies for illiquidity; Amihud-style compensation.
3. **Momentum channel**: underreaction to information, 12-1 continuation.
4. **Complementarity**: momentum in *low-attention* names may be stronger (slower diffusion
   → longer continuation) or weaker (no news flow to sustain trend). The interaction sign is
   an empirical question; we do not pre-commit to a sign, only to testing it.

## 4. Falsification criteria (explicit, pre-registered)
- **H1 falsified** if residualised low-turnover Rank IC ≤ 0 or |t| < 1.5 on the full sample.
- **H2 falsified** if momentum Rank IC ≤ 0 or |t| < 1.5.
- **H3 falsified** if additive combo Rank IC ≤ max(single-factor ICs) (no diversification gain).
- **H4 falsified** if interaction term's incremental IC (combo+interaction minus combo) ≤ 0
  or |t| < 1.5.
- **H5 falsified** if residualised factors lose significance (|t| < 1.5) after controlling
  industry, size, beta, liquidity.
- **Cost falsification**: if net-of-cost (1x fee) long-short or Top-50 excess return ≤ 0,
  the strategy is not economically viable regardless of IC.

## 5. Distinguishing factor residualisation vs portfolio risk neutrality
- **Factor residualisation**: regress the factor cross-sectionally on controls each date,
  use the residual as the signal. Tests *statistical* independence of the signal.
- **Portfolio risk neutrality**: build the long-short portfolio from the raw factor, then
  neutralise *holdings* (industry/size/beta/liquidity) via constrained optimisation or
  demeaning within buckets. Tests *realised exposure* neutrality.
These are NOT the same: a residualised factor can still produce a portfolio with residual
exposures (nonlinearity, selection effects), and a neutralised portfolio can still load on
the factor's residual. We will run both and compare.

## 6. Design
- Signal computed strictly causally from data up to and including date t (no look-ahead).
- Evaluation: Rank IC (Spearman) vs forward 5-day return, per-date, then mean/t-stat/IR.
- Controls: industry dummies (one-hot `industry_id`), log(float_mv), beta (60d rolling
  regression of stock ret on equal-weight CSI500 ret), liquidity (log amount 20d mean and
  Amihud 20d mean).
- Backtest: biweekly Top-50, 0x/1x/2x fees, via `/tools/backtest.py`.
- Turnover and cost sensitivity reported explicitly.

## 7. Version lineage plan
v1: single factors + additive + interaction, raw.
v2: residualised versions (industry/size/beta/liquidity).
v3: portfolio-neutralised versions.
Each version gets its own `evaluate.py` run and receipt; lineage recorded in claims.json.
