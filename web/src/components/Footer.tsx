import Link from "next/link";

export function Footer() {
  return (
    <footer
      className="mt-20 border-t py-10 text-xs"
      style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}
    >
      <div className="mx-auto flex max-w-5xl flex-col items-start justify-between gap-6 px-4 sm:flex-row sm:items-center sm:px-6">
        <div className="space-y-1">
          <div className="font-serif-editorial text-sm font-semibold" style={{ color: "var(--text-primary)" }}>
            Narayan&apos;s Quant Cookbook
          </div>
          <p className="max-w-lg leading-relaxed" style={{ color: "var(--text-muted)" }}>
            An educational field guide to 20 quantitative strategies built with reproducible Python
            backtests, honest transaction costs, and original academic citations. Not financial
            advice.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-4 font-medium">
          <Link href="/" className="hover:underline">
            Table of Contents
          </Link>
          <Link href="/matrix" className="hover:underline">
            Compare 20
          </Link>
          <Link href="/research" className="hover:underline">
            Papers
          </Link>
          <Link href="/methodology" className="hover:underline">
            How Backtests Work
          </Link>
          <a
            href="https://github.com/GodSpeedn/narayans-quant-cookbook"
            target="_blank"
            rel="noopener noreferrer"
            className="hover:underline"
          >
            GitHub Source &nearr;
          </a>
        </div>
      </div>
    </footer>
  );
}
