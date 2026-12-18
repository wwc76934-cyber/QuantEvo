# Research Notes — Low Turnover × Momentum in CSI500 (2009–2025)

## 0. Scope & data
- Panel: dynamic CSI 500 constituents, 2009–2025, fields per `/data/schema.json`
  (`hfq_open/close/high/low`, `volume`, `amount`, `turn`, `pe_ttm`, `pb_mrq`, `ps_ttm`,
  `float_mv`, `tradable`, `in_csi500`, `industry_id`, `roe`, `gross_margin`, `np_yoy`, `cfo_per_share`).
- Universe mask: `in_csi500 == 1 & tradable == 1`. All signals strictly causal (no negative shifts,
  no full-sample statistics).
- Prior KB: one verified historical falsification (`fk-p05a-liquidity-instability-decay`) — a
  liquidity-instability factor that decayed post-2021 and failed after fees. Lesson: demand
  incremental IC after controls AND net-of-cost viability; do not trust raw IC alone.

## 1. Pre-registered hypotheses (written BEFORE any `/evaluate.py` call)

### H1 — Low turnover standalone
Low-turnover (low `turn`, averaged over 20–60d) stocks earn positive cross-sectional excess
returns in CSI500. Mechanism: investor overconfidence / attention-driven trading (Barberis-Odean),
and liquidity-provision premium; high-turnover stocks are overpriced.
- Direction: +1 on `-turn` (i.e. factor = low turnover).
- Falsification: Rank IC (mean) not positive at p<=0.05, or incremental IC after controlling for
  size/beta/liquidity/industry collapses to ~0.

### H2 — Momentum standalone
12-1 momentum (`close/close.shift(20) - 1` over ~230d, skipping last 20d) earns positive excess
returns in CSI500. Mechanism: underreaction / information diffusion.
- Direction: +1 on momentum.
- Falsification: mean Rank IC <= 0 or insignificant; or incremental IC after controls ~0.

### H3 — Simple additive combination
`z(-turn) + z(mom)` improves on either leg alone (diversification of two weakly-correlated
premia). Falsification: combo IC not better than best leg, or incremental IC after controls ~0.

### H4 — Interaction (low turnover × momentum)
The *interaction* carries independent information: momentum is stronger among low-turnover
(low-attention, underreaction) stocks; high-turnover momentum is crowded/overreaction and
reverses. Test both a multiplicative interaction and a conditional (momentum within low-turn
tercile) construction.
- Falsification: interaction term insignificant after controls, or its IC is explained by the
  two main effects (i.e. no incremental value over additive).

### H5 — Residualization vs. risk-neutralization distinction
Cross-sectional OLS residualization of the factor on {log float_mv, rolling_beta60, turn/amount
liquidity, industry dummies, vol10, ret5} removes *statistical* exposure but does NOT equal
portfolio-level risk neutrality. We will report both: (a) residual IC from `/evaluate.py`
(statistical control), and (b) realized ex-post beta / size / industry tilts from the backtest
(actual holdings). A factor can have high residual IC yet large realized bets.

## 2. Decision rules
- Keep a variant only if: residual (controlled) IC is significant (|t|>2) AND backtest net
  excess at 1x fee is positive AND turnover is not so high that 2x fee destroys it.
- Report negative results honestly; stop and document if falsified.
- Never flip direction post-hoc; encode sign in code.

## 3. Experimental log
(entries appended after each receipt)
