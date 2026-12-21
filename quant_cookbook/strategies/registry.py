"""Unified registry assembling all 20 strategies for Narayan's Quant Cookbook."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Callable

from quant_cookbook.strategies.chapter1_directional import (
    build_breakout_trading,
    build_intraday_reversal,
    build_mean_reversion,
    build_momentum,
    build_trend_following,
)
from quant_cookbook.strategies.chapter2_relative_value import (
    build_carry_trade,
    build_cross_sectional_alpha,
    build_factor_investing,
    build_pairs_trading,
    build_statistical_arbitrage,
)
from quant_cookbook.strategies.chapter3_derivatives_events import (
    build_event_driven,
    build_options_strategies,
    build_volatility_arbitrage,
)
from quant_cookbook.strategies.chapter4_microstructure import (
    build_execution_algorithms,
    build_market_making,
    build_order_flow_signals,
)
from quant_cookbook.strategies.chapter5_portfolio_ml import (
    build_machine_learning_alpha,
    build_portfolio_optimization,
    build_regime_switching,
    build_risk_parity,
)

STRATEGY_BUILDERS: list[Callable[[], dict[str, Any]]] = [
    build_momentum,
    build_mean_reversion,
    build_statistical_arbitrage,
    build_pairs_trading,
    build_trend_following,
    build_market_making,
    build_event_driven,
    build_factor_investing,
    build_carry_trade,
    build_volatility_arbitrage,
    build_options_strategies,
    build_order_flow_signals,
    build_cross_sectional_alpha,
    build_intraday_reversal,
    build_breakout_trading,
    build_risk_parity,
    build_portfolio_optimization,
    build_regime_switching,
    build_machine_learning_alpha,
    build_execution_algorithms,
]


def build_all_strategies() -> list[dict[str, Any]]:
    """Execute all 20 strategy recipes and serialize to JSON-ready dictionaries."""
    results: list[dict[str, Any]] = []
    for builder in STRATEGY_BUILDERS:
        raw = builder()
        meta_dict = asdict(raw["meta"])
        results.append(
            {
                **meta_dict,
                "provenance": raw["provenance"],
                "universe": raw["universe"],
                "code": raw["code"],
                "labData": raw["labData"],
            }
        )
    # Sort strictly 01..20 matching the reference chart
    results.sort(key=lambda item: int(item["number"]))
    return results
