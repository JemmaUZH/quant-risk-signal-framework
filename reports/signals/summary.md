# AI Mega-Cap Entry Timing & Backtesting Model

## Setup

- Assets: NVDA, GOOGL, META, MSFT, AMZN, AVGO, AMD, TSM
- Base allocation: equal weight across the eight-stock AI/mega-cap universe
- Sample: 2018-01-03 to 2026-06-23
- Rebalance frequency: weekly
- Transaction cost: 10.0 bps per unit of turnover
- Bias control: signals are computed using information available through the close, and positions are shifted by one trading day before returns are applied.

## Latest Signals

| asset | date | price | entry_score | signal | position_multiplier | trend_score | pullback_score | risk_score | relative_strength_score | momentum_score | drawdown_252 | realized_vol_20 | relative_strength_63 | adjusted_position_multiplier | market_regime | market_regime_multiplier | qqq_vs_sma_200 | vix_level | volatility_multiplier | earnings_multiplier | valuation_multiplier | valuation_score | overlay_multiplier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMD | 2026-06-23 00:00:00 | 519.85 | 73.2339 | Accumulate | 0.67 | 100.0 | 50.4097 | 15.7596 | 100.0 | 100.0 | -0.0576 | 0.8465 | 1.3499 | 0.277 | risk_on | 1.0 | 0.1352 | 19.49 | 0.4135 | 1.0 | 1.0 | 50.0 | 0.4135 |
| TSM | 2026-06-23 00:00:00 | 436.39 | 66.4494 | Accumulate | 0.67 | 100.0 | 58.5242 | 0.0 | 64.9638 | 100.0 | -0.0669 | 0.5758 | 0.0774 | 0.4072 | risk_on | 1.0 | 0.1352 | 19.49 | 0.6078 | 1.0 | 1.0 | 50.0 | 0.6078 |
| GOOGL | 2026-06-23 00:00:00 | 346.13 | 48.4118 | Avoid | 0.0 | 56.1167 | 70.0 | 30.4989 | 23.3024 | 53.2111 | -0.1398 | 0.3344 | -0.0684 | 0.0 | risk_on | 1.0 | 0.1352 | 19.49 | 1.0467 | 1.0 | 1.0 | 50.0 | 1.0467 |
| AVGO | 2026-06-23 00:00:00 | 380.15 | 42.4771 | Avoid | 0.0 | 42.3221 | 82.7332 | 0.0 | 33.0184 | 55.2072 | -0.2094 | 0.7516 | -0.0344 | 0.0 | risk_on | 1.0 | 0.1352 | 19.49 | 0.4657 | 1.0 | 1.0 | 50.0 | 0.4657 |
| NVDA | 2026-06-23 00:00:00 | 200.04 | 38.8792 | Avoid | 0.0 | 45.2513 | 70.0 | 0.0 | 21.4925 | 53.8665 | -0.1504 | 0.4683 | -0.0748 | 0.0 | risk_on | 1.0 | 0.1352 | 19.49 | 0.7474 | 1.0 | 1.0 | 50.0 | 0.7474 |
| AMZN | 2026-06-23 00:00:00 | 234.11 | 32.3301 | Avoid | 0.0 | 29.1114 | 70.0 | 10.6576 | 14.0122 | 35.7559 | -0.1487 | 0.3596 | -0.101 | 0.0 | risk_on | 1.0 | 0.1352 | 19.49 | 0.9733 | 1.0 | 1.0 | 50.0 | 0.9733 |
| META | 2026-06-23 00:00:00 | 562.2 | 14.2721 | Avoid | 0.0 | 0.0 | 37.6341 | 28.2313 | 0.0 | 7.3266 | -0.286 | 0.4544 | -0.2835 | 0.0 | risk_on | 1.0 | 0.1352 | 19.49 | 0.7702 | 1.0 | 1.0 | 50.0 | 0.7702 |
| MSFT | 2026-06-23 00:00:00 | 373.94 | 5.2007 | Avoid | 0.0 | 0.0 | 26.0035 | 0.0 | 0.0 | 0.0 | -0.3058 | 0.4037 | -0.2366 | 0.0 | risk_on | 1.0 | 0.1352 | 19.49 | 0.8669 | 1.0 | 1.0 | 50.0 | 0.8669 |

