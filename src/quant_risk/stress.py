from __future__ import annotations

import pandas as pd


DEFAULT_SCENARIOS = {
    "AI bubble correction": {"NVDA": -0.20, "GOOGL": -0.08, "META": -0.10, "MSFT": -0.08, "AMZN": -0.09, "AVGO": -0.16, "AMD": -0.18, "TSM": -0.12},
    "Nasdaq selloff": {"NVDA": -0.15, "GOOGL": -0.10, "META": -0.11, "MSFT": -0.09, "AMZN": -0.11, "AVGO": -0.14, "AMD": -0.16, "TSM": -0.10},
    "Semiconductor shock": {"NVDA": -0.18, "GOOGL": -0.04, "META": -0.05, "MSFT": -0.04, "AMZN": -0.05, "AVGO": -0.17, "AMD": -0.20, "TSM": -0.16},
    "Platform regulatory shock": {"NVDA": -0.04, "GOOGL": -0.12, "META": -0.14, "MSFT": -0.06, "AMZN": -0.10, "AVGO": -0.05, "AMD": -0.05, "TSM": -0.04},
    "Rates shock": {"NVDA": -0.10, "GOOGL": -0.07, "META": -0.08, "MSFT": -0.07, "AMZN": -0.09, "AVGO": -0.09, "AMD": -0.11, "TSM": -0.08},
    "AI capex concern": {"NVDA": -0.16, "GOOGL": -0.10, "META": -0.09, "MSFT": -0.08, "AMZN": -0.08, "AVGO": -0.12, "AMD": -0.14, "TSM": -0.10},
}


def run_stress_tests(
    weights: pd.Series,
    scenarios: dict[str, dict[str, float]] | None = None,
) -> pd.DataFrame:
    scenarios = scenarios or DEFAULT_SCENARIOS
    rows = []

    for name, shocks in scenarios.items():
        shock_vector = pd.Series(shocks, dtype=float).reindex(weights.index).fillna(0.0)
        portfolio_return = float((shock_vector * weights).sum())
        rows.append(
            {
                "scenario": name,
                "portfolio_return": portfolio_return,
                "portfolio_loss": -portfolio_return,
                **{f"{ticker}_shock": shock_vector[ticker] for ticker in weights.index},
            }
        )

    return pd.DataFrame(rows).set_index("scenario").sort_values("portfolio_return")
