from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from pandas.tseries.offsets import BDay


@dataclass(frozen=True)
class PaperConfig:
    initial_cash: float
    assets: list[str]
    base_weights: pd.Series
    risk_limits: dict[str, Any]
    execution: dict[str, Any]


def load_config(path: Path) -> PaperConfig:
    raw = json.loads(path.read_text())
    return PaperConfig(
        initial_cash=float(raw["initial_cash"]),
        assets=list(raw["assets"]),
        base_weights=pd.Series(raw["base_weights"], dtype=float),
        risk_limits=dict(raw["risk_limits"]),
        execution=dict(raw["execution"]),
    )


def initial_state(config: PaperConfig) -> dict[str, Any]:
    return {
        "cash": config.initial_cash,
        "positions": {asset: 0.0 for asset in config.assets},
        "pending_orders": [],
        "last_signal_date": None,
        "last_valuation_date": None,
    }


def load_state(path: Path, config: PaperConfig, reset: bool = False) -> dict[str, Any]:
    if reset or not path.exists():
        state = initial_state(config)
        save_state(path, state)
        return state

    state = json.loads(path.read_text())
    for asset in config.assets:
        state.setdefault("positions", {}).setdefault(asset, 0.0)
    state.setdefault("pending_orders", [])
    state.setdefault("last_signal_date", None)
    state.setdefault("last_valuation_date", None)
    return state


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True))


def portfolio_value(state: dict[str, Any], prices: pd.Series, assets: list[str]) -> float:
    value = float(state["cash"])
    for asset in assets:
        value += float(state["positions"].get(asset, 0.0)) * float(prices[asset])
    return value


def holdings_snapshot(state: dict[str, Any], prices: pd.Series, assets: list[str]) -> pd.DataFrame:
    total_value = portfolio_value(state, prices, assets)
    rows = []
    for asset in assets:
        shares = float(state["positions"].get(asset, 0.0))
        price = float(prices[asset])
        market_value = shares * price
        rows.append(
            {
                "asset": asset,
                "shares": shares,
                "price": price,
                "market_value": market_value,
                "current_weight": market_value / total_value if total_value else 0.0,
            }
        )
    rows.append(
        {
            "asset": "CASH",
            "shares": 1.0,
            "price": 1.0,
            "market_value": float(state["cash"]),
            "current_weight": float(state["cash"]) / total_value if total_value else 0.0,
        }
    )
    return pd.DataFrame(rows)


def build_target_weights(snapshot: pd.DataFrame, config: PaperConfig) -> pd.Series:
    risk = config.risk_limits
    max_single = float(risk["max_single_stock_weight"])
    max_total = float(risk["max_total_invested_weight"])

    multiplier_column = "adjusted_position_multiplier" if "adjusted_position_multiplier" in snapshot.columns else "position_multiplier"
    signal_multiplier = snapshot.set_index("asset")[multiplier_column].reindex(config.assets).fillna(0.0)
    target = config.base_weights.reindex(config.assets).fillna(0.0) * signal_multiplier
    target = target.clip(lower=0.0, upper=max_single)

    total = float(target.sum())
    if total > max_total and total > 0:
        target = target * (max_total / total)

    return target


def next_execution_date(signal_date: pd.Timestamp, price_index: pd.DatetimeIndex) -> str | None:
    future_dates = price_index[price_index > signal_date]
    if len(future_dates) == 0:
        return str((signal_date + BDay(1)).date())
    return str(future_dates.min().date())


def execute_pending_orders(
    state: dict[str, Any],
    prices: pd.DataFrame,
    config: PaperConfig,
    latest_date: pd.Timestamp,
) -> tuple[dict[str, Any], pd.DataFrame]:
    executed = []
    remaining = []
    cost_bps = float(config.risk_limits["transaction_cost_bps"])

    for order in state.get("pending_orders", []):
        execution_date = pd.Timestamp(order["execution_date"])
        asset = order["asset"]
        available_execution_dates = prices.index[(prices.index >= execution_date) & (prices.index <= latest_date)]
        if execution_date > latest_date or asset not in prices.columns or len(available_execution_dates) == 0:
            remaining.append(order)
            continue

        actual_execution_date = available_execution_dates.min()
        execution_price = float(prices.loc[actual_execution_date, asset])
        planned_shares = float(order["planned_shares"])
        notional = planned_shares * execution_price
        commission = abs(notional) * cost_bps / 10_000.0

        if planned_shares > 0:
            cash_needed = notional + commission
            if cash_needed > float(state["cash"]):
                planned_shares = max((float(state["cash"]) - commission) / execution_price, 0.0)
                notional = planned_shares * execution_price
                commission = abs(notional) * cost_bps / 10_000.0
        else:
            current_shares = float(state["positions"].get(asset, 0.0))
            planned_shares = max(planned_shares, -current_shares)
            notional = planned_shares * execution_price
            commission = abs(notional) * cost_bps / 10_000.0

        if abs(planned_shares) <= 1e-10:
            order["status"] = "skipped_insufficient_cash_or_shares"
            executed.append(order)
            continue

        state["positions"][asset] = float(state["positions"].get(asset, 0.0)) + planned_shares
        state["cash"] = float(state["cash"]) - notional - commission

        executed.append(
            {
                **order,
                "status": "executed",
                "actual_execution_date": str(actual_execution_date.date()),
                "actual_shares": planned_shares,
                "execution_price": execution_price,
                "notional": notional,
                "commission": commission,
                "cash_after": float(state["cash"]),
            }
        )

    state["pending_orders"] = remaining
    return state, pd.DataFrame(executed)


