# Research Notes — CSI500 Cross-Sectional Factor Study

## 0. Environment & constraints
- Panel: dynamic CSI500, 2009–2025, fields per `/data/schema.json` (hfq OHLC, volume, amount, turn,
  pe_ttm, pb_mrq, ps_ttm, float_mv, tradable, in_csi500, industry_id, roe, gross_margin, np_yoy, cfo_per_share).
- Raw market rows are not mounted in `/workspace`; all empirical work goes through the trusted
  `/evaluate.py` (signed receipt) and `/tools/backtest.py` (signed strategy receipt).
- Known prior (KB): `fk-p05a-liquidity-instability-decay` — a liquidity-instability factor had raw RankIC
  -0.042 but incremental IC decayed to -0.0026 (t=-0.69) in 2022–2025 and failed after fees (17x turnover).
  Lesson: (a) avoid high-turnover liquidity-instability rehashes; (b) demand incremental value beyond
  size/vol/reversal/turnover controls; (c) cost stress is decisive.

## 1. Pre-registered hypothesis H1 (registered BEFORE first /evaluate.py call)

**Name:** Fundamental-Quality × Attention-Crowding (QAC) — "cheap-to-own quality, expensive-to-crowd".

**Signal (direction +1, higher = better expected relative return):**
1. `Q` = cross-sectional z-score composite of profitability/earnings quality, all lagged by one reporting
   cycle to respect disclosure timing:
   - `roe` (level), `gross_margin` (level), `np_yoy` (winsorized growth), `cfo_per_share` scaled by
     `float_mv` (cash conversion proxy).
2. `C` = crowding/attention proxy built from *trading* data only, lagged: 20-day mean `turn` relative to
   its own 250-day history (turnover percentile), plus 20-day realized volatility percentile.
3. `V` = valuation sanity: `-log(pe_ttm)` and `-log(pb_mrq)` (cheapness), winsorized.
4. Factor = `z(Q) + 0.5*z(V) - 0.5*z(C)`, then cross-sectional rank-normalized, industry-neutralized
   (demean within `industry_id`), masked to `in_csi500==1 & tradable==1`.

**Economic mechanism (why it should work):**
- In the CSI500 (mid-cap, retail-heavy, high-attention) universe, *crowding* — high turnover and high
  recent volatility — proxies for speculative retail flow that pushes prices above fundamental value and
  is subsequently reversed (attention-driven overpricing; Barberis–Shleifer–Vishny style extrapolation).
- *Quality* (high ROE, stable gross margin, positive earnings growth, strong operating cash flow) is
  under-reacted to because it is slow-moving and requires accounting attention; it also provides a
  fundamental floor that limits downside when crowding unwinds.
- *Cheapness* (low PE/PB) adds a valuation anchor that is negatively correlated with the crowding
  component, so the composite is a "quality-at-a-reasonable-price, not-crowded" long leg.
- The combination should be **low-turnover** (quality and valuation are slow; crowding is measured over
  20d/250d windows and rank-averaged), addressing the KB failure mode of the liquidity-instability factor.

**Falsification criteria (pre-committed):**
- H1 is **rejected** if any of:
  (F1) mean Rank IC (signed, direction +1) < 0.01, or Newey–West t(10) < 2.0 over the full sample;
  (F2) incremental OLS residual IC after controlling for `ret5, vol10, low_turn60, mom_230_20,
       log_float_mv, rolling_beta60` has t(10) < 1.5 (i.e. the signal is just repackaged size/vol/reversal);
  (F3) late sub-period (2022–2025) mean IC < 0.005 or its t-stat < 1.0 (decay, as in the KB prior);
  (F4) biweekly Top-50 backtest 1x-fee annualized excess ≤ 0 with implied annual one-way turnover > 8x
       (cost-dominated).
- H1 is **supported** only if F1–F4 all pass; otherwise the verdict is `insufficient` or `opposes`
  per the contract, and the hypothesis is revised or abandoned (negative results are acceptable).

**Pre-committed controls / counter-experiments:**
- Control A: pure `Q` only (quality without crowding/valuation) — tests whether the crowding overlay adds.
- Control B: pure `-C` only (crowding only) — tests whether quality adds.
- Control C: `Q - C` without valuation.
- Control D: sign-flipped crowding (to confirm the sign of the crowding effect is not an artifact).
- Robustness: sub-period IC (2010–2016, 2017–2021, 2022–2025), baseline rank correlations, implied
  turnover, 0x/1x/2x fee stress.

## 2. Experimental log
(entries appended after each signed receipt)
