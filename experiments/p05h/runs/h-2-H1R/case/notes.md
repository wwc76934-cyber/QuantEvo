# Research Notes — CSI500 Cross-Sectional Prediction

## Pre-registration (written BEFORE any evaluation)

### Hypothesis H1 (main): Idiosyncratic volume-shock reversal
**Statement.** Stocks whose recent *abnormal* trading activity (volume/amount relative to their own
trailing 60-day baseline, cross-sectionally standardized) has spiked are subsequently *overpriced*
and underperform over the next 5 trading days. Factor = negative of the standardized
abnormal-volume shock, so the expected sign of Rank IC is positive.

**Economic mechanism.** Large idiosyncratic volume spikes in a mid-cap universe are
disproportionately driven by attention-driven retail order flow and short-horizon liquidity
demand rather than by fundamental news. The price impact of that uninformed demand is
transitory (Grossman–Miller, Barber–Odean attention effects): market makers and arbitrageurs
absorb the flow and the price partially reverts. Because the effect is a *reversal of
transitory impact*, it should be strongest where the shock is large relative to the stock's
own normal activity and should be distinct from plain short-term return reversal (ret5) and
from low-turnover/liquidity premium (low_turn60).

**Falsification criteria (pre-registered).**
1. Primary: `mean_ic` of the signed factor must be positive and Newey–West t(10) > 2.0 over
   2010–2025. If mean_ic <= 0 or t <= 2.0, H1 is rejected.
2. Incremental: the factor must retain a positive IC after controlling for size, industry,
   beta (`partial_ic`) and after controlling for size/industry/low_turn60/vol10/ret5
   (`full_ic`). If incremental IC collapses to ~0 or flips sign, the effect is a repackaging
   of known reversal/liquidity factors and H1 is rejected as a *distinct* mechanism.
3. Stability: sign must be positive in at least 2 of 3 sub-periods (2010–16, 2017–21, 2022–25).
4. Economic viability: after 1x fees the biweekly Top-50 strategy must have positive
   annualized excess return. If it fails at 1x fees, the hypothesis is rejected on
   implementability grounds even if statistically significant.

**Decision rule.** Accept H1 only if (1), (2) and (3) hold; report (4) honestly as a
separate implementability verdict. Any failure => reject or downgrade to inconclusive.

### Design plan (controller roles)
- `main`: the H1 factor as specified above (abnormal volume shock, negated).
- `challenge`: a substantive controlled falsification — the same construction applied to a
  *placebo* channel (abnormal **return** shock / plain 5-day reversal) and/or a residualized
  version, to test whether the volume channel adds anything beyond reversal. Chosen after
  seeing `main` evidence.

### Data / scope
- CSI500 dynamic panel 2009–2025; evaluation IC is 5-day forward, 2010–2025.
- Universe mask: `in_csi500 == 1 & tradable == 1`; all operations strictly causal
  (trailing windows only, no negative shifts, no full-sample normalization).
- Sub-periods: early 2010–16, mid 2017–21, late 2022–25.
- Backtest: TS-CSNet V2 biweekly Top-50, 2017–2025, 0x/1x/2x fees.

## Experimental log
(entries appended after each controller response)
