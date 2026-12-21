"""Build script exporting all 20 Quant Cookbook recipes & benchmark outputs into web/src/data/generated/."""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from quant_cookbook.strategies.registry import build_all_strategies


def _sanitize(obj: Any) -> Any:
    """Recursively convert NaN/Inf floats to None/0.0 so JSON is strictly valid RFC 8259."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return 0.0
        return obj
    return obj


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out_dir = root / "web" / "src" / "data" / "generated"
    out_dir.mkdir(parents=True, exist_ok=True)
    recipes_dir = out_dir / "recipes"
    recipes_dir.mkdir(parents=True, exist_ok=True)

    print("Running all 20 quantitative strategy recipes...")
    strategies = _sanitize(build_all_strategies())

    index_items = []
    for item in strategies:
        slug = item["slug"]
        # Extract lightweight default headline metric for the home catalog card
        headline_sharpe = None
        headline_cagr = None
        headline_mdd = None
        lab = item.get("labData", {})
        if "scenarios" in lab and lab["scenarios"]:
            # Pick default control scenario key
            controls = item.get("param_controls", [])
            if controls:
                default_key = "|".join(f"{c['key']}={c['default']}" for c in controls)
                scen = lab["scenarios"].get(default_key) or next(iter(lab["scenarios"].values()))
            else:
                scen = next(iter(lab["scenarios"].values()))
            summary_5 = scen.get("costSummaries", {}).get("5") or next(
                iter(scen.get("costSummaries", {}).values()), {}
            )
            headline_sharpe = summary_5.get("sharpe")
            headline_cagr = summary_5.get("cagr")
            headline_mdd = summary_5.get("maxDrawdown")

        recipe_path = recipes_dir / f"{slug}.json"
        recipe_path.write_text(json.dumps(item, indent=2), encoding="utf-8")

        index_items.append(
            {
                "number": item["number"],
                "slug": item["slug"],
                "title": item["title"],
                "chapter": item["chapter"],
                "chapter_slug": item["chapter_slug"],
                "tagline": item["tagline"],
                "asset_class": item["asset_class"],
                "horizon": item["horizon"],
                "complexity": item["complexity"],
                "math_tools": item["math_tools"],
                "alpha_source": item["alpha_source"],
                "capacity": item["capacity"],
                "typical_turnover": item["typical_turnover"],
                "skew_profile": item["skew_profile"],
                "key_failure_mode": item["key_failure_mode"],
                "lab_type": item["lab_type"],
                "provenance": item["provenance"],
                "papers": item["papers"],
                "variationsCount": len(item["variations"]),
                "headlineSharpe": headline_sharpe,
                "headlineCagr": headline_cagr,
                "headlineMaxDrawdown": headline_mdd,
            }
        )
        print(f"  [{item['number']}] {item['title']} -> {recipe_path.name} (provenance: {item['provenance']})")

    manifest = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "totalStrategies": len(index_items),
        "strategies": index_items,
    }
    (out_dir / "cookbook_index.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Successfully built {len(index_items)} strategies into {out_dir}")


if __name__ == "__main__":
    main()
