"use client";

import { useMemo, useState } from "react";
import { BarComparisonChart, MultiSeriesChart } from "@/components/InteractiveCharts";
import {
  computeAlmgrenChrissTS,
  computeOptionsWorkbenchTS,
  simulateAvellanedaStoikovTS,
  simulateGammaScalpingTS,
  simulateOrderFlowTS,
  type OptionPresetKey,
} from "@/lib/quantSimulators";

function KpiBox({
  label,
  value,
  tone = "neutral",
}: {
  label: string;
  value: string;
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
      className="rounded-xl border px-3.5 py-2.5"
      style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
    >
      <div className="text-xs" style={{ color: "var(--text-muted)" }}>
        {label}
      </div>
      <div className="mt-1 font-mono text-base font-semibold tabular-nums" style={{ color }}>
        {value}
      </div>
    </div>
  );
}

export function MarketMakingLab() {
  const [gamma, setGamma] = useState(0.1);
  const [kappa, setKappa] = useState(1.5);
  const [sigma, setSigma] = useState(2.0);
  const [maxInventory, setMaxInventory] = useState(20);
  const [seed, setSeed] = useState(42);

  const sim = useMemo(
    () => simulateAvellanedaStoikovTS({ gamma, kappa, sigma, maxInventory, seed }),
    [gamma, kappa, sigma, maxInventory, seed]
  );

  return (
    <div className="space-y-5">
      <div
        className="grid grid-cols-1 gap-4 rounded-xl border p-4 sm:grid-cols-2 lg:grid-cols-4"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Risk Aversion (γ)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {gamma.toFixed(2)}
            </span>
          </div>
          <input
            type="range"
            min="0.02"
            max="0.50"
            step="0.02"
            value={gamma}
            onChange={(e) => setGamma(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Order Book Density (κ)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {kappa.toFixed(2)}
            </span>
          </div>
          <input
            type="range"
            min="0.5"
            max="3.5"
            step="0.1"
            value={kappa}
            onChange={(e) => setKappa(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Mid Volatility (σ)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {sigma.toFixed(1)}
            </span>
          </div>
          <input
            type="range"
            min="0.8"
            max="4.0"
            step="0.2"
            value={sigma}
            onChange={(e) => setSigma(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <div className="flex items-end">
          <button
            type="button"
            onClick={() => setSeed((s) => s + 1)}
            className="w-full rounded-lg border px-3 py-2 text-xs font-medium transition"
            style={{
              borderColor: "var(--accent-primary)",
              backgroundColor: "var(--bg-elevated)",
              color: "var(--accent-primary)",
            }}
          >
            Simulate New Path (#{seed})
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiBox
          label="Session P&L"
          value={`$${sim.summary.finalPnl.toFixed(2)}`}
          tone={sim.summary.finalPnl >= 0 ? "pos" : "neg"}
        />
        <KpiBox label="Episode Sharpe" value={sim.summary.episodeSharpe.toFixed(2)} tone="blue" />
        <KpiBox label="Total Fills" value={String(sim.summary.fills)} />
        <KpiBox label="Peak |Inventory|" value={`${sim.summary.maxAbsInventory} / ±${maxInventory}`} />
      </div>

      <div
        className="rounded-xl border p-4 space-y-2"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <div className="text-xs font-medium">
          Quoted Bid &amp; Ask Around Mid and Reservation Price
        </div>
        <MultiSeriesChart
          data={sim.series}
          xKey="step"
          series={[
            { key: "ask", label: "Quoted Ask", color: "var(--accent-danger)", dashed: true },
            { key: "mid", label: "True Mid", color: "var(--accent-secondary)" },
            { key: "reservation", label: "Reservation Price", color: "var(--accent-warn)", dashed: true },
            { key: "bid", label: "Quoted Bid", color: "var(--accent-primary)", dashed: true },
          ]}
          yFormatter={(v) => `$${v.toFixed(2)}`}
          height={215}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div
          className="rounded-xl border p-4 space-y-2"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <div className="text-xs font-medium">Cumulative Session P&amp;L ($)</div>
          <MultiSeriesChart
            data={sim.series}
            xKey="step"
            zeroLine
            series={[{ key: "pnl", label: "P&L ($)", color: "var(--accent-primary)" }]}
            yFormatter={(v) => `$${v.toFixed(1)}`}
            height={170}
          />
        </div>
        <div
          className="rounded-xl border p-4 space-y-2"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <div className="text-xs font-medium">Live Inventory Held (Shares)</div>
          <MultiSeriesChart
            data={sim.series}
            xKey="step"
            zeroLine
            series={[{ key: "inventory", label: "Inventory (q)", color: "var(--accent-warn)" }]}
            yFormatter={(v) => `${v.toFixed(0)}`}
            height={170}
          />
        </div>
      </div>

      <div className="text-xs" style={{ color: "var(--text-muted)" }}>
        <label className="inline-flex items-center gap-2">
          Max Inventory Cap: ±{maxInventory} shares
          <input
            type="range"
            min="5"
            max="40"
            step="5"
            value={maxInventory}
            onChange={(e) => setMaxInventory(Number(e.target.value))}
            className="accent-[var(--accent-primary)]"
          />
        </label>
      </div>
    </div>
  );
}

export function OrderFlowLab() {
  const [ofiThreshold, setOfiThreshold] = useState(0.28);
  const [vpinCutoff, setVpinCutoff] = useState(0.72);
  const [horizon, setHorizon] = useState(5);

  const sim = useMemo(
    () => simulateOrderFlowTS({ ofiThreshold, vpinCutoff, horizon }),
    [ofiThreshold, vpinCutoff, horizon]
  );

  return (
    <div className="space-y-5">
      <div
        className="grid grid-cols-1 gap-4 rounded-xl border p-4 sm:grid-cols-3"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Order Imbalance Trigger |ρ|</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {ofiThreshold.toFixed(2)}
            </span>
          </div>
          <input
            type="range"
            min="0.10"
            max="0.60"
            step="0.02"
            value={ofiThreshold}
            onChange={(e) => setOfiThreshold(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>VPIN Toxicity Guard</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {vpinCutoff.toFixed(2)}
            </span>
          </div>
          <input
            type="range"
            min="0.30"
            max="0.95"
            step="0.05"
            value={vpinCutoff}
            onChange={(e) => setVpinCutoff(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Hold Horizon (Ticks)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {horizon} ticks
            </span>
          </div>
          <input
            type="range"
            min="1"
            max="15"
            step="1"
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiBox
          label="Replay Return"
          value={`${sim.summary.returnPct >= 0 ? "+" : ""}${sim.summary.returnPct}%`}
          tone={sim.summary.returnPct >= 0 ? "pos" : "neg"}
        />
        <KpiBox label="Directional Hit Rate" value={`${sim.summary.hitRatePct}%`} tone="blue" />
        <KpiBox label="Signals Fired" value={String(sim.summary.signalsTriggered)} />
        <KpiBox label="Mean VPIN" value={sim.summary.avgVpin.toFixed(3)} />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div
          className="rounded-xl border p-4 space-y-2"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <div className="text-xs font-medium">Order-Flow Strategy Growth ($1 Start)</div>
          <MultiSeriesChart
            data={sim.series}
            xKey="tick"
            series={[{ key: "equity", label: "Strategy Equity", color: "var(--accent-primary)" }]}
            yFormatter={(v) => `$${v.toFixed(3)}`}
            height={185}
          />
        </div>
        <div
          className="rounded-xl border p-4 space-y-2"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <div className="text-xs font-medium">Imbalance (ρ) vs. VPIN Toxicity</div>
          <MultiSeriesChart
            data={sim.series}
            xKey="tick"
            zeroLine
            series={[
              { key: "imbalance", label: "Order Imbalance", color: "var(--accent-secondary)" },
              { key: "vpin", label: "VPIN Toxicity", color: "var(--accent-warn)", dashed: true },
            ]}
            yFormatter={(v) => v.toFixed(2)}
            height={185}
          />
        </div>
      </div>
    </div>
  );
}

export function ExecutionLab() {
  const [totalShares, setTotalShares] = useState(100000);
  const [horizonSteps, setHorizonSteps] = useState(20);
  const [urgencyExp, setUrgencyExp] = useState(-5.6);
  const [etaMicro, setEtaMicro] = useState(2.5);

  const sim = useMemo(
    () =>
      computeAlmgrenChrissTS({
        totalShares,
        horizonSteps,
        urgencyExponent: urgencyExp,
        etaMicro,
      }),
    [totalShares, horizonSteps, urgencyExp, etaMicro]
  );

  const sliceGroups = sim.schedule.slice(0, 20).map((s) => ({
    label: `T${s.slice}`,
    bars: [
      { name: "Almgren-Chriss", value: s.acShares / 1000, color: "var(--accent-primary)" },
      { name: "TWAP", value: s.twapShares / 1000, color: "var(--accent-secondary)" },
    ],
  }));

  return (
    <div className="space-y-5">
      <div
        className="grid grid-cols-1 gap-4 rounded-xl border p-4 sm:grid-cols-2 lg:grid-cols-4"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Order Size</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {(totalShares / 1000).toFixed(0)}k sh
            </span>
          </div>
          <input
            type="range"
            min="25000"
            max="300000"
            step="25000"
            value={totalShares}
            onChange={(e) => setTotalShares(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Time Slices (T)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {horizonSteps}
            </span>
          </div>
          <input
            type="range"
            min="10"
            max="20"
            step="2"
            value={horizonSteps}
            onChange={(e) => setHorizonSteps(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Urgency log₁₀(λ)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {urgencyExp.toFixed(1)}
            </span>
          </div>
          <input
            type="range"
            min="-7.0"
            max="-4.4"
            step="0.2"
            value={urgencyExp}
            onChange={(e) => setUrgencyExp(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Impact Coeff (η)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-warn)" }}>
              {etaMicro.toFixed(1)}
            </span>
          </div>
          <input
            type="range"
            min="1.0"
            max="6.0"
            step="0.5"
            value={etaMicro}
            onChange={(e) => setEtaMicro(Number(e.target.value))}
            className="w-full accent-[var(--accent-warn)]"
          />
        </label>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiBox
          label="A-C Expected Shortfall"
          value={`$${sim.summary.acExpectedShortfallUsd.toLocaleString()}`}
          tone="pos"
        />
        <KpiBox
          label="A-C Risk (StdDev)"
          value={`$${sim.summary.acStdUsd.toLocaleString()}`}
          tone="blue"
        />
        <KpiBox
          label="TWAP Shortfall"
          value={`$${sim.summary.twapExpectedShortfallUsd.toLocaleString()}`}
        />
        <KpiBox
          label="TWAP Risk (StdDev)"
          value={`$${sim.summary.twapStdUsd.toLocaleString()}`}
          tone="neg"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div
          className="rounded-xl border p-4 space-y-2"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <div className="text-xs font-medium">Remaining Order Trajectory (% Unexecuted)</div>
          <MultiSeriesChart
            data={sim.schedule}
            xKey="slice"
            series={[
              { key: "acRemainingPct", label: "Almgren-Chriss", color: "var(--accent-primary)" },
              { key: "twapRemainingPct", label: "TWAP", color: "var(--accent-secondary)", dashed: true },
            ]}
            yFormatter={(v) => `${v.toFixed(0)}%`}
            height={190}
          />
        </div>

        <div
          className="rounded-xl border p-4 space-y-2"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <div className="text-xs font-medium">Shares Executed per Slice (Thousands)</div>
          <BarComparisonChart groups={sliceGroups} unit="k" height={190} />
        </div>
      </div>
    </div>
  );
}

export function OptionsWorkbenchLab() {
  const [preset, setPreset] = useState<OptionPresetKey>("iron_condor");
  const [spot, setSpot] = useState(100);
  const [ivPct, setIvPct] = useState(22);
  const [dteDays, setDteDays] = useState(30);
  const [ivShockPct, setIvShockPct] = useState(0);

  const res = useMemo(
    () => computeOptionsWorkbenchTS({ preset, spot, ivPct, dteDays, ivShockPct }),
    [preset, spot, ivPct, dteDays, ivShockPct]
  );

  const presets: Array<{ value: OptionPresetKey; label: string }> = [
    { value: "iron_condor", label: "Iron Condor" },
    { value: "long_straddle", label: "Long Straddle" },
    { value: "bull_call_spread", label: "Bull Call Spread" },
    { value: "long_butterfly", label: "Long Butterfly" },
    { value: "cash_secured_put", label: "Cash-Secured Put" },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2">
        {presets.map((p) => {
          const active = preset === p.value;
          return (
            <button
              key={p.value}
              type="button"
              onClick={() => setPreset(p.value)}
              className="rounded-lg border px-3 py-1.5 text-xs font-medium transition"
              style={{
                borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                backgroundColor: active ? "var(--accent-primary)" : "var(--bg-card)",
                color: active ? "#ffffff" : "var(--text-secondary)",
              }}
            >
              {p.label}
            </button>
          );
        })}
      </div>

      <div
        className="grid grid-cols-1 gap-4 rounded-xl border p-4 sm:grid-cols-2 lg:grid-cols-4"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Spot Price ($S)</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              ${spot}
            </span>
          </div>
          <input
            type="range"
            min="82"
            max="118"
            step="1"
            value={spot}
            onChange={(e) => setSpot(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Implied Vol</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {ivPct}%
            </span>
          </div>
          <input
            type="range"
            min="10"
            max="50"
            step="1"
            value={ivPct}
            onChange={(e) => setIvPct(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Days Remaining</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {dteDays}d
            </span>
          </div>
          <input
            type="range"
            min="1"
            max="90"
            step="1"
            value={dteDays}
            onChange={(e) => setDteDays(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>

        <label className="space-y-1 text-xs">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>IV Shock</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-warn)" }}>
              {ivShockPct >= 0 ? "+" : ""}
              {ivShockPct} pts
            </span>
          </div>
          <input
            type="range"
            min="-12"
            max="18"
            step="1"
            value={ivShockPct}
            onChange={(e) => setIvShockPct(Number(e.target.value))}
            className="w-full accent-[var(--accent-warn)]"
          />
        </label>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiBox
          label="Current MTM P&L"
          value={`$${res.currentPnl.toFixed(2)}`}
          tone={res.currentPnl >= 0 ? "pos" : "neg"}
        />
        <KpiBox label="Delta (Δ)" value={res.greeks.delta.toFixed(3)} tone="blue" />
        <KpiBox label="Vega (ν per 1%)" value={res.greeks.vega.toFixed(3)} />
        <KpiBox
          label="Theta (Θ per day)"
          value={res.greeks.theta.toFixed(3)}
          tone={res.greeks.theta >= 0 ? "pos" : "neg"}
        />
      </div>

      <div
        className="rounded-xl border p-4 space-y-2"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="font-medium">Payoff at Expiration vs. Current MTM</span>
          <span style={{ color: "var(--text-secondary)" }}>
            Max Profit: <strong>${res.maxProfit}</strong> · Max Loss:{" "}
            <strong>${res.maxLoss}</strong>
          </span>
        </div>
        <MultiSeriesChart
          data={res.curve}
          xKey="spot"
          zeroLine
          series={[
            { key: "expiryPnl", label: "At Expiration", color: "var(--accent-primary)" },
            { key: "mtmPnl", label: `Today (${dteDays}d left)`, color: "var(--accent-secondary)", dashed: true },
          ]}
          yFormatter={(v) => `$${v.toFixed(1)}`}
          height={230}
        />
      </div>
    </div>
  );
}

export function GammaScalpingMiniSim() {
  const [impliedVolPct, setImpliedVolPct] = useState(24);
  const [realizedVolPct, setRealizedVolPct] = useState(16);
  const [rehedgeDays, setRehedgeDays] = useState(1);
  const [direction, setDirection] = useState<"long_gamma" | "short_gamma">("short_gamma");

  const sim = useMemo(
    () => simulateGammaScalpingTS({ impliedVolPct, realizedVolPct, rehedgeDays, direction }),
    [impliedVolPct, realizedVolPct, rehedgeDays, direction]
  );

  return (
    <div
      className="space-y-4 rounded-xl border p-4"
      style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-xs font-semibold">30-Day Delta-Hedged Gamma Scalping Simulator</div>
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            Compare Implied Vol vs. Realized Path Vol across delta re-hedge intervals.
          </p>
        </div>
        <div className="flex gap-2">
          {(["short_gamma", "long_gamma"] as const).map((d) => {
            const active = direction === d;
            return (
              <button
                key={d}
                type="button"
                onClick={() => setDirection(d)}
                className="rounded-md border px-2.5 py-1 text-xs font-medium"
                style={{
                  borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                  backgroundColor: active ? "var(--accent-primary)" : "var(--bg-elevated)",
                  color: active ? "#ffffff" : "var(--text-secondary)",
                }}
              >
                {d === "short_gamma" ? "Short Vol" : "Long Gamma"}
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 text-xs">
        <label className="space-y-1">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Implied Vol</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
              {impliedVolPct}%
            </span>
          </div>
          <input
            type="range"
            min="10"
            max="45"
            step="1"
            value={impliedVolPct}
            onChange={(e) => setImpliedVolPct(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>
        <label className="space-y-1">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Realized Vol</span>
            <span className="font-mono font-semibold" style={{ color: "var(--accent-warn)" }}>
              {realizedVolPct}%
            </span>
          </div>
          <input
            type="range"
            min="8"
            max="50"
            step="1"
            value={realizedVolPct}
            onChange={(e) => setRealizedVolPct(Number(e.target.value))}
            className="w-full accent-[var(--accent-warn)]"
          />
        </label>
        <label className="space-y-1">
          <div className="flex justify-between">
            <span style={{ color: "var(--text-secondary)" }}>Re-Hedge Interval</span>
            <span className="font-mono font-semibold">Every {rehedgeDays}d</span>
          </div>
          <input
            type="range"
            min="1"
            max="7"
            step="1"
            value={rehedgeDays}
            onChange={(e) => setRehedgeDays(Number(e.target.value))}
            className="w-full accent-[var(--accent-primary)]"
          />
        </label>
      </div>

      <div className="flex justify-between text-xs font-mono">
        <span style={{ color: "var(--text-muted)" }}>Entry Straddle: ${sim.entryStraddle}</span>
        <span style={{ color: sim.finalPnl >= 0 ? "var(--accent-primary)" : "var(--accent-danger)" }}>
          30d P&amp;L: {sim.finalPnl >= 0 ? "+" : ""}${sim.finalPnl}
        </span>
      </div>

      <MultiSeriesChart
        data={sim.path}
        xKey="day"
        zeroLine
        series={[{ key: "cumulativePnl", label: "Delta-Hedged P&L ($)", color: "var(--accent-primary)" }]}
        yFormatter={(v) => `$${v.toFixed(1)}`}
        height={170}
      />
    </div>
  );
}
