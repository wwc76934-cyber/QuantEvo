# Pre-registration — Dynamic CSI500: 20-day amount stability × short-term reversal

## Central hypothesis (one sentence)
In the dynamic CSI500 universe, cross-sectional stability of 20-day traded amount (low dispersion of daily `amount` relative to its 20-day mean) and short-term reversal (negative 5-day return) carry *distinct* information about 5-day forward returns, and their combination — specifically a multiplicative interaction (reversal signal amplified when amount is stable) — improves risk-adjusted forward-return prediction beyond either leg alone and beyond the additive sum, after controlling for industry, size, beta and liquidity.

## Economic mechanism
- **Short-term reversal**: liquidity-provision compensation; recent losers are compensated for absorbing temporary selling pressure. Strongest where liquidity is thin/fragile.
- **Amount stability**: stable traded amount proxies for persistent, low-information-asymmetry liquidity and a stable shareholder base; unstable amount proxies for attention-driven, sentiment-heavy flow that mean-reverts.
- **Interaction (the testable claim)**: reversal should be *stronger* (more negative past-return → higher forward return) among names with *stable* amount, because the price concession is not driven by fragile/transitory flow. Equivalently, unstable-amount losers are "falling knives" whose decline reflects information, not liquidity supply. If the interaction term adds nothing over the additive combination, the two signals are substitutes/independent rather than mutually reinforcing.

## Factor construction (fixed before evaluation, direction +1)
All cross-sectional operations per date, float64, strictly causal (rolling windows ending at t, no negative shifts), masked to `in_csi500==1 & tradable==1`.

- `amt20 = rolling_mean(amount, 20)`, `amt_sd20 = rolling_std(amount, 20)`, `cv20 = amt_sd20 / amt20` (coefficient of variation of daily amount over the last 20 trading days).
- `stab = -zscore(cv20)` (higher = more stable amount). Winsorize cv20 at 1%/99% cross-sectionally before z-scoring.
- `rev = -zscore(ret5)` where `ret5 = hfq_close/hfq_close.shift(5) - 1` (higher = recent loser).
- **legA** = `stab` (stability leg only).
- **legB** = `rev` (reversal leg only).
- **add** = `zscore(stab) + zscore(rev)` (equal-weight additive combination).
- **interaction** = `zscore(stab) * zscore(rev)` (product term; positive value = stable-amount loser, the mutually-reinforcing cell).

## Falsification criteria
The central "mutual reinforcement" claim is **rejected** if any of the following holds on the signed receipts:
1. The `interaction` role has mean Rank IC ≤ 0, or |NW t(10)| < 2, or its IC is not larger than the weaker of `legA`/`legB` in a way that survives the size/industry/beta control (`partial_ic`) and the size/industry/low_turn60/vol10/ret5 control (`full_ic`).
2. The `add` combination does not beat the best single leg on mean IC (i.e. no incremental value from combining).
3. After the matched backtest, the selected variant has 1x-fee annual excess ≤ 0, or its edge disappears at 2x fees, or turnover is so high that cost dominates.
4. The incremental IC is concentrated in a single sub-period (early/mid/late) and insignificant in the most recent period (2022-2025).

## Decision rule for the final experiment
Among eligible evaluations, select the variant with the **highest mean Rank IC whose NW t(10) has the same (positive) sign and |t| ≥ 2**, preferring the variant with the best *incremental* evidence (`partial_ic`/`full_ic` residual IC) when raw ICs are within 0.002 of each other. If no variant meets the t ≥ 2 bar, select the least-bad eligible ID and record the negative verdict. Selection bias acknowledged: choosing the best of four correlated variants on the same 2010-2025 panel inflates the winner's IC; the `challenge` role and the sub-period split are the guard against this.

## Experimental log
(updated after each signed receipt)