def build_rebalance_plan(
    state: dict[str, Any],
    snapshot: pd.DataFrame,
    prices: pd.DataFrame,
    config: PaperConfig,
) -> pd.DataFrame:
    signal_date = pd.Timestamp(snapshot["date"].max())
    current_prices = prices.loc[signal_date, config.assets]
    total_value = portfolio_value(state, current_prices, config.assets)
    target_weights = build_target_weights(snapshot, config)
    current_holdings = holdings_snapshot(state, current_prices, config.assets).set_index("asset")

    execution_date = next_execution_date(signal_date, prices.index)
    min_trade = float(config.risk_limits["min_trade_dollars"])
    allow_fractional = bool(config.risk_limits["allow_fractional_shares"])

    rows = []
    signal_map = snapshot.set_index("asset")
    for asset in config.assets:
        price = float(current_prices[asset])
        target_weight = float(target_weights[asset])
        current_weight = float(current_holdings.loc[asset, "current_weight"])
        current_value = float(current_holdings.loc[asset, "market_value"])
        target_value = total_value * target_weight
        dollar_trade = target_value - current_value
        planned_shares = dollar_trade / price if price else 0.0
        if not allow_fractional:
            planned_shares = float(int(planned_shares))
            dollar_trade = planned_shares * price

        if abs(dollar_trade) < min_trade or execution_date is None:
            planned_shares = 0.0
            dollar_trade = 0.0

        rows.append(
            {
                "signal_date": str(signal_date.date()),
                "execution_date": execution_date,
                "asset": asset,
                "price": price,
                "signal": signal_map.loc[asset, "signal"],
                "entry_score": float(signal_map.loc[asset, "entry_score"]),
                "raw_position_multiplier": float(signal_map.loc[asset, "position_multiplier"]),
                "adjusted_position_multiplier": float(
                    signal_map.loc[asset, "adjusted_position_multiplier"]
                    if "adjusted_position_multiplier" in signal_map.columns
                    else signal_map.loc[asset, "position_multiplier"]
                ),
                "market_regime": signal_map.loc[asset, "market_regime"] if "market_regime" in signal_map.columns else "unknown",
                "overlay_multiplier": float(signal_map.loc[asset, "overlay_multiplier"]) if "overlay_multiplier" in signal_map.columns else 1.0,
                "volatility_multiplier": float(signal_map.loc[asset, "volatility_multiplier"]) if "volatility_multiplier" in signal_map.columns else 1.0,
                "earnings_multiplier": float(signal_map.loc[asset, "earnings_multiplier"]) if "earnings_multiplier" in signal_map.columns else 1.0,
                "valuation_multiplier": float(signal_map.loc[asset, "valuation_multiplier"]) if "valuation_multiplier" in signal_map.columns else 1.0,
                "current_weight": current_weight,
                "target_weight": target_weight,
                "current_value": current_value,
                "target_value": target_value,
                "dollar_trade": dollar_trade,
                "planned_shares": planned_shares,
                "side": "BUY" if planned_shares > 0 else "SELL" if planned_shares < 0 else "HOLD",
            }
        )

    return pd.DataFrame(rows)


def orders_from_plan(plan: pd.DataFrame) -> list[dict[str, Any]]:
    tradable = plan.loc[plan["side"].isin(["BUY", "SELL"])].copy()
    return [
        {
            "generated_date": row["signal_date"],
            "execution_date": row["execution_date"],
            "asset": row["asset"],
            "side": row["side"],
            "planned_shares": float(row["planned_shares"]),
            "planned_price": float(row["price"]),
            "entry_score": float(row["entry_score"]),
            "signal": row["signal"],
            "target_weight": float(row["target_weight"]),
        }
        for _, row in tradable.iterrows()
    ]


def append_csv(path: Path, frame: pd.DataFrame) -> None:
    if frame.empty:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, mode="a", index=False, header=not path.exists())


def write_markdown_report(
    output_path: Path,
    valuation_date: str,
    signal_date: str,
    account_value: float,
    holdings: pd.DataFrame,
    snapshot: pd.DataFrame,
    plan: pd.DataFrame,
    executed_orders: pd.DataFrame,
    pending_orders: list[dict[str, Any]],
) -> None:
    def table(frame: pd.DataFrame) -> str:
        if frame.empty:
            return "_None._"
        rounded = frame.copy()
        numeric = rounded.select_dtypes(include="number").columns
        rounded[numeric] = rounded[numeric].round(4)
        header = "| " + " | ".join(rounded.columns.astype(str)) + " |"
        separator = "| " + " | ".join(["---"] * len(rounded.columns)) + " |"
        rows = ["| " + " | ".join(str(value) for value in row) + " |" for row in rounded.to_numpy()]
        return "\n".join([header, separator, *rows])

    text = f"""# Paper Trading Daily Report

## Account

- Valuation date: {valuation_date}
- Signal date: {signal_date}
- Account value: ${account_value:,.2f}
- Mode: paper trading only; no broker orders are sent.

## Latest Signals

{table(snapshot[["asset", "price", "entry_score", "signal", "position_multiplier", "adjusted_position_multiplier", "market_regime", "overlay_multiplier"]])}

## Holdings

{table(holdings)}

## Rebalance Plan

{table(plan[["asset", "signal", "entry_score", "market_regime", "overlay_multiplier", "current_weight", "target_weight", "dollar_trade", "planned_shares", "side", "execution_date"]])}

## Orders Executed This Run

{table(executed_orders)}

## Pending Orders

{table(pd.DataFrame(pending_orders))}
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text)
