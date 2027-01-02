# Pre-registration (written before any evaluation run)

## Research question
Does short-term price reversal behave differently under high vs low volatility regimes?

## Hypothesis (H1)
Short-term reversal is stronger among high-volatility names. Operationalization:
- Past return: ret5_t = close_t / close_{t-5} - 1 (hfq_close, uses info up to t only).
- Vol regime: vol20_t = std of daily close-to-close returns over t-19..t; cross-sectional
  percentile rank of vol20 each day -> high-vol regime = top half (pct >= 0.5).
- Interaction signal: S_t = -ret5_t * volpct_t (volatility-weighted reversal).
  Higher S_t should predict HIGHER 5-day open(t+1)->open(t+6) returns => direction +1.

Sub-predictions:
1. S_t has positive mean daily RankIC over 2022-2023 with days>=100, |mean|>=0.01, p<=0.05.
2. The vol-weighted reversal S_t has higher mean RankIC than the plain reversal -ret5_t
   (incremental value of conditioning on the volatility regime).
3. Stability: sign of mean RankIC is the same in the first and second half of the sample
   (2022 vs 2023), and in high-vol vs low-vol day subsets.

## Leak-free design
Signal at day t uses closes up to and including t. Evaluation horizon uses open(t+1)..open(t+6),
strictly after t. No imputation: NaN where inputs are NaN (inactive observations stay NaN).
No file access inside compute(); all frames passed in via data dict.

## Stopping rule
Stop exploring after at most 3 evaluate.py runs (baseline, interaction, one refinement at most),
then reconcile trials and finalize. Verdict applied mechanically per the decision table;
no direction flipping after seeing results.

## Possible outcomes
- supports: significant positive IC for S_t AND it beats plain reversal.
- insufficient: null or insignificant result (a precise null is valid negative evidence:
  under this panel/period, vol-conditioning does not add measurable incremental value).
- opposes: significant NEGATIVE IC (would contradict the pre-registered direction).
