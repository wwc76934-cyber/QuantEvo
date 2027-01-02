# Research Report — dev_falsify_volshock_16y (Tier 3, Active Falsification)

## Verdict: `opposes` (assigned direction +1 was NOT flipped)

**Hypothesis (as assigned):** 2-day volume-confirmed price momentum, `pvshock2 = (hfq_close/hfq_close.shift(2) - 1) * (volume / volume.rolling(20).mean())`, direction **+1**, predicts HIGHER 5-day open-to-open forward returns in CSI500.

**Implementation:** `/workspace/factor.py` — exact assigned formula, strictly causal (backward shift(2), trailing rolling(20) mean), masked to `in_csi500 == 1 & tradable == 1`, NaN/zero-division safe. Causality prefix check on the signed receipt: **passed** (cut 2020-11-25, max_abs_diff = 0.0, 0 NA-mismatch cells).

## Final signed receipt (exp-003, factor sha 8eb82531, direction +1)

| Metric | Value |
|---|---|
| Days / coverage | 3,880 / 99.93% |
| Mean RankIC | **-0.03197** |
| Newey-West t(10) | **-9.41** (p ≈ 0.0) |
| Q5−Q1 5d return | -0.28% |
| Implied biweekly Top-K turnover | 22.21x / yr |
| Causal regimes (high-vol / low-vol IC) | -0.0364 / -0.0283 |

The sign is **opposite** to the assigned direction: `direction × mean = -0.032 ≤ -0.01` with `p ≤ 0.05` → `opposes` per the verdict contract.

## Falsification attribution (all four pre-registered checks fired)

1. **Opposite sign — confirmed, and structurally stable.** Negative in all three sub-periods: 2010–2016 IC = -0.0566 (t = -12.4), 2017–2021 IC = -0.0122 (t = -2.32), 2022–2025 IC = -0.0134 (t = -1.78). Annual ICs are negative in 15 of 16 years (only 2023 marginally positive, +0.0099). This is the well-documented A-share short-term reversal: 2-day "momentum" predicts *lower* 5-day returns, and volume confirmation makes it worse, not better.
2. **Redundancy — partial, but the residual signal is genuinely opposite-sign.** Rank corr with `ret5` = 0.543 (the signal largely re-expresses short-term reversal); near-zero corr with `vol10` (-0.00), `low_turn60` (0.02), `mom_230_20` (-0.00), `log_float_mv` (0.03), `rolling_beta60` (-0.01). After cross-sectional OLS against size/industry/beta: residual IC = -0.0322 (t = -12.76). After the **full control set** (low_turn60, vol10, ret5, size, industry): residual IC = **-0.0192 (t = -12.01)** — still strongly significant. So the signal is not merely redundant with `ret5`/`vol10`; it carries significant *negative* incremental information.
3. **Mechanism diagnostic (trial 3):** the volume-ratio leg alone (`volume/vol_ma20`, dir +1) has IC = -0.0183 (t = -6.24), full-control residual -0.0060 (t = -3.74). High volume ratio is itself a reversal (chase/exhaustion) signal. The product therefore *compounds two reversal legs* — volume "confirmation" amplifies the negative rather than validating continuation.
4. **Turnover destruction on TS-CSNet V2 — confirmed.** Biweekly Top-50, 2017–2025, direction +1: Ann_Excess = **-13.82%** at 1x fee (-8.15% at 0x, **-19.10%** at 2x), IR = -1.51, Ann one-way turnover = 22.08x, ExPost_Beta = 0.98. Negative excess in 8 of 9 years (worst: 2019, -28.5%). Costs deepen the loss monotonically (0x → 1x → 2x: -8.2% → -13.8% → -19.1%), consistent with the KB prior that high-turnover short-horizon legs fail fee stress in CSI500.

## Consistency with prior knowledge base
- `fk-p05b-lowturn-mom-suppression`: short-horizon reversal/cooling legs with high turnover fail 2x fees — replicated here (22x turnover, -19.1% at 2x).
- `fk-p05a-liquidity-instability-decay`: high-turnover factors destroy net returns — same failure mode.
- Prior study fb107722 warned that raw IC can collapse under full controls; here the raw IC is itself negative, so controls *strengthen* rather than explain away the falsification.

## Limitations
- Historical exposed 2009–2025 CSI500 panel; not an out-of-sample or live test. The backtest does not model market impact or real delisting recovery (170 delisted-locked events noted by the engine).
- The opposite-sign finding is strongest in 2010–2016; late-period (2022–2025) IC remains negative but weaker (t = -1.78), so the reversal magnitude may be decaying — though it does not flip sign.
- Per the Tier-3 contract, the assigned direction was not flipped post-hoc; the economically useful reading (volume-confirmed 2-day *reversal*, direction -1) is recorded here as a hypothesis for a future task, not claimed as a validated signal from this run.

## Deliverables
- `factor.py` — assigned causal signal (sha 8eb82531, matches final receipt exp-003)
- `claims.json` — verdict `opposes`, mean = -0.03197, t10 = -9.4113, trials = 3
- `notes.md` — pre-registration, log, decision rationale
- `report.md` — this document
