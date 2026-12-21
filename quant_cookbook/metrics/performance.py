"""Quantitative performance, risk, and multiple-testing metrics."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm


def cagr(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Compute Compound Annual Growth Rate from periodic simple returns."""
    clean = returns.dropna()
    if len(clean) == 0:
        return 0.0
    total_growth = float((1.0 + clean).prod())
    if total_growth <= 0:
        return -1.0
    years = len(clean) / float(periods_per_year)
    if years <= 0:
        return 0.0
    return float(total_growth ** (1.0 / years) - 1.0)


def annualized_volatility(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Compute annualized sample volatility."""
    clean = returns.dropna()
    if len(clean) < 2:
        return 0.0
    return float(clean.std(ddof=1) * math.sqrt(periods_per_year))


def sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252,
) -> float:
    """Compute annualized Sharpe ratio."""
    clean = returns.dropna()
    if len(clean) < 2:
        return 0.0
    excess = clean - risk_free_rate / float(periods_per_year)
    vol = float(excess.std(ddof=1))
    if vol < 1e-12:
        return 0.0
    return float((excess.mean() / vol) * math.sqrt(periods_per_year))


def sortino_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252,
) -> float:
    """Compute annualized Sortino ratio using downside deviation below 0."""
    clean = returns.dropna()
    if len(clean) < 2:
        return 0.0
    excess = clean - risk_free_rate / float(periods_per_year)
    downside = np.minimum(excess.to_numpy(dtype=float), 0.0)
    downside_dev = float(np.sqrt(np.mean(downside**2)))
    if downside_dev < 1e-12:
        return 0.0
    return float((excess.mean() / downside_dev) * math.sqrt(periods_per_year))


def drawdown_series(returns: pd.Series) -> pd.Series:
    """Compute percentage drawdown series from periodic returns."""
    clean = returns.fillna(0.0)
    wealth = (1.0 + clean).cumprod()
    running_max = wealth.cummax()
    dd = wealth / running_max - 1.0
    return dd


def max_drawdown(returns: pd.Series) -> float:
    """Return worst peak-to-trough drawdown (negative float, e.g. -0.25)."""
    dd = drawdown_series(returns)
    if len(dd) == 0:
        return 0.0
    return float(dd.min())


def calmar_ratio(returns: pd.Series, periods_per_year: int = 252) -> float:
    """Compute Calmar ratio (CAGR / |Max Drawdown|)."""
    mdd = abs(max_drawdown(returns))
    if mdd < 1e-12:
        return 0.0
    return float(cagr(returns, periods_per_year) / mdd)


def annualized_turnover(
    weights: pd.DataFrame,
    periods_per_year: int = 252,
) -> float:
    """Compute annualized one-way portfolio turnover."""
    if weights.empty:
        return 0.0
    deltas = weights.diff().abs().fillna(weights.abs()).sum(axis=1)
    return float(deltas.mean() * periods_per_year)


def win_rate(returns: pd.Series) -> float:
    """Fraction of non-zero return periods that are strictly positive."""
    active = returns[returns != 0.0].dropna()
    if len(active) == 0:
        return 0.0
    return float((active > 0.0).mean())


def profit_factor(returns: pd.Series) -> float:
    """Ratio of gross gains to gross losses across active periods."""
    clean = returns.dropna()
    gains = float(clean[clean > 0.0].sum())
    losses = float(-clean[clean < 0.0].sum())
    if losses < 1e-12:
        return 0.0 if gains <= 0 else 99.0
    return float(gains / losses)


def deflated_sharpe_ratio(
    returns: pd.Series,
    n_trials: int = 1,
    periods_per_year: int = 252,
) -> float:
    """Estimate Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio probability.

    Returns the probability in [0, 1] that the observed Sharpe ratio exceeds
    the expected maximum Sharpe ratio under `n_trials` independent tests,
    accounting for skewness and excess kurtosis.
    """
    clean = returns.dropna()
    n_obs = len(clean)
    if n_obs < 10:
        return 0.0
    sr_annual = sharpe_ratio(clean, periods_per_year=periods_per_year)
    sr_period = sr_annual / math.sqrt(periods_per_year)

    skew = float(clean.skew()) if n_obs > 2 else 0.0
    kurt_excess = float(clean.kurt()) if n_obs > 3 else 0.0
    kurt = kurt_excess + 3.0  # pandas kurt() is excess kurtosis

    euler_gamma = 0.5772156649015329
    if n_trials <= 1:
        sr_benchmark = 0.0
    else:
        z1 = norm.ppf(1.0 - 1.0 / n_trials)
        z2 = norm.ppf(1.0 - 1.0 / (n_trials * math.e))
        sr_benchmark = ((1.0 - euler_gamma) * z1 + euler_gamma * z2) / math.sqrt(
            max(n_obs - 1, 1)
        )

    denom_sq = max(
        1.0 - skew * sr_period + ((kurt - 1.0) / 4.0) * (sr_period**2),
        1e-8,
    )
    stat = ((sr_period - sr_benchmark) * math.sqrt(n_obs - 1)) / math.sqrt(denom_sq)
    return float(norm.cdf(stat))


def information_coefficient(
    signals: pd.DataFrame,
    forward_returns: pd.DataFrame,
    method: str = "spearman",
) -> pd.Series:
    """Compute cross-sectional Information Coefficient (IC) time series."""
    aligned_sig, aligned_ret = signals.align(forward_returns, join="inner")
    ics = []
    dates = []
    for dt in aligned_sig.index:
        s_row = aligned_sig.loc[dt].dropna()
        r_row = aligned_ret.loc[dt].dropna()
        common = s_row.index.intersection(r_row.index)
        if len(common) >= 3 and s_row.loc[common].std() > 1e-12:
            val = s_row.loc[common].corr(r_row.loc[common], method=method)
            if pd.notna(val):
                ics.append(float(val))
                dates.append(dt)
    return pd.Series(ics, index=dates, name="ic")


def compute_summary_metrics(
    returns: pd.Series,
    weights: pd.DataFrame | None = None,
    periods_per_year: int = 252,
    n_trials: int = 1,
) -> dict[str, Any]:
    """Assemble standardized JSON-safe summary dictionary for a return stream."""
    clean = returns.fillna(0.0)
    total_ret = float((1.0 + clean).prod() - 1.0) if len(clean) > 0 else 0.0
    return {
        "totalReturn": round(total_ret, 6),
        "cagr": round(cagr(clean, periods_per_year), 6),
        "volatility": round(annualized_volatility(clean, periods_per_year), 6),
        "sharpe": round(sharpe_ratio(clean, periods_per_year=periods_per_year), 4),
        "sortino": round(sortino_ratio(clean, periods_per_year=periods_per_year), 4),
        "calmar": round(calmar_ratio(clean, periods_per_year=periods_per_year), 4),
        "maxDrawdown": round(max_drawdown(clean), 6),
        "turnover": round(annualized_turnover(weights, periods_per_year), 4)
        if weights is not None
        else 0.0,
        "winRate": round(win_rate(clean), 4),
        "profitFactor": round(profit_factor(clean), 4),
        "deflatedSharpe": round(
            deflated_sharpe_ratio(clean, n_trials=n_trials, periods_per_year=periods_per_year),
            4,
        ),
        "observations": int(len(clean)),
    }
