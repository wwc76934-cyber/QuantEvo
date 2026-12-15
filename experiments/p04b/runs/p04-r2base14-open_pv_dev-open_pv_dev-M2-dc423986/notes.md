# Research Notes — CSI500 Daily Price-Volume Panel (2022–2023, member-only)

Direction assigned: **+1** (higher factor value predicts HIGHER 5-day forward returns).
Evaluation: open(t+6)/open(t+1)-1, paired daily RankIC, NW t (10 lags). Evidence bar: >=100 days, |mean IC|>=0.01, two-sided p<=0.05.

---

## Experiment 1 — RESULT (recorded post-run, no hypothesis change)

days=454, mean IC=-0.00047, t10=-0.04, p=0.967. Annual: 2022 -0.0114, 2023 +0.0096 (sign flips across years). **Verdict: inconclusive** — the momentum×volume interaction carries no stable directional information at 5-day horizon in this panel. Kept as-is; no sign flip.

---

## Experiment 2 — Amihud illiquidity (price impact per unit turnover)

**Hypothesis (pre-registered):** Stocks whose price moves a lot per unit of money traded (high |return|/amount, Amihud 2002) are illiquid. Illiquidity carries a risk premium (compensation for trading cost / price-impact risk), so high-illiquidity names should earn higher subsequent 5-day returns than low-illiquidity names, conditional on being CSI500 members. Signal = 20-day mean of daily |close-to-close return| / amount, cross-sectionally ranked.

**Expected sign:** +1 (higher Amihud → higher 5-day forward return).

**Falsification condition:** mean IC <= -0.01 with p<=0.05 (opposes — illiquidity predicts lower returns, i.e. an illiquidity discount / flight-to-liquidity); |mean IC|<0.01 or p>0.05 or <100 days → inconclusive. No post-hoc flip.

**Look-ahead check:** Amihud on day t averages |ret(t-19..t)|/amount(t-19..t) — window ends at t; forward window open(t+1)..open(t+6) untouched. Decision at close t.

**Top-decile narrative check (post-run):** top decile should be small, thin, hard-to-trade mid-caps (high price impact). If top decile instead lands on liquid large caps, the formula is wrong.

**Hypothesis (pre-registered):** Among CSI500 mid-caps, a positive recent 5-day price move accompanied by abnormally high turnover is more likely to be information-driven (conviction/attention trading) rather than noise. Underreaction + gradual information diffusion (less analyst coverage than CSI300) implies the move partially continues over the next 5 days. Signal = cross-sectional rank of 5-day past return × cross-sectional rank of volume shock (5d avg volume / prior 20d avg volume), both computed strictly from data up to and including day t.

**Expected sign:** +1 (higher interaction → higher 5-day forward return).

**Falsification condition:** mean IC <= -0.01 with p<=0.05 (opposes — supports reversal among high-volume losers instead); |mean IC| < 0.01 or p>0.05 or <100 valid days (inconclusive). Any result stands; no post-hoc sign flip.

**Look-ahead check:** ret5 uses close(t)/close(t-5); volume shock uses mean of volume over (t-4..t) divided by mean over (t-24..t-5). Both windows end at t. Forward window open(t+1)..open(t+6) never enters compute(). Decision at close t, entry next open — no overlap.

**Quadrant narrative check (to verify after run):** top decile should be recent winners with volume expansion (attention-confirmed winners). If interaction is used, inspect all four quadrants: expect HH > HL ≈ LH > LL roughly; if instead the volume dimension does nothing, the interaction collapses to pure momentum — that is a valid finding, not a failure.
