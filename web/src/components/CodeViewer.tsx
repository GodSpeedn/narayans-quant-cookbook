"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

export function CodeViewer({ code, filename }: { code: string; filename: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard fallback unavailable
    }
  };

  return (
    <div
      className="overflow-hidden rounded-xl border"
      style={{
        borderColor: "var(--border-subtle)",
        backgroundColor: "var(--code-bg)",
      }}
    >
      <div
        className="flex items-center justify-between border-b px-4 py-2.5 text-xs"
        style={{
          borderColor: "var(--border-subtle)",
          backgroundColor: "var(--code-header)",
          color: "var(--text-secondary)",
        }}
      >
        <span className="font-mono">{filename}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 font-mono text-xs transition"
          style={{
            borderColor: "var(--border-subtle)",
            backgroundColor: "var(--bg-card)",
            color: "var(--text-primary)",
          }}
        >
          {copied ? (
            <>
              <Check className="h-3 w-3" style={{ color: "var(--accent-primary)" }} /> Copied
            </>
          ) : (
            <>
              <Copy className="h-3 w-3" /> Copy Python
            </>
          )}
        </button>
      </div>
      <pre
        className="max-h-[420px] overflow-auto p-4 font-mono text-xs leading-relaxed"
        style={{ color: "var(--code-fg)" }}
      >
        <code>{code}</code>
      </pre>
    </div>
  );
}
