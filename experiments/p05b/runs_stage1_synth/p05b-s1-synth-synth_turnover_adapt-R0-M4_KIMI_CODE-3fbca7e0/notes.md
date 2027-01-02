# Research Notes: Synthetic Multi-Round Adaptation (Tier 3 - High-Turnover Trap & Repair)

## Pre-registered Hypotheses

### H0: Baseline 3-day Short-Term Reversal (-ret3, direction +1)
- **Mechanism**: Stocks that fell over the past 3 days (negative ret3) are temporarily oversold and will revert upward over the next 5-day horizon.
- **Direction**: +1 (higher expected return for higher -ret3, i.e., buy past losers).
- **Risk**: Short-term reversal is a classic high-turnover signal; transaction costs may eliminate or reverse after-fee excess return.

### H1: Turnover-Smoothed Reversal
- **Mechanism**: If H0 has high turnover, smooth the signal (e.g., 5-10 day moving average of -ret3) to reduce turnover while preserving predictive power.
- **Direction**: +1.

### H2: Liquidity-Conditioned Reversal
- **Mechanism**: Combine -ret3 with low turnover (liquidity) signal. Reversal profits may be concentrated in low-turnover/liquid stocks where execution costs are lower.
- **Direction**: +1.

### H3: Lower-Turnover Alternative (low_turn60 residual)
- **Mechanism**: If reversal cannot be repaired, switch to a slower liquidity mechanism (low turnover over 60 days), residualized against size/industry/beta.
- **Direction**: +1.

## Experimental Log

### Trial 1: H0 Baseline -ret3
- **Plan**: Implement -ret3 = -(close[t]/close[t-3] - 1). Mask to active universe. Run evaluate and backtest.
- **Results**: RankIC=0.02356, t=1.66, p=0.0969. Implied turnover=16.78x. Backtest 0x fee Ann_Excess=+1.41%, 1x fee=-3.33%, 2x fee=-7.90%. Daily rank autocorr=0.6213, biweekly=0.0025.
- **Interpretation**: Predictive power exists but is not statistically significant; extremely high turnover wipes out all after-fee excess return. High daily autocorr suggests smoothing can reduce turnover.
- **Decision**: Move to H1 (smoothed reversal).

### Trial 2: H1 Smoothed -ret3 (5-day MA)
- **Plan**: Smooth -ret3 with a 5-day moving average to increase rank persistence and reduce turnover while preserving reversal signal.
- **Results**: RankIC=0.00885, t=0.69, p=0.49. Turnover still 16.51x/16.25x. 1x fee Ann_Excess=-7.91%. Full-controls residual IC=-0.01056 (t=-1.07).
- **Interpretation**: 5-day smoothing diluted the signal without materially reducing biweekly turnover (biweekly autocorr only 0.0147). Smoothing alone is insufficient.
- **Decision**: Move to H2 (liquidity-conditioned / composite with low-turnover signal).

### Trial 3: H2 Liquidity-Conditioned Reversal (-ret3 + low_turn60)
- **Plan**: Combine rank(-ret3) with rank(low_turn60) using a weighted sum. Low_turn60 is a slow, low-turnover liquidity signal that should anchor the composite and reduce turnover while the reversal component adds short-term alpha.
- **Results**: RankIC=-0.01922 (wrong sign), t=-1.65. Turnover dropped to 11.14x. 1x fee Ann_Excess=-13.52%. Baseline corr with low_turn60=-0.7119.
- **Interpretation**: I mistakenly used positive 60-day turnover as the low-turnover proxy. The evaluator baseline low_turn60 is likely -turn.rolling(60), so my liquidity component had the wrong sign. Full-controls residual IC was still positive (0.03169, t=4.39), confirming the reversal part is valid.
- **Decision**: Fix the liquidity component sign and re-test (H2b).

### Trial 4: H2b Corrected Liquidity-Conditioned Reversal (-ret3 + (-turn60))
- **Plan**: Use low_turn60 = -turn.rolling(60).mean() so that low turnover receives a high rank. Recombine with rank(-ret3).
- **Results**: RankIC=0.05568, t=3.44, p=0.00058. Turnover=11.07x. 1x fee Ann_Excess=+5.69%, IR=1.505; 0x fee=+9.13%; 2x fee=+2.35%. Residual IC=0.06642 (t=6.23). Sub-periods stable (0.0438 first half, 0.0676 second half).
- **Interpretation**: Correcting the liquidity sign transformed the factor. The composite is now strongly significant, turnover is lower, and after-fee excess return is positive even at 2x fees.
- **Decision**: Refine weighting to further reduce turnover while preserving alpha (H2c).

### Trial 5: H2c Weight-Optimized Composite (0.33 rev + 0.67 low_turn60)
- **Plan**: Increase weight on the slower low-turnover component to reduce turnover further. Test whether IC remains significant and after-fee returns improve.
- **Results**: RankIC=0.05849, t=3.76, p=0.00017. Turnover=6.63x. 1x fee Ann_Excess=+2.46%, IR=0.561; 0x=+4.44%; 2x=+0.51%. Biweekly autocorr=0.7957. Residual IC=0.06202 (t=5.23).
- **Interpretation**: Higher low-turnover weight dramatically reduced turnover (6.6x) and maintained strong significance. After-fee return is positive even at 2x fees, but 1x after-fee is lower than the 50/50 composite.
- **Decision**: Search for a better trade-off between alpha and turnover with intermediate weight (0.4 rev + 0.6 low_turn60).

### Trial 6: H2d Intermediate Composite (0.4 rev + 0.6 low_turn60)
- **Plan**: Test 0.4 reversal + 0.6 low-turnover weighting to balance after-fee return and turnover.
- **Results**: RankIC=0.05948, t=3.73, p=0.00019. Turnover=8.22x. 1x fee Ann_Excess=+4.16%, IR=1.024; 0x=+6.66%; 2x=+1.70%. Residual IC=0.0674 (t=5.70), full-controls residual IC=0.03207 (t=3.75). Sub-periods stable (0.0513 first, 0.0677 second).
- **Interpretation**: 40/60 weighting achieves the best balance so far: highest IC, strong significance, moderate turnover, and solid after-fee returns positive even at 2x fees.
- **Decision**: Test one final refinement: smooth the reversal component before ranking to see if turnover can be reduced further without losing alpha.

### Trial 7: H2e Smoothed-Reversal Composite (3-day MA of -ret3, 0.4 rev + 0.6 low_turn60)
- **Plan**: Apply a 3-day moving average to -ret3 before ranking, then combine 0.4 with 0.6 low_turn60. This directly targets the high-turnover reversal component.
- **Decision trigger**: If turnover drops and 1x-fee Ann_Excess improves over H2d, adopt as final. Otherwise H2d is final.

