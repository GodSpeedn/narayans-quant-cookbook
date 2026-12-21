import Link from "next/link";
import type { StrategyIndexItem } from "@/types/cookbook";

export function StrategyCard({ item }: { item: StrategyIndexItem }) {
  return (
    <Link
      href={`/strategies/${item.slug}`}
      className="group flex flex-col justify-between rounded-xl border p-5 transition duration-150 hover:-translate-y-0.5"
      style={{
        borderColor: "var(--border-subtle)",
        backgroundColor: "var(--bg-card)",
      }}
    >
      <div>
        <div className="flex items-center justify-between gap-2 text-xs">
          <span className="font-mono font-semibold" style={{ color: "var(--accent-primary)" }}>
            #{item.number}
          </span>
          <span style={{ color: "var(--text-muted)" }}>
            {item.complexity} · {item.horizon}
          </span>
        </div>

        <h3
          className="font-serif-editorial mt-2 text-lg font-semibold tracking-tight group-hover:underline"
          style={{ color: "var(--text-primary)" }}
        >
          {item.title}
        </h3>

        <p className="mt-1.5 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
          {item.tagline}
        </p>
      </div>

      <div
        className="mt-4 pt-3 border-t flex items-center justify-between text-xs font-medium"
        style={{ borderColor: "var(--border-subtle)", color: "var(--accent-primary)" }}
      >
        <span>Open recipe &rarr;</span>
        <span className="text-[11px] font-normal" style={{ color: "var(--text-muted)" }}>
          {item.variationsCount} ideas · {item.papers.length} papers
        </span>
      </div>
    </Link>
  );
}
