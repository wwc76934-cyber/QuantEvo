# Pre-registration (written BEFORE any evaluation)

## Hypothesis
Liquidity Instability Factor (LIF-20): for each stock-day, take the trailing 20-day window of
daily traded amount (dollar turnover), a_t = log1p(amount). Instability is the cross-time
standard deviation of a_t over the window (requires >= 12 valid observations, no imputation).

Economic narrative: stocks whose trading liquidity is erratic (episodic attention, speculative
in-and-out flow, unstable market-making) have fragile price discovery. When liquidity is unstable,
recent prices are more likely to have been set by thin, transient order flow, and liquidity
withdrawal tends to coincide with selling pressure. Hence HIGH liquidity instability should predict
LOW 5-day forward returns.

## Expected sign
Assigned direction: -1 (higher factor => lower 5-day open(t+6)/open(t+1)-1 returns).
Expected mean daily RankIC < 0.

## Falsifier (decided in advance)
- Directional falsification: mean daily RankIC >= +0.01 with two-sided p <= 0.05 (i.e., a
  significant POSITIVE relation). No post-hoc sign flips; if the sign comes out positive and
  significant, the hypothesis is falsified and will be reported as "opposes".
- Incremental-value falsifier: if after cross-sectional rank-regression residualization against
  (a) 5-day reversal and (b) 20-day return volatility the residual mean IC is < 0.005 in absolute
  value (or its |t| < 1.6), the factor adds nothing beyond basic volatility/reversal and the
  incremental claim fails (verdict would be "insufficient", not a sign flip).
- Stability falsifier: if the sign of the yearly mean IC flips between 2022 and 2023, the signal
  is regime-fragile and will be reported as such.

## Analysis plan
1. Raw daily RankIC at horizon 5 (Newey-West t, lag 10).
2. Incremental: residual RankIC after orthogonalizing to reversal (past 5d return) and
   volatility (20d std of daily returns), same horizon.
3. Stability: mean IC by year (2022 vs 2023) and by market regime (months split at the median
   of cross-sectional return dispersion).
4. Extremes: mean 5-day forward return of top-decile instability vs bottom decile; check the
   top decile is the weak side, consistent with the narrative.

## Execution log (appended after evaluation; pre-registration above unchanged)
- Run 1 (exp-001-96a27a5d), raw LIF-20: mean RankIC -0.02902, t(10) -3.0855, p 0.00203,
  467 days. 2022 -0.0467 / 2023 -0.0117; high-vol -0.0399 / low-vol -0.0154. Directional
  falsifier NOT triggered.
- Run 2 (exp-002-88178d2a), LIF-20 residualized vs vol10+ret5: mean -0.00565, t -0.6285,
  p 0.53; 2022 -0.0296 / 2023 +0.0177. Incremental falsifier TRIGGERED (|t| < 1.6).
- Final verdict per pre-registered rule: insufficient. No sign flips; no post-hoc variants.
