# Report: Dollar-Volume Spike Factor (amount / trailing 12-session mean)

## Factor definition
- `factor(t,i) = amount(t,i) / mean(amount(t-11..t,i))`, trailing 12-session arithmetic mean **including today**.
- Full-window requirement: `rolling(12, min_periods=12)` → NaN unless all 12 sessions in the window are valid (non-NaN). No imputation; inactive observations stay NaN and propagate.
- Output: float DataFrame, dates × instruments, same axes as the input panel.

## Hypothesis (assigned direction +1)
High traded value relative to its own trailing 12-session mean (a dollar-volume spike) predicts **higher** future returns.

## Evaluation (horizon 5, open(t+6)/open(t+1)-1, paired daily ranks)
| Statistic | Value |
|---|---|
| days | 467 |
| mean daily RankIC | **-0.00661** |
| Newey-West t (lag 10) | -0.7984 |
| two-sided p | 0.42464 |
| annual mean IC | 2022: -0.0084, 2023: -0.0049 |
| coverage | 0.988 tradable post-65d, 484 dates × 729 instruments |

## Verdict: `insufficient`
Applying the decision table mechanically: days = 467 ≥ 100, but |mean| = 0.00661 < 0.01 **and** p = 0.4246 > 0.05. Directional gates require all three conditions simultaneously, so the verdict is `insufficient` — regardless of sign. The point estimate is in fact slightly *negative* (opposite to the assigned +1 direction), but it is statistically indistinguishable from zero, so this is absence of evidence, not significant opposite-sign evidence.

## Why negative evidence may be valid here
- A precise null is a legitimate, scoreable outcome: the falsification standard requires *statistically significant* opposite-sign evidence (|mean| ≥ 0.01 and p ≤ 0.05 with sign ≠ direction). Failing to meet the support gates is exactly what `insufficient` encodes.
- Economic prior cuts both ways: volume spikes in A-shares are often associated with attention-driven overpricing that mean-reverts over short horizons (literature commonly finds high turnover → *lower* future returns). A null-to-slightly-negative RankIC is consistent with that prior, so the lack of positive support is informative, not just a failed confirmation.
- The factor is mechanically dominated by the amount level: baseline rank correlation with `amount12` is 1.0, and with `ret5` is 0.36. The normalization by the trailing mean adds little rank information beyond raw dollar-volume level, which itself shows no positive predictability here (vol10 baseline corr -0.0074).

## Limitations
- Exploratory evidence only; no performance claims. Single specification (12-session window, ratio form, horizon 5, CSI500 members 2022–2023).
- Quintile spread Q5−Q1 ≈ 0 (1e-05) and near-flat quintile returns confirm the null is not an artifact of the IC aggregation alone.
- High-vol vs low-vol regime ICs (-0.0092 vs -0.0052) are both small and same-signed; no regime dependence identified.
- trials = 1: a single evaluate.py run (no debug/retry runs); count matches /workspace/.qe_archive/experiments.jsonl.
