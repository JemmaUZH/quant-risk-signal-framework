from __future__ import annotations

import numpy as np
import pandas as pd

from quant_risk.metrics import performance_summary


def build_target_weights(
    signals: pd.DataFrame,
    base_weights: pd.Series,
    max_single_stock_weight: float = 0.35,
    max_total_invested_weight: float = 0.80,
) -> pd.DataFrame:
    multiplier_column = "adjusted_position_multiplier" if "adjusted_position_multiplier" in signals.columns else "position_multiplier"
    pivot = signals.pivot(index="date", columns="asset", values=multiplier_column)
    pivot = pivot.reindex(columns=base_weights.index).fillna(0.0)
    target = pivot.multiply(base_weights, axis=1)
    target = target.clip(lower=0.0, upper=max_single_stock_weight)
    total_weight = target.sum(axis=1)
    scale = (max_total_invested_weight / total_weight).clip(upper=1.0)
    target = target.multiply(scale.fillna(1.0), axis=0)
    return target


def apply_rebalance_frequency(target_weights: pd.DataFrame, frequency: str) -> pd.DataFrame:
    if frequency == "daily":
        return target_weights
    if frequency == "weekly":
        rebalance_mask = target_weights.index.to_series().dt.weekday == 4
    elif frequency == "monthly":
        rebalance_mask = target_weights.index.to_period("M") != target_weights.index.to_series().shift(1).dt.to_period("M")
    else:
        raise ValueError("frequency must be one of: daily, weekly, monthly")

    applied = target_weights.copy() * np.nan
    applied.iloc[0] = target_weights.iloc[0]
    applied.loc[rebalance_mask] = target_weights.loc[rebalance_mask]
    return applied.ffill().fillna(0.0)


def backtest_signal_strategy(
    asset_returns: pd.DataFrame,
    signals: pd.DataFrame,
    base_weights: pd.Series,
    transaction_cost_bps: float = 10.0,
    rebalance_frequency: str = "weekly",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Backtest score-based targets, shifting positions by one day."""
    target_weights = build_target_weights(signals, base_weights)
    target_weights = target_weights.reindex(asset_returns.index).ffill().fillna(0.0)
    target_weights = apply_rebalance_frequency(target_weights, rebalance_frequency)

    active_weights = target_weights.shift(1).fillna(0.0)
    gross_returns = (active_weights * asset_returns).sum(axis=1)

    turnover = target_weights.diff().abs().sum(axis=1).fillna(target_weights.abs().sum(axis=1))
    transaction_cost = turnover * transaction_cost_bps / 10_000.0
    net_returns = gross_returns - transaction_cost

    benchmark_weights = base_weights.reindex(asset_returns.columns).fillna(0.0)
    benchmark_returns = (asset_returns * benchmark_weights).sum(axis=1)

    results = pd.DataFrame(
        {
            "strategy_return_gross": gross_returns,
            "transaction_cost": transaction_cost,
            "strategy_return_net": net_returns,
            "benchmark_return": benchmark_returns,
            "turnover": turnover,
            "cash_weight": 1.0 - target_weights.sum(axis=1),
        },
        index=asset_returns.index,
    )
    results["strategy_equity"] = (1.0 + results["strategy_return_net"]).cumprod()
    results["benchmark_equity"] = (1.0 + results["benchmark_return"]).cumprod()

    weight_history = target_weights.add_prefix("target_")
    weight_history["cash_weight"] = results["cash_weight"]
    return results, weight_history


def summarize_backtest(results: pd.DataFrame) -> pd.DataFrame:
    strategy = performance_summary(results["strategy_return_net"]).rename("strategy")
    benchmark = performance_summary(results["benchmark_return"]).rename("benchmark")
    summary = pd.concat([strategy, benchmark], axis=1)
    summary.loc["average_turnover", "strategy"] = results["turnover"].mean()
    summary.loc["total_transaction_cost", "strategy"] = results["transaction_cost"].sum()
    summary.loc["average_cash_weight", "strategy"] = results["cash_weight"].mean()
    return summary


def forward_return_analysis(
    signals: pd.DataFrame,
    prices: pd.DataFrame,
    horizons: tuple[int, ...] = (21, 63, 126),
) -> pd.DataFrame:
    """Measure forward returns by signal label. Used for signal sanity checks."""
    rows = []
    for asset, asset_signals in signals.groupby("asset"):
        asset_frame = asset_signals.set_index("date").sort_index()
        asset_prices = prices[asset].reindex(asset_frame.index)
        for horizon in horizons:
            forward_return = asset_prices.shift(-horizon) / asset_prices - 1.0
            grouped = forward_return.groupby(asset_frame["signal"]).agg(["count", "mean", "median"])
            grouped["asset"] = asset
            grouped["horizon_days"] = horizon
            rows.append(grouped.reset_index())
    return pd.concat(rows, ignore_index=True).sort_values(["asset", "horizon_days", "signal"])
