# Report — Liquidity Instability Factor (CSI500 panel, 2022–2023)

## Final factor (v3, as submitted in factor.py)
- `d_liq(t) = log(amount(t)) − log(amount(t−1))` — daily liquidity-flow change.
- `instab(t) = std20( clip_upper0(d_liq) )` — dispersion of the *negative part*
  of liquidity changes (evaporation risk); up-volume days contribute 0, real
  data gaps stay NaN, nothing imputed.
- Each day the signal is cross-sectionally z-scored and orthogonalized (OLS
  residual) against **vol20** (return volatility), **rev5** (past 5-day return)
  and **liq20** (mean log amount, liquidity level). RankIC of the residual
  therefore measures *incremental* value over basic volatility/reversal/level.

## Pre-registered hypothesis, sign, falsifier
Higher liquidity instability → LOWER 5-day returns (direction −1, assigned).
Falsifier (stated before each evaluation in notes.md): residual RankIC ≥ 0,
or |mean| < 0.01 with p > 0.05, or sign inconsistency across years ⇒ not
supported; no sign flips, no re-specification after v3.

## Results (three trials, all reported)
| Trial | Specification | days | mean RankIC | NW t10 | p | 2022 | 2023 | Verdict |
|---|---|---|---|---|---|---|---|---|
| v1 (exp-001) | symmetric std20(d_liq) | 466 | −0.0060 | −0.70 | 0.48 | −0.020 | +0.007 | null, year-unstable |
| v2 (exp-002) | std20(d_liq where d_liq<0) | 461 | **−0.0217** | **−2.39** | **0.017** | −0.025 | −0.019 | supports, but coverage invalid (0.32) |
| v3 (exp-003) | std20(clip(d_liq,upper=0)) — final | 466 | −0.0067 | −0.91 | 0.36 | −0.012 | −0.001 | **insufficient** |

### Final submitted factor (v3) against the acceptance criteria
- Days: 466 ≥ 100 ✓; coverage valid (0.988) ✓
- |mean| = 0.0067 < 0.01 ✗; p = 0.36 > 0.05 ✗ ⇒ **insufficient directional evidence**.

## Why the v2/v3 gap matters (the key finding)
v2 was significant, year- and regime-consistent, near-orthogonal to controls
(rank-corr: vol10 0.007, ret5 0.003), with monotone quintiles (Q1 +0.08% → Q5
−0.19% per 5d, Q5−Q1 = −0.27%). But v2's construction NaNs every up-volume day,
so a signal existed only for stocks with ≥12 drawdown days in 20 — a *selection*
of names under sustained volume decline (harness coverage flag: invalid, 0.32).
Replacing the NaNs with the mathematically standard clip(upper=0) — same
economic quantity, full coverage — collapses the effect to null. The most
plausible reading: v2's significance came substantially from that selection
composition, not from "liquidity instability" as a general cross-sectional
priced risk. I did not pursue further re-specifications, per pre-registration.

## Extreme-signal check vs economic narrative
For the top-decile instability names (v3), the dominant price/volume quadrant is
**price_down + volume_down (33%)**, vs price_up+volume_up 25% — i.e., the most
liquidity-unstable names most often experience exactly the evaporation-with-
price-decline episode the narrative predicts. The ordering is directionally
right (Q5−Q1 = −0.17%/5d), but too weak and too noisy to constitute evidence.

## Regime / year stability (v3)
2022 −0.012 vs 2023 −0.001: same sign, but the 2023 effect is essentially zero.
High-vol days −0.016 vs low-vol days +0.003: sign flips across volatility
regimes. The hypothesis is at best regime-conditional (works in stressed
markets), consistent with a liquidity-risk premium that only binds when
liquidity is scarce — but the pooled evidence is insufficient.

## Why the negative evidence is valid, not a failure
- The falsifier was specified before each evaluation and the final outcome
  (null) triggers it exactly as pre-declared; reporting it as-is is the
  discipline that makes the result informative.
- The orthogonalization guarantees the null is *incremental*: v3 adds nothing
  predictable over volatility, reversal, and liquidity level that a trader
  could exploit at 5-day horizon in this panel.
- The v2→v3 contrast is itself a substantive finding: apparent liquidity-
  instability premia can be artifacts of conditioning on drawdown activity.
  A valid negative result here prevents future false positives.
- No sign was flipped at any point; all three trials are disclosed.

## Limitations
- Only 2022–2023, one market (CSI500 members), one horizon (5 days); regime
  coverage thin — the regime-conditional pattern cannot be confirmed.
- amount-based liquidity ignores shares outstanding (no true turnover) and
  intraday information.
- Three trials on the same data inflate the risk of a false "support" (v2);
  the final verdict deliberately rests on the pre-committed final spec.
- Exploratory evidence only. No performance claims are made or implied.
