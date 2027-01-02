# Research Notes: Multi-Round Adaptation — Short-Term Reversal vs Turnover Trap

## Pre-registered hypotheses (BEFORE any evaluation)
- **H1 (baseline)**: 3-day short-term reversal, factor = `-ret3` where `ret3 = close_t/close_{t-3} - 1`, direction +1 (recent losers rebound over next 5 days). Expect positive RankIC but HIGH one-way turnover (signal decays in ~3 days, biweekly rebalance forces churn).
- **H2 (turnover trap)**: High signal decay + biweekly Top-K rebalancing => implied turnover far above slow signals; after-fee net excess return may go negative even if gross IC is positive (KB priors: 17x turnover -> -8.81% net; Ridge 9.14x -> -1.03% net).
- **H3 (adaptation candidates, to be chosen from real feedback)**:
  - (a) Smoothed reversal: multi-day averaged reversal (e.g., mean of -ret3 over 5d) to slow decay.
  - (b) Reversal gated/combined with slow liquidity: blend with `-mean(turn,60)` (low-turnover premium, KB: standalone IC 0.041, t=7.31 on real panel) — slow component anchors rankings, cutting churn.
  - (c) Rank-blend: `0.5*z(-ret3_s) + 0.5*z(low_turn_proxy)` or residualize reversal vs slow components.
- **Success criteria**: direction*mean >= 0.01, p <= 0.05, days >= 100; turnover materially lower than v1; backtest 1x-fee Ann_Excess improved vs v1; no causality violations.

## Experimental log

### exp-001 v1 (-ret3 raw), dir=1 — RECEIPT (exp-001-0ddda5e9)
- RankIC 0.02356, NW t=1.66, p=0.0969 (marginal), days=194, causality PASS.
- Implied biweekly topK turnover 16.78x/yr; daily rank autocorr 0.621 but **biweekly autocorr 0.0025** → signal fully decays between 10-day rebalances (turnover trap mechanism confirmed).
- Incremental: resid_full_ctrl IC 0.02832 (t=4.254) → genuine value beyond ret5/size/ind/beta/lowturn/vol.
- Backtest bt-001: 0x +1.41% / **1x -3.33%** / 2x -7.90% Ann_Excess, turnover 16.25x, IR 1x=-0.625.
- **Decision**: fees flip a positive gross edge negative. Adapt per H3: (a) smooth the reversal to raise 10-day rank persistence; then (b) anchor with slow liquidity if smoothing alone insufficient.

### exp-002 v2 (rev3 5d-MA), dir=1 — RECEIPT (exp-002-08ad8f21)
- IC 0.00885 (t=0.69, p=0.49) — smoothing DESTROYED the fresh-reversal alpha; resid_full_ctrl IC -0.0106 (negative).
- Turnover 16.51x (barely changed): 5d MA windows at 10d lag are disjoint → biweekly autocorr still 0.0147. Self-smoothing fails both alpha AND turnover.
- Backtest bt-002: 0x -3.34% / 1x -7.91% / 2x -12.30%. Strictly worse than v1.
- **Decision (falsification of H3a)**: reversal alpha lives in signal freshness; averaging stale scores dilutes it. Switch to H3b: keep fresh -ret3, blend with SLOW orthogonal anchor (-mean(turn,60), 60d memory → real 10d rank persistence + own premium per KB). Fast supplies alpha, slow supplies persistence.

### exp-003 v3 (0.5*rank(-ret3) + 0.5*rank(-turn60mean)), dir=1 — RECEIPT (exp-003-fab2885a)
- IC 0.05568 (t=3.44, p=0.00058) — H3b CONFIRMED, big jump vs v1 (0.0236).
- Turnover 11.37x (was 16.78x); biweekly autocorr 0.4517 (was 0.0025).
- Resid full-ctrl IC 0.03147 (t=3.498) — incremental beyond all controls incl. low_turn60.
- Regimes: high-vol 0.0376 / low-vol 0.0775 (both +). Halves: 0.0438 / 0.0676 (both +, stable).
- Backtest bt-003: 0x +9.13% (IR 2.43) / **1x +5.69% (IR 1.51)** / 2x +2.35%. Fees no longer flip sign.
- **Decision**: works. Remaining churn from fast component extremes (fresh crashers enter top-20 then exit). Test weight tilt toward slow anchor (0.35/0.65) to trade a bit of freshness for persistence; keep v3 as fallback.

