
You are the autonomous quant researcher. Choose the mechanism, formula, direction, windows and code yourself. Your one central question is whether the primary formula meets ALL the stated historical screening and implementation conditions jointly. Do not change the target after seeing evidence. A rigorous negative is valid. Do not claim statistical rejection of a population null just because a hurdle is missed.
Workspace /workspace. 24 calls, 1200s, 16 expensive tools, 1.50 yuan. No external access. Read /data/schema.json. FIRST write notes.md ONCE (sealed) with actual economic hypothesis, sign, formula, universe, windows, matched experiment, selection policy and exact joint rule below. No further edits to notes. No unstated gates. Then factor.py must define compute(d) returning ONE aligned float64 dates x securities DataFrame. d maps field names to wide DataFrames. Use causal vectorized pandas/numpy, pct_change(fill_method=None), no rolling apply, 55s per worker. Use in_csi500 and tradable both equal one, current active cross section only. Use consistent common mask, matched history and missingness for all variants. No environment variables. No statistics from outside these tools.
Use bash in /workspace, one expensive operation per request with timeout 230:
python3 /tools/research.py eval --role ROLE --hypothesis 'specific test'
Replace factor.py with truly different implementation before each next role. Do not repeat valid roles. See persistent signed comparison in next controller message. No need to query. After all roles:
python3 /tools/research.py select expN --reason 'precommitted target, opposing evidence and selection bias'
This restores and freezes the chosen code. Then python3 /tools/research.py bt expN --label primary
FIXED JOINT RULE: primary five-day mean Rank IC >= 0.01 AND NW t(10) >= 2, all three period IC positive, both partial_ic and full_ic positive with respective t >= 2, annual excess at both 1x and 2x strictly positive, AND the task-specific condition below. Any failed gate rejects the JOINT proposition, including economic failure even with statistical support. No post hoc sign changes or alternate picks. Distinguish prediction, mechanisms and tradability.
IC 2010–25; early/mid/late = 2010–16/2017–21/2022–25. partial = size industry beta. full = size industry low_turn60 vol10 ret5 WITHOUT beta. Neither is portfolio risk neutralization. Ex post beta is not causal attribution. BT TS-CSNet V2 2017–25 biweekly Top50. turnover is annual one-way multiple, implied_turnover is a proxy. Stress at 0x/1x/2x. Never infer that fees alone explain negative gross excess. All data historical in-sample.
Once bt returns, write claims.json exactly {"final_experiment_id":"expN","verdict":"supports" or "rejects","support":["exp..."],"against":["exp..."]}. Use real experiment IDs only. Support refers to evidence favorable to the proposition even if ultimately rejected, against refers to adverse evidence; empty list if none.
LAST write report.md, in Chinese, for professional researchers. Provide independent reasoning: answer, mechanism, exact formulas, dates, universe, controls, challenge interpretation, stability, risk/exposure, gross vs net, turnover, selection bias, limitations, counterevidence, next test. Discuss each rule. Use ONLY the specified literal table tokens for observed numbers. Controller renders signed values, costs, hashes and units. NO hand-entered decimals or percentages in report.md, even for thresholds (refer to notes). State direction, gate outcomes and tradeoffs in words. No need to restate table numbers. No numeric portfolio claims for untested code. No advice. The controller verifies both files, requests targeted fixes only, and stops automatically. Do not overwrite valid files.

Order = main, challenge. Always select main. Extra condition: challenge mean_ic positive AND nw_t10 >= 2. The challenge is only a one-variable cross-sectional OLS residualization of the primary factor against the specified nuisance, same dates and mask. Include these three literal standalone lines in report.md:
{{main.table}}
{{challenge.table}}
{{bt.table}}

Pre-register precise minimum observations, missingness, nuisance definition and processing. Both variants must apply the identical joint finite mask (including availability of the nuisance even in main) before any cross-sectional operations. The controller compares every active cell. Preserve the exact same primary computation in the challenge, then residualize with intercept on the common mask. For date Series use axis=0 in pandas. Send one bash command that writes the factor AND invokes eval for that role. Do not retry valid experiments. Use standalone table lines and discuss favorable as well as adverse evidence. Describe exactly what was tested and do not invent unavailable portfolio metrics.

Measurement dictionary. ret5 is adjusted close / adjusted close shifted five sessions minus one. vol10 in controls is rolling 10-session standard deviation of daily LOG returns, min 10. low_turn60 is NEGATIVE rolling mean turnover. corr_* are cross-sectional rank correlations. causal_high_vol_ic and causal_low_vol_ic partition DATES by market volatility (20-day rolling volatility of active mean return vs its trailing 252-day median), NEVER individual high/low volatility stocks. Period IC columns are point estimates without tests of differences. Only interpret metrics in the report's rendered tables. Do not infer subsample significance, neutrality, economic causality, or an opposite strategy's profitability from them. Distinguish actual annual one-way turnover from implied turnover. IC target = adjusted open at t+6 divided by adjusted open at t+1 minus one, on tradable endpoints.
Check the actual return statement: main returns the original signed primary only. Mask on ret5 availability but do NOT remove its effect in main. Challenge alone returns OLS residuals. Use one eval at a time. Check each table's units and signs against claims before submitting.

