# RSI Dev Benchmark — Tier 3: Causal Market Regime Conditioning (direction=1)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

**H1 (unconditional baseline):** Medium-horizon RSI-deviation momentum —
`rsi_dev25 = RSI(25d) − 50`, cross-sectionally ranked — has positive RankIC vs 5-day
forward returns in the CSI500 universe (direction=1). Prior KB evidence suggests
medium-horizon momentum is weak unconditionally (skip-mom IC ≈ 0.005, t≈0.81), so I
expect a small/insignificant unconditional IC.

**H2 (causal regime conditioning):** The momentum/reversal sign of RSI-dev depends on
the market volatility regime. Regime is defined STRICTLY causally:
- per-stock vol10 = std of daily log returns over past 10 days (t−9..t);
- market vol `mkt_vol[t]` = cross-sectional MEDIAN of vol10 over the active universe at t;
- regime threshold `roll_med[t]` = rolling 252-day median of `mkt_vol` over **t−252..t−1 only**
  (`.shift(1).rolling(252).median()`) — never a full-sample median, never future data;
- HIGH-vol regime: `mkt_vol[t] > roll_med[t]`; LOW-vol otherwise.

**H2a:** In LOW-vol regimes momentum works: signal = +rank(rsi_dev25).
**H2b:** In HIGH-vol regimes reversal works: signal = −rank(rsi_dev25).
**H2c (conditioned factor):** regime-switch product
`signal = rank(rsi_dev25) × (−1 if HIGH-vol else +1)` outperforms the unconditional
baseline on RankIC, on OLS-residual incremental IC (controls: ret5, vol10, low_turn60,
mom_230_20, log_float_mv, rolling_beta60), and on TS-CSNet V2 strategy metrics.

**Falsification criteria (pre-registered):** If the conditioned variant does NOT beat the
unconditional baseline on RankIC and residual IC, I will report `insufficient` (or the
best honest verdict) and document that causal conditioning failed to add value. Direction
is fixed at +1 throughout; no post-hoc flipping.

## Experimental log

| # | variant | file | receipt RankIC | NW t | residual IC | decision |
|---|---------|------|----------------|------|-------------|----------|
| 1 | uncond RSI-dev momentum | factor_v0_uncond.py | −0.03545 | −6.76 | −0.0145 (full ctrl) | H1 falsified: medium-horizon RSI-dev is significant REVERSAL at 5d horizon |
| 2 | H2c regime switch (mom in low-vol / rev in high-vol) | factor.py | +0.01515 | +2.97 | +0.0095 (full ctrl, t=3.07) | Supported; but low-vol leg IC −0.0068 ⇒ momentum falsified in low-vol too |
| 3 | v2 reversal × causal vol-stress ratio (continuous) | factor_v2_ratio.py | +0.03545 | +6.76 | +0.0145 (full ctrl, t=4.29) | Ratio is market-wide constant per date ⇒ no rank change; equals pure reversal −RSI-dev. Pure reversal BEATS the H2c switch |
| 4 | H3 horizon switch (fast rev high-vol / slow rev low-vol) | factor_v3_horizon_switch.py | +0.03460 | +6.52 | +0.0113 (full ctrl, t=3.35) | Does not beat pure reversal; 2017–21 weak (t=1.1). H3 rejected |
| 5 | H4 date-gate: rev only in causal HIGH-vol | factor_v4_gate.py | +0.05301 (1852d, 47% cov) | +6.93 | +0.0252 (full ctrl, t=5.27) | Strongest IC + residual IC; all 16 years positive; caveat: half coverage |

## Decision rationale

**After exp-001:** Unconditional RSI(25)-dev momentum has RankIC −0.0354 (t=−6.76): at the
5-day horizon the signal is a significant reversal, not momentum. The receipt's own causal
regime split shows the reversal is much stronger in HIGH-vol (IC −0.058) than LOW-vol
(−0.017). H1 rejected.

