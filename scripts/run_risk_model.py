from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from quant_risk.data import load_market_data
from quant_risk.factor_model import prepare_factor_frame, run_factor_models
from quant_risk.metrics import (
    performance_summary,
    portfolio_returns,
    rolling_beta,
    rolling_correlation,
    var_table,
)
from quant_risk.plots import (
    save_cumulative_returns,
    save_drawdown,
    save_factor_heatmap,
    save_rolling_correlations,
    save_var_backtest,
)
from quant_risk.stress import run_stress_tests
from quant_risk.var_backtesting import run_var_backtests


ASSETS = ["NVDA", "GOOGL", "META", "MSFT", "AMZN", "AVGO", "AMD", "TSM"]
FACTORS = ["SPY", "QQQ", "XLK", "SMH", "^VIX", "^TNX"]
DEFAULT_WEIGHTS = pd.Series({asset: 1.0 / len(ASSETS) for asset in ASSETS})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run AI mega-cap quant risk model.")
    parser.add_argument("--start", default="2018-01-01", help="Start date, YYYY-MM-DD.")
    parser.add_argument("--end", default=None, help="End date, YYYY-MM-DD. Defaults to latest available.")
    parser.add_argument("--refresh", action="store_true", help="Refresh downloaded market data cache.")
    parser.add_argument("--portfolio-value", type=float, default=100_000.0, help="Portfolio notional for loss estimates.")
    return parser.parse_args()


