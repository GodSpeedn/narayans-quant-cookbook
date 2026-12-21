"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ExternalLink, Search } from "lucide-react";
import type { PaperReference } from "@/types/cookbook";

interface EnrichedPaper extends PaperReference {
  strategyNumber: string;
  strategyTitle: string;
  strategySlug: string;
  chapter: string;
}

export function ResearchLibrary({ papers }: { papers: EnrichedPaper[] }) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return papers;
    return papers.filter(
      (p) =>
        p.title.toLowerCase().includes(q) ||
        p.authors.toLowerCase().includes(q) ||
        p.strategyTitle.toLowerCase().includes(q) ||
        p.takeaway.toLowerCase().includes(q) ||
        String(p.year).includes(q)
    );
  }, [papers, query]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="max-w-2xl space-y-2">
          <h1 className="font-serif-editorial text-3xl font-normal tracking-tight">
            Original Research Papers
          </h1>
          <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            A curated reading list of the academic papers and practitioner monographs behind each
            recipe in Narayan&apos;s Quant Cookbook.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search
            className="pointer-events-none absolute left-3 top-2.5 h-4 w-4"
            style={{ color: "var(--text-muted)" }}
          />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter author, title, year..."
            className="w-full rounded-lg border py-2 pl-9 pr-3 text-xs outline-none"
            style={{
              borderColor: "var(--border-subtle)",
              backgroundColor: "var(--bg-card)",
              color: "var(--text-primary)",
            }}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {filtered.map((p, idx) => (
          <div
            key={`${p.strategySlug}-${idx}`}
            className="flex flex-col justify-between rounded-xl border p-5"
            style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
          >
            <div>
              <div className="flex items-center justify-between gap-2 text-xs">
                <Link
                  href={`/strategies/${p.strategySlug}`}
                  className="font-medium hover:underline"
                  style={{ color: "var(--accent-primary)" }}
                >
                  #{p.strategyNumber} {p.strategyTitle}
                </Link>
                <span className="font-mono" style={{ color: "var(--text-muted)" }}>
                  {p.year}
                </span>
              </div>

              <a
                href={p.url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-2.5 flex items-start justify-between gap-2 font-serif-editorial text-base font-semibold hover:underline"
                style={{ color: "var(--accent-secondary)" }}
              >
                <span>{p.title}</span>
                <ExternalLink className="mt-1 h-3.5 w-3.5 shrink-0" />
              </a>
              <div className="mt-1 text-xs" style={{ color: "var(--text-muted)" }}>
                {p.authors} · <span className="italic">{p.venue}</span>
              </div>
              <p className="mt-2.5 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                {p.takeaway}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
