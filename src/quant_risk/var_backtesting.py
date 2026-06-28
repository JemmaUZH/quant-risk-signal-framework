from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2, norm


def rolling_var_forecasts(
    returns: pd.Series,
    confidence: float,
    window: int = 250,
) -> pd.DataFrame:
    """Forecast one-day VaR using prior rolling windows."""
    clean = returns.dropna().rename("return")
    alpha = 1.0 - confidence

    historical = clean.rolling(window).quantile(alpha).shift(1)
    rolling_mean = clean.rolling(window).mean().shift(1)
    rolling_vol = clean.rolling(window).std(ddof=1).shift(1)
    parametric = rolling_mean + rolling_vol * norm.ppf(alpha)

    return pd.DataFrame(
        {
            "return": clean,
            "historical_var": historical,
            "parametric_var": parametric,
        }
    ).dropna()


def kupiec_pof_test(exceedances: pd.Series, expected_rate: float) -> dict[str, float]:
    """Kupiec proportion-of-failures test for unconditional VaR coverage."""
    clean = exceedances.dropna().astype(int)
    n_obs = int(len(clean))
    n_exceed = int(clean.sum())
    if n_obs == 0:
        return {"observations": 0, "exceedances": 0, "actual_rate": np.nan, "expected_rate": expected_rate, "lr_pof": np.nan, "p_value": np.nan}

    actual_rate = n_exceed / n_obs
    eps = 1e-12
    p_hat = min(max(actual_rate, eps), 1.0 - eps)
    p = min(max(expected_rate, eps), 1.0 - eps)

    log_likelihood_null = (n_obs - n_exceed) * np.log(1.0 - p) + n_exceed * np.log(p)
    log_likelihood_alt = (n_obs - n_exceed) * np.log(1.0 - p_hat) + n_exceed * np.log(p_hat)
    lr_pof = -2.0 * (log_likelihood_null - log_likelihood_alt)
    p_value = 1.0 - chi2.cdf(lr_pof, df=1)

    return {
        "observations": n_obs,
        "exceedances": n_exceed,
        "actual_rate": actual_rate,
        "expected_rate": expected_rate,
        "expected_exceedances": n_obs * expected_rate,
        "lr_pof": lr_pof,
        "p_value": p_value,
    }


def basel_traffic_light(exceedances: int, confidence: float, trading_days: int = 250) -> str:
    """Simple Basel-style traffic light for 99% VaR; fallback labels for other levels."""
    if abs(confidence - 0.99) < 1e-9 and trading_days == 250:
        if exceedances <= 4:
            return "green"
        if exceedances <= 9:
            return "yellow"
        return "red"
    return "pass" if exceedances <= int(np.ceil((1.0 - confidence) * trading_days * 1.5)) else "review"


def var_backtest(
    returns: pd.Series,
    confidence: float,
    window: int = 250,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    forecasts = rolling_var_forecasts(returns, confidence, window)
    rows = []

    for method in ["historical", "parametric"]:
        var_column = f"{method}_var"
        exceedance_column = f"{method}_exceedance"
        forecasts[exceedance_column] = forecasts["return"] < forecasts[var_column]
        stats = kupiec_pof_test(forecasts[exceedance_column], expected_rate=1.0 - confidence)
        rows.append(
            {
                "method": method,
                "confidence": confidence,
                "window": window,
                "traffic_light": basel_traffic_light(int(stats["exceedances"]), confidence),
                **stats,
            }
        )

    return forecasts, pd.DataFrame(rows).set_index(["confidence", "method"])


def run_var_backtests(
    returns: pd.Series,
    confidences: tuple[float, ...] = (0.95, 0.99),
    window: int = 250,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    forecast_frames = []
    summary_frames = []

    for confidence in confidences:
        forecasts, summary = var_backtest(returns, confidence, window)
        forecasts = forecasts.copy()
        forecasts["confidence"] = confidence
        forecast_frames.append(forecasts.reset_index(names="date"))
        summary_frames.append(summary.reset_index())

    all_forecasts = pd.concat(forecast_frames, ignore_index=True)
    all_summary = pd.concat(summary_frames, ignore_index=True).set_index(["confidence", "method"])
    return all_forecasts, all_summary
