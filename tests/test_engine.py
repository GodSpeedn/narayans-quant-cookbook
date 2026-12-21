"""Core backtest engine, metric, and pricing invariant tests."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from quant_cookbook.data.microstructure import (
    almgren_chriss_trajectory,
    bsm_greeks,
    bsm_price,
    simulate_avellaneda_stoikov,
)
from quant_cookbook.engine.backtest import run_backtest, verify_no_lookahead
from quant_cookbook.metrics.performance import (
    deflated_sharpe_ratio,
    drawdown_series,
    max_drawdown,
    sharpe_ratio,
)


def _sample_prices(n: int = 300) -> pd.DataFrame:
    rng = np.random.default_rng(123)
    dates = pd.bdate_range("2022-01-01", periods=n)
    r1 = rng.normal(0.0004, 0.012, n)
    r2 = rng.normal(0.0002, 0.010, n)
    return pd.DataFrame(
        {
            "SPY": 100.0 * np.exp(np.cumsum(r1)),
            "TLT": 100.0 * np.exp(np.cumsum(r2)),
        },
        index=dates,
    )


def test_rebalance_lag_enforced() -> None:
    prices = _sample_prices(50)
    weights = pd.DataFrame(0.5, index=prices.index, columns=prices.columns)
    with pytest.raises(ValueError):
        run_backtest(prices, weights, rebalance_lag=0)


def test_zero_lookahead_invariant() -> None:
    prices = _sample_prices(250)

    def momentum_weights(px: pd.DataFrame) -> pd.DataFrame:
        sig = px.pct_change(20).fillna(0.0)
        return np.sign(sig) * 0.5

    assert verify_no_lookahead(momentum_weights, prices, cutoff_idx=160)


def test_cost_monotonicity_and_accounting_identity() -> None:
    prices = _sample_prices(260)
    # Alternating weight strategy with meaningful turnover
    w = pd.DataFrame(index=prices.index, columns=prices.columns, dtype=float)
    w["SPY"] = [1.0 if i % 5 < 3 else -0.5 for i in range(len(prices))]
    w["TLT"] = 1.0 - w["SPY"]

    res_low = run_backtest(prices, w, cost_bps=1.0, borrow_bps_annual=0.0)
    res_high = res_low.with_cost(25.0)

    assert res_low.net_returns.sum() > res_high.net_returns.sum()
    expected_diff = res_low.turnover * ((25.0 - 1.0) / 10_000.0)
    np.testing.assert_allclose(
        (res_low.net_returns - res_high.net_returns).to_numpy(),
        expected_diff.to_numpy(),
        atol=1e-12,
    )


def test_metrics_bounds_and_drawdown() -> None:
    rets = pd.Series([0.02, -0.05, 0.03, -0.02, 0.04, 0.01])
    dd = drawdown_series(rets)
    assert (dd <= 0.0).all()
    assert (dd >= -1.0).all()
    assert max_drawdown(rets) == pytest.approx(float(dd.min()))

    rng = np.random.default_rng(1)
    good_rets = pd.Series(rng.normal(0.001, 0.01, 500))
    dsr_single = deflated_sharpe_ratio(good_rets, n_trials=1)
    dsr_many = deflated_sharpe_ratio(good_rets, n_trials=100)
    assert 0.0 <= dsr_many <= dsr_single <= 1.0
    assert sharpe_ratio(good_rets) > 0.0


def test_bsm_put_call_parity_and_greeks() -> None:
    s, k, t, r, vol = 105.0, 100.0, 0.5, 0.04, 0.22
    call_p = bsm_price(s, k, t, r, vol, "call")
    put_p = bsm_price(s, k, t, r, vol, "put")
    rhs = s - k * math.exp(-r * t)
    assert (call_p - put_p) == pytest.approx(rhs, abs=1e-9)

    cg = bsm_greeks(s, k, t, r, vol, "call")
    pg = bsm_greeks(s, k, t, r, vol, "put")
    assert cg["delta"] - pg["delta"] == pytest.approx(1.0, abs=1e-5)
    assert cg["gamma"] == pytest.approx(pg["gamma"], abs=1e-5)
    assert cg["vega"] == pytest.approx(pg["vega"], abs=1e-5)


def test_microstructure_simulators_deterministic() -> None:
    mm1 = simulate_avellaneda_stoikov(seed=42)
    mm2 = simulate_avellaneda_stoikov(seed=42)
    assert mm1["summary"] == mm2["summary"]

    ac = almgren_chriss_trajectory(total_shares=50_000, horizon_steps=10, risk_aversion=5e-6)
    assert len(ac["schedule"]) == 10
    assert ac["schedule"][-1]["acRemainingPct"] == pytest.approx(0.0, abs=1e-6)
