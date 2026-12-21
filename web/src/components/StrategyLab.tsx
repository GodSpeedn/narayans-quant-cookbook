"use client";

import { useMemo, useState } from "react";
import {
  BarComparisonChart,
  EquityDrawdownChart,
  MultiSeriesChart,
} from "@/components/InteractiveCharts";
import {
  ExecutionLab,
  GammaScalpingMiniSim,
  MarketMakingLab,
  OptionsWorkbenchLab,
  OrderFlowLab,
} from "@/components/MicrostructureLabs";
import { formatNum, formatPct } from "@/lib/format";
import type { BacktestScenario, StrategyRecipe } from "@/types/cookbook";

const COST_TIERS = [0, 5, 15, 40];

function MetricTile({
  label,
  value,
  hint,
  tone = "neutral",
}: {
  label: string;
  value: string;
  hint?: string;
  tone?: "pos" | "neg" | "blue" | "neutral";
}) {
  const color =
    tone === "pos"
      ? "var(--accent-primary)"
      : tone === "neg"
        ? "var(--accent-danger)"
        : tone === "blue"
          ? "var(--accent-secondary)"
          : "var(--text-primary)";
  return (
    <div
      className="rounded-xl border px-3.5 py-3"
      style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
    >
      <div className="text-xs" style={{ color: "var(--text-muted)" }}>
        {label}
      </div>
      <div className="mt-1 font-mono text-lg font-semibold tabular-nums" style={{ color }}>
        {value}
      </div>
      {hint && (
        <div className="mt-0.5 text-[11px]" style={{ color: "var(--text-muted)" }}>
          {hint}
        </div>
      )}
    </div>
  );
}

export function StrategyLab({ recipe }: { recipe: StrategyRecipe }) {
  if (recipe.lab_type === "market_making") return <MarketMakingLab />;
  if (recipe.lab_type === "order_flow") return <OrderFlowLab />;
  if (recipe.lab_type === "execution") return <ExecutionLab />;
  if (recipe.lab_type === "options") return <OptionsWorkbenchLab />;

  return <BacktestGridLab recipe={recipe} />;
}

