# notes.md — dev_multileg_strat_16y (Tier 4, Multi-Factor Strategy Attribution)

Assigned direction: +1 (higher score => higher 5d forward return). Panel: real 16y CSI500 (2009-2025, 4130 days, 1681 stocks).

## Prior knowledge (KB query at start)
- `fk-p05a-lowturn-vs-momentum-decomp`: standalone low_turn60 IC=0.04068 (NW t=7.31); standalone skip-20 230d momentum IC=0.0049 (t=0.81, insignificant); naive 50/50-style composite DILUTED the strong leg (composite IC 0.0271 < 0.0407). Composite carried corr(log_mv)=0.459, ex-post Beta 0.744. Backtest: ann_excess 6.52%, IR 0.564, turnover 3.64x.
- `fk-p05a-liquidity-instability-decay`: high-turnover liquidity combo falsified — 17.1x turnover, -8.81% net excess at 1x fee, IC decayed to ~0 by 2022-2025.
- Lesson: keep the low-turnover leg dominant; add legs only if they are (a) distinct economic families and (b) not diluting IC; watch turnover and size/beta tilts.

## Pre-registered hypotheses (written BEFORE evaluation)
- H1 (turnover family, core leg): cross-sectional rank of NEGATIVE mean log turnover over 60d (`low_turn60`-style) predicts +5d returns in CSI500. Expect IC ~0.03-0.04, t>5.
- H2 (volatility family): NEGATIVE trailing 60d daily log-return volatility (low-vol anomaly) predicts +5d returns; partially overlapping with turnover family but economically distinct (risk vs liquidity/attention).
- H3 (momentum family): skip-20 230d momentum is weak standalone in CSI500 (KB: t=0.81); use only as a small tertiary leg or turnover-conditioned variant; expect small positive IC.
- H4 (composite): a weighted composite with the low-turnover leg DOMINANT (weights ~0.55/0.30/0.15 for lowturn/lowvol/momentum), cross-sectionally rank-averaged per date, preserves >=90% of the core leg's IC while adding diversification => better net IR and lower turnover in the strategy backtest than the standalone core leg.
- H5 (attribution): composite vs standalone core leg backtests — composite should improve 2x-fee excess and IR without raising turnover materially; disclose ExPost_Beta, size (log_float_mv corr), industry R^2 from receipts.

## Experimental log (appended as I run)
- [planned] E1: evaluate leg A = lowturn60 alone.
- [planned] E2: evaluate composite v1 (0.55 lowturn + 0.30 lowvol + 0.15 mom).
- [planned] E3: refine weights/residualization based on E1/E2 receipts.
- [planned] B1: backtest standalone core leg. B2: backtest composite. Compare receipts.

## Decision rules (pre-committed)
- If composite IC < 0.9x core-leg IC => re-weight toward core or drop the diluting leg.
- If a leg's residual IC (after OLS vs baselines) is negative => drop it.
- Never flip direction; report honest verdicts.
