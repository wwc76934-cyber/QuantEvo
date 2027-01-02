# Report: Liquidity Instability Factor (LIQ-INST, Variant B)

## Hypothesis (pre-registered in notes.md before any evaluation)
Stocks whose trading liquidity is erratic — here, instability of Amihud price
impact (|daily return| per yuan of trading value, 20d std of its log) — are
costlier to trade and reflect unstable speculative flow, so they should earn
LOWER 5-day returns. Assigned direction: **-1**. Falsifier: significant
(days>=100, |mean|>=0.01, p<=0.05) **positive** RankIC.

## Factor construction (factor.py, Variant B — final)
- `amihud_t = |ret1_t| / amount_t`; `raw = rolling-std(20, min 10) of log(amihud)`.
- Incrementalization: each day, cross-sectional OLS residual of `raw` on
  20d return volatility and 5d reversal over CSI500 members (no imputation;
  >=10 names required). Baseline rank correlations of the final factor are small
  (vol10 +0.051, ret5 -0.007, amount12 -0.002), confirming the residualization
  removed the basic volatility/reversal content.
- Winsorized at 3 MAD per day. Output: dates x instruments, NaN where inputs NaN.

## Results (trial 2, exp-002; trial 1 = turnover-shock-vol variant, exp-001)
| stat | value |
|---|---|
| days | 468 |
| mean daily RankIC | **-0.00873** |
| Newey-West t (lag 10) | -0.9883 |
| two-sided p | 0.323 |
| annual mean IC | 2022: -0.0069, 2023: -0.0105 |
| high-vol days (229) / low-vol days (229) | -0.0058 / -0.0098 |
| Q5 - Q1 mean 5d return spread | -0.00038 (Q5 -0.00194 vs Q1 -0.00156) |

## Verdict: `insufficient` (mechanical decision table)
days >= 100 holds, but |mean| = 0.0087 < 0.01 and p = 0.323 > 0.05. The sign is
negative — consistent with the hypothesis — but the evidence gate requires all
three conditions simultaneously, so this is **absence of support, not support**.
Per the table, a precise null is never `opposes`; falsification would have
required significant opposite-sign (positive) evidence, which did not occur.

## Stability across regimes/years
Sign-stable everywhere: negative in both calendar years and in both volatility
regimes (slightly stronger in calm markets). No sign instability, but also no
regime where magnitude reaches the 0.01 gate. Trial 1 (turnover-shock
instability, same residualization) was a precise null with sign UNSTABLE across
regimes (+0.014 low-vol / -0.007 high-vol, mean +0.0027) — Variant B is the more
coherent measure but still short of significance.

## Extreme signals vs economic narrative
Top-decile instability stocks sit predominantly in the "price down / volume
down" quadrant (33% of the top decile vs ~25% under independence), and the
extreme quintile underperforms the lowest quintile over 5 days. This matches the
narrative that erratic liquidity accompanies fading, speculative interest
followed by price drift lower — directionally supportive, economically small.

## Why this negative evidence is valid
- Both trials were pre-registered (hypothesis, sign, falsifier) in notes.md
  BEFORE running the evaluator; no post-hoc sign flips or metric switching.
- Only two evaluator runs were made; the second was a pre-logged fallback, not
  a response to p-hacking pressure. With so few trials, the multiple-testing
  inflation of the observed |t| is negligible.
- A sign-consistent but statistically insignificant result (t = -0.99) is an
  honest, scoreable outcome: it neither confirms nor refutes the hypothesis at
  the pre-committed evidence bar. Claiming `supports` would overstate; claiming
  `opposes` would misrepresent a null as falsification.

## Limitations
- 2022–2023 CSI500 panel only (~468 decision days); results may not generalize
  to other periods or universes.
- 5-day horizon with Newey-West lag 10; cross-sectional correlation of liquidity
  shocks could make the effective standard error larger still.
- Residualization removes only linear vol/reversal content; nonlinear
  interactions (e.g., instability that matters only at high vol) are not tested.
- Amount/turnover-based liquidity proxies are noisy at daily frequency; a true
  execution-cost measure (effective spread, depth) is unavailable here.
- Exploratory evidence only — no performance claims.