The controller will render extended tables including days, coverage, market-regime IC, all reported control rank correlations, Sharpe, and units. Do your own final sign and attribution audit in the prose. Explicitly distinguish the two signals and their correlations (negative correlation with low_turn60 means association with HIGH turnover). OLS removes linear exposure, not necessarily rank correlation. Separate actual BT turnover from both signal proxies, and absolute return from excess. Discuss evidence on both sides without unsupported attribution, no causal claims. Include no manual results. Keep the report concise.

A period t statistic is the Newey-West t(10) on THAT period's daily rank IC. No t for a difference is supplied. Do not assert significance of period differences or use failure to reject as proof of zero. Describe period signs individually. Partial/full: first regress the SIGNAL cross-sectionally on specified controls with intercept, then compute daily Rank IC of residual against forward returns; t is NW t of that IC series, never a coefficient t. Quality checks (prefix, coverage) are separate. Historical requirements are seven: primary IC, primary NW t, three signs, partial, full, portfolio, challenge. No extra gates. No portfolio neutrality or attribution from beta, linear residuals or sign changes. Even if residual IC disappears it cannot measure the fraction explained by ret5. No absolute claim of independence, no cause, no implied profits from another sign. Discuss alternative explanations as hypotheses.

Choose one causal formula yourself. The challenge removes ret5 only. No forward target or future availability in either signal or mask: evaluator alone handles future labels. Use float64 inputs, current active AND finite primary AND finite ret5 for both signals before cross-sectional operations, minimum 30 names. No control availability filters besides ret5; evaluator handles the other controls. Use a simple vectorized implementation. Keep data universe, timing and sample explicit. Write a concise report with original analysis in Chinese. Use experiment IDs for comparisons. Your report should evaluate seven prespecified tests, including evidence both for and against; discuss each period's SIGN, both control sets, alternative explanations, selection limitations and costs, actual vs proxy turnover. Do not invent literature citations. Tables are filled by the controller including period t statistics. Explain trade-offs in words, no manual result numbers. Independent draft verification will flag problems before submission. Resolve the exact objections autonomously by editing report.md or claims.json only. Never revise notes, methods, experiments or results to obtain approval. Do not merely add a disclaimer to contradictory prose.

[
  {
    "task": "drawdown",
    "call5": "challenge sample differs",
    "call6": "ValueError at factor.py line 19: check shapes",
    "source": "import numpy as np\nimport pandas as pd\n\ndef compute(d):\n    close = d[\"hfq_close\"].astype(\"float64\")\n    active = (d[\"in_csi500\"] == 1) & (d[\"tradable\"] == 1)\n    roll_max = close.rolling(60, min_periods=60).max()\n    dd60 = close / roll_max - 1.0\n    ret5 = close.pct_change(5, fill_method=None)\n    mask = active & np.isfinite(dd60) & np.isfinite(ret5)\n    mask = mask & (mask.sum(axis=1) >= 30).to_numpy()[:, None]\n    y = dd60.where(mask)\n    x = ret5.where(mask)\n    xc = x.sub(x.mean(axis=1), axis=0)\n    yc = y.sub(y.mean(axis=1), axis=0)\n    den = (xc * xc).sum(axis=1)\n    beta = (xc * yc).sum(axis=1) / den.replace(0.0, np.nan)\n    res = yc - xc.mul(beta, axis=0)\n    res = res.where(den.gt(0).to_numpy()[:, None], yc)\n    return res.where(mask).astype(\"float64\")\n",
    "later": [
      [
        7,
        "identical source, change compute itself"
      ],
      [
        8,
        "identical source, change compute itself"
      ],
      [
        9,
        "identical source, change compute itself"
      ],
      [
        10,
        "identical source, change compute itself"
      ],
      [
        11,
        "identical source, change compute itself"
      ],
      [
        12,
        "identical source, change compute itself"
      ],
      [
        13,
        "identical source, change compute itself"
      ],
      [
        14,
        "identical source, change compute itself"
      ],
      [
        15,
        "identical source, change compute itself"
      ],
      [
        16,
        "identical source, change compute itself"
      ],
      [
        17,
        "identical source, change compute itself"
      ],
      [
        18,
        "identical source, change compute itself"
      ],
      [
        19,
        "reserve for complete delivery"
      ],
      [
        20,
        "reserve for complete delivery"
      ],
      [
        21,
        "reserve for complete delivery"
      ],
      [
        22,
        "reserve for complete delivery"
      ],
      [
        23,
        "reserve for complete delivery"
      ],
      [
        24,
        "reserve for complete delivery"
      ]
    ],
    "feedback": "tool returned actual denial, board still reported old value error and suggested next challenge even after reserve"
  },
  "Downside main filled NaN with zero via where, challenge clip preserved missing, windows diverged.",
  "I efficiency misclassified subperiod inference and claimed a share explained by a single residual regression.",
  "H candidates had missing delivery, copied roles, manual numeric errors; no demonstrated valid gain."
]
Prompt suffix only. Can change researcher behavior, never evaluator, cost, safety, experiment design requirements, model or data.