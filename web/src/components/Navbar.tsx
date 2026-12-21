"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";

const NAV_LINKS = [
  { href: "/", label: "Recipes" },
  { href: "/matrix", label: "Compare 20" },
  { href: "/research", label: "Papers" },
  { href: "/methodology", label: "How Backtests Work" },
];

export function Navbar() {
  const pathname = usePathname();
  const [dark, setDark] = useState(false);

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("nqb-theme") : null;
    if (saved === "dark") {
      document.documentElement.classList.add("dark");
      setDark(true);
    }
  }, []);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    if (next) {
      document.documentElement.classList.add("dark");
      localStorage.setItem("nqb-theme", "dark");
    } else {
      document.documentElement.classList.remove("dark");
      localStorage.setItem("nqb-theme", "light");
    }
  };

  return (
    <header
      className="sticky top-0 z-40 border-b backdrop-blur-md"
      style={{
        borderColor: "var(--border-subtle)",
        backgroundColor: dark ? "rgba(21, 22, 24, 0.92)" : "rgba(250, 248, 243, 0.92)",
      }}
    >
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
        <Link href="/" className="group">
          <div
            className="font-serif-editorial text-lg font-semibold tracking-tight sm:text-xl"
            style={{ color: "var(--text-primary)" }}
          >
            Narayan&apos;s Quant Cookbook
          </div>
          <div className="text-xs" style={{ color: "var(--text-muted)" }}>
            20 systematic trading ideas explained from first principles
          </div>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-2">
          {NAV_LINKS.map((item) => {
            const active =
              item.href === "/"
                ? pathname === "/" || pathname?.startsWith("/strategies")
                : pathname?.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className="rounded-lg px-2.5 py-1.5 text-xs font-medium transition sm:px-3 sm:text-sm"
                style={{
                  color: active ? "var(--accent-primary)" : "var(--text-secondary)",
                  backgroundColor: active ? "var(--bg-elevated)" : "transparent",
                }}
              >
                {item.label}
              </Link>
            );
          })}

          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle reading theme"
            title={dark ? "Switch to paper light mode" : "Switch to evening mode"}
            className="ml-1 rounded-lg border p-2 transition"
            style={{
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
              backgroundColor: "var(--bg-card)",
            }}
          >
            {dark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          </button>
        </nav>
      </div>
    </header>
  );
}
