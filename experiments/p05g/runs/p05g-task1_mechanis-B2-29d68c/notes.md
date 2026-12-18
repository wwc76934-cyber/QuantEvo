# Research Notes — Low-Turnover × Momentum in CSI500 (2009–2025)

## 0. Research question (fixed by mandate)

Decompose the excess-return source of a **low-turnover** and **momentum** combination in the
dynamic CSI500 universe, and test whether either factor retains **independent predictive value**
after controlling for industry, size, beta, and liquidity. Strictly compare:

1. Single factor: low turnover (`low_turn60`)
2. Single factor: momentum (`mom_230_20`)
3. Simple additive combination
4. Interaction combination (low-turnover × momentum)

Distinguish **factor residualization** (cross-sectional OLS residual IC) from **actual portfolio
risk neutrality** (holdings-level exposure control). Report risk exposures, turnover, and
transaction-cost impact. Report both supporting and opposing evidence. Negative results allowed.

## 1. Pre-registered hypotheses (written BEFORE first /evaluate.py call)

**H1 (low turnover standalone).** Cross-sectional low turnover (60-day average turnover, sign
flipped so high = low turnover) has positive Rank IC on forward CSI500 returns.
Mechanism: illiquidity/neglected-stock premium + investor overconfidence/attention-driven
over-trading (turnover as a proxy for disagreement and speculative demand). Falsification:
mean Rank IC <= 0, or |NW t10| < 2, or IC vanishes after controlling for size/liquidity/beta.

**H2 (momentum standalone).** 12-1 momentum (`mom_230_20`, skip most recent month) has positive
Rank IC. Mechanism: under-reaction to information, gradual diffusion. Falsification: mean Rank
IC <= 0 or NW t10 < 2.

**H3 (additive combination).** A simple equal-weight z-score sum of low-turnover and momentum
has higher Rank IC than either single factor. Falsification: combination IC <= max(single IC).

**H4 (interaction).** The interaction term (low turnover conditional on high momentum, i.e.
"quiet winners") adds incremental IC beyond the additive combination. Mechanism: momentum
crashes are concentrated in high-turnover, high-attention names; low turnover filters out
speculative momentum that reverses. Falsification: interaction IC <= additive IC, or
interaction residual IC insignificant after controls.

**H5 (incremental / residualization).** After cross-sectional OLS residualization on
`ret5`, `vol10`, `low_turn60`, `mom_230_20`, `log_float_mv`, `rolling_beta60` (and industry
where available), the final factor retains positive residual Rank IC with NW t10 >= 2.
Falsification: residual IC <= 0 or |t| < 2.

**H6 (portfolio / cost).** A biweekly Top-50 portfolio on the final factor delivers positive
annualized excess return net of 1x fees, with turnover low enough that 2x fees do not erase it.
Falsification: 1x-fee Ann_Excess <= 0, or 2x-fee Ann_Excess <= 0, or turnover so high that
cost dominates.

## 2. Economic mechanism (pre-registered)

- **Low turnover**: stocks with persistently low share turnover are neglected / under-attended;
  they carry an illiquidity and disagreement premium. In A-shares, retail-dominated turnover is
  a strong proxy for speculative demand and overvaluation; low-turnover stocks should earn
  higher subsequent returns.
- **Momentum**: gradual information diffusion and disposition effect produce 12-1 continuation.
- **Interaction**: momentum in low-turnover names is "information-driven" momentum (slow
  diffusion, persistent); momentum in high-turnover names is "attention/speculation-driven" and
  prone to reversal. Hence low-turnover × momentum should be the cleanest momentum sleeve.

## 3. Falsification criteria (pre-registered)

A hypothesis is **rejected** if any of:
- mean Rank IC has the wrong sign, or
- Newey-West t(10) < 2 in absolute value, or
- the incremental (full-control OLS residual) IC is insignificant (|t| < 2), or
- the strategy backtest shows non-positive 1x-fee annualized excess return, or
- sub-period IC decays to insignificance in the most recent period (2022–2025).

## 4. Experimental log

(Entries appended after each signed receipt; see below.)
