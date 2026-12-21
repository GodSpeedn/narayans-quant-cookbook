"""Zero-look-ahead vectorized portfolio backtesting engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from quant_cookbook.metrics.performance import compute_summary_metrics, drawdown_series


@dataclass
class BacktestResult:
    """Container for portfolio backtest time series and summary statistics."""

    gross_returns: pd.Series
    net_returns: pd.Series
    benchmark_returns: pd.Series
    effective_weights: pd.DataFrame
    turnover: pd.Series
    equity_curve: pd.Series
    benchmark_curve: pd.Series
    drawdown: pd.Series
    cost_bps: float
    borrow_bps_annual: float
    periods_per_year: int
    n_trials: int = 1

    @property
    def summary(self) -> dict:
        return compute_summary_metrics(
            self.net_returns,
            weights=self.effective_weights,
            periods_per_year=self.periods_per_year,
            n_trials=self.n_trials,
        )

    @property
    def benchmark_summary(self) -> dict:
        return compute_summary_metrics(
            self.benchmark_returns,
            weights=None,
            periods_per_year=self.periods_per_year,
            n_trials=1,
        )

    def with_cost(self, new_cost_bps: float) -> "BacktestResult":
        """Recompute net returns under a different linear transaction cost assumption."""
        tx_cost = self.turnover * (new_cost_bps / 10_000.0)
        short_exp = (-self.effective_weights.clip(upper=0.0)).sum(axis=1)
        borrow_cost = short_exp * (self.borrow_bps_annual / 10_000.0 / self.periods_per_year)
        net = self.gross_returns - tx_cost - borrow_cost
        return BacktestResult(
            gross_returns=self.gross_returns,
            net_returns=net,
            benchmark_returns=self.benchmark_returns,
            effective_weights=self.effective_weights,
            turnover=self.turnover,
            equity_curve=(1.0 + net).cumprod(),
            benchmark_curve=self.benchmark_curve,
            drawdown=drawdown_series(net),
            cost_bps=new_cost_bps,
            borrow_bps_annual=self.borrow_bps_annual,
            periods_per_year=self.periods_per_year,
            n_trials=self.n_trials,
        )

    def to_compact_series(self, max_points: int = 320) -> list[dict]:
        """Serialize equity, drawdown, and benchmark curves for web charts."""
        df = pd.DataFrame(
            {
                "equity": self.equity_curve,
                "benchmark": self.benchmark_curve,
                "drawdown": self.drawdown,
                "grossEquity": (1.0 + self.gross_returns).cumprod(),
            }
        ).dropna()
        if df.empty:
            return []
        if len(df) > max_points:
            idx = np.linspace(0, len(df) - 1, max_points, dtype=int)
            df = df.iloc[np.unique(idx)]
        records = []
        for dt, row in df.iterrows():
            date_str = dt.strftime("%Y-%m-%d") if hasattr(dt, "strftime") else str(dt)
            records.append(
                {
                    "date": date_str,
                    "equity": round(float(row["equity"]), 4),
                    "grossEquity": round(float(row["grossEquity"]), 4),
                    "benchmark": round(float(row["benchmark"]), 4),
                    "drawdown": round(float(row["drawdown"]), 4),
                }
            )
        return records


def run_backtest(
    prices: pd.DataFrame,
    target_weights: pd.DataFrame,
    benchmark_prices: pd.Series | None = None,
    cost_bps: float = 5.0,
    borrow_bps_annual: float = 50.0,
    rebalance_lag: int = 1,
    periods_per_year: int = 252,
    n_trials: int = 1,
    start_date: str | None = None,
) -> BacktestResult:
    """Run a strict no-look-ahead vectorized backtest.

    Parameters
    ----------
    prices:
        Asset price matrix indexed by timestamp.
    target_weights:
        Desired portfolio weights decided at close `t` using data <= `t`.
    rebalance_lag:
        Minimum 1 bar delay between signal observation at `t` and return
        accrual over `(t + lag - 1) -> (t + lag)`.
    cost_bps:
        One-way transaction cost in basis points per unit of turnover.
    borrow_bps_annual:
        Annualized short borrow fee in basis points on gross short notional.
    """
    if rebalance_lag < 1:
        raise ValueError("rebalance_lag must be >= 1 to prevent look-ahead bias.")

    aligned_prices = prices.sort_index().ffill()
    aligned_weights = target_weights.reindex(aligned_prices.index).fillna(0.0)
    asset_returns = aligned_prices.pct_change().fillna(0.0)

    # Strict causality: signal at close t earns return at t + rebalance_lag
    effective_weights = aligned_weights.shift(rebalance_lag).fillna(0.0)

    if benchmark_prices is not None:
        bench_ret = benchmark_prices.reindex(aligned_prices.index).ffill().pct_change().fillna(0.0)
    else:
        bench_ret = asset_returns.mean(axis=1).fillna(0.0)

    if start_date is not None:
        mask = aligned_prices.index >= pd.Timestamp(start_date)
        effective_weights = effective_weights.loc[mask]
        asset_returns = asset_returns.loc[mask]
        bench_ret = bench_ret.loc[mask]

    gross_returns = (effective_weights * asset_returns).sum(axis=1)
    turnover = effective_weights.diff().abs().fillna(effective_weights.abs()).sum(axis=1)
    tx_cost = turnover * (cost_bps / 10_000.0)
    short_exposure = (-effective_weights.clip(upper=0.0)).sum(axis=1)
    borrow_cost = short_exposure * (borrow_bps_annual / 10_000.0 / periods_per_year)

    net_returns = gross_returns - tx_cost - borrow_cost
    equity_curve = (1.0 + net_returns).cumprod()
    benchmark_curve = (1.0 + bench_ret).cumprod()
    dd = drawdown_series(net_returns)

    return BacktestResult(
        gross_returns=gross_returns,
        net_returns=net_returns,
        benchmark_returns=bench_ret,
        effective_weights=effective_weights,
        turnover=turnover,
        equity_curve=equity_curve,
        benchmark_curve=benchmark_curve,
        drawdown=dd,
        cost_bps=cost_bps,
        borrow_bps_annual=borrow_bps_annual,
        periods_per_year=periods_per_year,
        n_trials=n_trials,
    )


def vol_target_weights(
    weights: pd.DataFrame,
    prices: pd.DataFrame,
    target_vol: float = 0.10,
    vol_window: int = 20,
    max_leverage: float = 2.0,
    periods_per_year: int = 252,
) -> pd.DataFrame:
    """Scale portfolio weights dynamically using strictly lagged realized volatility."""
    asset_ret = prices.pct_change().fillna(0.0)
    # Use unscaled lagged portfolio return proxy (weights_{t-1} * ret_t)
    port_ret = (weights.shift(1).fillna(0.0) * asset_ret).sum(axis=1)
    realized_vol = port_ret.rolling(vol_window, min_periods=max(5, vol_window // 2)).std() * np.sqrt(
        periods_per_year
    )
    scale = (target_vol / realized_vol.replace(0.0, np.nan)).clip(upper=max_leverage).fillna(1.0)
    return weights.mul(scale, axis=0)


def cross_sectional_zscore(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectionally demean and standardize each row."""
    mean = df.mean(axis=1)
    std = df.std(axis=1).replace(0.0, np.nan)
    return df.sub(mean, axis=0).div(std, axis=0).fillna(0.0)


