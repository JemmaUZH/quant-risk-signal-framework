# Interview Guide

## One-Minute Explanation

I built a risk-aware entry timing model for an AI-exposed equity portfolio covering NVIDIA, Alphabet, Meta, Microsoft, Amazon, Broadcom, AMD, and TSM. I started with a factor-based risk model to understand market, technology, semiconductor, volatility, and interest-rate exposures. Then I built a score-based entry model using trend, controlled pullback, volatility, relative strength versus QQQ, and medium-term momentum. The model maps scores into Buy, Accumulate, Watch, and Avoid labels, then backtests target weights with transaction costs, weekly rebalancing, and a one-day signal lag to reduce look-ahead bias.

The goal is not to predict tomorrow's return. The goal is to identify better entry zones while controlling drawdown and risk exposure.

## What I Actually Built

- Data pipeline using adjusted close prices from Yahoo Finance through `yfinance`
- Factor risk model for an eight-stock AI/mega-cap universe
- Entry score model from price-based signals
- Risk overlays for market regime, volatility sizing, earnings windows, and valuation scores
- VaR/CVaR analytics with rolling-window VaR backtesting and Kupiec POF tests
- Transaction-cost-aware backtest
- Buy-and-hold benchmark comparison
- Train / validation / test period performance checks
- Signal quality analysis using 21-day, 63-day, and 126-day forward returns
- Robustness grid across rebalancing frequency and transaction costs
- Paper trading workflow with simulated cash, holdings, pending orders, and daily rebalance plans
- Automated Markdown, CSV, and figure outputs

## Why These Stocks

The universe is designed to cover different parts of the AI equity chain:

- `NVDA`: AI infrastructure, GPUs, semiconductor cycle
- `GOOGL`: search, cloud, advertising, AI product risk
- `META`: advertising, social platforms, AI capex, regulatory risk
- `MSFT`: enterprise software, cloud, AI platform integration
- `AMZN`: cloud, e-commerce, AI infrastructure demand
- `AVGO`: AI networking and semiconductor infrastructure
- `AMD`: GPU/CPU competition and semiconductor beta
- `TSM`: semiconductor manufacturing and AI supply chain

Together they form a focused universe for studying AI equity risk without mixing too many unrelated industries.

## Signal Design

The entry score is a weighted 0-100 score:

- 30% trend: price versus 50-day and 200-day moving averages
- 20% pullback: drawdown from the 252-day high
- 20% risk: realized volatility rank
- 15% relative strength: recent performance versus `QQQ`
- 15% momentum: 126-day medium-term return

After the raw score is calculated, I apply risk overlays:

- Market regime: uses `QQQ` versus its 200-day moving average and `VIX`
- Volatility sizing: reduces target weight when realized volatility is high
- Earnings filter: reduces exposure around known earnings dates if the calendar is populated
- Valuation filter: uses manual 0-100 valuation scores as a conservative overlay

I keep raw signal and adjusted signal separate so I can later review whether alpha signals or risk overlays drove the portfolio decision.

Signal labels:

- `Buy`: score >= 75
- `Accumulate`: score >= 65
- `Watch`: score >= 50
- `Avoid`: score < 50

## How I Avoided Look-Ahead Bias

Signals are calculated using data available through the market close. The portfolio target weights are shifted by one trading day before returns are applied. That means the model does not use same-day information to earn same-day returns.

## Why Strategy Return Can Be Lower Than Buy-and-Hold

This is a risk-aware strategy, not a maximum-return strategy. It holds significant cash when the entry scores are weak, so it can underperform during strong bull markets. The tradeoff is lower volatility and much smaller drawdowns.

For the latest run, the strategy had lower annualized return than the static benchmark, but it also reduced max drawdown substantially and had a higher Sharpe ratio.

## Validation Checks

I added several checks to make the project more robust:

- Split-period evaluation: development, validation, and test periods
- Rolling VaR backtesting with exceedance counts and Kupiec tests
- Signal forward-return analysis by Buy / Accumulate / Watch / Avoid buckets
- Robustness grid across daily, weekly, and monthly rebalancing
- Transaction-cost sensitivity at 0, 5, 10, 25, and 50 bps
- Benchmark comparison against static portfolio weights

These checks help distinguish a research framework from a single overfit backtest.

## VaR Backtesting

The risk module computes both historical and parametric VaR at 95% and 99% confidence levels. I then validate one-day VaR forecasts using a rolling 250-day window:

- Use the previous 250 trading days to forecast next-day VaR
- Compare the next realized portfolio return against the VaR forecast
- Count exceedances where realized return is worse than VaR
- Compare actual exceedance rate against expected rate
- Use the Kupiec proportion-of-failures test for unconditional coverage

In the current run, 95% VaR coverage is close to the expected breach rate. At 99%, parametric VaR has too many breaches, which suggests the normal distribution assumption underestimates tail risk for this equity portfolio.

## Paper Trading Workflow

After building the backtest, I added a simulated live workflow. The paper trading script maintains a local account state with cash, positions, and pending orders. Each run does three things:

- Executes any pending paper orders if the execution date has market data
- Recomputes the latest entry signals from updated prices
- Generates a new rebalance plan under risk limits

The workflow does not connect to a broker and does not place real orders. It is designed to test discipline, signal stability, and portfolio behavior before any live deployment.

Default risk rules:

- No margin
- No shorting
- Max single-stock weight: 35%
- Max total invested weight: 80%
- 10 bps transaction cost
- Minimum trade size: $25
- Execution assumption: next available close

## Expected Questions

### Why not optimize the score weights?

The current weights are heuristic. I chose interpretability first, then tested robustness. A next step would be walk-forward optimization where weights are selected only on prior training windows and evaluated out of sample.

### Why use QQQ as the benchmark for relative strength?

QQQ is a reasonable growth/technology benchmark. Since the universe is concentrated in AI, semiconductors, cloud, and mega-cap technology, relative strength against QQQ helps separate stock-specific strength from broad Nasdaq momentum.

### Why weekly rebalancing?

Daily rebalancing can overtrade and monthly rebalancing can react too slowly. Weekly rebalancing is a practical middle ground. The model also tests daily and monthly assumptions in the robustness grid.

### What are the biggest limitations?

- The model currently uses mostly price-based data.
- Valuation, earnings dates, analyst revisions, and option-implied volatility are not yet included.
- The universe has eight AI/mega-cap names, but broader generalization should still be tested across more sectors and market regimes.
- Score weights are heuristic and should be validated through walk-forward testing.

### How would you improve accuracy?

I would improve signal quality by adding valuation z-scores, earnings-event filters, market regime detection, volatility-targeted position sizing, and broader universe testing across names like `MSFT`, `AMZN`, `AVGO`, `AMD`, `TSM`, and `ASML`.

### Would you trade this with real money?

Not immediately. I would first run the paper trading workflow daily for at least one to three months, compare planned trades with realized outcomes, monitor drawdowns, and review whether the signals remain stable around earnings and high-volatility markets. Only after that would I consider very small capital, no leverage, and strict risk limits.

## Resume Version

Developed a score-based entry timing model for an eight-stock AI equity portfolio, combining trend, pullback, volatility, relative strength, and momentum signals; backtested weekly-rebalanced Buy/Accumulate/Watch/Avoid allocations against a buy-and-hold benchmark with transaction costs, one-day signal lag, train/test split analysis, and robustness checks across rebalancing and cost assumptions.
