# Narayan's Quant Cookbook

**Live Cookbook:** [https://godspeedn.github.io/narayans-quant-cookbook/](https://godspeedn.github.io/narayans-quant-cookbook/)

An interactive, live-hosted quantitative finance cookbook implementing **20 systematic trading strategies**—complete with a zero-look-ahead Python backtesting engine, real-time microstructure & derivatives simulators, transaction-cost stress sliders, **Chef's Variations** (60 extension ideas), and curated academic paper references.

## Why This Architecture?
Recruiters rarely clone repositories or execute raw `.ipynb` notebooks. **Narayan's Quant Cookbook** pairs:
1. **`quant_cookbook/` (Python Research Engine):** Vectorized zero-look-ahead backtesting (`rebalance_lag >= 1`), Deflated Sharpe Ratio, real daily market data via `yfinance`, deterministic microstructure simulators, and a `pytest` suite.
2. **`web/` (Live Interactive Web App):** Static-exported Next.js + TypeScript + KaTeX + interactive SVG chart application featuring live parameter controls, cost stress testing (`0–40 bps`), and real-time browser simulators (`Avellaneda-Stoikov`, `Order-Flow/VPIN`, `BSM Options`, `Almgren-Chriss Execution`, `Gamma Scalping`).

---

## Local Development

### 1. Python Engine & Data Export
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Verify invariants & all 20 strategies
pytest -v

# Re-compute backtests and export JSON datasets to web/src/data/generated/
python scripts/build_cookbook_data.py
```

### 2. Live Web Application
```bash
cd web
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## One-Click Live Deployment for Recruiters (Free, Zero Cold Starts)

### Option A: Vercel (Recommended)
1. Push this repository to GitHub.
2. Go to [vercel.com/new](https://vercel.com/new), import your repository, and click **Deploy**.
   (`vercel.json` at the repo root is pre-configured to build `web/` into `web/out`.)

### Option B: GitHub Pages (Free Branch Deployment — No Actions Required)
Run the included static branch deployer:
```bash
./scripts/deploy_gh_pages.sh narayans-quant-cookbook
```
It builds `web/out/` with `NEXT_PUBLIC_BASE_PATH="/narayans-quant-cookbook"`, adds `.nojekyll`, and pushes directly to the `gh-pages` branch.