def dollar_neutral_weights(scores: pd.DataFrame, gross_leverage: float = 1.0) -> pd.DataFrame:
    """Convert cross-sectional scores into dollar-neutral weights summing to 0."""
    demeaned = scores.sub(scores.mean(axis=1), axis=0)
    abs_sum = demeaned.abs().sum(axis=1).replace(0.0, np.nan)
    return demeaned.div(abs_sum, axis=0).fillna(0.0) * gross_leverage


def verify_no_lookahead(
    weight_fn: Callable[[pd.DataFrame], pd.DataFrame],
    prices: pd.DataFrame,
    cutoff_idx: int | None = None,
    atol: float = 1e-10,
) -> bool:
    """Perturb prices strictly after `cutoff_idx` and verify past weights do not change."""
    if cutoff_idx is None:
        cutoff_idx = int(len(prices) * 0.7)
    base_w = weight_fn(prices)
    perturbed = prices.copy()
    rng = np.random.default_rng(42)
    shock = rng.uniform(0.5, 1.8, size=(len(prices) - cutoff_idx, prices.shape[1]))
    perturbed.iloc[cutoff_idx:] = perturbed.iloc[cutoff_idx:] * shock
    new_w = weight_fn(perturbed)
    diff = (base_w.iloc[:cutoff_idx] - new_w.iloc[:cutoff_idx]).abs().max().max()
    return bool(pd.isna(diff) or diff <= atol)
