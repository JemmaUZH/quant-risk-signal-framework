from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from quant_live.paper import (
    append_csv,
    build_rebalance_plan,
    execute_pending_orders,
    holdings_snapshot,
    load_config,
    load_state,
    orders_from_plan,
    portfolio_value,
    save_state,
    write_markdown_report,
)
from quant_risk.data import load_market_data
from quant_signal.entry_model import build_entry_scores, latest_signal_snapshot
from quant_signal.indicators import compute_indicators
from quant_signal.overlays import (
    apply_position_overlays,
    load_earnings_calendar,
    load_valuation_scores,
)


FACTORS = ["SPY", "QQQ", "XLK", "SMH", "^VIX", "^TNX"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run paper trading workflow for AI mega-cap strategy.")
    parser.add_argument("--start", default="2018-01-01", help="Start date for indicator history.")
    parser.add_argument("--end", default=None, help="End date, YYYY-MM-DD. Defaults to latest available.")
    parser.add_argument("--refresh", action="store_true", help="Refresh market data cache.")
    parser.add_argument("--reset", action="store_true", help="Reset paper account state to initial cash.")
    parser.add_argument("--config", default="config/paper_portfolio.json", help="Paper portfolio config path.")
    parser.add_argument("--earnings-calendar", default="config/earnings_calendar.csv")
    parser.add_argument("--valuation-scores", default="config/valuation_scores.csv")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]
    config = load_config(root / args.config)
    data_dir = root / "data"
    live_dir = root / "reports" / "live"
    state_path = live_dir / "paper_state.json"

    market = load_market_data(
        tickers=config.assets + FACTORS,
        start=args.start,
        end=args.end,
        cache_path=data_dir / "prices.csv",
        refresh=args.refresh,
    )
    signal_prices = market.prices.dropna(subset=[*config.assets, "QQQ"]).copy()
    indicators = compute_indicators(signal_prices, config.assets, benchmark="QQQ")
    signals = build_entry_scores(indicators)
    signals = apply_position_overlays(
        signals=signals,
        prices=signal_prices,
        earnings_calendar=load_earnings_calendar(root / args.earnings_calendar),
        valuation_scores=load_valuation_scores(root / args.valuation_scores),
        config=config.risk_limits,
    )
    snapshot = latest_signal_snapshot(signals)

    state = load_state(state_path, config, reset=args.reset)
    latest_valuation_date = signal_prices.index.max()
    latest_prices = signal_prices.loc[latest_valuation_date, config.assets]

    state, executed_orders = execute_pending_orders(
        state=state,
        prices=signal_prices[config.assets],
        config=config,
        latest_date=latest_valuation_date,
    )

    signal_date = str(pd.Timestamp(snapshot["date"].max()).date())
    if state.get("last_signal_date") != signal_date:
        plan = build_rebalance_plan(
            state=state,
            snapshot=snapshot,
            prices=signal_prices[config.assets],
            config=config,
        )
        new_orders = orders_from_plan(plan)
        state["pending_orders"].extend(new_orders)
        state["last_signal_date"] = signal_date
    else:
        plan = build_rebalance_plan(
            state=state,
            snapshot=snapshot,
            prices=signal_prices[config.assets],
            config=config,
        )
        new_orders = []

    account_value = portfolio_value(state, latest_prices, config.assets)
    holdings = holdings_snapshot(state, latest_prices, config.assets)
    state["last_valuation_date"] = str(latest_valuation_date.date())
    save_state(state_path, state)

    live_dir.mkdir(parents=True, exist_ok=True)
    snapshot.to_csv(live_dir / "latest_signal_report.csv", index=False)
    plan.to_csv(live_dir / "latest_rebalance_plan.csv", index=False)
    holdings.to_csv(live_dir / "latest_holdings.csv", index=False)

    history_row = pd.DataFrame(
        [
            {
                "valuation_date": str(latest_valuation_date.date()),
                "signal_date": signal_date,
                "account_value": account_value,
                "cash": float(state["cash"]),
                "invested_value": account_value - float(state["cash"]),
                "pending_order_count": len(state.get("pending_orders", [])),
            }
        ]
    )
    append_csv(live_dir / "portfolio_history.csv", history_row)
    append_csv(live_dir / "trade_journal.csv", executed_orders)

    write_markdown_report(
        output_path=live_dir / "daily_report.md",
        valuation_date=str(latest_valuation_date.date()),
        signal_date=signal_date,
        account_value=account_value,
        holdings=holdings,
        snapshot=snapshot,
        plan=plan,
        executed_orders=executed_orders,
        pending_orders=state.get("pending_orders", []),
    )

    print("\nPaper Trading Daily Report")
    print("=" * 32)
    print(f"Valuation date: {latest_valuation_date.date()}")
    print(f"Signal date: {signal_date}")
    print(f"Account value: ${account_value:,.2f}")
    print("\nLatest signals")
    print(snapshot[["asset", "price", "entry_score", "signal", "position_multiplier", "adjusted_position_multiplier", "market_regime"]].round(3).to_string(index=False))
    print("\nRebalance plan")
    print(plan[["asset", "market_regime", "overlay_multiplier", "current_weight", "target_weight", "dollar_trade", "planned_shares", "side", "execution_date"]].round(4).to_string(index=False))
    if new_orders:
        print(f"\nNew pending orders: {len(new_orders)}")
    else:
        print("\nNew pending orders: 0")
    print(f"Total pending orders: {len(state.get('pending_orders', []))}")
    print(f"Saved live report to: {live_dir / 'daily_report.md'}")


if __name__ == "__main__":
    main()
