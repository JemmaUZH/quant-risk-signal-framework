from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass(frozen=True)
class RegressionResult:
    asset: str
    coefficients: pd.Series
    t_stats: pd.Series
    p_values: pd.Series
    r_squared: float
    adj_r_squared: float
    residual_vol_annualized: float
    observations: int


def prepare_factor_frame(prices: pd.DataFrame, returns: pd.DataFrame) -> pd.DataFrame:
    """Create the factor return/change matrix used by the risk model."""
    factor_data = pd.DataFrame(index=returns.index)

    for ticker in ["SPY", "QQQ", "XLK", "SMH"]:
        if ticker in returns.columns:
            factor_data[ticker] = returns[ticker]

    if "^VIX" in prices.columns:
        factor_data["VIX_change"] = prices["^VIX"].diff() / 100.0

    if "^TNX" in prices.columns:
        # Yahoo's ^TNX is quoted as 10x the yield percentage.
        # A one-point move in ^TNX is roughly a 10bp yield move, or 0.001 in decimal.
        factor_data["TNX_change"] = prices["^TNX"].diff() / 1000.0

    return factor_data.dropna()


def fit_ols(y: pd.Series, x: pd.DataFrame) -> RegressionResult:
    """Fit OLS using numpy, returning a compact risk-model summary."""
    aligned = pd.concat([y.rename("y"), x], axis=1).dropna()
    y_vec = aligned["y"].to_numpy(dtype=float)
    x_mat = aligned.drop(columns="y").to_numpy(dtype=float)

    x_names = ["Intercept", *aligned.drop(columns="y").columns.tolist()]
    x_design = np.column_stack([np.ones(len(aligned)), x_mat])

    beta, *_ = np.linalg.lstsq(x_design, y_vec, rcond=None)
    fitted = x_design @ beta
    residuals = y_vec - fitted

    n_obs, n_params = x_design.shape
    dof = n_obs - n_params
    if dof <= 0:
        raise ValueError("Not enough observations for regression.")

    sse = float(np.sum(residuals**2))
    tss = float(np.sum((y_vec - y_vec.mean()) ** 2))
    r_squared = 1.0 - sse / tss if tss else np.nan
    adj_r_squared = 1.0 - (1.0 - r_squared) * (n_obs - 1) / dof if tss else np.nan

    sigma2 = sse / dof
    cov_beta = sigma2 * np.linalg.inv(x_design.T @ x_design)
    std_err = np.sqrt(np.diag(cov_beta))
    t_stats = beta / std_err
    p_values = 2.0 * (1.0 - stats.t.cdf(np.abs(t_stats), dof))

    return RegressionResult(
        asset=y.name,
        coefficients=pd.Series(beta, index=x_names),
        t_stats=pd.Series(t_stats, index=x_names),
        p_values=pd.Series(p_values, index=x_names),
        r_squared=float(r_squared),
        adj_r_squared=float(adj_r_squared),
        residual_vol_annualized=float(np.std(residuals, ddof=1) * np.sqrt(252)),
        observations=n_obs,
    )


def run_factor_models(
    asset_returns: pd.DataFrame,
    factor_returns: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run one factor regression per asset."""
    summary_rows = []
    coefficient_rows = []

    for asset in asset_returns.columns:
        result = fit_ols(asset_returns[asset], factor_returns)
        coefficient_rows.append(result.coefficients.rename(asset))
        summary_rows.append(
            {
                "asset": asset,
                "r_squared": result.r_squared,
                "adj_r_squared": result.adj_r_squared,
                "residual_vol_annualized": result.residual_vol_annualized,
                "observations": result.observations,
            }
        )

    coefficients = pd.DataFrame(coefficient_rows)
    summary = pd.DataFrame(summary_rows).set_index("asset")
    return coefficients, summary
