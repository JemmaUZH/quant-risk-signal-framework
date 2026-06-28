# AI Mega-Cap Quant Risk Model Summary

## Portfolio

- Assets: NVDA, GOOGL, META, MSFT, AMZN, AVGO, AMD, TSM
- Weights: NVDA 12%, GOOGL 12%, META 12%, MSFT 12%, AMZN 12%, AVGO 12%, AMD 12%, TSM 12%
- Sample: 2018-01-03 to 2026-06-18

## Key Risk Metrics

- Annualized return: 36.89%
- Annualized volatility: 31.29%
- Sharpe ratio: 1.18
- Max drawdown: -50.43%
- Worst daily return: -13.78%

## VaR / CVaR

- 95% historical 1-day VaR: -3.19%
- 95% historical 1-day CVaR: -4.51%
- 99% historical 1-day VaR: -5.33%
- 99% historical 1-day CVaR: -6.51%

## VaR Backtesting

Rolling 250-day one-day VaR forecasts are compared against next-day realized returns. Exceedance rates are checked against expected breach rates using the Kupiec proportion-of-failures test.

| confidence | method | window | traffic_light | observations | exceedances | actual_rate | expected_rate | expected_exceedances | lr_pof | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.95 | historical | 250 | review | 1875 | 95 | 0.0507 | 0.05 | 93.75 | 0.0175 | 0.8948 |
| 0.95 | parametric | 250 | review | 1875 | 103 | 0.0549 | 0.05 | 93.75 | 0.9322 | 0.3343 |
| 0.99 | historical | 250 | red | 1875 | 25 | 0.0133 | 0.01 | 18.75 | 1.9052 | 0.1675 |
| 0.99 | parametric | 250 | red | 1875 | 42 | 0.0224 | 0.01 | 18.75 | 21.5364 | 0.0 |

## Worst Stress Scenario

- Scenario: AI bubble correction
- Portfolio return: -12.62%
- Portfolio loss: 12.62%
- Loss on selected notional: $12,625

## Factor Model Fit

| asset | r_squared | adj_r_squared | residual_vol_annualized | observations |
| --- | --- | --- | --- | --- |
| NVDA | 0.724 | 0.7233 | 0.2662 | 2125 |
| GOOGL | 0.6306 | 0.6295 | 0.1882 | 2125 |
| META | 0.529 | 0.5277 | 0.2843 | 2125 |
| MSFT | 0.7841 | 0.7834 | 0.1331 | 2125 |
| AMZN | 0.6901 | 0.6892 | 0.1906 | 2125 |
| AVGO | 0.6238 | 0.6228 | 0.256 | 2125 |
| AMD | 0.5575 | 0.5562 | 0.3747 | 2125 |
| TSM | 0.6838 | 0.6829 | 0.205 | 2125 |

## Interpretation

This model treats NVIDIA, Alphabet, and Meta as an AI-exposed mega-cap portfolio and decomposes risk into market, growth/technology, semiconductor, volatility, and interest-rate components. The output is intended for risk analysis: factor exposure, drawdown behavior, correlation regimes, tail risk, and scenario losses.

One important modeling caveat: SPY, QQQ, XLK, and SMH are highly correlated equity factors, so individual regression coefficients can be unstable. For interview discussion, focus on the framework, rolling behavior, residual risk, and stress-testing logic rather than treating each coefficient as a standalone causal estimate.
