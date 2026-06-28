from __future__ import annotations

import numpy as np
import pandas as pd


def min_max_score(series: pd.Series, lower: float, upper: float) -> pd.Series:
    """Scale a series to 0-100 where lower maps to 0 and upper maps to 100."""
    score = (series - lower) / (upper - lower) * 100.0
    return score.clip(0.0, 100.0)


def inverse_min_max_score(series: pd.Series, lower: float, upper: float) -> pd.Series:
    """Scale a series to 0-100 where lower is better and upper is worse."""
    return (100.0 - min_max_score(series, lower, upper)).clip(0.0, 100.0)


def pullback_score(drawdown: pd.Series) -> pd.Series:
    """Reward controlled pullbacks, while penalizing tiny dips and deep breaks."""
    dd = drawdown.abs()
    too_small = min_max_score(dd, 0.00, 0.08) * 0.7
    sweet_spot = pd.Series(100.0, index=drawdown.index)
    too_deep = inverse_min_max_score(dd, 0.18, 0.35)

    score = pd.concat([too_small, sweet_spot, too_deep], axis=1).min(axis=1)
    score = score.where(dd >= 0.08, too_small)
    score = score.where(dd <= 0.18, too_deep)
    return score.clip(0.0, 100.0)


def compute_asset_indicators(
    prices: pd.Series,
    benchmark_prices: pd.Series,
    short_window: int = 50,
    long_window: int = 200,
    volatility_window: int = 20,
    relative_strength_window: int = 63,
) -> pd.DataFrame:
    """Compute trend, pullback, risk, and relative-strength indicators."""
    returns = prices.pct_change(fill_method=None)
    benchmark_returns = benchmark_prices.pct_change(fill_method=None)

    sma_short = prices.rolling(short_window).mean()
    sma_long = prices.rolling(long_window).mean()
    high_252 = prices.rolling(252).max()
    drawdown = prices / high_252 - 1.0

    realized_vol = returns.rolling(volatility_window).std() * np.sqrt(252)
    vol_rank = realized_vol.rolling(252).rank(pct=True)
    rel_strength = (
        (1.0 + returns).rolling(relative_strength_window).apply(np.prod, raw=True)
        - (1.0 + benchmark_returns).rolling(relative_strength_window).apply(np.prod, raw=True)
    )
    momentum_126 = prices.pct_change(126, fill_method=None)

    trend_raw = (
        0.45 * (prices / sma_short - 1.0)
        + 0.45 * (prices / sma_long - 1.0)
        + 0.10 * (sma_short / sma_long - 1.0)
    )
    trend_score = min_max_score(trend_raw, -0.10, 0.15)
    risk_score = inverse_min_max_score(vol_rank, 0.20, 0.90)
    rs_score = min_max_score(rel_strength, -0.15, 0.20)
    momentum_score = min_max_score(momentum_126, -0.20, 0.45)

    return pd.DataFrame(
        {
            "price": prices,
            "return": returns,
            "sma_50": sma_short,
            "sma_200": sma_long,
            "drawdown_252": drawdown,
            "realized_vol_20": realized_vol,
            "vol_rank_252": vol_rank,
            "relative_strength_63": rel_strength,
            "momentum_126": momentum_126,
            "trend_score": trend_score,
            "pullback_score": pullback_score(drawdown),
            "risk_score": risk_score,
            "relative_strength_score": rs_score,
            "momentum_score": momentum_score,
        }
    )


def compute_indicators(
    prices: pd.DataFrame,
    assets: list[str],
    benchmark: str = "QQQ",
) -> dict[str, pd.DataFrame]:
    benchmark_prices = prices[benchmark]
    return {
        asset: compute_asset_indicators(prices[asset], benchmark_prices)
        for asset in assets
    }
