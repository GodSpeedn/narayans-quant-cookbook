"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowUpDown } from "lucide-react";
import { formatNum, formatPct } from "@/lib/format";
import type { StrategyIndexItem } from "@/types/cookbook";

type SortKey = "number" | "sharpe" | "cagr" | "maxDrawdown";

export function MatrixTable({ strategies }: { strategies: StrategyIndexItem[] }) {
  const [sortKey, setSortKey] = useState<SortKey>("number");
  const [asc, setAsc] = useState(true);

  const sorted = useMemo(() => {
    const copy = [...strategies];
    copy.sort((a, b) => {
      if (sortKey === "number") {
        return asc ? Number(a.number) - Number(b.number) : Number(b.number) - Number(a.number);
      }
      const mapField = (item: StrategyIndexItem) => {
        if (sortKey === "sharpe") return item.headlineSharpe ?? -999;
        if (sortKey === "cagr") return item.headlineCagr ?? -999;
        return item.headlineMaxDrawdown ?? -999;
      };
      const va = mapField(a);
      const vb = mapField(b);
      return asc ? va - vb : vb - va;
    });
    return copy;
  }, [strategies, sortKey, asc]);

  const toggleSort = (k: SortKey) => {
    if (sortKey === k) {
      setAsc(!asc);
    } else {
      setSortKey(k);
      setAsc(k === "number");
    }
  };

  return (
    <div className="space-y-6">
      <div className="max-w-2xl space-y-2">
        <h1 className="font-serif-editorial text-3xl font-normal tracking-tight">
          Compare All 20 Strategies
        </h1>
        <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
          Side-by-side overview of all 20 recipes across baseline 5 bps net backtest results (where
          daily market series apply), typical turnover, capacity, and primary failure mode.
        </p>
      </div>

      <div
        className="overflow-x-auto rounded-xl border"
        style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
      >
        <table className="w-full min-w-[920px] border-collapse text-left text-xs">
          <thead>
            <tr
              className="border-b font-medium"
              style={{
                borderColor: "var(--border-subtle)",
                backgroundColor: "var(--bg-elevated)",
                color: "var(--text-secondary)",
              }}
            >
              <th className="px-4 py-3">
                <button
                  type="button"
                  onClick={() => toggleSort("number")}
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  # Strategy <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3">Chapter</th>
              <th className="px-4 py-3 text-right">
                <button
                  type="button"
                  onClick={() => toggleSort("sharpe")}
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  Sharpe (5 bps) <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3 text-right">
                <button
                  type="button"
                  onClick={() => toggleSort("cagr")}
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  Annual Return <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3 text-right">
                <button
                  type="button"
                  onClick={() => toggleSort("maxDrawdown")}
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  Worst Drop <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3">Turnover &amp; Capacity</th>
              <th className="px-4 py-3">When It Breaks</th>
            </tr>
          </thead>
          <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
            {sorted.map((s) => (
              <tr key={s.slug} style={{ borderColor: "var(--border-subtle)" }}>
                <td className="px-4 py-3.5 font-medium">
                  <Link
                    href={`/strategies/${s.slug}`}
                    className="hover:underline"
                    style={{ color: "var(--accent-primary)" }}
                  >
                    <span className="mr-1.5 font-mono" style={{ color: "var(--text-muted)" }}>
                      #{s.number}
                    </span>
                    {s.title}
                  </Link>
                </td>
                <td className="px-4 py-3.5" style={{ color: "var(--text-secondary)" }}>
                  {s.chapter}
                </td>
                <td className="px-4 py-3.5 text-right font-mono tabular-nums">
                  {s.headlineSharpe !== null ? (
                    <span
                      style={{
                        color:
                          s.headlineSharpe >= 0.5
                            ? "var(--accent-primary)"
                            : s.headlineSharpe < 0
                              ? "var(--accent-danger)"
                              : "var(--text-primary)",
                        fontWeight: 600,
                      }}
                    >
                      {formatNum(s.headlineSharpe, 2)}
                    </span>
                  ) : (
                    <span style={{ color: "var(--accent-secondary)" }}>Interactive Sim</span>
                  )}
                </td>
                <td
                  className="px-4 py-3.5 text-right font-mono tabular-nums"
                  style={{ color: "var(--text-secondary)" }}
                >
                  {formatPct(s.headlineCagr, 1)}
                </td>
                <td
                  className="px-4 py-3.5 text-right font-mono tabular-nums"
                  style={{ color: "var(--accent-danger)" }}
                >
                  {formatPct(s.headlineMaxDrawdown, 1)}
                </td>
                <td className="px-4 py-3.5" style={{ color: "var(--text-secondary)" }}>
                  <div>{s.typical_turnover}</div>
                  <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                    {s.capacity}
                  </div>
                </td>
                <td className="px-4 py-3.5 max-w-xs" style={{ color: "var(--text-secondary)" }}>
                  {s.key_failure_mode}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
