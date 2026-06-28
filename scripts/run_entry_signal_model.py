from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from quant_risk.data import load_market_data
from quant_signal.backtest import (
    backtest_signal_strategy,
    forward_return_analysis,
    summarize_backtest,
)
from quant_signal.entry_model import build_entry_scores, latest_signal_snapshot
from quant_signal.indicators import compute_indicators
from quant_signal.overlays import (
    apply_position_overlays,
    load_earnings_calendar,
    load_valuation_scores,
)
from quant_signal.plots import (
    save_entry_scores,
    save_period_sharpe,
    save_robustness_heatmap,
    save_strategy_vs_benchmark,
    save_target_weights,
)
from quant_signal.validation import (
    evaluate_period_splits,
    forward_return_lift_vs_avoid,
    robustness_grid,
    signal_frequency_by_year,
    signal_quality_by_bucket,
)


ASSETS = ["NVDA", "GOOGL", "META", "MSFT", "AMZN", "AVGO", "AMD", "TSM"]
FACTORS = ["SPY", "QQQ", "XLK", "SMH", "^VIX", "^TNX"]
BASE_WEIGHTS = pd.Series({asset: 1.0 / len(ASSETS) for asset in ASSETS})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run AI mega-cap entry timing backtest.")
    parser.add_argument("--start", default="2018-01-01", help="Start date, YYYY-MM-DD.")
    parser.add_argument("--end", default=None, help="End date, YYYY-MM-DD. Defaults to latest available.")
    parser.add_argument("--refresh", action="store_true", help="Refresh downloaded market data cache.")
    parser.add_argument("--transaction-cost-bps", type=float, default=10.0, help="One-way transaction cost in basis points.")
    parser.add_argument("--rebalance", choices=["daily", "weekly", "monthly"], default="weekly")
    parser.add_argument("--earnings-calendar", default="config/earnings_calendar.csv")
    parser.add_argument("--valuation-scores", default="config/valuation_scores.csv")
    return parser.parse_args()


def markdown_table(frame: pd.DataFrame, precision: int = 4) -> str:
    rounded = frame.copy()
    numeric_columns = rounded.select_dtypes(include="number").columns
    rounded[numeric_columns] = rounded[numeric_columns].round(precision)
    table = rounded.reset_index()
    header = "| " + " | ".join(table.columns.astype(str)) + " |"
    separator = "| " + " | ".join(["---"] * len(table.columns)) + " |"
    rows = ["| " + " | ".join(str(value) for value in row) + " |" for row in table.to_numpy()]
    return "\n".join([header, separator, *rows])


