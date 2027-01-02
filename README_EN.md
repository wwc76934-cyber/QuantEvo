# QuantEvo — Autonomous Quantitative Research Agent

> **An open, verifiable AI-native research platform that autonomously formulates quantitative hypotheses, compiles & double-checks factor expressions, runs purge-safe multi-cost backtests, and delivers evidence-grounded Chinese research reports.**

[中文主页 (README.md)](README.md) · [Data Protocol](docs/DATA_PROTOCOL.md) · [Curated Cases](docs/cases/CASE_01_LOW_VOLATILITY_AND_COSTS.md) · [Research Archive](docs/research_archive/README.md) · [V1.0 Release Notes](docs/release/V1_RELEASE_NOTES.md)

---

## Why QuantEvo?

General coding agents struggle with real quantitative research:
1. **Silent lookahead & data leakage** (using future rows, unpurged splits, or static constituent backfills).
2. **Numerical & formula-definition drift** (confusing `negative(x) = max(-x, 0)` with `-x`, close-to-close with intraday returns, or silently changing windows/denominators).
3. **Unverified narrative hallucinations** (reporting positive signs for negative metrics, contradicting earlier claims in the same report, or claiming joint control without running it).
4. **Selection overfitting** (ranking candidate factors solely by in-sample exploration backtests and discarding the user's original hypothesis).

**QuantEvo V1.0** solves these problems by decoupling **untrusted LLM reasoning** from a **deterministic verification & calculation plane**:
- **Allow-listed Quantitative DSL + Dual-Engine Independent Numerical Oracle**: Every factor pair is executed by both a compiled vectorized engine and a pure-NumPy AST oracle (`atol=1e-8`), plus physical tail-truncation prefix causality verification.
- **Strict Sample Isolation & Purge-Safe Backtesting**: Physical separation across Exploration (`2010–2019`), Validation (`2020–2022`), and single-open Sealed Holdout (`2023–2025`), with next-open execution and `0x / 1x / 2x` transaction-cost sensitivity.
- **Deterministic Credibility & Cross-Claim Verification (`E_V1-1.0`)**: Programmatically computes metric signs, main-vs-competitor direction comparisons, AST endpoint semantics, and cross-claim contradictions before accepting any report.
- **Hard Atomic Budget Governance**: Micro-CNY SQLite reservations with HTTP 429 paced backoff, HTTP 402/401/403 immediate fail-fast, and crash-resumable checkpoints.

---

## Quick Start (Zero API Key, Zero Private Data)

```bash
git clone https://github.com/wwc76934-cyber/QuantEvo.git
cd QuantEvo
pip install -e ".[dev]"

# 1. Verify environment & configuration
quantevo doctor

# 2. Mode 1: Run zero-cost Offline Demo (synthetic panel + dual-engine Oracle + 0x/1x/2x backtest + report)
quantevo demo

# 3. Replay the 3 curated real historical research cases offline
quantevo replay
quantevo replay case1-low-volatility-cost

# 4. Run standalone dual-engine formula verification
quantevo verify \
  --main "neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 20))" \
  --challenge "neutral(-rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))"

# 5. Run full offline audit & regression suite
quantevo audit
pytest -q tests/test_v1_release.py
```

For **Mode 2 (Live Autonomous Research)** and the **Local Web Workbench (`quantevo ui`)**, copy `.env.example` to `.env`, configure your LLM API key and authorized panel per [docs/DATA_PROTOCOL.md](docs/DATA_PROTOCOL.md), and run:

```bash
quantevo research "检验动态中证500中20日日内低波动效应，并以同窗隔夜低波动为竞争对照"
```

---

## Key Empirical Findings (Verified & Independently Recomputed)

- **Stable Baseline Selection (`Y0-V1`)**: On 12 unseen answerable tasks, the frozen `Y0` baseline delivered **10/12 (83.3%)** at **¥0.0693/delivery** (+ 2/2 honest missing-data refusals), outperforming unverified automated experience injection (`1/12`, `p_holm = 0.0234`). Therefore, unverified experience learning, online memory mutation, and autonomous Harness RSI remain **disabled by default** in V1.0 and preserved in [docs/research_archive/README.md](docs/research_archive/README.md).
- **Intent-Preserving Candidate Selection Replay**: Across 130 historical frozen trajectories with qualified candidates (from 38 unique questions across three studies), ranking purely by exploration backtest retained **111/130 (85.4%)**, whereas both simple first-candidate protection (`S1`) and public-intent selection (`S2`) retained **130/130 (100.0%)** (`S2` additionally preserved repaired candidates in controlled fault-injection tasks).
- **Credibility Hardening**: V1.0 deterministically catches all 9 release-blocking report/evaluator bug classes (`10/10` fault-injection tests passing, including real historical `y11` intra-report sign contradiction, `x08` return-endpoint conflation, `yb` `negative()` truncation confusion, `x01` unexecuted joint-control claim, and `y10` reviewer schema hardening).

---

## Limitations & Disclaimer

QuantEvo is a **quantitative research engineering & AI agent evaluation platform**, not an investment advisory or live trading system. Mode 1 offline demos use synthetic market data. Historical backtests use fixed fee models without market impact or short-selling constraints and do not guarantee future performance.