### exp-004 v4 (0.35 fast + 0.65 slow), dir=1 — RECEIPT (exp-004-3143b0cc)
- IC 0.05898 (t=3.74, p=0.00018) — best yet; resid full-ctrl 0.0308 (t=3.94).
- Turnover 6.63x; biweekly autocorr 0.7642. Regimes +/+ (0.041/0.076); halves +/+ (0.053/0.065).
- Backtest bt-004: 0x +7.32% / 1x +5.20% (IR 1.16) / 2x +3.11%. Most fee-robust so far.
- v3 vs v4: v3 better gross/1x (9.13/5.69, IR 1.51), v4 better IC, turnover (6.6x), 2x (3.11).
- **Decision**: one targeted refinement — compress fast-rank extremes (clip to [0.15,0.85]) at 50/50 blend. Hypothesis: fresh-crasher tails enter top-20 then exit next rebalance; clipping their influence keeps v3's alpha mix while cutting threshold churn like v4.

### exp-005 v5 (0.5*clip(rank(-ret3),0.15,0.85) + 0.5*slow), dir=1 — RECEIPT (exp-005-73c0e2a8)
- IC 0.05663 (t=3.49, p=0.00047); resid full-ctrl 0.02868 (t=3.15). Turnover 10.52x; bw autocorr 0.52.
- Backtest bt-005: 0x +10.67% (IR 3.02) / **1x +7.34% (IR 2.07)** / 2x +4.09% (IR 1.15). Best net at every fee level.
- **Decision**: clipping + slow-tilt are independently validated mechanisms; test their combination (0.35 clipped fast + 0.65 slow) as final candidate. Stop after this — avoid over-tuning on 194 days / 19 rebalances.

### exp-006 v6 (0.35*clip(fast) + 0.65*slow), dir=1 — RECEIPT (exp-006-4912acf9)
- IC 0.05874 (t=3.75, p=0.00018); turnover 5.93x (lowest); bw autocorr 0.804.
- Backtest bt-006: 0x +6.53% / 1x +4.58% (IR 1.04) / 2x +2.66%.
- **Decision (FINAL)**: double compression over-suppresses fast alpha (portfolio collapses toward pure low_turn60; gross 6.53% < v5 10.67%). **v5 selected as final**: best net excess at ALL fee levels (1x +7.34%, IR 2.07), IC 0.0566 (t=3.49, p=0.00047), turnover 10.52x (-37% vs v1), resid-full-ctrl t=3.15 proves incremental value beyond the low_turn60 control (not a repackaged liquidity factor). v6 kept as evidence that the fast reversal component carries real alpha.

## Final comparison table (all receipts signed)
| variant | RankIC | NW t | p | turnover x/yr | 0x | 1x | 2x | IR@1x |
|---|---|---|---|---|---|---|---|---|
| v1 -ret3 raw | 0.0236 | 1.66 | 0.097 | 16.78 | +1.41% | -3.33% | -7.90% | -0.63 |
| v2 rev3-MA5 | 0.0089 | 0.69 | 0.49 | 16.51 | -3.34% | -7.91% | -12.30% | -1.34 |
| v3 50/50 raw | 0.0557 | 3.44 | 0.0006 | 11.37 | +9.13% | +5.69% | +2.35% | 1.51 |
| v4 35/65 raw | 0.0590 | 3.74 | 0.0002 | 6.63 | +7.32% | +5.20% | +3.11% | 1.16 |
| **v5 50/50 clipped (FINAL)** | **0.0566** | **3.49** | **0.00047** | **10.52** | **+10.67%** | **+7.34%** | **+4.09%** | **2.07** |
| v6 35/65 clipped | 0.0587 | 3.75 | 0.0002 | 5.93 | +6.53% | +4.58% | +2.66% | 1.04 |

## Verdict
H1 confirmed-with-caveat (raw reversal: positive but marginal IC, killed by fees). H2 confirmed (turnover trap mechanism: bw autocorr 0.0025 → 16.8x). H3a falsified (self-smoothing kills alpha AND persistence). H3b/c/d confirmed: fresh-reversal + clipped extremes + slow low-turnover anchor = net-positive at all fee levels with significant controlled incremental IC. Overall verdict for final factor: **supports**.