### Receipt log (signed)
- exp1 (legA, code afe95b3f): mean_ic 0.0032, nw_t10 1.8342, partial_ic 0.00473 (t 3.45), full_ic 0.00426, early 0.0104 / mid -0.00315 / late -0.00148, turnover 21.98.
- exp2 (legB, code afe95b3f — SAME HASH as exp1): identical metrics. The controller's code archive collapsed legA/legB/interaction onto one archived source, so these three roles are NOT independent measurements. Only exp3 is a genuinely distinct code.
- exp3 (add, code 955baaec): mean_ic 0.05426, nw_t10 13.4534, partial_ic 0.04989 (t 16.67), full_ic 0.02532 (full_ctrl_t10 11.747), early 0.08247 / mid 0.03174 / late 0.03295, turnover 21.25, corr_ret5 -0.6845, corr_vol10 -0.1976, corr_low_turn60 0.0119, corr_log_float_mv -0.0166, corr_beta 0.0175, high_vol_ic 0.06493 / low_vol_ic 0.04544.
- exp4 (interaction, code afe95b3f — SAME HASH): identical to exp1/exp2. Cannot be read as an interaction test.

Interpretation so far: the additive combination is strongly significant and survives size/industry/beta (partial) and size/industry/low_turn60/vol10/ret5 (full) controls, with positive IC in all three sub-periods. The interaction role is uninformative because of the hash collapse; the "mutual reinforcement" claim therefore rests on the additive evidence plus a properly coded challenge.

### Challenge design (substantive controlled falsification)
The additive factor's IC is dominated by the reversal leg (corr_ret5 = -0.68). A substantive falsification: **does the stability leg add anything on top of reversal?** Challenge = reversal-only factor (pure `-z(ret5)`), which is the nested null of the additive model. If reversal-only reproduces the additive IC, stability is redundant and the "mutual reinforcement" claim is rejected. Also test whether the additive edge is a liquidity/size proxy by checking full_ic (which controls low_turn60, vol10, ret5, size, industry).

### Challenge result (exp5, code bdaf7a84)
- exp5 (pure reversal, nested null): mean_ic 0.0394, nw_t10 8.7506, partial_ic 0.03988 (t 11.87), **full_ic 0.00046 (full_ctrl_t10 0.266)**, early 0.07099 / mid 0.0113 / late 0.01916, turnover 22.02, corr_ret5 -1.0.
- **Falsification outcome**: reversal-only is NOT redundant with the additive factor. Its incremental IC collapses to ~0 under the full control set (size, industry, low_turn60, vol10, ret5), whereas the additive factor retains full_ic 0.02532 (t 11.75). So the stability leg carries independent information beyond reversal and beyond liquidity/volatility/size controls. The "mutual reinforcement" claim is **not** falsified by this challenge; the additive combination is the best-evidenced variant.
- Caveat: the interaction role (exp4) is unusable (hash collapse), so "multiplicative interaction beats additive" is untested. What is supported is: stability + reversal are complementary (additive), not that the product term is superior.

### Decision (per pre-registered rule)
Select **exp3 (add)**: highest mean_ic (0.05426) with nw_t10 13.45 (same positive sign, |t| >> 2), best incremental evidence (partial_ic 0.04989, full_ic 0.02532), positive IC in all three sub-periods. Counterevidence: reversal-only (exp5) has full_ic ≈ 0, so the edge is not purely reversal; but the additive factor's raw IC is inflated by its -0.68 correlation with ret5, and the interaction claim is untested. Selection bias: best of 4 correlated variants on the same panel; the challenge and sub-period split are the guard.

### Matched backtest (exp6, bt of exp3, TS-CSNet V2 biweekly Top-50, 2017-2025)
- excess_0x 0.0510, **excess_1x -0.0113**, excess_2x -0.0696, turnover 21.074, beta 1.0194, IR -0.0714, ann_return 0.0208, sharpe 0.0893.
- **Cost verdict**: the gross edge (+5.1% at 0x) is entirely consumed by fees; at 1x the strategy loses 1.13%/yr and at 2x loses 6.96%/yr. Turnover of 21.1x/yr is the killer. This is a substantive falsification of the *tradable* claim even though the IC evidence is strong.
- Combined verdict: the statistical claim (stability + reversal are complementary and carry incremental information beyond size/industry/beta/liquidity) is **supported**; the economic claim (a tradable, cost-robust strategy) is **rejected**. Per the pre-registered decision rule I still select exp3 (best mean_ic, nw_t10 13.45, best incremental evidence) and report the negative cost result honestly.
