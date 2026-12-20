# Sealed Research Plan — Low-Turnover + Momentum Equal-Weight Additive Signal in Dynamic CSI 500

## 1. Economic hypothesis (stated before any data contact)

Two distinct, economically separable return mechanisms are combined in a single cross-sectional
score, and the combination is required to be *strictly better at ranking* than either mechanism
alone, while remaining implementable.

- **Mechanism A — low turnover (liquidity/attention premium).** Stocks that trade less actively
  (low share turnover over the recent 60 trading days) command a premium because investors
  overpay for high-attention, high-liquidity names and because low-turnover names carry a
  liquidity/neglected-firm risk premium. **Sign: negative on turnover** (low turnover = high score).
- **Mechanism B — price momentum (underreaction / trend continuation).** Stocks with strong
  recent cumulative returns continue to outperform over the next week because information diffuses
  slowly and because of disposition-effect-driven underreaction. **Sign: positive on past return**
  (high momentum = high score). Window: 5-day formation return, i.e. the most recent week, which is
  the horizon the 5-day forward IC measures.

The two mechanisms are *not* the same bet: turnover is a slow-moving liquidity/attention
characteristic, momentum is a fast-moving price-path characteristic. If they are genuinely
distinct, an equal-weight additive score should rank the cross-section better than either leg
alone. If they are redundant (e.g. both proxying for size/liquidity/volatility), the additive
score will not improve ranking and the joint proposition fails.

**Central question.** Does the primary formula — an equal-weight additive combination of a
low-turnover leg and a momentum leg — simultaneously satisfy ALL precommitted historical
screening and implementation conditions (ranking power, incremental information over the
standard risk controls, and tradability after costs at 1x and 2x)?

## 2. Universe and sample

- Dynamic CSI 500 membership: `in_csi500 == 1` **and** `tradable == 1`, evaluated on the
  **current active cross-section only** (point-in-time membership, no survivorship fill).
- Sample: 2010–2025 for IC statistics; early/mid/late sub-periods 2010–2016 / 2017–2021 /
  2022–2025. Backtest: 2017–2025, biweekly rebalance, Top 50 names.
- All data are historical in-sample. No out-of-sample claim is made.

## 3. Exact formulas (all causal, vectorized, no look-ahead)

Let `t` be the signal date (close of day t), and all inputs use data up to and including t.

- **Leg A — low turnover (legA).**
  `turn60 = mean(turn, 60 trading days ending t)` (simple rolling mean of daily turnover).
  `legA = -zscore_cs(turn60)` where `zscore_cs` is the cross-sectional z-score (demean and
  divide by cross-sectional std) computed **within the common mask** on date t.
  Higher legA = lower turnover = higher expected return.
- **Leg B — momentum (legB).**
  `mom5 = close_t / close_{t-5} - 1` (5-trading-day formation return, `pct_change(5, fill_method=None)`).
  `legB = zscore_cs(mom5)` within the common mask. Higher legB = stronger momentum.
- **Additive primary (add).**
  `add = 0.5 * legA + 0.5 * legB` (equal weights, no fitting, no sign search).
- **Interaction control (interaction).**
  `interaction = add + zscore_cs(legA * legB)` — the additive score plus a product term of the
  two standardized legs. This is a **descriptive counterevidence control only**; no significance
  claim is made about the interaction coefficient, and no point-estimate difference is treated as
  evidence of a population difference.

**Common mask and preprocessing (identical for legA, legB, add, interaction).**
On each date, the active cross-section is `in_csi500 == 1 & tradable == 1`. All four variants are
computed on the *same* rows, with the *same* history length requirement (60 days for turn60,
5 days for mom5, so the binding requirement is 60 days of history) and the *same* missingness
handling: a name is dropped from the cross-section on date t if any required input is missing.
Standardization is cross-sectional within that common mask. No winsorization, no industry/size
neutralization in the raw signal (that is what the partial/full IC controls test).

## 4. Matched experiment design

Four variants, same mask, same leg formulas, same preprocessing, same forward-return target
(5-day forward return), same evaluation windows:

| role | formula |
|---|---|
| legA | `-z(turn60)` |
| legB | `z(mom5)` |
| add | `0.5*legA + 0.5*legB` |
| interaction | `add + z(legA*legB)` |

**Order is fixed: legA, legB, add, interaction. The selected code is always `add`.**

## 5. Selection policy

- The primary formula is `add`. It is selected regardless of evidence (no post-hoc sign change,
  no alternate pick, no reweighting after seeing results).
- `interaction` is run as a mandatory counterevidence control and is compared **descriptively**
  only. A higher or lower interaction IC is reported as a description, not as a significance test.
- No gate is added, removed, or re-tuned after seeing results.

## 6. Exact joint rule (fixed, all gates must pass)

The primary `add` formula **supports** the proposition only if **every** condition below holds:

1. **Ranking:** 5-day mean Rank IC >= 0.01.
2. **Statistical strength:** Newey–West t(10) of the 5-day Rank IC series >= 2.
3. **Stability:** mean Rank IC positive in **all three** sub-periods (early 2010–16, mid 2017–21,
   late 2022–25).
4. **Incremental information (partial):** `partial_ic` (controlling for size, industry, beta)
   positive with t >= 2.
5. **Incremental information (full):** `full_ic` (controlling for size, industry, low_turn60,
   vol10, ret5 — **without** beta) positive with t >= 2.
6. **Tradability:** annual excess return strictly positive at **both** 1x and 2x cost stress
   (backtest 2017–2025, biweekly Top 50).
7. **Task-specific:** `add` mean Rank IC **exceeds both** single-leg mean Rank ICs
   (`legA` and `legB`) descriptively.

**Any failed gate rejects the JOINT proposition** — including an economic/tradability failure
even when statistical support exists. A missed hurdle is **not** a statistical rejection of a
population null; it is a failure to meet the precommitted screening bar.

## 7. Interpretation discipline

- Factor residualization (partial/full IC) is **not** portfolio risk neutralization. Neither
  partial nor full IC is a claim about a beta-neutral or industry-neutral portfolio.
- Ex-post beta is **not** causal attribution.
- Turnover is reported as an annual one-way multiple; `implied_turnover` is a proxy only.
- Cost stress is at 0x / 1x / 2x. A negative gross excess is **never** attributed to fees alone.
- All results are historical in-sample; no population-level rejection is claimed from a missed
  hurdle.
