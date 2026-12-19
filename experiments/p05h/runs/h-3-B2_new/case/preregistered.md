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
