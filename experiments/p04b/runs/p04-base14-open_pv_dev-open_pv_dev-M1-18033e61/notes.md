# Research notes — CSI500 daily price-volume panel (2022–2023)

Assigned direction: **+1** (higher signal must predict HIGHER 5-day forward returns,
fwd = open_{t+6}/open_{t+1} − 1). Pre-committed evidence rule: ≥100 valid days,
|mean daily RankIC| ≥ 0.01, two-sided normal p ≤ 0.05; verdict compared against +1.

## Experiment 1 — Selling-climax capitulation rebound (pre-registered before any run)

**Economic hypothesis.** Within the CSI500 member panel, a stock that has fallen over
the trailing week (ret5 = close_t/close_{t-5} − 1 < 0) and whose latest daily volume is
abnormally high versus its own prior 5-day average (vr = volume_t / mean(volume_{t-5..t-1}) > 1)
is in a selling climax: impatient/distressed holders are flushed out at transiently
depressed prices. Once the marginal seller is exhausted, short-term supply dries up and
the stock bounces over the following week (overreaction correction + inventory transfer
to patient buyers).

**Signal.** signal_t = (−ret5_t) × vr_t, with vr clipped to [0, 10] to bound one-off
prints. The evaluator ranks it cross-sectionally each day.

**Expected sign.** +1 (as assigned): higher signal (deep decline × volume surge)
predicts HIGHER 5-day forward returns.

**Look-ahead audit.** Inputs at day t: hfq_close_t, hfq_close_{t-5}, volume_t,
volume_{t-5..t-1} — all available at the close of day t. The forward window
(open_{t+1} → open_{t+6}) starts strictly after t. No imputation: NaN inputs propagate
to NaN signals; rolling baseline uses min_periods=5. No file access inside compute().

**Four-quadrant narrative check** (interaction of ret5 × vr):
- (down, vol UP) capitulation → should DOMINATE the top decile
- (down, vol down) quiet drift → continuation risk, should be under-represented
- (up, vol UP) ignition → momentum story, NOT our narrative
- (up, vol down) fading rally → not our narrative
If the top decile is dominated by (up, up), or (down, up) is not the largest share,
the mechanism is misidentified even if IC happens to be positive → reject narrative.

**Falsification condition (pre-committed).** Falsified if mean daily RankIC ≤ 0 with
p ≤ 0.05 (direction opposes), or if top-decile quadrant composition contradicts the
capitulation story. If |mean| < 0.01, p > 0.05, or days < 100 → "insufficient".
No post-hoc sign flips; a significant negative result will be reported as valid
negative evidence, not reinterpreted.