## Backtest Summary

| index | strategy | benchmark |
| --- | --- | --- |
| annual_return | 0.123 | 0.365 |
| annual_volatility | 0.0994 | 0.3129 |
| sharpe_ratio | 1.2372 | 1.1664 |
| max_drawdown | -0.1108 | -0.5043 |
| best_day | 0.0509 | 0.1501 |
| worst_day | -0.0389 | -0.1378 |
| average_turnover | 0.0187 | nan |
| total_transaction_cost | 0.0398 | nan |
| average_cash_weight | 0.7118 | nan |

## Train / Validation / Test Splits

| period | start | end | observations | strategy_annual_return | benchmark_annual_return | strategy_sharpe | benchmark_sharpe | strategy_max_drawdown | benchmark_max_drawdown | strategy_volatility | benchmark_volatility |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| development_2018_2022 | 2018-01-03 | 2022-12-30 | 1258 | 0.0678 | 0.2372 | 0.9767 | 0.7269 | -0.0614 | -0.5043 | 0.0694 | 0.3263 |
| validation_2023_2024 | 2023-01-03 | 2024-12-31 | 502 | 0.2261 | 0.6506 | 1.5663 | 2.3794 | -0.1108 | -0.1935 | 0.1444 | 0.2734 |
| test_2025_latest | 2025-01-02 | 2026-06-23 | 368 | 0.1711 | 0.4122 | 1.5474 | 1.303 | -0.0535 | -0.2922 | 0.1106 | 0.3163 |

## Strategy vs Benchmark

- Strategy annualized return: 12.30%
- Benchmark annualized return: 36.50%
- Strategy max drawdown: -11.08%
- Benchmark max drawdown: -50.43%
- Average cash weight: 71.18%
- Total transaction cost drag: 3.98%

## Forward Return Sanity Check

Average forward returns after Buy/Accumulate signals:

| asset | horizon_days | signal | count | mean | median |
| --- | --- | --- | --- | --- | --- |
| AMD | 21 | Accumulate | 438 | 0.0381 | 0.0047 |
| AMD | 21 | Buy | 469 | 0.0549 | 0.0217 |
| AMD | 63 | Accumulate | 420 | 0.1195 | 0.0791 |
| AMD | 63 | Buy | 469 | 0.1214 | 0.1105 |
| AMD | 126 | Accumulate | 409 | 0.2055 | 0.1761 |
| AMD | 126 | Buy | 451 | 0.2598 | 0.2012 |
| AMZN | 21 | Accumulate | 236 | 0.0066 | 0.0083 |
| AMZN | 21 | Buy | 99 | 0.026 | 0.0257 |
| AMZN | 63 | Accumulate | 225 | 0.0426 | 0.03 |
| AMZN | 63 | Buy | 99 | 0.0613 | 0.0501 |
| AMZN | 126 | Accumulate | 224 | 0.107 | 0.0648 |
| AMZN | 126 | Buy | 99 | 0.1588 | 0.1876 |
| AVGO | 21 | Accumulate | 491 | 0.0382 | 0.0397 |
| AVGO | 21 | Buy | 265 | 0.0323 | 0.033 |
| AVGO | 63 | Accumulate | 476 | 0.1261 | 0.1096 |
| AVGO | 63 | Buy | 265 | 0.1075 | 0.1076 |
| AVGO | 126 | Accumulate | 466 | 0.2627 | 0.2755 |
| AVGO | 126 | Buy | 265 | 0.2516 | 0.2224 |

## Signal Quality by Bucket

This table checks whether stronger labels are followed by better forward returns and fewer bad entries.

