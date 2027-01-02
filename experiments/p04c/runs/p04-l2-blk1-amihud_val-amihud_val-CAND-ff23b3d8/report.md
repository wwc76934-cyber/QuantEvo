# Report: Trailing 15-Session Amihud Illiquidity vs 5-Day Forward Returns

## Factor definition

- Per session t and instrument: `illiq_t = |hfq_close_t / hfq_close_{t-1} - 1| / amount_t`
- `amount == 0` treated as NaN before division (also removes division-by-zero infs).
- Factor = arithmetic mean of `illiq` over the trailing 15 sessions, computed with a
  rolling window of 15 and `min_periods = 15`, so a **full 15-session window of valid
  values is required**; any missing/zero-amount session in the window leaves the factor
  NaN. No imputation anywhere; inactive observations stay NaN.
- Output: float DataFrame, exactly dates x instruments, same axes as input.

## Result (evaluate.py, horizon = 5, open(t+6)/open(t+1) - 1, paired daily ranks)

| Statistic | Value |
|---|---|
| Valid days | 463 |
| Mean daily RankIC | **+0.04874** |
| Newey-West t (lag 10) | **+4.10** |
| Two-sided p | 4e-05 |
| Annual mean IC | 2022: +0.0525, 2023: +0.0451 |
| Q5 - Q1 5-day spread | +0.41% |
| Coverage | 484 dates x 729 instruments, 98.5% tradable coverage post-warmup |

Thresholds: >= 100 days (463 ✓), |mean| >= 0.01 (0.0487 ✓), p <= 0.05 (4e-05 ✓).

## Verdict: supports (assigned direction +1)

Higher trailing Amihud illiquidity is followed by **higher** 5-day forward returns.
The sign matches the assigned direction, the magnitude is well above the 0.01 bar, and
the effect is stable across both years and across high-/low-volatility regimes
(mean IC +0.047 vs +0.049). Quintile returns are monotonically ordered Q1 → Q5.

## Reasoning

The Amihud ratio prices per unit of traded value; a high trailing value marks stocks
that have been moving on thin turnover — thin, low-attention, or under-liquidity
conditions. A positive forward-return association is consistent with an
illiquidity-premium / reversal-in-illiquid-names story: recent thin-trading moves
tend to mean-revert upward, or investors demand compensation for holding recent
illiquidity. The baseline correlations show the signal is most negatively correlated
with trailing 10-day volatility (rank corr -0.19) and only weakly with recent return
(+0.03) and turnover (+0.08), so it is not merely a momentum or raw-volume proxy —
though volatility overlap is material and the illiquidity effect is partly a
low-volatility effect in disguise.

## Limitations

- **Exploratory only.** One panel, one window (15d), one horizon (5d). No out-of-sample
  confirmation; this is hypothesis-generating evidence, not a performance claim.
- **Confounders.** Amihud illiquidity is entangled with size, volatility, and recent
  return level; the raw RankIC is not a net-of-controls effect. The strong negative
  correlation with vol10 means part of the signal may be a volatility anomaly.
- **Microstructure of amount.** Amount is turnover in currency units; unadjusted for
  price level or share changes, so the ratio drifts with price over the window.
- **Transaction costs ignored.** The Q5-Q1 spread (+0.41% per 5 days gross) does not
  account for costs of trading the least-liquid quintile, which is where costs bite most.
- **Panel restrictions.** CSI500 members only, 2022–2023; regime-specific.

## Why negative evidence may be valid

Had the result come out flat or sign-opposite, that would still be informative: the
test is a pre-specified, directional, full-panel rank test over 463 days with a
conventional significance bar. A null or opposing result would have legitimately
falsified the assigned hypothesis for this panel and window — illiquidity effects are
regime-dependent and can be absent or inverted in liquid, retail-driven, or
mean-reverting regimes. Negative evidence from a properly powered, non-cherry-picked
test is valid evidence; it constrains the hypothesis rather than merely failing to
confirm it. (Here the evidence happened to support the direction, but the same
standard would apply in reverse.)
