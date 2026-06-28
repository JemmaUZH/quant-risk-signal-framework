# AI Mega-Cap Quant Research

This repository contains Python research models for an AI-focused equity universe:

- `NVDA`: NVIDIA
- `GOOGL`: Alphabet
- `META`: Meta Platforms
- `MSFT`: Microsoft
- `AMZN`: Amazon
- `AVGO`: Broadcom
- `AMD`: Advanced Micro Devices
- `TSM`: Taiwan Semiconductor Manufacturing

The project currently includes two modules:

1. **Quant Risk Model**: factor exposure, rolling risk, VaR/CVaR, and stress testing.
2. **Entry Timing & Backtesting Model**: score-based Buy/Accumulate/Watch/Avoid signals with transaction-cost-aware backtesting.
3. **Paper Trading Workflow**: simulated live portfolio tracking, rebalance plans, pending orders, and trade journal outputs.

The goal is to analyze risk-aware entry timing, not to produce investment advice.

## Project 1: Quant Risk Model

Research question:

> How much of the risk in an AI mega-cap portfolio is driven by broad market exposure, technology/growth exposure, semiconductor exposure, volatility regimes, interest-rate shocks, and company-specific residual risk?

Components:

- Factor regression against `SPY`, `QQQ`, `XLK`, `SMH`, `^VIX`, and `^TNX`
- Portfolio performance and drawdown analysis
- Rolling beta versus `QQQ`
- Rolling pairwise correlations across the eight-stock AI/mega-cap universe
- Historical and parametric VaR / CVaR at 95% and 99%
- Rolling 250-day VaR backtesting with exceedance counts and Kupiec POF tests
- Scenario stress tests for AI-cycle, Nasdaq, semiconductor, regulatory, rates, and capex shocks

Run:

```bash
PYTHONPATH=src python scripts/run_risk_model.py --refresh
```

## Project 2: Entry Timing & Backtesting Model

Research question:

> Can a rules-based signal model identify risk-aware entry zones across an AI equity universe while controlling drawdowns and transaction costs?

The model builds a 0-100 entry score from:

- Trend score: price versus 50-day and 200-day moving averages
- Pullback score: controlled drawdown from the 252-day high
- Risk score: realized volatility rank
- Relative strength score: 63-day performance versus `QQQ`
- Momentum score: 126-day medium-term return

The raw score is then adjusted by risk overlays:

- Market regime filter: scales exposure using `QQQ` versus its 200-day moving average and `VIX`
- Volatility sizing: reduces exposure when realized volatility is above target
- Earnings filter: optionally reduces exposure around known earnings dates from `config/earnings_calendar.csv`
- Valuation filter: optionally scales exposure using manual valuation scores from `config/valuation_scores.csv`

Signal labels:

- `Buy`: score >= 75
- `Accumulate`: score >= 65
- `Watch`: score >= 50
- `Avoid`: score < 50

Backtest controls:

- Signals are computed using information available through the close.
- Positions are shifted by one trading day before returns are applied to reduce look-ahead bias.
- Default rebalance frequency is weekly.
- Default transaction cost is 10 bps per unit of turnover.
- Buy-and-hold benchmark uses the same equal-weight base allocation across all eight stocks.
- Results are evaluated across development, validation, and test periods.
- Robustness is tested across daily/weekly/monthly rebalancing and multiple transaction-cost assumptions.
- Target weights are capped at 35% per stock and 80% total invested exposure.

Run:

```bash
PYTHONPATH=src python scripts/run_entry_signal_model.py
```

Optional:

```bash
PYTHONPATH=src python scripts/run_entry_signal_model.py --rebalance monthly --transaction-cost-bps 15
```

## Project 3: Paper Trading Workflow

Research/live-simulation question:

> If the signal model were followed after the close, what trades would it plan, how would the simulated portfolio evolve, and how would risk limits affect position sizing?

Default simulated account rules:

- Initial paper cash: `$1,500`
- No margin
- No short selling
- Fractional shares allowed
- Max single-stock weight: 35%
- Max total invested weight: 80%
- Min trade size: `$25`
- Transaction cost: 10 bps
- Signal timing: after close
- Execution assumption: next available close

Run the daily paper workflow:

```bash
PYTHONPATH=src python scripts/run_paper_trading.py --refresh
```

Reset the simulated account:

```bash
PYTHONPATH=src python scripts/run_paper_trading.py --reset
```

## Setup

