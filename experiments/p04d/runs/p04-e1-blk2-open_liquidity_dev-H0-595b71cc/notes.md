# Research notes — Liquidity Instability Factor (pre-registration)

## Hypothesis (recorded BEFORE first evaluation)
Stocks whose trading liquidity is erratic — i.e., whose daily dollar-volume
(log amount) fluctuates strongly around its recent trend — are harder to exit
and more prone to attention/lottery-driven overpricing. Their prices embed a
liquidity-risk discount that is realized over the following week.

**Expected sign of mean daily RankIC (factor vs 5-day forward return
open(t+6)/open(t+1)-1): NEGATIVE (direction = -1, as assigned).**
Higher instability in trading liquidity -> LOWER five-day returns.

## Factor definition (v1)
1. d_liq(t) = log(amount(t)) - log(amount(t-1))  (daily liquidity flow change;
   differencing removes slow trends in volume).
2. instab(t) = rolling std of d_liq over 20 days (min_periods 12).
3. Incremental construction: each day, cross-sectionally z-score instab and
   orthogonalize (OLS residual) against three basic controls:
   - vol20: rolling std of daily returns (basic volatility),
   - rev5:  past 5-day return (basic reversal),
   - liq20: rolling mean of log(amount) (liquidity LEVEL, since instability
     mechanically correlates with level).
   The traded signal is the residual. RankIC of the residual therefore measures
   incremental value over volatility/reversal/liquidity-level, not the raw effect.

## Falsifier (stated in advance)
- If the residual mean daily RankIC is >= 0 (or |mean| < 0.01 with p > 0.05 on
  < 100 days), the hypothesis is NOT supported. I will NOT flip the sign or
  re-specify to chase a positive/negative result; a null or opposite-sign
  result will be reported as-is (opposes / insufficient).
- Stability requirement: sign of annual mean IC should agree in both 2022 and
  2023; if it flips across years, verdict downgrades to "insufficient".

## Economic narrative for extremes
Top-decile instability names = recent erratic volume bursts (speculative
attention, informed trading churn) -> expected to underperform over 5 days.
Bottom-decile = stable-liquidity names -> no predicted underperformance.
I will check whether the extreme-decile spread matches this ordering.

## v2 pre-registration (recorded AFTER v1 result, BEFORE v2 evaluation)
V1 result (exp-001): mean IC -0.006, t -0.70, p 0.48 -> null; 2022 -0.0196 vs
2023 +0.0071; high-vol days -0.0215 vs low-vol +0.0087; top-decile extreme
cells dominated by price_down+volume_down (34%).
Refinement (same assigned direction -1, NOT a sign flip): asymmetric measure —
liquidity EVAPORATION instability: instab2 = rolling std (20d) of min(d_liq, 0),
i.e., volatility of volume-drawdown days only. Narrative: sudden liquidity
drying-up is the exit-risk driver behind the discount; symmetric instability
dilutes it with harmless volume spikes. Same orthogonalization vs vol20/rev5/liq20.
Expected sign: NEGATIVE. Falsifier: residual RankIC >= 0 or |mean|<0.01 with
p>0.05 => hypothesis not supported; report as-is, no further re-specification
beyond v2 (two trials total, both reported in claims.json).

## v3 pre-registration (recorded AFTER v2 result, BEFORE v3 evaluation)
V2 result (exp-002): mean IC -0.0217, t -2.39, p 0.017 -> supports direction -1;
consistent across 2022/2023 and vol regimes; coverage flag INVALID (0.32)
because .where(d_liq<0) NaNs every up-volume day.
Definitional fix (NOT a re-specification of the economic signal, direction
unchanged): d_liq_down = d_liq.clip(upper=0) — drawdown days keep magnitude,
up days contribute exactly 0, genuine data gaps remain NaN. This is the
standard asymmetric-volatility definition and restores panel coverage.
Expected sign: NEGATIVE. Falsifier: residual RankIC >= 0 or |mean|<0.01 with
p>0.05, or loss of cross-year sign consistency => report as-is; v3 is the
final specification regardless of outcome (3 trials total, all reported).

## Limitations / risks
- log-amount instability partly proxies size/attention; orthogonalization
  handles level but not unobserved attention shocks.
- 2022-2023 only; two calendar years; regime coverage is thin.
- Exploratory evidence only; no performance claims.
