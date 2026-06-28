from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


DEFAULT_OVERLAY_CONFIG: dict[str, Any] = {
    "market_regime": {
        "risk_on_multiplier": 1.0,
        "neutral_multiplier": 0.7,
        "risk_off_multiplier": 0.4,
        "vix_neutral_threshold": 20.0,
        "vix_risk_off_threshold": 25.0,
    },
    "volatility_sizing": {
        "target_annual_vol": 0.35,
        "min_multiplier": 0.4,
        "max_multiplier": 1.1,
    },
    "earnings_filter": {
        "pre_earnings_days": 5,
        "post_earnings_days": 1,
        "pre_earnings_multiplier": 0.5,
        "post_earnings_multiplier": 0.75,
    },
    "valuation_filter": {
        "cheap_score": 70.0,
        "expensive_score": 30.0,
        "cheap_multiplier": 1.1,
        "neutral_multiplier": 1.0,
        "expensive_multiplier": 0.75,
    },
}


def nested_config(defaults: dict[str, Any], overrides: dict[str, Any] | None) -> dict[str, Any]:
    output = {key: value.copy() if isinstance(value, dict) else value for key, value in defaults.items()}
    for key, value in (overrides or {}).items():
        if isinstance(value, dict) and isinstance(output.get(key), dict):
            output[key].update(value)
        else:
            output[key] = value
    return output


def load_earnings_calendar(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["asset", "earnings_date"])
    frame = pd.read_csv(path)
    if frame.empty:
        return pd.DataFrame(columns=["asset", "earnings_date"])
    frame["earnings_date"] = pd.to_datetime(frame["earnings_date"], errors="coerce")
    return frame.dropna(subset=["asset", "earnings_date"])


def load_valuation_scores(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["asset", "valuation_score"])
    frame = pd.read_csv(path)
    if frame.empty:
        return pd.DataFrame(columns=["asset", "valuation_score"])
    frame["valuation_score"] = pd.to_numeric(frame["valuation_score"], errors="coerce")
    return frame.dropna(subset=["asset", "valuation_score"])


def market_regime_frame(prices: pd.DataFrame, config: dict[str, Any] | None = None) -> pd.DataFrame:
    cfg = nested_config(DEFAULT_OVERLAY_CONFIG, config)["market_regime"]
    qqq = prices["QQQ"]
    vix = prices["^VIX"] if "^VIX" in prices.columns else pd.Series(np.nan, index=prices.index)
    qqq_sma_200 = qqq.rolling(200).mean()

    risk_off = (qqq < qqq_sma_200) | (vix > float(cfg["vix_risk_off_threshold"]))
    risk_on = (qqq > qqq_sma_200) & (vix < float(cfg["vix_neutral_threshold"]))

    regime = pd.Series("neutral", index=prices.index)
    regime.loc[risk_on] = "risk_on"
    regime.loc[risk_off] = "risk_off"

    multiplier = pd.Series(float(cfg["neutral_multiplier"]), index=prices.index)
    multiplier.loc[regime == "risk_on"] = float(cfg["risk_on_multiplier"])
    multiplier.loc[regime == "risk_off"] = float(cfg["risk_off_multiplier"])

    return pd.DataFrame(
        {
            "market_regime": regime,
            "market_regime_multiplier": multiplier,
            "qqq_vs_sma_200": qqq / qqq_sma_200 - 1.0,
            "vix_level": vix,
        }
    )


def earnings_multiplier(
    asset: str,
    date: pd.Timestamp,
    earnings_calendar: pd.DataFrame,
    config: dict[str, Any],
) -> float:
    if earnings_calendar.empty:
        return 1.0

    cfg = nested_config(DEFAULT_OVERLAY_CONFIG, config)["earnings_filter"]
    asset_dates = earnings_calendar.loc[earnings_calendar["asset"] == asset, "earnings_date"]
    if asset_dates.empty:
        return 1.0

    days_to_earnings = (asset_dates - date).dt.days
    days_since_earnings = (date - asset_dates).dt.days
    if ((days_to_earnings >= 0) & (days_to_earnings <= int(cfg["pre_earnings_days"]))).any():
        return float(cfg["pre_earnings_multiplier"])
    if ((days_since_earnings >= 0) & (days_since_earnings <= int(cfg["post_earnings_days"]))).any():
        return float(cfg["post_earnings_multiplier"])
    return 1.0


def valuation_multiplier(asset: str, valuation_scores: pd.DataFrame, config: dict[str, Any]) -> tuple[float, float]:
    cfg = nested_config(DEFAULT_OVERLAY_CONFIG, config)["valuation_filter"]
    if valuation_scores.empty or asset not in set(valuation_scores["asset"]):
        return float(cfg["neutral_multiplier"]), 50.0

    score = float(valuation_scores.loc[valuation_scores["asset"] == asset, "valuation_score"].iloc[-1])
    if score >= float(cfg["cheap_score"]):
        return float(cfg["cheap_multiplier"]), score
    if score <= float(cfg["expensive_score"]):
        return float(cfg["expensive_multiplier"]), score
    return float(cfg["neutral_multiplier"]), score


def volatility_multiplier(realized_vol: float, config: dict[str, Any]) -> float:
    cfg = nested_config(DEFAULT_OVERLAY_CONFIG, config)["volatility_sizing"]
    if pd.isna(realized_vol) or realized_vol <= 0:
        return 1.0
    raw = float(cfg["target_annual_vol"]) / realized_vol
    return float(np.clip(raw, float(cfg["min_multiplier"]), float(cfg["max_multiplier"])))


def apply_position_overlays(
    signals: pd.DataFrame,
    prices: pd.DataFrame,
    earnings_calendar: pd.DataFrame | None = None,
    valuation_scores: pd.DataFrame | None = None,
    config: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Add risk-overlay multipliers and adjusted position multipliers to signal rows."""
    cfg = nested_config(DEFAULT_OVERLAY_CONFIG, config)
    earnings_calendar = earnings_calendar if earnings_calendar is not None else pd.DataFrame()
    valuation_scores = valuation_scores if valuation_scores is not None else pd.DataFrame()
    regime = market_regime_frame(prices, cfg)

    output = signals.merge(regime.reset_index(names="date"), on="date", how="left")
    volatility_multipliers = []
    earnings_multipliers = []
    valuation_multipliers = []
    valuation_score_values = []

    for row in output.itertuples(index=False):
        date = pd.Timestamp(row.date)
        asset = str(row.asset)
        volatility_multipliers.append(volatility_multiplier(float(row.realized_vol_20), cfg))
        earnings_multipliers.append(earnings_multiplier(asset, date, earnings_calendar, cfg))
        value_multiplier, value_score = valuation_multiplier(asset, valuation_scores, cfg)
        valuation_multipliers.append(value_multiplier)
        valuation_score_values.append(value_score)

    output["volatility_multiplier"] = volatility_multipliers
    output["earnings_multiplier"] = earnings_multipliers
    output["valuation_multiplier"] = valuation_multipliers
    output["valuation_score"] = valuation_score_values
    output["overlay_multiplier"] = (
        output["market_regime_multiplier"].fillna(1.0)
        * output["volatility_multiplier"]
        * output["earnings_multiplier"]
        * output["valuation_multiplier"]
    )
    output["adjusted_position_multiplier"] = (
        output["position_multiplier"] * output["overlay_multiplier"]
    ).clip(lower=0.0, upper=1.25)
    return output
