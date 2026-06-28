from __future__ import annotations

import pandas as pd


DEFAULT_SCORE_WEIGHTS = {
    "trend_score": 0.30,
    "pullback_score": 0.20,
    "risk_score": 0.20,
    "relative_strength_score": 0.15,
    "momentum_score": 0.15,
}


def label_signal(score: float) -> str:
    if pd.isna(score):
        return "No Signal"
    if score >= 75:
        return "Buy"
    if score >= 65:
        return "Accumulate"
    if score >= 50:
        return "Watch"
    return "Avoid"


def position_multiplier(score: float) -> float:
    if pd.isna(score):
        return 0.0
    if score >= 75:
        return 1.0
    if score >= 65:
        return 0.67
    if score >= 50:
        return 0.33
    return 0.0


def build_entry_scores(
    indicators: dict[str, pd.DataFrame],
    score_weights: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Build a long-form table with entry scores and signal labels."""
    weights = score_weights or DEFAULT_SCORE_WEIGHTS
    rows = []

    for asset, frame in indicators.items():
        missing = [column for column in weights if column not in frame.columns]
        if missing:
            raise ValueError(f"{asset} is missing score columns: {missing}")

        score = sum(frame[column] * weight for column, weight in weights.items())
        asset_signals = frame.copy()
        asset_signals["asset"] = asset
        asset_signals["entry_score"] = score.clip(0.0, 100.0)
        asset_signals["signal"] = asset_signals["entry_score"].apply(label_signal)
        asset_signals["position_multiplier"] = asset_signals["entry_score"].apply(position_multiplier)
        rows.append(asset_signals.reset_index(names="date"))

    return pd.concat(rows, ignore_index=True).sort_values(["date", "asset"])


def latest_signal_snapshot(signals: pd.DataFrame) -> pd.DataFrame:
    complete_scores = signals.dropna(subset=["entry_score"])
    if complete_scores.empty:
        latest_date = signals["date"].max()
    else:
        counts_by_date = complete_scores.groupby("date")["asset"].nunique()
        expected_assets = signals["asset"].nunique()
        complete_dates = counts_by_date[counts_by_date == expected_assets]
        latest_date = complete_dates.index.max() if not complete_dates.empty else complete_scores["date"].max()
    columns = [
        "date",
        "asset",
        "price",
        "entry_score",
        "signal",
        "position_multiplier",
        "trend_score",
        "pullback_score",
        "risk_score",
        "relative_strength_score",
        "momentum_score",
        "drawdown_252",
        "realized_vol_20",
        "relative_strength_63",
    ]
    optional_columns = [
        "adjusted_position_multiplier",
        "market_regime",
        "market_regime_multiplier",
        "qqq_vs_sma_200",
        "vix_level",
        "volatility_multiplier",
        "earnings_multiplier",
        "valuation_multiplier",
        "valuation_score",
        "overlay_multiplier",
    ]
    columns = columns + [column for column in optional_columns if column in signals.columns]
    return signals.loc[signals["date"] == latest_date, columns].sort_values("entry_score", ascending=False)