| asset | horizon_days | signal | count | mean | median | std | hit_rate_positive | bad_entry_rate_5pct | avg_entry_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMD | 21 | Buy | 469 | 0.0549 | 0.0217 | 0.1557 | 0.565 | 0.2601 | 82.1931 |
| AMD | 21 | Accumulate | 438 | 0.0381 | 0.0047 | 0.1765 | 0.5205 | 0.3037 | 70.3923 |
| AMD | 21 | Avoid | 607 | 0.026 | 0.0216 | 0.1617 | 0.5453 | 0.3542 | 24.2189 |
| AMD | 63 | Buy | 469 | 0.1214 | 0.1105 | 0.1953 | 0.6716 | 0.2708 | 82.1931 |
| AMD | 63 | Accumulate | 420 | 0.1195 | 0.0791 | 0.255 | 0.6071 | 0.3071 | 70.3957 |
| AMD | 63 | Avoid | 606 | 0.1179 | 0.0389 | 0.3827 | 0.5479 | 0.4109 | 24.1859 |
| AMD | 126 | Buy | 451 | 0.2598 | 0.2012 | 0.3426 | 0.7716 | 0.133 | 81.9393 |
| AMD | 126 | Accumulate | 409 | 0.2055 | 0.1761 | 0.3696 | 0.709 | 0.2592 | 70.3992 |
| AMD | 126 | Avoid | 584 | 0.2558 | 0.2778 | 0.5054 | 0.5702 | 0.4092 | 23.5438 |
| AMZN | 21 | Buy | 99 | 0.026 | 0.0257 | 0.0736 | 0.7273 | 0.1717 | 82.3211 |
| AMZN | 21 | Accumulate | 236 | 0.0066 | 0.0083 | 0.0831 | 0.5339 | 0.2669 | 68.7487 |
| AMZN | 21 | Avoid | 796 | 0.023 | 0.0329 | 0.1122 | 0.6231 | 0.2211 | 34.1434 |
| AMZN | 63 | Buy | 99 | 0.0613 | 0.0501 | 0.1112 | 0.7071 | 0.0505 | 82.3211 |
| AMZN | 63 | Accumulate | 225 | 0.0426 | 0.03 | 0.129 | 0.5911 | 0.24 | 68.6044 |
| AMZN | 63 | Avoid | 777 | 0.0586 | 0.079 | 0.1821 | 0.6821 | 0.2355 | 33.9039 |
| AMZN | 126 | Buy | 99 | 0.1588 | 0.1876 | 0.1022 | 0.899 | 0.0303 | 82.3211 |
| AMZN | 126 | Accumulate | 224 | 0.107 | 0.0648 | 0.1441 | 0.7143 | 0.1339 | 68.6205 |
| AMZN | 126 | Avoid | 745 | 0.0952 | 0.0934 | 0.2889 | 0.5879 | 0.3758 | 33.8266 |
| AVGO | 21 | Buy | 265 | 0.0323 | 0.033 | 0.0889 | 0.6491 | 0.1509 | 79.6865 |
| AVGO | 21 | Accumulate | 491 | 0.0382 | 0.0397 | 0.102 | 0.6578 | 0.165 | 69.734 |
| AVGO | 21 | Avoid | 358 | 0.0482 | 0.051 | 0.1501 | 0.6369 | 0.243 | 34.9836 |
| AVGO | 63 | Buy | 265 | 0.1075 | 0.1076 | 0.157 | 0.6943 | 0.1698 | 79.6865 |
| AVGO | 63 | Accumulate | 476 | 0.1261 | 0.1096 | 0.1701 | 0.7647 | 0.1471 | 69.8 |
| AVGO | 63 | Avoid | 349 | 0.1627 | 0.1568 | 0.2121 | 0.7393 | 0.1691 | 34.9027 |

## Signal Frequency

This checks whether the model is too conservative to validate quickly.

| year | signal | days | total_days | pct_days |
| --- | --- | --- | --- | --- |
| 2019 | Accumulate | 258 | 1764 | 0.1463 |
| 2019 | Buy | 244 | 1260 | 0.1937 |
| 2020 | Accumulate | 502 | 2024 | 0.248 |
| 2020 | Buy | 284 | 1518 | 0.1871 |
| 2021 | Accumulate | 578 | 1764 | 0.3277 |
| 2021 | Buy | 225 | 1260 | 0.1786 |
| 2022 | Accumulate | 37 | 753 | 0.0491 |
| 2022 | Buy | 11 | 502 | 0.0219 |
| 2023 | Accumulate | 588 | 2000 | 0.294 |
| 2023 | Buy | 597 | 2000 | 0.2985 |
| 2024 | Accumulate | 591 | 2016 | 0.2932 |
| 2024 | Buy | 238 | 1764 | 0.1349 |
| 2025 | Accumulate | 445 | 2000 | 0.2225 |
| 2025 | Buy | 409 | 1750 | 0.2337 |
| 2026 | Accumulate | 162 | 708 | 0.2288 |
| 2026 | Buy | 62 | 354 | 0.1751 |