```bash
cd quant
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Outputs

Risk model outputs:

- `reports/summary.md`
- `reports/factor_coefficients.csv`
- `reports/factor_model_summary.csv`
- `reports/portfolio_performance.csv`
- `reports/var_cvar.csv`
- `reports/var_backtest_summary.csv`
- `reports/var_backtest_forecasts.csv`
- `reports/stress_tests.csv`
- `reports/figures/cumulative_returns.png`
- `reports/figures/portfolio_drawdown.png`
- `reports/figures/rolling_correlations.png`
- `reports/figures/factor_exposures.png`
- `reports/figures/var_backtest_95.png`
- `reports/figures/var_backtest_99.png`

Signal model outputs:

- `reports/signals/summary.md`
- `reports/signals/entry_signals.csv`
- `reports/signals/latest_signal_snapshot.csv`
- `reports/signals/backtest_results.csv`
- `reports/signals/backtest_summary.csv`
- `reports/signals/forward_return_analysis.csv`
- `reports/signals/period_split_performance.csv`
- `reports/signals/signal_quality_by_bucket.csv`
- `reports/signals/robustness_grid.csv`
- `reports/signals/figures/strategy_vs_benchmark.png`
- `reports/signals/figures/entry_scores.png`
- `reports/signals/figures/target_weights.png`
- `reports/signals/figures/period_sharpe.png`
- `reports/signals/figures/robustness_sharpe_heatmap.png`

Paper trading outputs:

- `reports/live/daily_report.md`
- `reports/live/latest_signal_report.csv`
- `reports/live/latest_rebalance_plan.csv`
- `reports/live/latest_holdings.csv`
- `reports/live/portfolio_history.csv`
- `reports/live/trade_journal.csv`
- `reports/live/paper_state.json`

Config files:

- `config/paper_portfolio.json`: paper account capital, risk limits, and overlay settings
- `config/earnings_calendar.csv`: optional earnings dates used by the earnings filter
- `config/valuation_scores.csv`: optional 0-100 valuation scores used by the valuation filter

## Validation Approach

The entry timing model includes several checks intended to reduce overfitting risk:

- Development / validation / test period splits
- One-day signal lag before applying returns
- Transaction-cost modeling based on turnover
- Rebalance-frequency robustness checks
- Signal quality analysis using 21-day, 63-day, and 126-day forward returns
- Comparison against a static buy-and-hold benchmark with the same base weights

The current model is intentionally conservative: it sacrifices some upside during strong bull markets in exchange for lower volatility and lower max drawdown.

## Resume Bullets

Risk model:

> Built a factor-based risk model for an AI-exposed equity portfolio across NVIDIA, Alphabet, Meta, Microsoft, Amazon, Broadcom, AMD, and TSM, decomposing returns into market, technology, semiconductor, volatility, and rate-risk exposures; implemented rolling beta/correlation, drawdown, VaR/CVaR, and stress-test scenarios.

VaR validation:

> Implemented rolling-window VaR backtesting for 95% and 99% historical and parametric VaR forecasts, comparing realized exceedance rates against expected breach rates using Kupiec proportion-of-failures tests.

Entry timing model:

> Developed a score-based entry timing model combining trend, pullback, volatility, relative strength, and risk filters; backtested Buy/Accumulate/Watch/Avoid signals against buy-and-hold benchmarks with transaction costs and position-sizing rules.

Combined version:

> Built a risk-aware entry timing model for an eight-stock AI equity portfolio, combining factor risk decomposition, VaR/CVaR analysis, trend/pullback/relative-strength signals, transaction-cost-aware backtesting, and volatility-based position sizing.

Validation-focused version:

> Extended the backtesting framework with development/validation/test splits, signal forward-return quality checks, transaction-cost sensitivity analysis, and rebalance-frequency robustness tests to evaluate model stability and reduce overfitting risk.

Paper-trading version:

> Built a paper-trading workflow for the AI equity signal model, maintaining simulated cash, positions, pending orders, holdings, daily rebalance plans, and trade journals under explicit risk limits before any live brokerage integration.

## GitHub Notes

Recommended to upload:

- `README.md`
- `requirements.txt`
- `scripts/`
- `src/`
- `config/paper_portfolio.json`
- selected report summaries and figures, if you want the repository to show outputs

Do not upload:

- `.venv/`
- local cache files in `data/`
- large raw data files
- local paper state files if they contain personal account assumptions

## Disclaimer

This is an educational research project, not investment advice. Results depend on historical data, heuristic signal weights, and free market data quality.
