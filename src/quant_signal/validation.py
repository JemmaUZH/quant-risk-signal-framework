from __future__ import annotations

import pandas as pd

from quant_risk.metrics import performance_summary
from quant_signal.backtest import backtest_signal_strategy


DEFAULT_PERIODS = {
    "development_2018_2022": ("2018-01-01", "2022-12-31"),
    "validation_2023_2024": ("2023-01-01", "2024-12-31"),
    "test_2025_latest": ("2025-01-01", None),
}


def evaluate_period_splits(
    results: pd.DataFrame,
    periods: dict[str, tuple[str, str | None]] | None = None,
) -> pd.DataFrame:
    """Summarize strategy and benchmark performance by time split."""
    periods = periods or DEFAULT_PERIODS
    rows = []

    for period_name, (start, end) in periods.items():
        period_results = results.loc[results.index >= pd.Timestamp(start)]
        if end is not None:
            period_results = period_results.loc[period_results.index <= pd.Timestamp(end)]

        if len(period_results) < 30:
            continue

        strategy = performance_summary(period_results["strategy_return_net"])
        benchmark = performance_summary(period_results["benchmark_return"])
        rows.append(
            {
                "period": period_name,
                "start": period_results.index.min().date(),
                "end": period_results.index.max().date(),
                "observations": len(period_results),
                "strategy_annual_return": strategy["annual_return"],
                "benchmark_annual_return": benchmark["annual_return"],
                "strategy_sharpe": strategy["sharpe_ratio"],
                "benchmark_sharpe": benchmark["sharpe_ratio"],
                "strategy_max_drawdown": strategy["max_drawdown"],
                "benchmark_max_drawdown": benchmark["max_drawdown"],
                "strategy_volatility": strategy["annual_volatility"],
                "benchmark_volatility": benchmark["annual_volatility"],
            }
        )

    return pd.DataFrame(rows).set_index("period")


def signal_quality_by_bucket(
    signals: pd.DataFrame,
    prices: pd.DataFrame,
    horizons: tuple[int, ...] = (21, 63, 126),
) -> pd.DataFrame:
    """Measure forward-return quality by signal bucket."""
    rows = []

    for asset, asset_signals in signals.groupby("asset"):
        asset_frame = asset_signals.set_index("date").sort_index()
        asset_prices = prices[asset].reindex(asset_frame.index)

        for horizon in horizons:
            forward_return = asset_prices.shift(-horizon) / asset_prices - 1.0
            sample = pd.DataFrame(
                {
                    "signal": asset_frame["signal"],
                    "entry_score": asset_frame["entry_score"],
                    "forward_return": forward_return,
                }
            ).dropna()

            if sample.empty:
                continue

            grouped = sample.groupby("signal")
            quality = grouped["forward_return"].agg(["count", "mean", "median", "std"])
            quality["hit_rate_positive"] = grouped["forward_return"].apply(lambda values: (values > 0).mean())
            quality["bad_entry_rate_5pct"] = grouped["forward_return"].apply(lambda values: (values < -0.05).mean())
            quality["avg_entry_score"] = grouped["entry_score"].mean()
            quality["asset"] = asset
            quality["horizon_days"] = horizon
            rows.append(quality.reset_index())

    if not rows:
        return pd.DataFrame()

    signal_order = {"Buy": 0, "Accumulate": 1, "Watch": 2, "Avoid": 3, "No Signal": 4}
    output = pd.concat(rows, ignore_index=True)
    output["_signal_order"] = output["signal"].map(signal_order).fillna(99)
    return output.sort_values(["asset", "horizon_days", "_signal_order"]).drop(columns="_signal_order")


def signal_frequency_by_year(signals: pd.DataFrame) -> pd.DataFrame:
    """Count signal labels by asset and calendar year."""
    sample = signals.copy()
    sample["year"] = pd.to_datetime(sample["date"]).dt.year
    grouped = sample.groupby(["year", "asset", "signal"]).size().rename("days").reset_index()
    totals = sample.groupby(["year", "asset"]).size().rename("total_days").reset_index()
    output = grouped.merge(totals, on=["year", "asset"], how="left")
    output["pct_days"] = output["days"] / output["total_days"]
    return output.sort_values(["year", "asset", "signal"])


def forward_return_lift_vs_avoid(signal_quality: pd.DataFrame) -> pd.DataFrame:
    """Compare Buy/Accumulate forward returns against Avoid for each asset/horizon."""
    rows = []
    if signal_quality.empty:
        return pd.DataFrame()

    for (asset, horizon), group in signal_quality.groupby(["asset", "horizon_days"]):
        avoid = group.loc[group["signal"] == "Avoid"]
        if avoid.empty:
            continue
        avoid_mean = float(avoid["mean"].iloc[0])
        avoid_hit_rate = float(avoid["hit_rate_positive"].iloc[0])

        for label in ["Buy", "Accumulate"]:
            candidate = group.loc[group["signal"] == label]
            if candidate.empty:
                continue
            rows.append(
                {
                    "asset": asset,
                    "horizon_days": horizon,
                    "signal": label,
                    "count": int(candidate["count"].iloc[0]),
                    "signal_mean_forward_return": float(candidate["mean"].iloc[0]),
                    "avoid_mean_forward_return": avoid_mean,
                    "mean_return_lift": float(candidate["mean"].iloc[0]) - avoid_mean,
                    "signal_hit_rate": float(candidate["hit_rate_positive"].iloc[0]),
                    "avoid_hit_rate": avoid_hit_rate,
                    "hit_rate_lift": float(candidate["hit_rate_positive"].iloc[0]) - avoid_hit_rate,
                }
            )

    return pd.DataFrame(rows).sort_values(["asset", "horizon_days", "signal"])


def robustness_grid(
    asset_returns: pd.DataFrame,
    signals: pd.DataFrame,
    base_weights: pd.Series,
    transaction_costs_bps: tuple[float, ...] = (0.0, 5.0, 10.0, 25.0, 50.0),
    rebalance_frequencies: tuple[str, ...] = ("daily", "weekly", "monthly"),
) -> pd.DataFrame:
    """Run the same model across cost and rebalance assumptions."""
    rows = []

    for rebalance in rebalance_frequencies:
        for cost_bps in transaction_costs_bps:
            results, _ = backtest_signal_strategy(
                asset_returns=asset_returns,
                signals=signals,
                base_weights=base_weights,
                transaction_cost_bps=cost_bps,
                rebalance_frequency=rebalance,
            )
            strategy = performance_summary(results["strategy_return_net"])
            benchmark = performance_summary(results["benchmark_return"])
            rows.append(
                {
                    "rebalance": rebalance,
                    "transaction_cost_bps": cost_bps,
                    "strategy_annual_return": strategy["annual_return"],
                    "benchmark_annual_return": benchmark["annual_return"],
                    "strategy_sharpe": strategy["sharpe_ratio"],
                    "benchmark_sharpe": benchmark["sharpe_ratio"],
                    "strategy_max_drawdown": strategy["max_drawdown"],
                    "benchmark_max_drawdown": benchmark["max_drawdown"],
                    "average_turnover": results["turnover"].mean(),
                    "total_transaction_cost": results["transaction_cost"].sum(),
                    "average_cash_weight": results["cash_weight"].mean(),
                    "final_strategy_equity": results["strategy_equity"].iloc[-1],
                    "final_benchmark_equity": results["benchmark_equity"].iloc[-1],
                }
            )

    return pd.DataFrame(rows).sort_values(["rebalance", "transaction_cost_bps"])