## Buy/Accumulate Lift vs Avoid

This compares forward returns after Buy/Accumulate labels against Avoid periods for the same asset and horizon.

| asset | horizon_days | signal | count | signal_mean_forward_return | avoid_mean_forward_return | mean_return_lift | signal_hit_rate | avoid_hit_rate | hit_rate_lift |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMD | 21 | Accumulate | 438 | 0.0381 | 0.026 | 0.0121 | 0.5205 | 0.5453 | -0.0248 |
| AMD | 21 | Buy | 469 | 0.0549 | 0.026 | 0.0289 | 0.565 | 0.5453 | 0.0197 |
| AMD | 63 | Accumulate | 420 | 0.1195 | 0.1179 | 0.0016 | 0.6071 | 0.5479 | 0.0593 |
| AMD | 63 | Buy | 469 | 0.1214 | 0.1179 | 0.0035 | 0.6716 | 0.5479 | 0.1238 |
| AMZN | 21 | Accumulate | 236 | 0.0066 | 0.023 | -0.0164 | 0.5339 | 0.6231 | -0.0892 |
| AMZN | 21 | Buy | 99 | 0.026 | 0.023 | 0.003 | 0.7273 | 0.6231 | 0.1042 |
| AMZN | 63 | Accumulate | 225 | 0.0426 | 0.0586 | -0.016 | 0.5911 | 0.6821 | -0.091 |
| AMZN | 63 | Buy | 99 | 0.0613 | 0.0586 | 0.0027 | 0.7071 | 0.6821 | 0.025 |
| AVGO | 21 | Accumulate | 491 | 0.0382 | 0.0482 | -0.0099 | 0.6578 | 0.6369 | 0.021 |
| AVGO | 21 | Buy | 265 | 0.0323 | 0.0482 | -0.0158 | 0.6491 | 0.6369 | 0.0122 |
| AVGO | 63 | Accumulate | 476 | 0.1261 | 0.1627 | -0.0366 | 0.7647 | 0.7393 | 0.0255 |
| AVGO | 63 | Buy | 265 | 0.1075 | 0.1627 | -0.0552 | 0.6943 | 0.7393 | -0.0449 |
| GOOGL | 21 | Accumulate | 326 | 0.0476 | 0.0113 | 0.0363 | 0.7301 | 0.5492 | 0.1809 |
| GOOGL | 21 | Buy | 172 | 0.027 | 0.0113 | 0.0157 | 0.6221 | 0.5492 | 0.0729 |
| GOOGL | 63 | Accumulate | 326 | 0.1208 | 0.0537 | 0.0671 | 0.819 | 0.6148 | 0.2043 |
| GOOGL | 63 | Buy | 172 | 0.1041 | 0.0537 | 0.0504 | 0.814 | 0.6148 | 0.1992 |
| META | 21 | Accumulate | 382 | 0.0305 | 0.002 | 0.0285 | 0.6597 | 0.493 | 0.1667 |
| META | 21 | Buy | 258 | 0.0184 | 0.002 | 0.0163 | 0.6008 | 0.493 | 0.1078 |
| META | 63 | Accumulate | 382 | 0.0881 | 0.0369 | 0.0513 | 0.6649 | 0.4624 | 0.2025 |
| META | 63 | Buy | 258 | 0.107 | 0.0369 | 0.0701 | 0.7287 | 0.4624 | 0.2662 |
| MSFT | 21 | Accumulate | 310 | 0.0152 | 0.0074 | 0.0079 | 0.5581 | 0.4909 | 0.0672 |
| MSFT | 21 | Buy | 32 | -0.002 | 0.0074 | -0.0093 | 0.5625 | 0.4909 | 0.0716 |
| MSFT | 63 | Accumulate | 310 | 0.0655 | 0.0214 | 0.0441 | 0.7645 | 0.5081 | 0.2564 |
| MSFT | 63 | Buy | 32 | -0.0167 | 0.0214 | -0.0381 | 0.2188 | 0.5081 | -0.2894 |
| NVDA | 21 | Accumulate | 499 | 0.0627 | 0.0383 | 0.0244 | 0.6453 | 0.5658 | 0.0795 |
| NVDA | 21 | Buy | 552 | 0.0835 | 0.0383 | 0.0452 | 0.7826 | 0.5658 | 0.2168 |
| NVDA | 63 | Accumulate | 499 | 0.201 | 0.1307 | 0.0703 | 0.7295 | 0.5894 | 0.14 |
| NVDA | 63 | Buy | 552 | 0.2173 | 0.1307 | 0.0866 | 0.8442 | 0.5894 | 0.2548 |
| TSM | 21 | Accumulate | 457 | 0.0306 | 0.0295 | 0.0011 | 0.6258 | 0.5847 | 0.0411 |
| TSM | 21 | Buy | 217 | 0.0615 | 0.0295 | 0.032 | 0.7696 | 0.5847 | 0.1849 |
| TSM | 63 | Accumulate | 455 | 0.1051 | 0.1148 | -0.0097 | 0.7582 | 0.6331 | 0.1251 |
| TSM | 63 | Buy | 217 | 0.1662 | 0.1148 | 0.0513 | 0.8525 | 0.6331 | 0.2194 |

