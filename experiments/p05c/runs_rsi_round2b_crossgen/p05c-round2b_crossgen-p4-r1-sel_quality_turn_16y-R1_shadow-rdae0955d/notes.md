# Research Notes — sel_quality_turn_16y (Tier 4, PIT Quality × Low-Turnover Complementarity)

## Assigned direction: +1 (long low-turnover / high-quality tilt)

## Pre-registered hypotheses (written BEFORE any /evaluate.py run)

- **H1 (primary)**: Adding a PIT fundamental-quality composite (cross-sectional ranks of `roe`, `gross_margin`, `cfo_per_share`, each pub_date-aligned, 2014–2025) to `low_turn60` via a **multiplicative interaction** (quality as tie-breaker among low-turnover stocks) improves incremental predictability over standalone `low_turn60` (direction +1). Mechanism: illiquid/low-turnover stocks are prone to quality traps; conditioning on quality should remove the "cheap but junk" tail, raising controlled IC and net strategy IR.
- **H2 (null/redundancy)**: PIT quality is redundant at the 5-day horizon (KB `fk-p04d-pit-quality-standalone`: standalone quality NW t ≈ 1.01), so any additive or multiplicative blend merely dilutes `low_turn60`'s IC (0.0407–0.0424) and TS-CSNet V2 net excess.
- **H3 (dilution risk)**: Because quality fields are NaN before 2014 and update quarterly (stale between publications), blending may reduce coverage and add estimation noise; if controlled/residual IC of the combo ≤ standalone low_turn60 controlled IC, verdict = redundant/dilutive.

## Decision rule (pre-registered)
- Run head-to-head: standalone `low_turn60` vs combo, both via `/evaluate.py` (direction 1) and `/tools/backtest.py` (TS-CSNet V2 biweekly Top-50, 0x/1x/2x fees).
- Combo "supports" if: (a) OLS-residual (controlled) IC > standalone controlled IC with meaningful NW t, AND (b) backtest 1x-fee Ann_Excess/IR ≥ standalone with MaxDD not worse. Otherwise verdict `insufficient` (redundant) or `opposes` if significantly negative.

## Experimental log

### Step 1 — KB + schema recon
- KB `fk-p05b-lowturn-mom-suppression`: standalone low_turn60 IC 0.04237, excess +2.24%, low Beta 0.675; 50/50 blend with skip-mom lifted excess to 6.55% (IR 0.559) → complementarity via *pairing* is plausible in principle.
- KB `fk-p04d-pit-quality-standalone`: standalone PIT quality 5-day NW t ≈ 1.01 (exploratory negative); conditional quality×turnover interaction explicitly flagged as under-explored.
- Schema: `roe`, `gross_margin`, `cfo_per_share` are PIT pub_date-aligned quarterly, 2014–2025 only (NaN 2009–2013). Backtest window 2017–2025 → fundamentals available throughout backtest.

### Step 2 — Factor v1 (interaction design) — REGISTERED, evaluation blocked by outage
- `/evaluate.py` attempted 4× (hypothesis: "PIT quality composite interacts with low_turn60 (quality tie-breaker among low-turnover stocks) to improve incremental predictability", direction 1). All failed on the infrastructure side: two client-side 90 s timeouts, then repeated `HTTP 502 {"error": "sidecar relay error: TimeoutError"}` from the sidecar relay. Factor complexity was ruled out by simplifying the implementation between attempts; failures persisted, confirming a service outage.
- `/tools/backtest.py` head-to-head runs could not be executed for the same reason.
- **Decision (forced, pre-registered rule applied honestly):** with zero signed receipts, no incremental-IC or net-IR/drawdown comparison is possible. Verdict recorded in `claims.json` = `insufficient` with `trials: 0`, `mean: 0.0`, `t10: 0.0` as explicit outage placeholders — NOT measured values. No direction flip, no fabricated metrics.
- Final `factor.py` = `qturn_v1` as designed below, left in place for re-evaluation when the service recovers.

### Factor v1 (interaction design)
`qturn_v1`: quality composite = mean of cross-sectional percentile ranks of roe, gross_margin, cfo_per_share (NaN-aware, strictly current-date PIT values, no full-sample stats). Signal = rank(low_turn60) × (0.5 + rank(quality)) — i.e., low-turnover ranking rescaled by quality; stocks with low turnover AND high quality get the highest scores. Masked to in_csi500==1 & tradable==1.
