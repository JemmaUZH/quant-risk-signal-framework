from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def save_cumulative_returns(returns: pd.DataFrame, output_path: Path) -> None:
    cumulative = (1.0 + returns).cumprod()
    ax = cumulative.plot(figsize=(11, 6), linewidth=1.8)
    ax.set_title("Cumulative Returns")
    ax.set_xlabel("")
    ax.set_ylabel("Growth of $1")
    ax.grid(True, alpha=0.25)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_drawdown(returns: pd.Series, output_path: Path) -> None:
    cumulative = (1.0 + returns).cumprod()
    drawdown = cumulative / cumulative.cummax() - 1.0
    ax = drawdown.plot(figsize=(11, 4), color="#b42318", linewidth=1.5)
    ax.set_title("Portfolio Drawdown")
    ax.set_xlabel("")
    ax.set_ylabel("Drawdown")
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_rolling_correlations(correlations: pd.DataFrame, output_path: Path) -> None:
    ax = correlations.plot(figsize=(11, 5), linewidth=1.5)
    ax.set_title("Rolling 63-Day Correlations")
    ax.set_xlabel("")
    ax.set_ylabel("Correlation")
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_factor_heatmap(coefficients: pd.DataFrame, output_path: Path) -> None:
    factors = coefficients.drop(columns=["Intercept"], errors="ignore")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    image = ax.imshow(factors, aspect="auto", cmap="RdBu", vmin=-abs(factors).max().max(), vmax=abs(factors).max().max())
    ax.set_xticks(range(len(factors.columns)))
    ax.set_xticklabels(factors.columns, rotation=35, ha="right")
    ax.set_yticks(range(len(factors.index)))
    ax.set_yticklabels(factors.index)
    ax.set_title("Factor Exposures")
    fig.colorbar(image, ax=ax, fraction=0.03, pad=0.04)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_var_backtest(forecasts: pd.DataFrame, confidence: float, output_path: Path) -> None:
    sample = forecasts.loc[forecasts["confidence"] == confidence].copy()
    if sample.empty:
        return
    sample = sample.set_index("date")
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(sample.index, sample["return"], label="Portfolio return", color="#344054", linewidth=0.8, alpha=0.8)
    ax.plot(sample.index, sample["historical_var"], label="Historical VaR", color="#b42318", linewidth=1.1)
    ax.plot(sample.index, sample["parametric_var"], label="Parametric VaR", color="#2563eb", linewidth=1.1)
    breaches = sample.loc[sample["historical_exceedance"]]
    ax.scatter(breaches.index, breaches["return"], label="Historical VaR breach", color="#d92d20", s=14, zorder=3)
    ax.set_title(f"Rolling 1-Day VaR Backtest ({confidence:.0%})")
    ax.set_xlabel("")
    ax.set_ylabel("Daily Return")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="best")
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()
