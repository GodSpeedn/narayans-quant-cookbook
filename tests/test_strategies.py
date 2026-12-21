"""End-to-end validation suite covering all 20 Narayan's Quant Cookbook strategies."""

from __future__ import annotations

from quant_cookbook.strategies.registry import build_all_strategies


def test_all_twenty_strategies_build_cleanly() -> None:
    strategies = build_all_strategies()
    assert len(strategies) == 20

    numbers = [s["number"] for s in strategies]
    expected = [f"{i:02d}" for i in range(1, 21)]
    assert numbers == expected

    slugs = {s["slug"] for s in strategies}
    assert len(slugs) == 20

    for item in strategies:
        assert item["title"]
        assert item["tagline"]
        assert len(item["intuition"]) >= 2
        assert len(item["math_blocks"]) >= 2
        assert len(item["warnings"]) >= 3
        assert len(item["variations"]) >= 2
        assert len(item["papers"]) >= 2
        assert item["code"].strip(), f"Missing Python source code for {item['slug']}"
        for paper in item["papers"]:
            assert paper["url"].startswith("https://")

        lab = item["labData"]
        if "scenarios" in lab:
            assert len(lab["scenarios"]) >= 1
            for scen_key, scen in lab["scenarios"].items():
                assert "costSummaries" in scen, f"Missing costSummaries in {item['slug']}/{scen_key}"
                assert "5" in scen["costSummaries"]
                assert "5" in scen["costSeries"]
                assert len(scen["costSeries"]["5"]) > 10
