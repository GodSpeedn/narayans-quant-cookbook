"use client";

import { useMemo, useState } from "react";
import type { EquityPoint } from "@/types/cookbook";

function formatDollar(v: number): string {
  return `$${v.toFixed(2)}`;
}

export function EquityDrawdownChart({
  data,
  showGross = false,
  benchmarkLabel = "Benchmark",
}: {
  data: EquityPoint[];
  showGross?: boolean;
  benchmarkLabel?: string;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const width = 740;
  const eqHeight = 225;
  const ddHeight = 86;
  const padL = 54;
  const padR = 16;
  const padT = 16;
  const padB = 22;

  const stats = useMemo(() => {
    if (!data.length) return null;
    const eqVals = data.flatMap((d) =>
      showGross ? [d.equity, d.benchmark, d.grossEquity] : [d.equity, d.benchmark]
    );
    const minEq = Math.min(...eqVals) * 0.96;
    const maxEq = Math.max(...eqVals) * 1.04;
    const eqSpan = Math.max(maxEq - minEq, 0.05);
    const minDd = Math.min(...data.map((d) => d.drawdown), -0.02) * 1.1;

    const plotW = width - padL - padR;
    const plotEqH = eqHeight - padT - padB;
    const plotDdH = ddHeight - 10 - 20;

    const xOf = (i: number) =>
      padL + (data.length <= 1 ? 0 : (i / (data.length - 1)) * plotW);
    const yEqOf = (v: number) => padT + (1 - (v - minEq) / eqSpan) * plotEqH;
    const yDdOf = (v: number) => 10 + (v / Math.min(minDd, -0.01)) * plotDdH;

    const makePath = (vals: number[], yFn: (v: number) => number) =>
      vals
        .map((v, i) => `${i === 0 ? "M" : "L"}${xOf(i).toFixed(1)},${yFn(v).toFixed(1)}`)
        .join(" ");

    const eqPath = makePath(
      data.map((d) => d.equity),
      yEqOf
    );
    const benchPath = makePath(
      data.map((d) => d.benchmark),
      yEqOf
    );
    const grossPath = showGross
      ? makePath(
          data.map((d) => d.grossEquity),
          yEqOf
        )
      : "";
    const ddPath = makePath(
      data.map((d) => d.drawdown),
      yDdOf
    );
    const areaEqPath = `${eqPath} L${xOf(data.length - 1).toFixed(1)},${(
      padT + plotEqH
    ).toFixed(1)} L${xOf(0).toFixed(1)},${(padT + plotEqH).toFixed(1)} Z`;
    const areaDdPath = `M${xOf(0).toFixed(1)},10 ${data
      .map((d, i) => `L${xOf(i).toFixed(1)},${yDdOf(d.drawdown).toFixed(1)}`)
      .join(" ")} L${xOf(data.length - 1).toFixed(1)},10 Z`;

    const yTicks = [minEq, minEq + eqSpan * 0.5, maxEq];
    return {
      minEq,
      maxEq,
      minDd,
      xOf,
      yEqOf,
      yDdOf,
      eqPath,
      benchPath,
      grossPath,
      ddPath,
      areaEqPath,
      areaDdPath,
      yTicks,
      plotW,
    };
  }, [data, showGross]);

  if (!stats || !data.length) {
    return (
      <div className="rounded-lg border p-6 text-center text-xs" style={{ color: "var(--text-muted)" }}>
        No equity series available for this scenario.
      </div>
    );
  }

  const activePoint = hoverIdx !== null ? data[hoverIdx] : data[data.length - 1];
  const activeIdx = hoverIdx !== null ? hoverIdx : data.length - 1;

  const handleMove = (clientX: number, rect: DOMRect) => {
    const relX = ((clientX - rect.left) / rect.width) * width;
    const ratio = Math.min(1, Math.max(0, (relX - padL) / stats.plotW));
    const idx = Math.round(ratio * (data.length - 1));
    setHoverIdx(idx);
  };

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-4">
          <span className="flex items-center gap-1.5 font-medium" style={{ color: "var(--accent-primary)" }}>
            <span className="inline-block h-2 w-4 rounded-sm" style={{ backgroundColor: "var(--accent-primary)" }} />
            Strategy (Net)
          </span>
          <span className="flex items-center gap-1.5" style={{ color: "var(--accent-secondary)" }}>
            <span
              className="inline-block h-0.5 w-4"
              style={{ borderTop: "2px dashed var(--accent-secondary)" }}
            />
            {benchmarkLabel}
          </span>
          {showGross && (
            <span className="flex items-center gap-1.5" style={{ color: "var(--accent-warn)" }}>
              <span
                className="inline-block h-0.5 w-4"
                style={{ borderTop: "2px dotted var(--accent-warn)" }}
              />
              Before Costs (0 bps)
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3 font-mono text-xs tabular-nums">
          <span style={{ color: "var(--text-muted)" }}>{activePoint.date}</span>
          <span style={{ color: "var(--accent-primary)" }}>Net {formatDollar(activePoint.equity)}</span>
          <span style={{ color: "var(--accent-secondary)" }}>Bench {formatDollar(activePoint.benchmark)}</span>
          <span style={{ color: "var(--accent-danger)" }}>
            Drop {(activePoint.drawdown * 100).toFixed(1)}%
          </span>
        </div>
      </div>

      <div className="w-full overflow-x-auto">
        <svg
          viewBox={`0 0 ${width} ${eqHeight}`}
          className="h-auto w-full min-w-[320px] select-none overflow-visible"
          onMouseMove={(e) => handleMove(e.clientX, e.currentTarget.getBoundingClientRect())}
          onMouseLeave={() => setHoverIdx(null)}
        >
          <defs>
            <linearGradient id="eqEditorialFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--accent-primary)" stopOpacity="0.18" />
              <stop offset="100%" stopColor="var(--accent-primary)" stopOpacity="0.01" />
            </linearGradient>
          </defs>

          {stats.yTicks.map((t, idx) => (
            <g key={idx}>
              <line
                x1={padL}
                x2={width - padR}
                y1={stats.yEqOf(t)}
                y2={stats.yEqOf(t)}
                stroke="var(--border-subtle)"
                strokeDasharray="3 3"
              />
              <text
                x={padL - 8}
                y={stats.yEqOf(t) + 4}
                textAnchor="end"
                fontSize="11"
                fill="var(--text-muted)"
                className="font-mono"
              >
                {formatDollar(t)}
              </text>
            </g>
          ))}

          {stats.minEq < 1 && stats.maxEq > 1 && (
            <line
              x1={padL}
              x2={width - padR}
              y1={stats.yEqOf(1)}
              y2={stats.yEqOf(1)}
              stroke="var(--text-muted)"
              strokeOpacity="0.35"
            />
          )}

          <path d={stats.areaEqPath} fill="url(#eqEditorialFill)" />
          <path
            d={stats.benchPath}
            fill="none"
            stroke="var(--accent-secondary)"
            strokeWidth="1.8"
            strokeDasharray="5 3"
          />
          {showGross && (
            <path
              d={stats.grossPath}
              fill="none"
              stroke="var(--accent-warn)"
              strokeWidth="1.6"
              strokeDasharray="2 3"
            />
          )}
          <path d={stats.eqPath} fill="none" stroke="var(--accent-primary)" strokeWidth="2.4" />

          <line
            x1={stats.xOf(activeIdx)}
            x2={stats.xOf(activeIdx)}
            y1={padT}
            y2={eqHeight - padB}
            stroke="var(--text-muted)"
            strokeOpacity="0.4"
            strokeDasharray="2 2"
          />
          <circle
            cx={stats.xOf(activeIdx)}
            cy={stats.yEqOf(activePoint.equity)}
            r="4.5"
            fill="var(--accent-primary)"
            stroke="var(--bg-card)"
            strokeWidth="1.5"
          />

          {[0, Math.floor(data.length / 2), data.length - 1].map((idx) => (
            <text
              key={idx}
              x={stats.xOf(idx)}
              y={eqHeight - 4}
              textAnchor={idx === 0 ? "start" : idx === data.length - 1 ? "end" : "middle"}
              fontSize="11"
              fill="var(--text-muted)"
              className="font-mono"
            >
              {data[idx]?.date}
            </text>
          ))}
        </svg>

        <svg
          viewBox={`0 0 ${width} ${ddHeight}`}
          className="mt-1 h-auto w-full min-w-[320px] select-none overflow-visible"
          onMouseMove={(e) => handleMove(e.clientX, e.currentTarget.getBoundingClientRect())}
          onMouseLeave={() => setHoverIdx(null)}
        >
          <line x1={padL} x2={width - padR} y1={10} y2={10} stroke="var(--border-subtle)" />
          <text x={padL - 8} y={14} textAnchor="end" fontSize="10" fill="var(--text-muted)" className="font-mono">
            0%
          </text>
          <text
            x={padL - 8}
            y={ddHeight - 16}
            textAnchor="end"
            fontSize="10"
            fill="var(--accent-danger)"
            className="font-mono"
          >
            {(stats.minDd * 100).toFixed(0)}%
          </text>
          <path d={stats.areaDdPath} fill="var(--accent-danger)" fillOpacity="0.16" />
          <path d={stats.ddPath} fill="none" stroke="var(--accent-danger)" strokeWidth="1.5" />
          <line
            x1={stats.xOf(activeIdx)}
            x2={stats.xOf(activeIdx)}
            y1={10}
            y2={ddHeight - 18}
            stroke="var(--text-muted)"
            strokeOpacity="0.4"
            strokeDasharray="2 2"
          />
          <text x={padL + 6} y={ddHeight - 4} fontSize="10" fill="var(--text-muted)" className="font-mono">
            Peak-to-Trough Drawdown
          </text>
        </svg>
      </div>
    </div>
  );
}

export function MultiSeriesChart<T extends object>({
  data,
  xKey,
  series,
  yFormatter = (v) => v.toFixed(2),
  zeroLine = false,
  height = 220,
}: {
  data: ReadonlyArray<T>;
  xKey: keyof T & string;
  series: Array<{ key: keyof T & string; label: string; color: string; dashed?: boolean }>;
  yFormatter?: (v: number) => string;
  zeroLine?: boolean;
  height?: number;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const width = 740;
  const padL = 56;
  const padR = 16;
  const padT = 16;
  const padB = 26;

  const parsed = useMemo(() => {
    if (!data.length) return null;
    const allVals: number[] = [];
    for (const row of data) {
      const rec = row as Record<string, unknown>;
      for (const s of series) {
        const val = Number(rec[s.key]);
        if (Number.isFinite(val)) allVals.push(val);
      }
    }
    if (zeroLine) allVals.push(0);
    let minY = Math.min(...allVals);
    let maxY = Math.max(...allVals);
    const pad = Math.max((maxY - minY) * 0.08, 0.01);
    minY -= pad;
    maxY += pad;
    const span = Math.max(maxY - minY, 1e-4);
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;
    const xOf = (i: number) => padL + (data.length <= 1 ? 0 : (i / (data.length - 1)) * plotW);
    const yOf = (v: number) => padT + (1 - (v - minY) / span) * plotH;
    return { minY, maxY, span, plotW, xOf, yOf };
  }, [data, series, zeroLine, height]);

  if (!parsed || !data.length) return null;

  const activeIdx = hoverIdx !== null ? hoverIdx : data.length - 1;
  const activeRow = data[activeIdx] as Record<string, unknown>;

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-4">
          {series.map((s) => (
            <span key={s.key} className="flex items-center gap-1.5" style={{ color: s.color }}>
              <span
                className="inline-block h-0.5 w-4"
                style={{ borderTop: `2px ${s.dashed ? "dashed" : "solid"} ${s.color}` }}
              />
              {s.label}
            </span>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-3 font-mono text-xs tabular-nums">
          <span style={{ color: "var(--text-muted)" }}>{String(activeRow[xKey])}</span>
          {series.map((s) => (
            <span key={s.key} style={{ color: s.color }}>
              {s.label.split(" ")[0]}: {yFormatter(Number(activeRow[s.key]))}
            </span>
          ))}
        </div>
      </div>

      <div className="w-full overflow-x-auto">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="h-auto w-full min-w-[320px] select-none overflow-visible"
          onMouseMove={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const relX = ((e.clientX - rect.left) / rect.width) * width;
            const ratio = Math.min(1, Math.max(0, (relX - padL) / parsed.plotW));
            setHoverIdx(Math.round(ratio * (data.length - 1)));
          }}
          onMouseLeave={() => setHoverIdx(null)}
        >
          {[parsed.minY, parsed.minY + parsed.span * 0.5, parsed.maxY].map((t, i) => (
            <g key={i}>
              <line
                x1={padL}
                x2={width - padR}
                y1={parsed.yOf(t)}
                y2={parsed.yOf(t)}
                stroke="var(--border-subtle)"
                strokeDasharray="3 3"
              />
              <text
                x={padL - 8}
                y={parsed.yOf(t) + 4}
                textAnchor="end"
                fontSize="11"
                fill="var(--text-muted)"
                className="font-mono"
              >
                {yFormatter(t)}
              </text>
            </g>
          ))}

          {zeroLine && (
            <line
              x1={padL}
              x2={width - padR}
              y1={parsed.yOf(0)}
              y2={parsed.yOf(0)}
              stroke="var(--text-muted)"
              strokeOpacity="0.45"
            />
          )}

          {series.map((s) => {
            const dPath = data
              .map((row, idx) => {
                const rec = row as Record<string, unknown>;
                const x = parsed.xOf(idx).toFixed(1);
                const y = parsed.yOf(Number(rec[s.key])).toFixed(1);
                return `${idx === 0 ? "M" : "L"}${x},${y}`;
              })
              .join(" ");
            return (
              <path
                key={s.key}
                d={dPath}
                fill="none"
                stroke={s.color}
                strokeWidth={s.dashed ? 1.8 : 2.2}
                strokeDasharray={s.dashed ? "5 3" : undefined}
              />
            );
          })}

          <line
            x1={parsed.xOf(activeIdx)}
            x2={parsed.xOf(activeIdx)}
            y1={padT}
            y2={height - padB}
            stroke="var(--text-muted)"
            strokeOpacity="0.4"
            strokeDasharray="2 2"
          />

          {[0, Math.floor(data.length / 2), data.length - 1].map((idx) => {
            const rec = data[idx] as Record<string, unknown> | undefined;
            return (
              <text
                key={idx}
                x={parsed.xOf(idx)}
                y={height - 5}
                textAnchor={idx === 0 ? "start" : idx === data.length - 1 ? "end" : "middle"}
                fontSize="11"
                fill="var(--text-muted)"
                className="font-mono"
              >
                {String(rec?.[xKey] ?? "")}
              </text>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

export function BarComparisonChart({
  groups,
  unit = "",
  height = 190,
}: {
  groups: Array<{
    label: string;
    bars: Array<{ name: string; value: number; color: string }>;
  }>;
  unit?: string;
  height?: number;
}) {
  if (!groups.length) return null;
  const width = 740;
  const padL = 48;
  const padR = 16;
  const padT = 18;
  const padB = 28;

  const allVals = groups.flatMap((g) => g.bars.map((b) => b.value));
  allVals.push(0);
  const minY = Math.min(...allVals);
  const maxY = Math.max(...allVals);
  const span = Math.max(maxY - minY, 1e-3);
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;
  const yOf = (v: number) => padT + (1 - (v - minY) / span) * plotH;
  const zeroY = yOf(0);
  const groupW = plotW / groups.length;

  const legend = groups[0]?.bars ?? [];

  return (
    <div className="space-y-2">
      {legend.length > 1 && (
        <div className="flex flex-wrap items-center gap-4 text-xs" style={{ color: "var(--text-secondary)" }}>
          {legend.map((b) => (
            <span key={b.name} className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: b.color }} />
              {b.name}
            </span>
          ))}
        </div>
      )}
      <div className="w-full overflow-x-auto">
        <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full min-w-[320px] select-none overflow-visible">
          <line x1={padL} x2={width - padR} y1={zeroY} y2={zeroY} stroke="var(--border-subtle)" />
          {[minY, maxY].map((t, idx) => (
            <text
              key={idx}
              x={padL - 8}
              y={yOf(t) + 4}
              textAnchor="end"
              fontSize="11"
              fill="var(--text-muted)"
              className="font-mono"
            >
              {t.toFixed(1)}
              {unit}
            </text>
          ))}
          {groups.map((g, gi) => {
            const innerW = groupW * 0.72;
            const barW = innerW / Math.max(g.bars.length, 1);
            const gx = padL + gi * groupW + (groupW - innerW) / 2;
            return (
              <g key={g.label}>
                {g.bars.map((b, bi) => {
                  const bx = gx + bi * barW;
                  const yVal = yOf(b.value);
                  const top = Math.min(yVal, zeroY);
                  const h = Math.max(Math.abs(yVal - zeroY), 2);
                  return (
                    <g key={b.name}>
                      <rect
                        x={bx + 1}
                        y={top}
                        width={Math.max(barW - 2, 4)}
                        height={h}
                        rx="3"
                        fill={b.color}
                        opacity="0.9"
                      />
                      <text
                        x={bx + barW / 2}
                        y={b.value >= 0 ? top - 4 : top + h + 12}
                        textAnchor="middle"
                        fontSize="10"
                        fill="var(--text-secondary)"
                        className="font-mono"
                      >
                        {b.value.toFixed(1)}
                        {unit}
                      </text>
                    </g>
                  );
                })}
                <text
                  x={padL + gi * groupW + groupW / 2}
                  y={height - 6}
                  textAnchor="middle"
                  fontSize="11"
                  fill="var(--text-muted)"
                  className="font-mono"
                >
                  {g.label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