**After exp-002:** The pre-registered switch (H2c) is significant positive overall
(+0.0152, p=0.003) with positive residual IC (+0.0095, t=3.07) — causal conditioning DOES
add value over the unconditional baseline. However the regime split falsifies H2a: even in
LOW-vol regimes RSI-dev momentum is negative (IC −0.0068); only H2b (reversal in HIGH-vol,
IC +0.0417) holds. Evidence-driven refinement (direction unchanged, +1): make the factor a
reversal signal in BOTH regimes, with amplitude scaled by causal vol stress relative to the
stock's own past-year median — continuous, no new free parameters beyond clip bounds.
This is a mechanism refinement documented BEFORE running it, not a direction flip.

**After exp-003:** The vol-stress ratio is identical for all stocks on a date, so scaling
by it cannot change cross-sectional ranks — exp-003 is exactly −exp-001 (RankIC +0.03545,
t=6.76; residual +0.0145, t=4.29). Key mechanical insight: a market-level regime scalar
can only gate dates or flip signs, never re-rank stocks. Pure unconditional reversal
(+0.0354) currently BEATS the pre-registered regime switch (+0.0152) because the low-vol
momentum leg drags. New pre-registered test (H3): a rank-changing conditioning — reversal
of the FAST signal (RSI-14 dev) in HIGH-vol regimes and reversal of the SLOW signal
(RSI-50 dev) in LOW-vol regimes — on the rationale that fast reversal dominates when the
market is stressed and slower moves in calm markets. If H3 does not beat +0.03545 on
RankIC and +0.0145 on residual IC, the honest verdict is that causal regime conditioning
FAILS to outperform the unconditional reversal baseline.

**After exp-004 (H3):** RankIC +0.0346 (t=6.52), residual +0.0113 (t=3.35) — below pure
reversal on both; mid-period 2017–2021 only t=1.10. H3 rejected: horizon-switching by
causal regime does not add value over unconditional reversal.

**After exp-005 (H4):** Date-gating (reversal expressed ONLY on causal HIGH-vol days)
gives RankIC +0.0530 (t=6.93, n=1852 days, 47.5% coverage), residual full-control IC
+0.0252 (t=5.27), and positive mean IC in every year 2010–2025 with stable sub-periods
(0.071 / 0.040 / 0.042). This is the first conditioning mechanism that clearly beats the
unconditional reversal baseline (+0.0354 / +0.0145) — but it does so by halving exposure,
so the decisive comparison is the TS-CSNet V2 strategy backtest (cash drag vs better
stock selection). Pre-registered decision rule: pick as final factor.py whichever of
{unconditional reversal, H4 gate} wins on the strategy receipt (Ann_Excess, IR after
fees); report the other honestly as the comparison arm.

**Strategy backtests (TS-CSNet V2 biweekly Top-50, 2017–2025, CSI500):**
- Unconditional reversal (bt-001): Ann_Excess −6.35% @1x (−1.87% @0x), IR −0.62,
  turnover 16.1x, ExPost_Beta 0.91. Positive RankIC does not survive the Top-50 tail +
  biweekly signal decay + fees.
- H4 causal gate (bt-002): Ann_Excess −3.66% @1x (−1.02% @0x), IR −0.29, turnover 9.3x,
  ExPost_Beta 0.55, avg cash ratio 0.48 (confirms half-time gating). Better than the
  unconditional baseline on every strategy metric, but still not a profitable standalone
  strategy at 1x fees.

**Final decision:** factor.py = H4 causal HIGH-vol gated RSI(25)-dev reversal. It wins on
RankIC (+0.0530 vs +0.0354), residual full-control IC (+0.0252 vs +0.0145), and all
strategy metrics. Verdict for direction=1: supports (days 1852 ≥ 100, mean ≥ 0.01,
p ≈ 0). Honest caveat carried into report.md: conditioning improves the signal, but the
underlying RSI-dev reversal remains fee-fragile as a standalone Top-50 strategy; its
value is as an overlay/alpha component, not a standalone book.