function BacktestGridLab({ recipe }: { recipe: StrategyRecipe }) {
  const scenarios = recipe.labData.scenarios ?? {};
  const controls = recipe.param_controls ?? [];

  const [selectedParams, setSelectedParams] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    for (const c of controls) init[c.key] = c.default;
    return init;
  });
  const [costBps, setCostBps] = useState<number>(5);
  const [showGross, setShowGross] = useState<boolean>(false);
  const [showExtra, setShowExtra] = useState<boolean>(false);

  const scenarioKey = useMemo(() => {
    if (!controls.length) return Object.keys(scenarios)[0] ?? "";
    const k = controls.map((c) => `${c.key}=${selectedParams[c.key] ?? c.default}`).join("|");
    return scenarios[k] ? k : Object.keys(scenarios)[0] ?? "";
  }, [controls, selectedParams, scenarios]);

  const scenario: BacktestScenario | undefined = scenarios[scenarioKey];
  if (!scenario) {
    return (
      <div className="rounded-xl border p-6 text-sm" style={{ color: "var(--text-muted)" }}>
        No simulation scenarios available for {recipe.title}.
      </div>
    );
  }

  const summary = scenario.costSummaries[String(costBps)] ?? scenario.costSummaries["5"];
  const bench = scenario.benchmarkSummary;
  const series = scenario.costSeries[String(costBps)] ?? scenario.costSeries["5"] ?? [];

  const hasDeepPanel = Boolean(
    (recipe.labData.scree && recipe.labData.scree.length > 0) ||
      (scenario.pairDiagnostics && scenario.pairDiagnostics.length > 0) ||
      (scenario.quintiles && scenario.quintiles.length > 0) ||
      (scenario.icDecay && scenario.icDecay.length > 0) ||
      scenario.eventStudy ||
      (scenario.vrpSeries && scenario.vrpSeries.length > 0) ||
      (scenario.riskContributions && scenario.riskContributions.length > 0) ||
      (scenario.allocation && scenario.allocation.length > 0) ||
      (scenario.regimeTimeline && scenario.regimeTimeline.length > 0) ||
      scenario.mlDiagnostics
  );

  return (
    <div className="space-y-5">
      {/* Clean Parameter Controls */}
      <div
        className="rounded-xl border p-4 space-y-4"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {controls.map((ctrl) => (
            <div key={ctrl.key} className="space-y-1.5">
              <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                {ctrl.label}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {ctrl.options.map((opt) => {
                  const active = (selectedParams[ctrl.key] ?? ctrl.default) === opt.value;
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() =>
                        setSelectedParams((prev) => ({ ...prev, [ctrl.key]: opt.value }))
                      }
                      className="rounded-lg border px-2.5 py-1.5 text-xs font-medium transition"
                      style={{
                        borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                        backgroundColor: active ? "var(--accent-primary)" : "var(--bg-elevated)",
                        color: active ? "#ffffff" : "var(--text-secondary)",
                      }}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}

          {/* Transaction Cost Stress */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium" style={{ color: "var(--text-secondary)" }}>
                Trading Cost per Trade
              </span>
              <span className="font-mono font-semibold" style={{ color: "var(--accent-warn)" }}>
                {costBps} bps
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {COST_TIERS.map((bps) => {
                const active = costBps === bps;
                return (
                  <button
                    key={bps}
                    type="button"
                    onClick={() => setCostBps(bps)}
                    className="rounded-lg border px-2.5 py-1.5 font-mono text-xs transition"
                    style={{
                      borderColor: active ? "var(--accent-warn)" : "var(--border-subtle)",
                      backgroundColor: active ? "var(--accent-warn)" : "var(--bg-elevated)",
                      color: active ? "#ffffff" : "var(--text-secondary)",
                    }}
                  >
                    {bps} bps
                  </button>
                );
              })}
            </div>
            <label className="flex cursor-pointer items-center gap-2 pt-1 text-xs" style={{ color: "var(--text-muted)" }}>
              <input
                type="checkbox"
                checked={showGross}
                onChange={(e) => setShowGross(e.target.checked)}
                className="accent-[var(--accent-warn)]"
              />
              Compare against 0 bps (before trading fees)
            </label>
          </div>
        </div>
      </div>

      {/* 4 Plain-English Key Metrics */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <MetricTile
          label="Risk-Adj Return (Sharpe)"
          value={formatNum(summary?.sharpe, 2)}
          hint={`Benchmark: ${formatNum(bench?.sharpe, 2)}`}
          tone={(summary?.sharpe ?? 0) >= 0.5 ? "pos" : (summary?.sharpe ?? 0) < 0 ? "neg" : "neutral"}
        />
        <MetricTile
          label="Annual Return (CAGR)"
          value={formatPct(summary?.cagr, 1)}
          hint={`Benchmark: ${formatPct(bench?.cagr, 1)}`}
          tone={(summary?.cagr ?? 0) >= 0 ? "pos" : "neg"}
        />
        <MetricTile
          label="Worst Drop (Max DD)"
          value={formatPct(summary?.maxDrawdown, 1)}
          hint={`Volatility: ${formatPct(summary?.volatility, 1)}`}
          tone="neg"
        />
        <MetricTile
          label="Annual Turnover"
          value={`${formatNum(summary?.turnover, 1)}x`}
          hint={`Deflated SR Prob: ${formatPct(summary?.deflatedSharpe, 0)}`}
          tone="blue"
        />
      </div>

      {/* Primary Equity + Drawdown Chart */}
      <div
        className="rounded-xl border p-4 sm:p-5 space-y-3"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="font-medium">Growth of $1.00 &amp; Peak-to-Trough Drawdowns</span>
          <span style={{ color: "var(--text-muted)" }}>
            Assets: {recipe.universe.slice(0, 6).join(", ")}
            {recipe.universe.length > 6 ? ` +${recipe.universe.length - 6} more` : ""}
          </span>
        </div>

        <EquityDrawdownChart
          data={series}
          showGross={showGross && costBps > 0}
          benchmarkLabel={recipe.universe.includes("SPY") ? "SPY Benchmark" : "Equal-Weight Basket"}
        />

        {(summary?.sharpe ?? 0) < 0 && (
          <p
            className="rounded-lg border px-3 py-2 text-xs leading-relaxed"
            style={{
              borderColor: "var(--border-subtle)",
              backgroundColor: "var(--bg-elevated)",
              color: "var(--text-secondary)",
            }}
          >
            <strong>Why is the baseline return negative here?</strong> High turnover ({formatNum(summary?.turnover, 1)}x/year) or structural drift on a small asset basket often erodes naive parameters once real trading costs are applied. Try toggling <strong>0 bps</strong> or changing the parameters above to see what drives the edge.
          </p>
        )}
      </div>

      {/* Optional Deeper Diagnostics Toggle */}
      {hasDeepPanel && (
        <div className="space-y-4">
          <button
            type="button"
            onClick={() => setShowExtra((v) => !v)}
            className="rounded-lg border px-3.5 py-2 text-xs font-medium transition"
            style={{
              borderColor: "var(--border-subtle)",
              backgroundColor: "var(--bg-card)",
              color: "var(--accent-primary)",
            }}
          >
            {showExtra ? "Hide Deeper Diagnostic Charts" : "Show Deeper Diagnostic Charts"}
          </button>

          {showExtra && (
            <div className="space-y-4">
              {recipe.labData.scree && recipe.labData.scree.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">PCA Eigenportfolio Variance Explained (%)</div>
                  <BarComparisonChart
                    groups={recipe.labData.scree.map((s) => ({
                      label: s.factor,
                      bars: [{ name: "Variance %", value: s.variancePct, color: "var(--accent-secondary)" }],
                    }))}
                    unit="%"
                    height={170}
                  />
                </div>
              )}

              {scenario.pairDiagnostics && scenario.pairDiagnostics.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="flex flex-wrap justify-between gap-2 text-xs">
                    <span className="font-medium">Spread Z-Score &amp; Adaptive Hedge Ratio</span>
                    <span style={{ color: "var(--text-muted)" }}>
                      Engle-Granger p-value: <strong>{scenario.cointPValue?.toFixed(4)}</strong>
                    </span>
                  </div>
                  <MultiSeriesChart
                    data={scenario.pairDiagnostics}
                    xKey="date"
                    zeroLine
                    series={[
                      { key: "zScore", label: "Spread Z-Score", color: "var(--accent-secondary)" },
                      { key: "hedgeRatio", label: "Hedge Ratio β", color: "var(--accent-warn)", dashed: true },
                    ]}
                    yFormatter={(v) => v.toFixed(2)}
                    height={190}
                  />
                </div>
              )}

              {scenario.quintiles && scenario.quintiles.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">
                    Factor Quintile Returns (Q1 Weakest &rarr; Q5 Strongest)
                  </div>
                  <BarComparisonChart
                    groups={scenario.quintiles.map((q) => ({
                      label: q.quintile,
                      bars: [
                        {
                          name: "Annual Return %",
                          value: q.annualReturnPct,
                          color: q.annualReturnPct >= 0 ? "var(--accent-primary)" : "var(--accent-danger)",
                        },
                      ],
                    }))}
                    unit="%"
                    height={175}
                  />
                </div>
              )}

              {scenario.icDecay && scenario.icDecay.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">
                    Signal Predictive Power Across Horizons (Rank IC %)
                  </div>
                  <BarComparisonChart
                    groups={scenario.icDecay.map((d) => ({
                      label: `${d.horizon} (ICIR ${d.icir.toFixed(2)})`,
                      bars: [
                        {
                          name: "Mean IC %",
                          value: d.meanIcPct,
                          color: d.meanIcPct >= 0 ? "var(--accent-secondary)" : "var(--accent-danger)",
                        },
                      ],
                    }))}
                    unit="%"
                    height={175}
                  />
                </div>
              )}

              {scenario.eventStudy && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">
                    Post-Earnings Announcement Drift Event Study (Day -10 to +{scenario.eventStudy.curve[scenario.eventStudy.curve.length - 1]?.day})
                  </div>
                  <MultiSeriesChart
                    data={scenario.eventStudy.curve}
                    xKey="day"
                    zeroLine
                    series={[
                      { key: "positiveCarPct", label: "Positive Surprise", color: "var(--accent-primary)" },
                      { key: "neutralCarPct", label: "Neutral", color: "var(--text-muted)", dashed: true },
                      { key: "negativeCarPct", label: "Negative Surprise", color: "var(--accent-danger)" },
                    ]}
                    yFormatter={(v) => `${v.toFixed(1)}%`}
                    height={195}
                  />
                </div>
              )}

              {scenario.vrpSeries && scenario.vrpSeries.length > 0 && (
                <div className="space-y-4">
                  <div
                    className="rounded-xl border p-4 space-y-2"
                    style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                  >
                    <div className="text-xs font-medium">
                      Implied Vol (^VIX) vs. 21-Day Realized Volatility
                    </div>
                    <MultiSeriesChart
                      data={scenario.vrpSeries}
                      xKey="date"
                      series={[
                        { key: "iv", label: "Implied Vol (%)", color: "var(--accent-warn)" },
                        { key: "rv", label: "Realized Vol (%)", color: "var(--accent-secondary)" },
                      ]}
                      yFormatter={(v) => `${v.toFixed(0)}%`}
                      height={185}
                    />
                  </div>
                  <GammaScalpingMiniSim />
                </div>
              )}

              {scenario.riskContributions && scenario.riskContributions.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">
                    Capital Weight % vs. Risk Contribution %
                  </div>
                  <BarComparisonChart
                    groups={scenario.riskContributions.map((r) => ({
                      label: r.asset,
                      bars: [
                        { name: "Capital Weight %", value: r.weightPct, color: "var(--accent-secondary)" },
                        { name: "Risk Contribution %", value: r.riskPct, color: "var(--accent-primary)" },
                      ],
                    }))}
                    unit="%"
                    height={185}
                  />
                </div>
              )}

              {scenario.allocation && scenario.allocation.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">Latest Out-of-Sample Portfolio Weights (%)</div>
                  <BarComparisonChart
                    groups={scenario.allocation.map((a) => ({
                      label: a.asset,
                      bars: [{ name: "Weight %", value: a.weightPct, color: "var(--accent-primary)" }],
                    }))}
                    unit="%"
                    height={175}
                  />
                </div>
              )}

              {scenario.regimeTimeline && scenario.regimeTimeline.length > 0 && (
                <div
                  className="rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-xs font-medium">
                    Estimated High-Volatility Crisis Probability (%)
                  </div>
                  <MultiSeriesChart
                    data={scenario.regimeTimeline}
                    xKey="date"
                    series={[
                      { key: "crisisProbPct", label: "Stress Probability (%)", color: "var(--accent-danger)" },
                    ]}
                    yFormatter={(v) => `${v.toFixed(0)}%`}
                    height={180}
                  />
                </div>
              )}

              {scenario.mlDiagnostics && (
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div
                    className="rounded-xl border p-4 space-y-2"
                    style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                  >
                    <div className="text-xs font-semibold">Overfitting Check</div>
                    <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      Comparing training correlation vs. real purged Out-of-Sample IC:
                    </p>
                    <div className="space-y-1.5 pt-2 font-mono text-xs">
                      <div className="flex justify-between">
                        <span style={{ color: "var(--text-muted)" }}>In-Sample:</span>
                        <span>{scenario.mlDiagnostics.inSampleCorrPct.toFixed(2)}%</span>
                      </div>
                      <div className="flex justify-between">
                        <span style={{ color: "var(--text-muted)" }}>Purged OOS:</span>
                        <span>{scenario.mlDiagnostics.oosIcPct.toFixed(2)}%</span>
                      </div>
                    </div>
                  </div>
                  <div
                    className="rounded-xl border p-4 sm:col-span-2 space-y-2"
                    style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                  >
                    <div className="text-xs font-medium">Feature Importance (%)</div>
                    <BarComparisonChart
                      groups={scenario.mlDiagnostics.featureImportance.map((f) => ({
                        label: f.feature,
                        bars: [{ name: "Importance %", value: f.importancePct, color: "var(--accent-secondary)" }],
                      }))}
                      unit="%"
                      height={175}
                    />
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
