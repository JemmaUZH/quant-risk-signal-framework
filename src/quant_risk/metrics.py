from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm


TRADING_DAYS = 252


def portfolio_returns(asset_returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    aligned_weights = weights.reindex(asset_returns.columns)
    if aligned_weights.isna().any():
        missing = aligned_weights[aligned_weights.isna()].index.tolist()
        raise ValueError(f"Missing portfolio weights for: {missing}")
    return (asset_returns * aligned_weights).sum(axis=1).rename("portfolio")


def performance_summary(returns: pd.Series) -> pd.Series:
    cumulative = (1.0 + returns).cumprod()
    drawdown = cumulative / cumulative.cummax() - 1.0

    annual_return = returns.mean() * TRADING_DAYS
    annual_vol = returns.std(ddof=1) * np.sqrt(TRADING_DAYS)
    sharpe = annual_return / annual_vol if annual_vol else np.nan

    return pd.Series(
        {
            "annual_return": annual_return,
            "annual_volatility": annual_vol,
            "sharpe_ratio": sharpe,
            "max_drawdown": drawdown.min(),
            "best_day": returns.max(),
            "worst_day": returns.min(),
        }
    )


def rolling_beta(asset_returns: pd.Series, benchmark_returns: pd.Series, window: int = 63) -> pd.Series:
    covariance = asset_returns.rolling(window).cov(benchmark_returns)
    variance = benchmark_returns.rolling(window).var()
    return (covariance / variance).rename(f"{asset_returns.name}_beta")


def rolling_correlation(asset_returns: pd.DataFrame, window: int = 63) -> pd.DataFrame:
    pairs = {}
    columns = asset_returns.columns.tolist()
    for i, left in enumerate(columns):
        for right in columns[i + 1 :]:
            pairs[f"{left}_{right}"] = asset_returns[left].rolling(window).corr(asset_returns[right])
    return pd.DataFrame(pairs)


def historical_var(returns: pd.Series, confidence: float) -> float:
    return float(np.percentile(returns.dropna(), (1.0 - confidence) * 100.0))


def historical_cvar(returns: pd.Series, confidence: float) -> float:
    clean = returns.dropna()
    var = historical_var(clean, confidence)
    tail = clean[clean <= var]
    return float(tail.mean())


def parametric_var(returns: pd.Series, confidence: float, horizon_days: int = 1) -> float:
    mu = returns.mean() * horizon_days
    sigma = returns.std(ddof=1) * np.sqrt(horizon_days)
    return float(mu + sigma * norm.ppf(1.0 - confidence))


def parametric_cvar(returns: pd.Series, confidence: float, horizon_days: int = 1) -> float:
    mu = returns.mean() * horizon_days
    sigma = returns.std(ddof=1) * np.sqrt(horizon_days)
    alpha = 1.0 - confidence
    return float(mu - sigma * norm.pdf(norm.ppf(alpha)) / alpha)


def var_table(returns: pd.Series, confidences: tuple[float, ...] = (0.95, 0.99)) -> pd.DataFrame:
    rows = []
    for confidence in confidences:
        rows.append(
            {
                "confidence": confidence,
                "historical_var_1d": historical_var(returns, confidence),
                "historical_cvar_1d": historical_cvar(returns, confidence),
                "parametric_var_1d": parametric_var(returns, confidence),
                "parametric_cvar_1d": parametric_cvar(returns, confidence),
                "parametric_var_10d": parametric_var(returns, confidence, horizon_days=10),
                "parametric_cvar_10d": parametric_cvar(returns, confidence, horizon_days=10),
            }
        )
    return pd.DataFrame(rows).set_index("confidence")
