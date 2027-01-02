# Pre-registration — Low-turnover × Momentum in CSI500

## Central hypothesis
Low-turnover (illiquidity/neglected-stock) and 12-1 momentum carry independent
cross-sectional predictive information for 5-day forward returns in the dynamic
CSI500 universe, and their combination adds value beyond either leg. The
interaction (momentum conditioned on low turnover) is hypothesized to be the
strongest form because momentum in high-turnover names is more likely to be
liquidity-driven reversal.

## Economic mechanisms
- Low turnover: neglect / illiquidity premium, limits-to-arbitrage; slow
  information diffusion.
- Momentum (230-20 skip): underreaction, herding continuation.
- Interaction: momentum signals in low-turnover stocks are less contaminated by
  short-horizon liquidity-provision reversal; high-turnover momentum is prone to
  crowding and reversal.

## Falsification criteria (pre-registered)
1. If residualized Rank IC (controlling size, industry, beta, low-turnover,
   vol, ret5) of the combined factor has NW t(10) < 2 in full sample, the
   "independent predictive value" claim is rejected.
2. If the interaction variant does not beat the simple additive combination on
   controlled IC and on net-of-cost backtest excess return, the interaction
   hypothesis is rejected.
3. If 2x-fee excess return is <= 0, the strategy is not economically viable.
4. If IC is concentrated in a single sub-period (early/mid/late) with
   late-period t < 1, stability claim is rejected.

## Design
- legA: low turnover (negative 60d turnover, cross-sectionally z-scored)
- legB: momentum (230d return skipping last 20d)
- add: equal-weight additive z-score combination
- interaction: add + z(low_turn) * z(mom) term
All strictly causal, masked to in_csi500 & tradable.