def write_summary(
    output_path: Path,
    start_date: str,
    end_date: str,
    transaction_cost_bps: float,
    rebalance: str,
    snapshot: pd.DataFrame,
    backtest_summary: pd.DataFrame,
    forward_returns: pd.DataFrame,
    period_splits: pd.DataFrame,
    signal_quality: pd.DataFrame,
    robustness: pd.DataFrame,
    signal_frequency: pd.DataFrame,
    signal_lift: pd.DataFrame,
) -> None:
    strategy = backtest_summary["strategy"]
    benchmark = backtest_summary["benchmark"]
    forward_preview = forward_returns.loc[
        forward_returns["signal"].isin(["Buy", "Accumulate"])
    ].head(18)
    signal_quality_preview = signal_quality.loc[
        signal_quality["signal"].isin(["Buy", "Accumulate", "Avoid"])
    ].head(24)
    robustness_preview = robustness.sort_values("strategy_sharpe", ascending=False).head(10)
    yearly_summary = (
        signal_frequency.loc[signal_frequency["signal"].isin(["Buy", "Accumulate"])]
        .groupby(["year", "signal"])[["days", "total_days"]]
        .sum()
        .assign(pct_days=lambda frame: frame["days"] / frame["total_days"])
        .reset_index()
    )
    signal_lift_preview = signal_lift.loc[signal_lift["horizon_days"].isin([21, 63])].head(32)

    text = f"""# AI Mega-Cap Entry Timing & Backtesting Model

## Setup

- Assets: NVDA, GOOGL, META, MSFT, AMZN, AVGO, AMD, TSM
- Base allocation: equal weight across the eight-stock AI/mega-cap universe
- Sample: {start_date} to {end_date}
- Rebalance frequency: {rebalance}
- Transaction cost: {transaction_cost_bps:.1f} bps per unit of turnover
- Bias control: signals are computed using information available through the close, and positions are shifted by one trading day before returns are applied.

## Latest Signals

{markdown_table(snapshot.set_index("asset"), precision=4)}

## Backtest Summary

{markdown_table(backtest_summary, precision=4)}

## Train / Validation / Test Splits

{markdown_table(period_splits, precision=4)}

## Strategy vs Benchmark

- Strategy annualized return: {strategy["annual_return"]:.2%}
- Benchmark annualized return: {benchmark["annual_return"]:.2%}
- Strategy max drawdown: {strategy["max_drawdown"]:.2%}
- Benchmark max drawdown: {benchmark["max_drawdown"]:.2%}
- Average cash weight: {strategy["average_cash_weight"]:.2%}
- Total transaction cost drag: {strategy["total_transaction_cost"]:.2%}

## Forward Return Sanity Check

Average forward returns after Buy/Accumulate signals:

{markdown_table(forward_preview.set_index(["asset", "horizon_days", "signal"]), precision=4)}

## Signal Quality by Bucket

This table checks whether stronger labels are followed by better forward returns and fewer bad entries.

{markdown_table(signal_quality_preview.set_index(["asset", "horizon_days", "signal"]), precision=4)}

## Signal Frequency

This checks whether the model is too conservative to validate quickly.

{markdown_table(yearly_summary.set_index(["year", "signal"]), precision=4)}

## Buy/Accumulate Lift vs Avoid

This compares forward returns after Buy/Accumulate labels against Avoid periods for the same asset and horizon.

{markdown_table(signal_lift_preview.set_index(["asset", "horizon_days", "signal"]), precision=4)}

## Robustness Check

Top configurations across rebalance frequency and transaction cost assumptions:

{markdown_table(robustness_preview.set_index(["rebalance", "transaction_cost_bps"]), precision=4)}

## Method

The entry score combines trend, controlled pullback, volatility/risk, relative strength versus QQQ, and medium-term momentum. The model maps scores into Buy, Accumulate, Watch, or Avoid labels and converts those labels into partial target weights. This is a research backtest, not investment advice.

## Caveats

- The score weights are heuristic and should be validated with broader walk-forward testing before real use.
- Free market data can contain vendor revisions and missing observations.
- The current version does not include valuation data, analyst revisions, earnings dates, or option-implied volatility.
"""
    output_path.write_text(text)


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    reports_dir = root / "reports" / "signals"
    figures_dir = reports_dir / "figures"

    market = load_market_data(
        tickers=ASSETS + FACTORS,
        start=args.start,
        end=args.end,
        cache_path=data_dir / "prices.csv",
        refresh=args.refresh,
    )
    signal_prices = market.prices.dropna(subset=[*ASSETS, "QQQ"]).copy()

    indicators = compute_indicators(signal_prices, ASSETS, benchmark="QQQ")
    signals = build_entry_scores(indicators)
    signals = apply_position_overlays(
        signals=signals,
        prices=signal_prices,
        earnings_calendar=load_earnings_calendar(root / args.earnings_calendar),
        valuation_scores=load_valuation_scores(root / args.valuation_scores),
    )
    signal_wide_index = signals["date"].drop_duplicates().sort_values()
    asset_returns = signal_prices[ASSETS].pct_change(fill_method=None).reindex(signal_wide_index).dropna()
    signals = signals.loc[signals["date"].isin(asset_returns.index)].copy()

    backtest, weight_history = backtest_signal_strategy(
        asset_returns=asset_returns,
        signals=signals,
        base_weights=BASE_WEIGHTS,
        transaction_cost_bps=args.transaction_cost_bps,
        rebalance_frequency=args.rebalance,
    )
    backtest_summary = summarize_backtest(backtest)
    snapshot = latest_signal_snapshot(signals)
    forward_returns = forward_return_analysis(signals, signal_prices[ASSETS])
    period_splits = evaluate_period_splits(backtest)
    signal_quality = signal_quality_by_bucket(signals, signal_prices[ASSETS])
    signal_frequency = signal_frequency_by_year(signals)
    signal_lift = forward_return_lift_vs_avoid(signal_quality)
    robustness = robustness_grid(asset_returns, signals, BASE_WEIGHTS)

    reports_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    signals.to_csv(reports_dir / "entry_signals.csv", index=False)
    snapshot.to_csv(reports_dir / "latest_signal_snapshot.csv", index=False)
    backtest.to_csv(reports_dir / "backtest_results.csv")
    weight_history.to_csv(reports_dir / "target_weights.csv")
    backtest_summary.to_csv(reports_dir / "backtest_summary.csv")
    forward_returns.to_csv(reports_dir / "forward_return_analysis.csv", index=False)
    period_splits.to_csv(reports_dir / "period_split_performance.csv")
    signal_quality.to_csv(reports_dir / "signal_quality_by_bucket.csv", index=False)
    signal_frequency.to_csv(reports_dir / "signal_frequency_by_year.csv", index=False)
    signal_lift.to_csv(reports_dir / "forward_return_lift_vs_avoid.csv", index=False)
    robustness.to_csv(reports_dir / "robustness_grid.csv", index=False)

    save_strategy_vs_benchmark(backtest, figures_dir / "strategy_vs_benchmark.png")
    save_entry_scores(signals, figures_dir / "entry_scores.png")
    save_target_weights(weight_history, figures_dir / "target_weights.png")
    save_period_sharpe(period_splits, figures_dir / "period_sharpe.png")
    save_robustness_heatmap(robustness, figures_dir / "robustness_sharpe_heatmap.png")
    write_summary(
        output_path=reports_dir / "summary.md",
        start_date=str(asset_returns.index.min().date()),
        end_date=str(asset_returns.index.max().date()),
        transaction_cost_bps=args.transaction_cost_bps,
        rebalance=args.rebalance,
        snapshot=snapshot,
        backtest_summary=backtest_summary,
        forward_returns=forward_returns,
        period_splits=period_splits,
        signal_quality=signal_quality,
        robustness=robustness,
        signal_frequency=signal_frequency,
        signal_lift=signal_lift,
    )

    print("\nAI Mega-Cap Entry Timing & Backtesting Model")
    print("=" * 48)
    print(f"Date range: {asset_returns.index.min().date()} to {asset_returns.index.max().date()}")
    print(f"Rebalance: {args.rebalance}, transaction cost: {args.transaction_cost_bps:.1f} bps")
    print("\nLatest signals")
    print(snapshot[["asset", "price", "entry_score", "signal", "position_multiplier", "adjusted_position_multiplier", "market_regime"]].round(3).to_string(index=False))
    print("\nBacktest summary")
    print(backtest_summary.round(4).to_string())
    print("\nPeriod splits")
    print(period_splits.round(4).to_string())
    print(f"\nSaved signal reports to: {reports_dir}")


if __name__ == "__main__":
    main()
