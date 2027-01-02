# Pre-registration — Volatility-Conditioned Short-Term Reversal (direction +1)

## Motivation
Short-term (5-day) reversal is a well-documented daily-horizon effect: stocks with very
negative recent returns tend to outperform over the next week, consistent with
liquidity-provider compensation. A standard economic argument says this effect is
driven by overreaction to idiosyncratic shocks, which should be strongest for
high-volatility names, where a given return move is less informative about fundamentals
and where limit-arbitrage / funding constraints bind hardest. Low-volatility names
should show much weaker (or no) reversal.

## Pre-registered hypothesis (written before any IC was computed)
H1 (primary, directional, +1): A leak-free daily signal that scales cross-sectionally
centered negative 5-day past return by cross-sectionally centered trailing volatility,

    s_t = z(-ret5_t) * z(vol20_t)

where ret5_t = close_t/close_{t-5} - 1 (hfq close) and vol20_t = std of the last 20
daily returns, both strictly known at the t close, has POSITIVE mean daily RankIC
against 5-day forward returns open(t+6)/open(t+1) - 1.

Interpretation: positive IC means the reversal leg dominates — losers among
high-vol names (negative ret5, high vol → positive product) earn higher subsequent
returns, i.e. reversal is amplified by volatility.

H2 (stability): the sign of the mean IC is the same in the first and second half of
the sample, and in yearly subsamples (2022, 2023).

H3 (incremental value): the interaction signal is not dominated by its two building
blocks alone — plain reversal z(-ret5) and plain low-vol effect z(-vol20) — measured
by comparing mean daily RankIC of each.

## Decision rule (fixed in advance)
Directional evidence for the assigned direction (+1) requires: >= 100 valid days,
|mean RankIC| >= 0.01, two-sided normal p <= 0.05 (Newey-West t with 10 lags), and
mean > 0. Verdict "supports" only if all hold; "opposes" if significant with mean < 0;
otherwise "insufficient". No flipping after seeing results.

## Falsification / negative findings
If the interaction IC is insignificant or negative, the volatility-amplification claim
is rejected for this market/period; a negative significant IC would indicate the
opposite regime dependence (reversal weaker among high-vol names). Such negative
evidence is valid because the signal was fully specified ex ante, uses only
point-in-time information, and the test has power (500-name cross section, ~2y daily).

## Stopping rule
Stop after: (a) the primary archived run, (b) at most two diagnostic runs (plain
reversal, low-vol-only reversal) for H3, and (c) subsample stability checks on the
returned IC series. No further signal iteration regardless of outcome; any redesign
would be a new pre-registration.