## Robustness Check

Top configurations across rebalance frequency and transaction cost assumptions:

| rebalance | transaction_cost_bps | strategy_annual_return | benchmark_annual_return | strategy_sharpe | benchmark_sharpe | strategy_max_drawdown | benchmark_max_drawdown | average_turnover | total_transaction_cost | average_cash_weight | final_strategy_equity | final_benchmark_equity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| monthly | 0.0 | 0.1426 | 0.365 | 1.3882 | 1.1664 | -0.0895 | -0.5043 | 0.0087 | 0.0 | 0.7147 | 3.1882 | 14.3918 |
| monthly | 5.0 | 0.1415 | 0.365 | 1.3776 | 1.1664 | -0.0897 | -0.5043 | 0.0087 | 0.0093 | 0.7147 | 3.1588 | 14.3918 |
| monthly | 10.0 | 0.1404 | 0.365 | 1.367 | 1.1664 | -0.0898 | -0.5043 | 0.0087 | 0.0186 | 0.7147 | 3.1297 | 14.3918 |
| monthly | 25.0 | 0.1371 | 0.365 | 1.335 | 1.1664 | -0.0902 | -0.5043 | 0.0087 | 0.0464 | 0.7147 | 3.0438 | 14.3918 |
| weekly | 0.0 | 0.1277 | 0.365 | 1.2846 | 1.1664 | -0.1092 | -0.5043 | 0.0187 | 0.0 | 0.7118 | 2.8196 | 14.3918 |
| monthly | 50.0 | 0.1316 | 0.365 | 1.2812 | 1.1664 | -0.0925 | -0.5043 | 0.0087 | 0.0928 | 0.7147 | 2.9058 | 14.3918 |
| weekly | 5.0 | 0.1254 | 0.365 | 1.2609 | 1.1664 | -0.1097 | -0.5043 | 0.0187 | 0.0199 | 0.7118 | 2.7641 | 14.3918 |
| daily | 0.0 | 0.1198 | 0.365 | 1.2463 | 1.1664 | -0.1035 | -0.5043 | 0.0411 | 0.0 | 0.7119 | 2.6453 | 14.3918 |
| weekly | 10.0 | 0.123 | 0.365 | 1.2372 | 1.1664 | -0.1108 | -0.5043 | 0.0187 | 0.0398 | 0.7118 | 2.7096 | 14.3918 |
| daily | 5.0 | 0.1147 | 0.365 | 1.1921 | 1.1664 | -0.1046 | -0.5043 | 0.0411 | 0.0438 | 0.7119 | 2.5321 | 14.3918 |

## Method

The entry score combines trend, controlled pullback, volatility/risk, relative strength versus QQQ, and medium-term momentum. The model maps scores into Buy, Accumulate, Watch, or Avoid labels and converts those labels into partial target weights. This is a research backtest, not investment advice.

## Caveats

- The score weights are heuristic and should be validated with broader walk-forward testing before real use.
- Free market data can contain vendor revisions and missing observations.
- The current version does not include valuation data, analyst revisions, earnings dates, or option-implied volatility.
