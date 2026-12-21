"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowLeft, ArrowRight, ExternalLink } from "lucide-react";
import { CodeViewer } from "@/components/CodeViewer";
import { MathLatex } from "@/components/MathLatex";
import { StrategyLab } from "@/components/StrategyLab";
import type { StrategyIndexItem, StrategyRecipe } from "@/types/cookbook";

type StepId = "idea" | "play" | "code" | "more";

const STEPS: Array<{ id: StepId; label: string }> = [
  { id: "idea", label: "1. The Idea" },
  { id: "play", label: "2. Try It Live" },
  { id: "code", label: "3. Math & Python" },
  { id: "more", label: "4. Ideas & Papers" },
];

export function RecipeDetailView({
  recipe,
  prevItem,
  nextItem,
}: {
  recipe: StrategyRecipe;
  prevItem: StrategyIndexItem | null;
  nextItem: StrategyIndexItem | null;
}) {
  const [step, setStep] = useState<StepId>("idea");
  const [fullPage, setFullPage] = useState(false);

  const showSection = (id: StepId) => fullPage || step === id;

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      {/* Breadcrumb & Prev/Next */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 font-medium hover:underline"
          style={{ color: "var(--text-secondary)" }}
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Table of Contents
        </Link>

        <div className="flex flex-wrap items-center gap-2">
          {prevItem && (
            <Link
              href={`/strategies/${prevItem.slug}`}
              className="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 transition hover:underline"
              style={{
                borderColor: "var(--border-subtle)",
                backgroundColor: "var(--bg-card)",
                color: "var(--text-secondary)",
              }}
            >
              <ArrowLeft className="h-3 w-3" /> #{prevItem.number} {prevItem.title}
            </Link>
          )}
          {nextItem && (
            <Link
              href={`/strategies/${nextItem.slug}`}
              className="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 transition hover:underline"
              style={{
                borderColor: "var(--border-subtle)",
                backgroundColor: "var(--bg-card)",
                color: "var(--text-secondary)",
              }}
            >
              #{nextItem.number} {nextItem.title} <ArrowRight className="h-3 w-3" />
            </Link>
          )}
        </div>
      </div>

      {/* Editorial Header */}
      <header className="space-y-3 border-b pb-6" style={{ borderColor: "var(--border-subtle)" }}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs font-medium" style={{ color: "var(--accent-primary)" }}>
            Recipe #{recipe.number} · {recipe.chapter} · {recipe.complexity}
          </div>
          <button
            type="button"
            onClick={() => setFullPage((v) => !v)}
            className="rounded-lg border px-3 py-1 text-xs transition"
            style={{
              borderColor: "var(--border-subtle)",
              backgroundColor: "var(--bg-card)",
              color: "var(--text-secondary)",
            }}
          >
            {fullPage ? "Switch to Step-by-Step" : "Show All on One Page"}
          </button>
        </div>

        <h1 className="font-serif-editorial text-3xl font-normal tracking-tight sm:text-4xl">
          {recipe.title}
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed sm:text-base" style={{ color: "var(--text-secondary)" }}>
          {recipe.tagline}
        </p>
      </header>

      {/* Guided Step Tabs */}
      {!fullPage && (
        <div
          className="flex gap-2 overflow-x-auto whitespace-nowrap border-b pb-3 text-xs"
          style={{ borderColor: "var(--border-subtle)" }}
        >
          {STEPS.map((s) => {
            const active = step === s.id;
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => setStep(s.id)}
                className="rounded-lg border px-3.5 py-2 font-medium transition"
                style={{
                  borderColor: active ? "var(--accent-primary)" : "var(--border-subtle)",
                  backgroundColor: active ? "var(--accent-primary)" : "var(--bg-card)",
                  color: active ? "#ffffff" : "var(--text-secondary)",
                }}
              >
                {s.label}
              </button>
            );
          })}
        </div>
      )}

      {/* STEP 1: THE IDEA */}
      {showSection("idea") && (
        <section className="space-y-6">
          {fullPage && (
            <h2 className="font-serif-editorial text-2xl font-normal">1. The Idea</h2>
          )}

          <div
            className="max-w-3xl space-y-4 text-sm leading-7 sm:text-base sm:leading-7"
            style={{ color: "var(--text-primary)" }}
          >
            {recipe.intuition.map((para, idx) => (
              <p key={idx}>{para}</p>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div
              className="rounded-xl border p-5 space-y-3"
              style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
            >
              <div className="text-xs font-semibold" style={{ color: "var(--text-primary)" }}>
                At a Glance
              </div>
              <dl className="space-y-2 text-xs">
                <div className="flex justify-between gap-3">
                  <dt style={{ color: "var(--text-muted)" }}>Markets</dt>
                  <dd className="text-right font-medium">{recipe.asset_class}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt style={{ color: "var(--text-muted)" }}>Horizon</dt>
                  <dd className="text-right font-medium">{recipe.horizon}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt style={{ color: "var(--text-muted)" }}>Turnover &amp; Capacity</dt>
                  <dd className="text-right font-medium">
                    {recipe.typical_turnover} · {recipe.capacity}
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt style={{ color: "var(--text-muted)" }}>Return Shape</dt>
                  <dd className="text-right font-medium">{recipe.skew_profile}</dd>
                </div>
              </dl>
            </div>

            <div
              className="rounded-xl border p-5 space-y-3"
              style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
            >
              <div className="text-xs font-semibold" style={{ color: "var(--accent-danger)" }}>
                When This Strategy Struggles
              </div>
              <ul className="space-y-2 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                {recipe.warnings.map((w, idx) => (
                  <li key={idx} className="flex gap-2">
                    <span style={{ color: "var(--accent-danger)" }}>•</span>
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {!fullPage && (
            <div className="flex justify-end pt-2">
              <button
                type="button"
                onClick={() => setStep("play")}
                className="rounded-lg px-4 py-2 text-xs font-medium transition"
                style={{ backgroundColor: "var(--accent-primary)", color: "#ffffff" }}
              >
                Next: Try It Live &rarr;
              </button>
            </div>
          )}
        </section>
      )}

      {/* STEP 2: TRY IT LIVE */}
      {showSection("play") && (
        <section className="space-y-4">
          {fullPage && (
            <h2 className="font-serif-editorial text-2xl font-normal pt-4">2. Try It Live</h2>
          )}
          <StrategyLab recipe={recipe} />

          {!fullPage && (
            <div className="flex justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep("idea")}
                className="rounded-lg border px-3.5 py-2 text-xs font-medium"
                style={{
                  borderColor: "var(--border-subtle)",
                  backgroundColor: "var(--bg-card)",
                  color: "var(--text-secondary)",
                }}
              >
                &larr; Back to Idea
              </button>
              <button
                type="button"
                onClick={() => setStep("code")}
                className="rounded-lg px-4 py-2 text-xs font-medium"
                style={{ backgroundColor: "var(--accent-primary)", color: "#ffffff" }}
              >
                Next: Math &amp; Python &rarr;
              </button>
            </div>
          )}
        </section>
      )}

      {/* STEP 3: MATH & PYTHON */}
      {showSection("code") && (
        <section className="space-y-6">
          {fullPage && (
            <h2 className="font-serif-editorial text-2xl font-normal pt-4">3. Math &amp; Python</h2>
          )}

          <div className="space-y-4">
            {recipe.math_blocks.map((mb, idx) => (
              <div
                key={idx}
                className="rounded-xl border p-5 space-y-2"
                style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
              >
                <div className="text-xs font-semibold" style={{ color: "var(--accent-primary)" }}>
                  {mb.label}
                </div>
                <div className="py-1">
                  <MathLatex latex={mb.latex} />
                </div>
                <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                  {mb.explanation}
                </p>
              </div>
            ))}
          </div>

          <div className="space-y-2">
            <div className="text-xs font-medium" style={{ color: "var(--text-muted)" }}>
              Reproducible Python function tested in the backtest suite:
            </div>
            <CodeViewer
              code={recipe.code}
              filename={`quant_cookbook/strategies/${recipe.slug}.py`}
            />
          </div>

          {!fullPage && (
            <div className="flex justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep("play")}
                className="rounded-lg border px-3.5 py-2 text-xs font-medium"
                style={{
                  borderColor: "var(--border-subtle)",
                  backgroundColor: "var(--bg-card)",
                  color: "var(--text-secondary)",
                }}
              >
                &larr; Back to Playground
              </button>
              <button
                type="button"
                onClick={() => setStep("more")}
                className="rounded-lg px-4 py-2 text-xs font-medium"
                style={{ backgroundColor: "var(--accent-primary)", color: "#ffffff" }}
              >
                Next: Ideas &amp; Papers &rarr;
              </button>
            </div>
          )}
        </section>
      )}

      {/* STEP 4: VARIATIONS & RESEARCH PAPERS */}
      {showSection("more") && (
        <section className="space-y-8">
          {fullPage && (
            <h2 className="font-serif-editorial text-2xl font-normal pt-4">
              4. Chef&apos;s Variations &amp; Original Papers
            </h2>
          )}

          <div className="space-y-3">
            <h3 className="font-serif-editorial text-xl font-normal">
              Chef&apos;s Variations ({recipe.variations.length} Next Experiments)
            </h3>
            <div className="space-y-3">
              {recipe.variations.map((v, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border p-5 space-y-1.5"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="text-sm font-semibold">
                    {idx + 1}. {v.title}
                  </div>
                  <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    {v.thesis}
                  </p>
                  <div className="pt-1 font-mono text-xs" style={{ color: "var(--accent-warn)" }}>
                    Recipe tweak: {v.tweak}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="font-serif-editorial text-xl font-normal">Original Research Papers</h3>
            <div className="space-y-3">
              {recipe.papers.map((p, idx) => (
                <a
                  key={idx}
                  href={p.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block rounded-xl border p-5 transition hover:-translate-y-0.5"
                  style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-sm font-semibold" style={{ color: "var(--accent-secondary)" }}>
                      {p.title}
                    </div>
                    <ExternalLink className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--text-muted)" }} />
                  </div>
                  <div className="mt-0.5 text-xs" style={{ color: "var(--text-muted)" }}>
                    {p.authors} ({p.year}) · {p.venue}
                  </div>
                  <p className="mt-2 text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    {p.takeaway}
                  </p>
                </a>
              ))}
            </div>
          </div>

          {!fullPage && (
            <div className="flex justify-between pt-2">
              <button
                type="button"
                onClick={() => setStep("code")}
                className="rounded-lg border px-3.5 py-2 text-xs font-medium"
                style={{
                  borderColor: "var(--border-subtle)",
                  backgroundColor: "var(--bg-card)",
                  color: "var(--text-secondary)",
                }}
              >
                &larr; Back to Math &amp; Python
              </button>
              {nextItem && (
                <Link
                  href={`/strategies/${nextItem.slug}`}
                  className="rounded-lg px-4 py-2 text-xs font-medium"
                  style={{ backgroundColor: "var(--accent-primary)", color: "#ffffff" }}
                >
                  Next Recipe: #{nextItem.number} {nextItem.title} &rarr;
                </Link>
              )}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