def write_summary_report(
    output_path: Path,
    start_date: str,
    end_date: str,
    weights: pd.Series,
    performance: pd.DataFrame,
    var: pd.DataFrame,
    stress: pd.DataFrame,
    factor_summary: pd.DataFrame,
    var_backtest_summary: pd.DataFrame,
) -> None:
    perf = performance["portfolio"]
    worst_stress = stress.iloc[0]
    weights_text = ", ".join(f"{ticker} {weight:.0%}" for ticker, weight in weights.items())
    factor_table = factor_summary.round(4).reset_index()
    factor_header = "| " + " | ".join(factor_table.columns) + " |"
    factor_separator = "| " + " | ".join(["---"] * len(factor_table.columns)) + " |"
    factor_rows = [
        "| " + " | ".join(str(value) for value in row) + " |"
        for row in factor_table.to_numpy()
    ]
    factor_markdown = "\n".join([factor_header, factor_separator, *factor_rows])
    var_bt_table = var_backtest_summary.round(4).reset_index()
    var_bt_header = "| " + " | ".join(var_bt_table.columns) + " |"
    var_bt_separator = "| " + " | ".join(["---"] * len(var_bt_table.columns)) + " |"
    var_bt_rows = [
        "| " + " | ".join(str(value) for value in row) + " |"
        for row in var_bt_table.to_numpy()
    ]
    var_bt_markdown = "\n".join([var_bt_header, var_bt_separator, *var_bt_rows])

    text = f"""# AI Mega-Cap Quant Risk Model Summary

## Portfolio

- Assets: NVDA, GOOGL, META, MSFT, AMZN, AVGO, AMD, TSM
- Weights: {weights_text}
- Sample: {start_date} to {end_date}

## Key Risk Metrics

- Annualized return: {perf["annual_return"]:.2%}
- Annualized volatility: {perf["annual_volatility"]:.2%}
- Sharpe ratio: {perf["sharpe_ratio"]:.2f}
- Max drawdown: {perf["max_drawdown"]:.2%}
- Worst daily return: {perf["worst_day"]:.2%}

## VaR / CVaR

- 95% historical 1-day VaR: {var.loc[0.95, "historical_var_1d"]:.2%}
- 95% historical 1-day CVaR: {var.loc[0.95, "historical_cvar_1d"]:.2%}
- 99% historical 1-day VaR: {var.loc[0.99, "historical_var_1d"]:.2%}
- 99% historical 1-day CVaR: {var.loc[0.99, "historical_cvar_1d"]:.2%}

## VaR Backtesting

Rolling 250-day one-day VaR forecasts are compared against next-day realized returns. Exceedance rates are checked against expected breach rates using the Kupiec proportion-of-failures test.

{var_bt_markdown}

## Worst Stress Scenario

- Scenario: {worst_stress.name}
- Portfolio return: {worst_stress["portfolio_return"]:.2%}
- Portfolio loss: {worst_stress["portfolio_loss"]:.2%}
- Loss on selected notional: ${worst_stress["loss_on_notional"]:,.0f}

## Factor Model Fit

{factor_markdown}

## Interpretation

This model treats the eight-stock universe as an AI-exposed equity portfolio and decomposes risk into market, growth/technology, semiconductor, volatility, and interest-rate components. The output is intended for risk analysis: factor exposure, drawdown behavior, correlation regimes, tail risk, and scenario losses.

One important modeling caveat: SPY, QQQ, XLK, and SMH are highly correlated equity factors, so individual regression coefficients can be unstable. For interview discussion, focus on the framework, rolling behavior, residual risk, and stress-testing logic rather than treating each coefficient as a standalone causal estimate.
"""
    output_path.write_text(text)


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    reports_dir = root / "reports"
    figures_dir = reports_dir / "figures"

    tickers = ASSETS + FACTORS
    market = load_market_data(
        tickers=tickers,
        start=args.start,
        end=args.end,
        cache_path=data_dir / "prices.csv",
        refresh=args.refresh,
    )

    asset_returns = market.returns[ASSETS].dropna()
    factor_returns = prepare_factor_frame(market.prices, market.returns)
    common_index = asset_returns.index.intersection(factor_returns.index)
    asset_returns = asset_returns.loc[common_index]
    factor_returns = factor_returns.loc[common_index]

    weights = DEFAULT_WEIGHTS.reindex(ASSETS)
    port_returns = portfolio_returns(asset_returns, weights)

    factor_coefficients, factor_summary = run_factor_models(asset_returns, factor_returns)
    perf = performance_summary(port_returns).to_frame("portfolio")
    var = var_table(port_returns)
    var_backtest_forecasts, var_backtest_summary = run_var_backtests(port_returns, confidences=(0.95, 0.99), window=250)
    stress = run_stress_tests(weights)
    stress["loss_on_notional"] = stress["portfolio_loss"] * args.portfolio_value

    rolling_betas = pd.DataFrame(
        {
            asset: rolling_beta(asset_returns[asset], market.returns["QQQ"], window=63)
            for asset in ASSETS
        }
    ).dropna(how="all")
    rolling_corr = rolling_correlation(asset_returns, window=63).dropna(how="all")

    reports_dir.mkdir(parents=True, exist_ok=True)
    factor_coefficients.to_csv(reports_dir / "factor_coefficients.csv")
    factor_summary.to_csv(reports_dir / "factor_model_summary.csv")
    perf.to_csv(reports_dir / "portfolio_performance.csv")
    var.to_csv(reports_dir / "var_cvar.csv")
    var_backtest_forecasts.to_csv(reports_dir / "var_backtest_forecasts.csv", index=False)
    var_backtest_summary.to_csv(reports_dir / "var_backtest_summary.csv")
    stress.to_csv(reports_dir / "stress_tests.csv")
    rolling_betas.to_csv(reports_dir / "rolling_betas_vs_qqq.csv")
    rolling_corr.to_csv(reports_dir / "rolling_correlations.csv")

    plot_returns = pd.concat([asset_returns, port_returns], axis=1)
    save_cumulative_returns(plot_returns, figures_dir / "cumulative_returns.png")
    save_drawdown(port_returns, figures_dir / "portfolio_drawdown.png")
    save_rolling_correlations(rolling_corr, figures_dir / "rolling_correlations.png")
    save_factor_heatmap(factor_coefficients, figures_dir / "factor_exposures.png")
    save_var_backtest(var_backtest_forecasts, 0.95, figures_dir / "var_backtest_95.png")
    save_var_backtest(var_backtest_forecasts, 0.99, figures_dir / "var_backtest_99.png")
    write_summary_report(
        output_path=reports_dir / "summary.md",
        start_date=str(asset_returns.index.min().date()),
        end_date=str(asset_returns.index.max().date()),
        weights=weights,
        performance=perf,
        var=var,
        stress=stress,
        factor_summary=factor_summary,
        var_backtest_summary=var_backtest_summary,
    )

    print("\nAI Mega-Cap Quant Risk Model")
    print("=" * 32)
    print(f"Date range: {asset_returns.index.min().date()} to {asset_returns.index.max().date()}")
    print(f"Assets: {', '.join(ASSETS)}")
    print(f"Weights: {weights.to_dict()}")
    print("\nPortfolio performance")
    print(perf.round(4).to_string())
    print("\nVaR / CVaR")
    print(var.round(4).to_string())
    print("\nVaR backtesting")
    print(var_backtest_summary.round(4).to_string())
    print("\nStress tests")
    print(stress[["portfolio_return", "portfolio_loss", "loss_on_notional"]].round(4).to_string())
    print(f"\nSaved reports to: {reports_dir}")


if __name__ == "__main__":
    main()
