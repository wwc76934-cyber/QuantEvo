{
  "fields": ["hfq_open", "hfq_close"],
  "history": "current",
  "lookback": 1,
  "min_names": 40,
  "target": "open(t+6)/open(t+1)-1",
  "hypothesis": "Intraday open-to-close return on day t is a noisy proxy for same-day information arrival and order-flow imbalance. If intraday buyers are informed about near-term fundamentals or persistent demand, high intraday returns should predict higher returns over the next five sessions (t+1 open to t+6 open). Competing explanation: intraday moves are transient liquidity/price pressure that reverses, predicting lower future returns; or the signal is a repackaging of short-term reversal and size/turnover exposures.",
  "signal": "S = hfq_close(t)/hfq_open(t) - 1, signed positive (higher intraday return = higher score).",
  "timing": "Signal uses only day t adjusted open and close. Target is open(t+6)/open(t+1)-1, evaluated by the evaluator on tradable endpoints. No forward data used in signal.",
  "sample": "Dynamic CSI500: in_csi500 == 1 and tradable == 1 at t only (history=current). Common cross section requires finite hfq_open and hfq_close at t for both primary and challenge; days with fewer than min_names eligible names are masked to NaN.",
  "missing": "Complete-case: both hfq_open(t) and hfq_close(t) must be finite and positive; otherwise NaN for both signals. No filling.",
  "order": "Build joint mask (in_csi500==1 & tradable==1 & finite positive open/close) before any cross-sectional operation; compute ratio per security; mask days with cross-section below min_names.",
  "controls": "Evaluator partial: size, industry, beta. Evaluator full: size, industry, low_turn60, vol10, ret5 (no beta). No additional controls.",
  "degenerate": "If hfq_open(t) <= 0 or non-finite, signal undefined -> NaN. If hfq_close non-finite -> NaN. Challenge denominator hfq_close(t) <= 0 or non-finite -> NaN. No rescaling or winsorization.",
  "challenge": "C = hfq_open(t)/hfq_close(t) - 1 = -S/(1+S), the overnight-gap complement: negative of the intraday move expressed as the close-to-next-open gap. It is a distinct signed formula (not a mere negation or rescale) capturing the overnight component of the same day's price path. Rationale: if the predictive content is intraday information, C should carry the opposite sign and fail the positive-IC hurdle; if the predictive content is overnight gap continuation, C should retain positive IC and NW t >= 2. Interpretation: challenge positive and significant means the signal is not specifically intraday; challenge failing means intraday component is the discriminating source.",
  "decision": "Fixed joint rule: primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period ICs (2010-16, 2017-21, 2022-25) positive, partial_ic and full_ic positive with respective t >= 2, annual excess strictly positive at both 1x and 2x cost, AND challenge mean_ic positive with NW t(10) >= 2. Any failed gate rejects the joint proposition. Selection: main is always selected; challenge is the prespecified discriminating control. Failure of any gate is interpreted as rejection of the joint proposition, not as proof of zero effect; period differences are not tested for significance."
}
