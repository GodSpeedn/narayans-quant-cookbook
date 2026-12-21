import { MathLatex } from "@/components/MathLatex";

export default function MethodologyPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <header className="space-y-3 border-b pb-6" style={{ borderColor: "var(--border-subtle)" }}>
        <div className="text-xs font-medium uppercase tracking-widest" style={{ color: "var(--accent-primary)" }}>
          Backtest Hygiene
        </div>
        <h1 className="font-serif-editorial text-3xl font-normal tracking-tight sm:text-4xl">
          How These Backtests Avoid Illusion
        </h1>
        <p className="text-sm leading-relaxed sm:text-base" style={{ color: "var(--text-secondary)" }}>
          It is surprisingly easy to create a fake high-Sharpe backtest by accidentally peeking at
          tomorrow&apos;s price or ignoring trading fees. Every recipe in Narayan&apos;s Quant
          Cookbook runs through one shared Python engine guarded by automated{" "}
          <code className="font-mono">pytest</code> checks.
        </p>
      </header>

      <div className="space-y-5">
        <section
          className="rounded-xl border p-6 space-y-3"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <h2 className="font-serif-editorial text-xl font-semibold">
            1. Strict One-Bar Signal Delay (Zero Look-Ahead)
          </h2>
          <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            Signals computed using market prices up to today&apos;s close are always shifted forward
            by at least <code>rebalance_lag = 1</code> bar before earning tomorrow&apos;s return.
            Passing a smaller lag throws an error, and our automated test suite actively scrambles
            future prices to verify historical weights do not change by a single decimal.
          </p>
          <div
            className="rounded-lg border p-3"
            style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-elevated)" }}
          >
            <MathLatex
              latex={String.raw`r^{\text{gross}}_{t} = \sum_{i=1}^{N} w_{i, t-1}\left(\frac{P_{i,t}}{P_{i,t-1}} - 1\right)`}
            />
          </div>
        </section>

        <section
          className="rounded-xl border p-6 space-y-3"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <h2 className="font-serif-editorial text-xl font-semibold">
            2. Realistic Trading Costs &amp; Short Borrow Fees
          </h2>
          <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            Every backtest lets you stress-test results from <strong>0 bps to 40 bps</strong> per
            dollar traded, alongside a 50 bps annual borrow fee on short positions. High-turnover
            ideas like Intraday Reversal show honestly how quickly trading costs eat thin paper
            edges.
          </p>
          <div
            className="rounded-lg border p-3"
            style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-elevated)" }}
          >
            <MathLatex
              latex={String.raw`r^{\text{net}}_t = r^{\text{gross}}_t - c_{\text{bps}}\cdot \|\mathbf{w}_t - \mathbf{w}_{t-1}\|_1 - c_{\text{borrow}}\cdot \sum_i \max(0, -w_{i,t})`}
            />
          </div>
        </section>

        <section
          className="rounded-xl border p-6 space-y-3"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <h2 className="font-serif-editorial text-xl font-semibold">
            3. Deflated Sharpe &amp; Purged Walk-Forward Validation
          </h2>
          <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            Alongside Sharpe, CAGR, and Max Drawdown, the engine computes Bailey &amp; López de
            Prado&apos;s <strong>Deflated Sharpe Ratio</strong> to adjust for non-normal tails and
            multiple parameter trials. In Machine Learning Alpha (#19), a strict 7-day purge gap
            separates training windows from out-of-sample evaluation.
          </p>
        </section>

        <section
          className="rounded-xl border p-6 space-y-3"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-card)" }}
        >
          <h2 className="font-serif-editorial text-xl font-semibold">
            4. Honest Data Sources
          </h2>
          <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
            Equity, ETF, FX, and volatility strategies run on real daily market data via{" "}
            <code>yfinance</code>. Microstructure and derivatives labs (#06 Market Making, #11
            Options Workbench, #12 Order Flow, #20 Execution) run on calibrated stochastic and
            analytical BSM / Almgren-Chriss simulators, labeled openly rather than pretending to use
            proprietary exchange tick feeds.
          </p>
        </section>
      </div>
    </div>
  );
}
