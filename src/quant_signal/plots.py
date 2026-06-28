from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def save_strategy_vs_benchmark(results: pd.DataFrame, output_path: Path) -> None:
    ax = results[["strategy_equity", "benchmark_equity"]].plot(figsize=(11, 6), linewidth=1.8)
    ax.set_title("Signal Strategy vs Buy-and-Hold Benchmark")
    ax.set_xlabel("")
    ax.set_ylabel("Growth of $1")
    ax.grid(True, alpha=0.25)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_entry_scores(signals: pd.DataFrame, output_path: Path) -> None:
    pivot = signals.pivot(index="date", columns="asset", values="entry_score")
    ax = pivot.plot(figsize=(11, 5), linewidth=1.4)
    ax.axhline(75, color="#0f766e", linestyle="--", linewidth=1.0, label="Buy threshold")
    ax.axhline(65, color="#2563eb", linestyle="--", linewidth=1.0, label="Accumulate threshold")
    ax.set_title("Entry Scores")
    ax.set_xlabel("")
    ax.set_ylabel("Score")
    ax.set_ylim(0, 100)
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_target_weights(weight_history: pd.DataFrame, output_path: Path) -> None:
    ax = weight_history.plot.area(figsize=(11, 5), alpha=0.85)
    ax.set_title("Target Weights")
    ax.set_xlabel("")
    ax.set_ylabel("Portfolio Weight")
    ax.set_ylim(0, 1)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_period_sharpe(period_splits: pd.DataFrame, output_path: Path) -> None:
    columns = ["strategy_sharpe", "benchmark_sharpe"]
    ax = period_splits[columns].plot(kind="bar", figsize=(10, 5), rot=20)
    ax.set_title("Sharpe Ratio by Evaluation Period")
    ax.set_xlabel("")
    ax.set_ylabel("Sharpe Ratio")
    ax.grid(True, axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()


def save_robustness_heatmap(robustness: pd.DataFrame, output_path: Path) -> None:
    pivot = robustness.pivot(index="rebalance", columns="transaction_cost_bps", values="strategy_sharpe")
    fig, ax = plt.subplots(figsize=(8, 4))
    image = ax.imshow(pivot, aspect="auto", cmap="viridis")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels([f"{value:g}" for value in pivot.columns])
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index)
    ax.set_title("Robustness: Strategy Sharpe")
    ax.set_xlabel("Transaction Cost (bps)")
    ax.set_ylabel("Rebalance Frequency")
    for row_idx, row_name in enumerate(pivot.index):
        for col_idx, col_name in enumerate(pivot.columns):
            ax.text(col_idx, row_idx, f"{pivot.loc[row_name, col_name]:.2f}", ha="center", va="center", color="white")
    fig.colorbar(image, ax=ax, fraction=0.04, pad=0.04)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close()
