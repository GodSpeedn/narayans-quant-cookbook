"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { StrategyCard } from "@/components/StrategyCard";
import type { StrategyIndexItem } from "@/types/cookbook";

const CHAPTER_GROUPS = [
  {
    slug: "all",
    shortLabel: "All 20",
    title: "",
    desc: "",
  },
  {
    slug: "directional",
    shortLabel: "I. Directional",
    title: "Chapter I · Directional & Price-Action Alpha",
    desc: "Strategies that bet on a market continuing its drift or snapping back from an extreme move.",
  },
  {
    slug: "relative-value",
    shortLabel: "II. Relative Value",
    title: "Chapter II · Relative Value & Cross-Sectional",
    desc: "Market-neutral books pairing undervalued assets against overvalued peers.",
  },
  {
    slug: "derivatives-events",
    shortLabel: "III. Derivatives & Events",
    title: "Chapter III · Volatility, Options & Corporate Events",
    desc: "Shaping nonlinear option payoffs, trading implied vs. realized volatility, and event drift.",
  },
  {
    slug: "microstructure",
    shortLabel: "IV. Microstructure",
    title: "Chapter IV · Market Microstructure & Execution",
    desc: "Inside the order book: quoting spreads, reading order flow, and executing large parent orders.",
  },
  {
    slug: "portfolio-ml",
    shortLabel: "V. Portfolio & ML",
    title: "Chapter V · Portfolio Construction, Regimes & ML",
    desc: "Balancing risk contributions, estimating market states, and preventing ML overfitting.",
  },
];

const STARTER_CARDS = [
  {
    slug: "momentum",
    kicker: "01 · Start with Trend",
    title: "Momentum",
    desc: "Why recent winners keep climbing over 3–12 months, and why skipping the last month matters.",
  },
  {
    slug: "pairs-trading",
    kicker: "04 · Start with Relative Value",
    title: "Pairs Trading",
    desc: "Tracking two similar businesses with a Kalman filter and trading temporary divergences.",
  },
  {
    slug: "market-making",
    kicker: "06 · Start with Microstructure",
    title: "Market Making",
    desc: "Quoting bid and ask prices to capture the spread without letting inventory pile up.",
  },
];

export function CookbookBrowser({ strategies }: { strategies: StrategyIndexItem[] }) {
  const [chapter, setChapter] = useState("all");
  const [query, setQuery] = useState("");

  const q = query.trim().toLowerCase();

  const matchingByChapter = useMemo(() => {
    return CHAPTER_GROUPS.filter((c) => c.slug !== "all")
      .filter((c) => chapter === "all" || chapter === c.slug)
      .map((c) => {
        const items = strategies.filter((item) => {
          if (item.chapter_slug !== c.slug) return false;
          if (!q) return true;
          return (
            item.title.toLowerCase().includes(q) ||
            item.tagline.toLowerCase().includes(q) ||
            item.number.includes(q) ||
            item.math_tools.some((m) => m.toLowerCase().includes(q))
          );
        });
        return { ...c, items };
      })
      .filter((c) => c.items.length > 0);
  }, [strategies, chapter, q]);

  return (
    <div className="space-y-12">
      {/* Calm Editorial Masthead */}
      <section className="max-w-2xl space-y-4 pt-2">
        <p
          className="text-xs font-medium uppercase tracking-widest"
          style={{ color: "var(--accent-primary)" }}
        >
          Field Guide &amp; Interactive Notebook
        </p>
        <h1 className="font-serif-editorial text-3xl font-normal tracking-tight sm:text-5xl">
          Narayan&apos;s Quant Cookbook
        </h1>
        <p className="text-sm leading-relaxed sm:text-base" style={{ color: "var(--text-secondary)" }}>
          Twenty quantitative trading strategies explained from first principles—starting with plain
          intuition, moving to an interactive chart you can tweak yourself, and finishing with the
          math, Python implementation, common pitfalls, and original research papers.
        </p>
        <div className="flex flex-wrap items-center gap-4 pt-1 text-xs font-medium">
          <a
            href="#table-of-contents"
            className="rounded-lg px-4 py-2 transition"
            style={{
              backgroundColor: "var(--accent-primary)",
              color: "#ffffff",
            }}
          >
            Browse All 20 Recipes
          </a>
          <Link
            href="/methodology"
            className="hover:underline"
            style={{ color: "var(--text-secondary)" }}
          >
            Read how backtests avoid look-ahead bias &rarr;
          </Link>
        </div>
      </section>

      {/* Starter Strip */}
      <section className="space-y-3">
        <div className="text-xs font-medium" style={{ color: "var(--text-muted)" }}>
          New here? Start with three classics:
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {STARTER_CARDS.map((s) => (
            <Link
              key={s.slug}
              href={`/strategies/${s.slug}`}
              className="rounded-xl border p-4 transition hover:-translate-y-0.5"
              style={{
                borderColor: "var(--border-subtle)",
                backgroundColor: "var(--bg-card)",
              }}
            >
              <div className="text-xs font-medium" style={{ color: "var(--accent-primary)" }}>
                {s.kicker}
              </div>
              <div className="font-serif-editorial mt-1 text-base font-semibold">{s.title}</div>
              <p className="mt-1 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                {s.desc}
              </p>
            </Link>
          ))}
        </div>
      </section>

      {/* Table of Contents */}
      <section id="table-of-contents" className="space-y-8">
        <div
          className="flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          <div className="flex gap-1.5 overflow-x-auto whitespace-nowrap pb-1 sm:pb-0 text-xs">
            {CHAPTER_GROUPS.map((c) => {
              const active = chapter === c.slug;
              return (
                <button
                  key={c.slug}
                  type="button"
                  onClick={() => setChapter(c.slug)}
                  className="rounded-full border px-3 py-1.5 font-medium transition"
                  style={{
                    borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                    backgroundColor: active ? "var(--accent-primary)" : "transparent",
                    color: active ? "#ffffff" : "var(--text-secondary)",
                  }}
                >
                  {c.shortLabel}
                </button>
              );
            })}
          </div>

          <div className="relative w-full sm:w-56">
            <Search
              className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5"
              style={{ color: "var(--text-muted)" }}
            />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search recipes..."
              className="w-full rounded-lg border py-1.5 pl-8 pr-3 text-xs outline-none"
              style={{
                borderColor: "var(--border-subtle)",
                backgroundColor: "var(--bg-card)",
                color: "var(--text-primary)",
              }}
            />
          </div>
        </div>

        {matchingByChapter.length === 0 ? (
          <div
            className="rounded-xl border p-8 text-center text-sm"
            style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}
          >
            No recipes matched &ldquo;{query}&rdquo;.{" "}
            <button
              type="button"
              onClick={() => {
                setChapter("all");
                setQuery("");
              }}
              className="underline"
              style={{ color: "var(--accent-primary)" }}
            >
              Show all 20
            </button>
          </div>
        ) : (
          <div className="space-y-10">
            {matchingByChapter.map((group) => (
              <div key={group.slug} className="space-y-4">
                <div className="border-b pb-2" style={{ borderColor: "var(--border-subtle)" }}>
                  <h2 className="font-serif-editorial text-xl font-semibold">{group.title}</h2>
                  <p className="mt-0.5 text-xs" style={{ color: "var(--text-secondary)" }}>
                    {group.desc}
                  </p>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {group.items.map((item) => (
                    <StrategyCard key={item.slug} item={item} />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
