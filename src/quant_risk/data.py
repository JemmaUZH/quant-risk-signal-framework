from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yfinance as yf


@dataclass(frozen=True)
class MarketData:
    prices: pd.DataFrame
    returns: pd.DataFrame


def download_adjusted_prices(
    tickers: list[str],
    start: str,
    end: str | None = None,
    cache_path: Path | None = None,
    refresh: bool = False,
) -> pd.DataFrame:
    """Download adjusted close prices, optionally caching them to CSV."""
    if cache_path and cache_path.exists() and not refresh:
        prices = pd.read_csv(cache_path, index_col=0, parse_dates=True)
        missing = [ticker for ticker in tickers if ticker not in prices.columns]
        if not missing:
            return prices.sort_index()

    raw = yf.download(
        tickers,
        start=start,
        end=end,
        auto_adjust=True,
        progress=False,
        group_by="column",
        threads=True,
    )

    if raw.empty:
        raise ValueError("No price data returned. Check tickers, dates, or network access.")

    if isinstance(raw.columns, pd.MultiIndex):
        if "Close" in raw.columns.get_level_values(0):
            prices = raw["Close"].copy()
        else:
            prices = raw.xs("Close", axis=1, level=1).copy()
    else:
        prices = raw[["Close"]].copy()
        prices.columns = tickers

    prices = prices.dropna(how="all").sort_index()
    prices = prices.loc[:, [ticker for ticker in tickers if ticker in prices.columns]]

    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        prices.to_csv(cache_path)

    return prices


def build_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Compute simple daily returns from adjusted prices."""
    return prices.pct_change(fill_method=None).dropna(how="all")


def load_market_data(
    tickers: list[str],
    start: str,
    end: str | None,
    cache_path: Path,
    refresh: bool = False,
) -> MarketData:
    prices = download_adjusted_prices(tickers, start, end, cache_path, refresh)
    returns = build_returns(prices)
    return MarketData(prices=prices, returns=returns)
