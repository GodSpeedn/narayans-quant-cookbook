"use client";

import katex from "katex";
import { useMemo } from "react";

export function MathLatex({ latex, display = true }: { latex: string; display?: boolean }) {
  const html = useMemo(() => {
    try {
      return katex.renderToString(latex, {
        displayMode: display,
        throwOnError: false,
        strict: false,
      });
    } catch {
      return latex;
    }
  }, [latex, display]);

  return (
    <div
      className="overflow-x-auto text-sm sm:text-base"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
