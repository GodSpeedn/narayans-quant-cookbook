"""Base dataclasses and serialization contract for Narayan's Quant Cookbook strategies."""

from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
import pandas as pd

from quant_cookbook.engine.backtest import BacktestResult


@dataclass(frozen=True)
class MathBlock:
    label: str
    latex: str
    explanation: str


@dataclass(frozen=True)
class ChefVariation:
    title: str
    thesis: str
    tweak: str


@dataclass(frozen=True)
class PaperReference:
    authors: str
    year: int
    title: str
    venue: str
    url: str
    takeaway: str


@dataclass(frozen=True)
class ParamControl:
    key: str
    label: str
    options: list[dict[str, Any]]  # e.g. [{"value": "63", "label": "3M (63d)"}]
    default: str


@dataclass
class StrategyMetadata:
    number: str
    slug: str
    title: str
    chapter: str
    chapter_slug: str
    tagline: str
    asset_class: str
    horizon: str
    complexity: str
    math_tools: list[str]
    alpha_source: str
    capacity: str
    typical_turnover: str
    skew_profile: str
    key_failure_mode: str
    lab_type: str
    intuition: list[str]
    math_blocks: list[MathBlock]
    warnings: list[str]
    variations: list[ChefVariation]
    papers: list[PaperReference]
    param_controls: list[ParamControl] = field(default_factory=list)


def serialize_backtest_scenarios(
    scenarios: dict[str, BacktestResult],
    cost_bps_levels: tuple[int, ...] = (0, 2, 5, 10, 15, 25, 40),
    extra_per_scenario: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Serialize multiple parameter scenarios and exact cost-sensitivity curves."""
    out: dict[str, Any] = {}
    for key, base_res in scenarios.items():
        cost_summaries: dict[str, dict[str, Any]] = {}
        cost_series: dict[str, list[dict[str, Any]]] = {}
        for bps in cost_bps_levels:
            res_bps = base_res.with_cost(float(bps))
            cost_summaries[str(bps)] = res_bps.summary
            # Store series at key cost snapshots to keep JSON compact
            if bps in (0, 5, 15, 40):
                cost_series[str(bps)] = res_bps.to_compact_series(max_points=260)

        entry: dict[str, Any] = {
            "benchmarkSummary": base_res.benchmark_summary,
            "costSummaries": cost_summaries,
            "costSeries": cost_series,
        }
        if extra_per_scenario and key in extra_per_scenario:
            entry.update(extra_per_scenario[key])
        out[key] = entry
    return out


def extract_source_code(func_or_module: Callable[..., Any] | Any) -> str:
    """Extract clean source code for display in the web recipe viewer."""
    try:
        return inspect.getsource(func_or_module)
    except Exception:
        return ""
