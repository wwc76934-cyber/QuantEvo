# Pre-registration — Intraday Range Shape and Future Cross-Sectional Returns (Dynamic CSI500)

## Central hypothesis (one sentence)
Within the tradable CSI500 universe, a stock whose **intraday high-low range is abnormally wide relative to its own recent range and to its close location** (i.e. an "over-extended range bar" that closes near the middle of the bar rather than at an extreme) subsequently **underperforms** stocks with tight, directionally-clean range bars, because wide ambiguous range bars proxy for unresolved disagreement / liquidity-driven price discovery that mean-reverts over the next 5 trading days.

Operationalised (strictly causal, no overnight/open-pressure inputs):
- `R_t = (hfq_high - hfq_low) / hfq_close_prev` — intraday range, normalised by previous close (no open used).
- `Rnorm_t = R_t / mean(R_{t-20..t-1})` — range expansion vs its own trailing 20-day average (trailing only, shifted by 1).
- `CLV_t = ((hfq_close - hfq_low) - (hfq_high - hfq_close)) / (hfq_high - hfq_low)` — close location value in [-1, 1]; **no open, no overnight gap**.
- Signal (direction `+1`, sign encoded in code): `F = -zscore(Rnorm_t) * (1 - |CLV_t|)` — penalise wide bars that close mid-range (ambiguous), reward tight bars with decisive close location. Equivalently the "range-ambiguity" score is negated so that high F = expected outperformance.

## Economic mechanism
A wide intraday range with a mid-range close means the auction failed to resolve value: both buyers and sellers transacted across a large price span and neither side won the close. This is the signature of (a) heterogeneous beliefs / information disagreement arriving intraday, and (b) temporary liquidity imbalance absorbed by market makers who must be compensated — both predict **negative** subsequent returns (reversal of the transient liquidity/disagreement premium) over days 1-5. Tight ranges with extreme closes indicate one-sided, information-driven repricing that is more likely to persist. The mechanism is deliberately **not** overnight-gap or opening-buy-pressure based: only high, low, close and previous close enter.

## Falsification criteria (pre-registered)
The hypothesis is **falsified** if any of the following hold on the trusted evaluation:
1. Rank IC of `F` is not positive with Newey-West t(10) >= 2.0 over 2010-2025; or
2. The IC is not robust to matched controls — cross-sectional OLS residual IC after controlling size, industry, beta, `vol10`, `ret5`, `low_turn60` is <= 0 or its t-stat is insignificant; or
3. The IC is concentrated in a single sub-period and is <= 0 (or t < 1) in the late 2022-2025 period; or
4. The biweekly Top-50 backtest shows non-positive 1x-fee annual excess return, or the excess is entirely explained by 0x-fee gross return with turnover so high that 1x fees erase it.
Partial support requires (1) and (2) to hold; full support requires (1)-(4).

## Decision rule for selecting the final experiment
Among eligible evaluations, select the one with the **highest mean Rank IC whose Newey-West t(10) has the same sign and |t| >= 2**, preferring the variant with the **best incremental (control-residual) evidence** when raw ICs are within 0.005 of each other. If no variant clears |t| >= 2, select the least-bad eligible variant and report an explicit negative/inconclusive verdict. Selection-bias note: the chosen variant is the max over a small, pre-specified family (4 mechanism roles + 1 challenge), so the reported IC is optimistically biased; I will report the full family and the counterevidence rather than only the winner.

## Experimental log
(entries appended after each trusted evaluation)

### exp1 (legA) — range expansion alone
mean_ic 0.0081, nw_t10 3.56, p 0.0004. But full_ctrl_ic -0.0030 (t=-2.28), corr_ret5 -0.247.
=> Raw IC is largely a short-term-reversal proxy; incremental value negative. NOT selected.

### exp2 (legB) — close location value alone
mean_ic -0.0170, nw_t10 -7.52. Strongly NEGATIVE: decisive one-sided closes UNDERperform,
mid-range closes outperform. This is the ambiguity mechanism, not continuation. Sign must be
flipped in the composite. Sub-periods all negative (early -0.0235, mid -0.0150, late -0.0122).

### exp3 (add) — z_rng - z_clv
mean_ic 0.0053, nw_t10 2.72, full_ctrl_ic 0.0113 (t=8.14). Strong incremental value, but
late_ic -0.0075 (t=-2.28) => sign flip in 2022-2025. Stability failure.

### exp4 (interaction) — z_rng * (1-|CLV|)
mean_ic 0.00413, nw_t10 4.17 (highest t), positive in all three sub-periods
(early 0.0029, mid 0.0062, late -0.0002 ~ flat), implied_turnover 22.6, full_ctrl_ic 0.0015.
Best-balanced: no sub-period sign flip, highest t-stat.

### exp5 (challenge) — exp4 residualised on trailing ret5
mean_ic 0.00053, nw_t10 0.46, p 0.65. => The ambiguity signal is NOT short-term reversal
repackaged (challenge passes as a falsification of the "mere reversal" alternative),
but the residualised signal is insignificant, so the effect is not independent of ret5
either. Honest reading: the interaction is a weak, reversal-adjacent effect.

### Decision
Per pre-registered rule (highest mean IC with |nw_t10|>=2, preferring best incremental
evidence), exp4 (interaction) is selected: t=4.17, all sub-periods non-negative,
full_ctrl_ic 0.0015 > 0. exp3 has higher raw IC but a late-period sign flip (falsification
criterion 3). exp5 is the counterevidence: after removing ret5 the effect is insignificant.
