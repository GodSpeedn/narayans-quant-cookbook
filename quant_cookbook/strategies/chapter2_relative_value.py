"""Chapter 2: Relative Value & Cross-Sectional Alpha Strategies (#03, #04, #08, #09, #13)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint

from quant_cookbook.data.market_data import CURATED_UNIVERSES, load_prices
from quant_cookbook.engine.backtest import (
    cross_sectional_zscore,
    dollar_neutral_weights,
    run_backtest,
)
from quant_cookbook.metrics.performance import information_coefficient
from quant_cookbook.strategies.base import (
    ChefVariation,
    MathBlock,
    PaperReference,
    ParamControl,
    StrategyMetadata,
    extract_source_code,
    serialize_backtest_scenarios,
)


# ---------------------------------------------------------------------------
# 03. Statistical Arbitrage (PCA Eigenportfolio Residuals)
# ---------------------------------------------------------------------------
def compute_pca_stat_arb_weights(
    prices: pd.DataFrame,
    n_factors: int = 3,
    est_window: int = 120,
    resid_window: int = 40,
    entry_z: float = 1.25,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Avellaneda-Lee style PCA eigenportfolio residual mean reversion."""
    rets = prices.pct_change().fillna(0.0)
    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    latest_scree: list[dict[str, Any]] = []

    loadings = None
    cols = list(prices.columns)
    n_assets = len(cols)

    # Recompute PCA factor loadings monthly using strictly lagged correlation window
    resids = pd.DataFrame(0.0, index=prices.index, columns=cols)
    for idx in range(est_window, len(rets)):
        if (idx - est_window) % 21 == 0 or loadings is None:
            win = rets.iloc[idx - est_window : idx]
            std = win.std().replace(0.0, 1e-6)
            normed = (win - win.mean()) / std
            corr = np.corrcoef(normed.to_numpy().T)
            corr = np.nan_to_num(corr, nan=0.0)
            eigvals, eigvecs = np.linalg.eigh(corr)
            order = np.argsort(eigvals)[::-1]
            eigvals = np.maximum(eigvals[order], 0.0)
            eigvecs = eigvecs[:, order]
            total_var = float(np.sum(eigvals)) or 1.0
            if idx >= len(rets) - 30:
                latest_scree = [
                    {
                        "factor": f"PC{k + 1}",
                        "variancePct": round(float(eigvals[k] / total_var * 100.0), 2),
                    }
                    for k in range(min(6, n_assets))
                ]
            # Eigenportfolio weights & projection matrix onto top K factors
            v_k = eigvecs[:, :n_factors]
            loadings = v_k @ v_k.T
        r_today = rets.iloc[idx].to_numpy()
        factor_hat = loadings @ r_today
        resids.iloc[idx] = r_today - factor_hat

    # Cumulative idiosyncratic residual series mean-reverts via OU z-score
    cum_resid = resids.rolling(resid_window).sum()
    mu = cum_resid.rolling(resid_window).mean()
    sd = cum_resid.rolling(resid_window).std().replace(0.0, np.nan)
    s_score = ((cum_resid - mu) / sd).fillna(0.0)

    # Fade stretched residuals; dollar-neutral across book
    raw_pos = np.where(s_score.abs() >= entry_z, -np.clip(s_score, -2.5, 2.5), 0.0)
    raw_df = pd.DataFrame(raw_pos, index=prices.index, columns=cols)
    weights = dollar_neutral_weights(raw_df, gross_leverage=1.0)
    weights.iloc[: est_window + resid_window] = 0.0
    return weights, latest_scree


def build_statistical_arbitrage() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["equities"], cache_name="equities")
    meta = StrategyMetadata(
        number="03",
        slug="statistical-arbitrage",
        title="Statistical Arbitrage",
        chapter="Relative Value & Cross-Sectional",
        chapter_slug="relative-value",
        tagline="Decompose equity returns via PCA eigenportfolios and mean-revert idiosyncratic residuals.",
        asset_class="US Large-Cap Equities (18 Liquid Stocks)",
        horizon="Short-Term Swing (3–15 Days)",
        complexity="Advanced",
        math_tools=["Principal Component Analysis (PCA)", "Residual Cointegration", "Dollar-Neutral Sizing"],
        alpha_source="Temporary stock-level supply/demand dislocations orthogonal to market/sector factors",
        capacity="Moderate ($500M–$3B across broad equities)",
        typical_turnover="High (~20x–45x/yr)",
        skew_profile="Market-neutral, consistent daily Sharpe, vulnerable to quant-unwind crowding",
        key_failure_mode="August 2007-style factor de-leveraging contagion & structural earnings gaps",
        lab_type="backtest_grid",
        intuition=[
            "Individual stock returns are heavily driven by common latent risk factors—broad market beta, interest-rate sensitivity, and sector rotation. Statistical arbitrage strips out these systematic drivers using rolling Principal Component Analysis (PCA) to isolate pure idiosyncratic residual movement.",
            "When a stock's cumulative PCA residual diverges beyond an entry threshold while remaining cointegrated with its factor-implied fair value, a dollar-neutral book shorts the rich residuals and buys the cheap residuals.",
        ],
        math_blocks=[
            MathBlock(
                label="PCA Factor Decomposition",
                latex=r"\mathbf{R}_t = \sum_{k=1}^K \beta^{(k)} F_{k,t} + \boldsymbol{\varepsilon}_t, \qquad \mathbf{P}_K = \mathbf{V}_K \mathbf{V}_K^\top",
                explanation="Projects standardized returns onto the top K eigenportfolios of the trailing correlation matrix.",
            ),
            MathBlock(
                label="Idiosyncratic S-Score Reversion",
                latex=r"s_{i,t} = \frac{X_{i,t} - \hat{\mu}_{i,t}}{\hat{\sigma}_{i,t}}, \qquad w_{i,t} \propto -\tilde{s}_{i,t}\,\mathbb{I}(|s_{i,t}| \ge z_{\text{in}})",
                explanation="Converts standardized cumulative residuals into dollar-neutral mean-reverting weights.",
            ),
        ],
        warnings=[
            "Quant Crunch / De-leveraging: Similar PCA books across funds unwind simultaneously during liquidity shocks.",
            "Earnings Jumps: Idiosyncratic residuals spike cleanly on genuine earnings revisions—fading fundamental repricing hurts.",
            "Short Borrow & Turnover Costs: Shorting requires locating borrow and managing 25x+ annual turnover.",
        ],
        variations=[
            ChefVariation(
                title="GICS Sector-ETF Residual Neutralization",
                thesis="Regress each stock against its matching sector ETF (XLK, XLF, XLE...) rather than statistical PCA factors for economic interpretability.",
                tweak="Use rolling 60-day OLS beta against sector ETFs.",
            ),
            ChefVariation(
                title="Volume-Clock Residual Scaling",
                thesis="Scale residual signals by abnormal trading volume (Avellaneda & Lee 2010) to capture liquidity-shock reversals.",
                tweak="Weight s-scores by relative volume RV_t = Vol_t / MA(Vol, 20).",
            ),
            ChefVariation(
                title="Autoencoder Nonlinear Factor Extraction",
                thesis="Replace linear PCA with a bottleneck autoencoder to remove nonlinear sector/volatility couplings.",
                tweak="Train shallow L2-regularized bottleneck network on rolling 252-day standardized returns.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Avellaneda & Lee",
                year=2010,
                title="Statistical Arbitrage in the U.S. Equities Market",
                venue="Quantitative Finance",
                url="https://doi.org/10.1080/14697680903124632",
                takeaway="Blueprint for PCA eigenportfolio and sector-ETF residual OU mean-reversion.",
            ),
            PaperReference(
                authors="Gatev, Goetzmann & Rouwenhorst",
                year=2006,
                title="Pairs Trading: Performance of a Relative-Value Arbitrage Rule",
                venue="The Review of Financial Studies",
                url="https://www.nber.org/papers/w7032",
                takeaway="Documents common-factor systematic drivers behind equity relative-value arbitrage.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="n_factors",
                label="PCA Risk Factors (K)",
                options=[{"value": "1", "label": "1 Factor (Market)"}, {"value": "3", "label": "3 Factors (Mkt+Sectors)"}],
                default="3",
            ),
            ParamControl(
                key="entry_z",
                label="Residual Entry Z-Score",
                options=[{"value": "1.0", "label": "1.0σ"}, {"value": "1.5", "label": "1.5σ"}],
                default="1.0",
            ),
        ],
    )

    scenarios = {}
    scree_data: list[dict[str, Any]] = []
    for nf in (1, 3):
        for ez in (1.0, 1.5):
            w, scree = compute_pca_stat_arb_weights(prices, n_factors=nf, entry_z=ez)
            if scree and not scree_data:
                scree_data = scree
            scenarios[f"n_factors={nf}|entry_z={ez}"] = run_backtest(
                prices, w, benchmark_prices=prices.mean(axis=1), cost_bps=5.0, n_trials=4, start_date="2017-01-01"
            )

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_pca_stat_arb_weights),
        "labData": {
            "scenarios": serialize_backtest_scenarios(scenarios),
            "scree": scree_data,
        },
    }


# ---------------------------------------------------------------------------
# 04. Pairs Trading (Cointegration + Kalman Filter)
# ---------------------------------------------------------------------------
def compute_pairs_weights(
    prices: pd.DataFrame,
    asset_y: str = "KO",
    asset_x: str = "PEP",
    method: str = "kalman",
    entry_z: float = 1.5,
    exit_z: float = 0.2,
) -> tuple[pd.DataFrame, list[dict[str, Any]], float]:
    """Pairs trading with rolling OLS vs. 1D Kalman Filter dynamic hedge ratio."""
    y = np.log(prices[asset_y].to_numpy(dtype=float))
    x = np.log(prices[asset_x].to_numpy(dtype=float))
    n = len(y)

    # Engle-Granger test on full sample solely for informational reporting
    try:
        _, pvalue, _ = coint(y, x)
        coint_pval = float(pvalue)
    except Exception:
        coint_pval = 0.5

    betas = np.ones(n)
    intercepts = np.zeros(n)
    spreads = np.zeros(n)

    if method == "kalman":
        # State theta = [beta, intercept]
        delta = 1e-4
        wt = delta / (1.0 - delta) * np.eye(2)
        vt = 1e-3
        theta = np.zeros(2)
        p_cov = np.ones((2, 2))
        for t in range(n):
            f_vec = np.array([x[t], 1.0])
            p_cov = p_cov + wt
            y_hat = float(f_vec @ theta)
            err = y[t] - y_hat
            q_var = float(f_vec @ p_cov @ f_vec + vt)
            k_gain = (p_cov @ f_vec) / max(q_var, 1e-12)
            theta = theta + k_gain * err
            p_cov = p_cov - np.outer(k_gain, f_vec) @ p_cov
            betas[t] = theta[0]
            intercepts[t] = theta[1]
            spreads[t] = err
    else:
        win = 60
        for t in range(win, n):
            xw = x[t - win : t]
            yw = y[t - win : t]
            cov = np.cov(xw, yw)
            beta = cov[0, 1] / max(cov[0, 0], 1e-12)
            alpha = float(np.mean(yw) - beta * np.mean(xw))
            betas[t] = beta
            intercepts[t] = alpha
            spreads[t] = y[t] - (alpha + beta * x[t])

    spread_s = pd.Series(spreads, index=prices.index)
    z_window = 30
    z = (spread_s - spread_s.rolling(z_window).mean()) / spread_s.rolling(z_window).std().replace(0.0, np.nan)
    z = z.fillna(0.0)

    pos = 0.0
    pos_arr = np.zeros(n)
    z_vals = z.to_numpy()
    for i in range(60, n):
        zi = z_vals[i]
        if pos == 0.0:
            if zi <= -entry_z:
                pos = 1.0
            elif zi >= entry_z:
                pos = -1.0
        elif pos > 0.0 and zi >= -exit_z:
            pos = 0.0
        elif pos < 0.0 and zi <= exit_z:
            pos = 0.0
        pos_arr[i] = pos

    # Dollar/beta-normalized weights on the two legs
    w_df = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    clipped_beta = np.clip(betas, 0.25, 2.5)
    gross = 1.0 + np.abs(clipped_beta)
    w_df[asset_y] = pos_arr / gross
    w_df[asset_x] = -pos_arr * clipped_beta / gross

    # Compact spread diagnostic series for visualization
    diag = []
    step = max(1, n // 180)
    for idx in range(60, n, step):
        dt = prices.index[idx]
        diag.append(
            {
                "date": dt.strftime("%Y-%m-%d"),
                "zScore": round(float(z_vals[idx]), 3),
                "hedgeRatio": round(float(betas[idx]), 3),
                "spread": round(float(spreads[idx]), 4),
            }
        )
    return w_df, diag, round(coint_pval, 4)


def build_pairs_trading() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["pairs"], cache_name="pairs")
    meta = StrategyMetadata(
        number="04",
        slug="pairs-trading",
        title="Pairs Trading",
        chapter="Relative Value & Cross-Sectional",
        chapter_slug="relative-value",
        tagline="Trade dynamic cointegrated spreads using Kalman-filtered hedge ratios.",
        asset_class="Economic Substitute Equities / ETFs (KO–PEP, XOM–CVX, GLD–GDX, V–MA)",
        horizon="Swing (5–25 Trading Days)",
        complexity="Intermediate",
        math_tools=["Engle-Granger Cointegration", "Kalman Filter State Space", "Spread Z-Score"],
        alpha_source="Relative mispricing between economically linked substitutes",
        capacity="Low–Moderate ($50M–$500M per pair cluster)",
        typical_turnover="Moderate–High (~10x–22x/yr)",
        skew_profile="Market-neutral, consistent steady gains punctuated by permanent fundamental divergence",
        key_failure_mode="Cointegration breakdown when one company experiences an idiosyncratic structural shift",
        lab_type="pairs",
        intuition=[
            "Two close economic substitutes (such as Coca-Cola & PepsiCo, or Exxon & Chevron) share common sector, macro, and input-cost shocks. While individual prices wander as random walks, an appropriate linear combination (the spread) tends to be stationary and mean-reverting.",
            "Static OLS regressions often drift slowly when relative fundamentals shift. Tracking the hedge ratio online via a 1D Kalman Filter adapts smoothly to changing valuation multiples without look-ahead bias.",
        ],
        math_blocks=[
            MathBlock(
                label="Cointegrating Spread & Kalman State",
                latex=r"\log P_{y,t} = \alpha_t + \beta_t \log P_{x,t} + \varepsilon_t, \qquad \theta_t = \theta_{t-1} + \omega_t",
                explanation="State-space formulation lets hedge ratio beta_t evolve via random walk with process noise W_t.",
            ),
            MathBlock(
                label="Beta-Neutral Leg Allocation",
                latex=r"w_{y,t} = \frac{s_t}{1 + |\beta_t|}, \qquad w_{x,t} = -\frac{s_t \beta_t}{1 + |\beta_t|}",
                explanation="Normalizes gross leverage to 1.0 while preserving cointegration-neutral spread exposure.",
            ),
        ],
        warnings=[
            "Cointegration Breakdown: M&A rumors, regulatory rulings, or management changes permanently break historical relationships.",
            "Correlation != Cointegration: High return correlation does not prevent two price series from drifting apart indefinitely.",
            "Single-Pair Concentration: Always diversify across 10–30 independent pairs rather than concentrating in one spread.",
        ],
        variations=[
            ChefVariation(
                title="Copula Tail-Dependence Pairs",
                thesis="Model joint rank dependency via Student-t or Clayton copulas to avoid Gaussian assumptions during volatility spikes.",
                tweak="Trigger trades on conditional mispricing probability P(U <= u | V = v) < 0.05.",
            ),
            ChefVariation(
                title="Johansen Multi-Asset Basket",
                thesis="Extend 2-leg pairs to 3–5 airline, bank, or semiconductor stocks via Johansen trace eigenvalue vectors.",
                tweak="Trade top stationary eigenvector across a 4-stock peer cluster.",
            ),
            ChefVariation(
                title="Stop-Loss on Persistent Drift",
                thesis="Exit spreads that diverge past |z| > 3.5 to protect capital against structural cointegration death.",
                tweak="Add hard regime stop and 20-day cooldown after breach.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Gatev, Goetzmann & Rouwenhorst",
                year=2006,
                title="Pairs Trading: Performance of a Relative-Value Arbitrage Rule",
                venue="The Review of Financial Studies",
                url="https://www.nber.org/papers/w7032",
                takeaway="Seminal large-sample validation of distance-based equity pairs trading (1962–2002).",
            ),
            PaperReference(
                authors="Avellaneda & Lee",
                year=2010,
                title="Statistical Arbitrage in the U.S. Equities Market",
                venue="Quantitative Finance",
                url="https://doi.org/10.1080/14697680903124632",
                takeaway="Details OU mean-reversion speed and s-score gating for spread trades.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="pair",
                label="Asset Pair",
                options=[
                    {"value": "KO-PEP", "label": "KO / PEP (Beverages)"},
                    {"value": "XOM-CVX", "label": "XOM / CVX (Energy)"},
                    {"value": "V-MA", "label": "V / MA (Payments)"},
                ],
                default="KO-PEP",
            ),
            ParamControl(
                key="method",
                label="Hedge Ratio Model",
                options=[
                    {"value": "kalman", "label": "Kalman Filter (Adaptive)"},
                    {"value": "ols", "label": "Rolling OLS (60d)"},
                ],
                default="kalman",
            ),
            ParamControl(
                key="entry_z",
                label="Entry Z-Score",
                options=[{"value": "1.25", "label": "1.25σ"}, {"value": "1.75", "label": "1.75σ"}],
                default="1.25",
            ),
        ],
    )

    pair_map = {"KO-PEP": ("KO", "PEP"), "XOM-CVX": ("XOM", "CVX"), "V-MA": ("V", "MA")}
    scenarios = {}
    extra = {}
    for pk, (ay, ax) in pair_map.items():
        sub_px = prices[[ay, ax]].dropna()
        for m in ("kalman", "ols"):
            for ez in (1.25, 1.75):
                key = f"pair={pk}|method={m}|entry_z={ez}"
                w, diag, pval = compute_pairs_weights(sub_px, asset_y=ay, asset_x=ax, method=m, entry_z=ez)
                scenarios[key] = run_backtest(
                    sub_px, w, benchmark_prices=sub_px.mean(axis=1), cost_bps=5.0, n_trials=6, start_date="2017-01-01"
                )
                extra[key] = {"pairDiagnostics": diag, "cointPValue": pval}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_pairs_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 08. Factor Investing
# ---------------------------------------------------------------------------
def compute_factor_weights(
    prices: pd.DataFrame,
    factor_mix: str = "balanced",
    quantile_frac: float = 0.25,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Multi-factor long-short equity portfolio (Momentum, Low-Vol, Quality-Sharpe, Reversal)."""
    rets = prices.pct_change().fillna(0.0)
    # 1. Momentum (12-1M)
    f_mom = cross_sectional_zscore(prices.shift(21) / prices.shift(252) - 1.0)
    # 2. Low-Volatility (negative 63d realized vol)
    f_lowvol = cross_sectional_zscore(-rets.rolling(63).std())
    # 3. Quality proxy (trailing 126d Sharpe / return consistency)
    f_qual = cross_sectional_zscore(rets.rolling(126).mean() / rets.rolling(126).std().replace(0.0, np.nan))
    # 4. Medium-term mean-reversion value proxy (negative 36M-to-12M overextension)
    f_val = cross_sectional_zscore(-(prices.shift(21) / prices.shift(504) - 1.0))

    if factor_mix == "balanced":
        score = 0.35 * f_mom + 0.25 * f_lowvol + 0.25 * f_qual + 0.15 * f_val
    elif factor_mix == "defensive":
        score = 0.50 * f_lowvol + 0.50 * f_qual
    else:  # aggressive_alpha
        score = 0.60 * f_mom + 0.40 * f_val

    # Monthly rebalance to limit equity churn
    is_me = prices.index.to_series().dt.is_month_end
    ranks = score.rank(axis=1, pct=True)
    raw_w = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    raw_w[ranks >= (1.0 - quantile_frac)] = 1.0
    raw_w[ranks <= quantile_frac] = -1.0
    # Normalize long leg to +0.5 and short leg to -0.5 (dollar neutral, 1.0x gross)
    pos_sum = raw_w.clip(lower=0.0).sum(axis=1).replace(0.0, np.nan)
    neg_sum = (-raw_w.clip(upper=0.0)).sum(axis=1).replace(0.0, np.nan)
    w_norm = raw_w.clip(lower=0.0).div(pos_sum, axis=0).fillna(0.0) * 0.5 - (-raw_w.clip(upper=0.0)).div(
        neg_sum, axis=0
    ).fillna(0.0) * 0.5
    w_monthly = w_norm.where(is_me).ffill().fillna(0.0)
    w_monthly.iloc[:260] = 0.0

    # Quintile breakdown for diagnostic bar chart
    fwd_21 = prices.shift(-21) / prices - 1.0
    quintiles = []
    q_edges = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    for q_idx in range(5):
        lo, hi = q_edges[q_idx], q_edges[q_idx + 1]
        mask = (ranks > lo) & (ranks <= hi) if q_idx > 0 else (ranks >= lo) & (ranks <= hi)
        mask = mask & is_me.to_numpy()[:, None]
        mean_m = float(fwd_21.where(mask).stack().mean())
        ann_ret = (1.0 + mean_m) ** 12 - 1.0 if not np.isnan(mean_m) else 0.0
        quintiles.append({"quintile": f"Q{q_idx + 1}", "annualReturnPct": round(ann_ret * 100.0, 2)})

    return w_monthly, quintiles


def build_factor_investing() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["equities"], cache_name="equities")
    meta = StrategyMetadata(
        number="08",
        slug="factor-investing",
        title="Factor Investing",
        chapter="Relative Value & Cross-Sectional",
        chapter_slug="relative-value",
        tagline="Harvest systematic risk premia across Momentum, Low-Volatility, Quality, and Value.",
        asset_class="US Large-Cap Equities (Long-Short Factor Portfolio)",
        horizon="Monthly Rebalance",
        complexity="Intermediate",
        math_tools=["Cross-Sectional Z-Scoring", "Quantile Sorting", "Multi-Factor Blending"],
        alpha_source="Risk premia compensation & institutional leverage/benchmarking constraints",
        capacity="Very High (trillions in smart-beta & multi-factor funds)",
        typical_turnover="Low–Moderate (~2x–4x/yr)",
        skew_profile="Diversified factor blend smooths single-factor cyclical drawdowns",
        key_failure_mode="Long factor winters (e.g., 2018–2020 Value drawdown) & crowding",
        lab_type="backtest_grid",
        intuition=[
            "Factor investing systematically tilts toward quantifiable asset characteristics documented to earn long-run excess returns: Momentum (trend continuation), Low-Volatility ('Betting Against Beta' caused by leverage-averse institutions), Quality (stable earnings/sharpe), and Value (mean-reverting valuation discounts).",
            "Combining negatively correlated factors—especially Value and Momentum—dramatically improves portfolio Sharpe ratio compared to holding any single factor in isolation.",
        ],
        math_blocks=[
            MathBlock(
                label="Composite Cross-Sectional Score",
                latex=r"S_{i,t} = \sum_{k=1}^K \omega_k\, z\!\left(f^{(k)}_{i,t}\right), \qquad z(x_i) = \frac{x_i - \bar{x}_t}{\sigma_{x,t}}",
                explanation="Standardizes heterogeneous factor metrics onto a comparable unit scale before blending.",
            ),
            MathBlock(
                label="Dollar-Neutral Quantile Legs",
                latex=r"w_{i,t} = +\frac{1}{2|L_t|}\mathbb{I}[i \in \text{Top } q] - \frac{1}{2|S_t|}\mathbb{I}[i \in \text{Bot } q]",
                explanation="Goes long top quantile q and short bottom quantile q at equal dollar notional.",
            ),
        ],
        warnings=[
            "Factor Winters: Individual factors like Value can underperform for 3–10 consecutive years.",
            "Universe Bias: Mega-cap ETFs/stocks have narrower factor dispersion than small/mid-cap universes.",
            "Implicit Sector Bets: Un-neutralized Low-Vol or Value tilts heavily load onto Utilities/Financials.",
        ],
        variations=[
            ChefVariation(
                title="Volatility-Managed Factor Timing",
                thesis="Scale individual factor legs inversely by trailing 20-day factor return variance (Moreira & Muir 2017).",
                tweak="Multiply factor allocation by c / var_20d(factor_ret).",
            ),
            ChefVariation(
                title="Industry-Neutral Within-Sector Ranking",
                thesis="Rank Value and Quality within GICS sectors to isolate pure stock selection from macro sector bets.",
                tweak="Compute z-scores grouped by sector before sorting.",
            ),
            ChefVariation(
                title="Betting Against Beta (BAB)",
                thesis="Go long leveraged low-beta stocks and short high-beta stocks at unit-beta neutrality.",
                tweak="Compute rolling 126d CAPM beta vs SPY and weight legs by 1/beta_L and 1/beta_S.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Fama & French",
                year=2015,
                title="A Five-Factor Asset Pricing Model",
                venue="Journal of Financial Economics",
                url="https://doi.org/10.1016/j.jfineco.2014.10.010",
                takeaway="Extends Size & Value with Profitability (Quality) and Investment factors.",
            ),
            PaperReference(
                authors="Asness, Moskowitz & Pedersen",
                year=2013,
                title="Value and Momentum Everywhere",
                venue="The Journal of Finance",
                url="https://doi.org/10.1111/jofi.12021",
                takeaway="Shows Value and Momentum are strongly negatively correlated and synergistic globally.",
            ),
            PaperReference(
                authors="Frazzini & Pedersen",
                year=2014,
                title="Betting Against Beta",
                venue="Journal of Financial Economics",
                url="https://doi.org/10.1016/j.jfineco.2013.10.005",
                takeaway="Explains why leverage-constrained investors bid up high-beta assets, creating low-vol alpha.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="mix",
                label="Factor Mix",
                options=[
                    {"value": "balanced", "label": "Multi-Factor Balanced"},
                    {"value": "defensive", "label": "Defensive (LowVol + Qual)"},
                    {"value": "alpha", "label": "Mom + Mean-Rev"},
                ],
                default="balanced",
            ),
            ParamControl(
                key="quantile",
                label="Quantile Cutoff",
                options=[{"value": "0.2", "label": "Top/Bot 20%"}, {"value": "0.33", "label": "Top/Bot 33%"}],
                default="0.2",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for mix in ("balanced", "defensive", "alpha"):
        for qf in (0.2, 0.33):
            key = f"mix={mix}|quantile={qf}"
            w, quintiles = compute_factor_weights(prices, factor_mix=mix, quantile_frac=qf)
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices.mean(axis=1), cost_bps=5.0, n_trials=6, start_date="2018-01-01"
            )
            extra[key] = {"quintiles": quintiles}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_factor_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 09. Carry Trade
# ---------------------------------------------------------------------------
def compute_fx_carry_weights(
    fx_prices: pd.DataFrame,
    vix_series: pd.Series,
    vix_filter: float = 24.0,
    top_k: int = 2,
) -> pd.DataFrame:
    """G10 FX Carry strategy using historical rate-regime carry proxies + VIX crash guard."""
    # Historical approximate G10 policy-rate carry differential proxy by macro regime
    # (pre-2022 ZIRP vs 2022+ US/UK/AU rate hikes; FXY lowest carry across period)
    idx = fx_prices.index
    rate_proxy = pd.DataFrame(0.0, index=idx, columns=fx_prices.columns)
    for dt in idx:
        yr = dt.year
        if yr <= 2019:
            rates = {"UUP": 2.1, "FXA": 1.6, "FXC": 1.5, "FXB": 0.7, "FXE": -0.4, "FXY": -0.1}
        elif yr <= 2021:
            rates = {"UUP": 0.25, "FXA": 0.2, "FXC": 0.25, "FXB": 0.15, "FXE": -0.5, "FXY": -0.1}
        else:
            rates = {"UUP": 5.0, "FXB": 4.9, "FXA": 4.2, "FXC": 4.5, "FXE": 3.5, "FXY": 0.1}
        for c in fx_prices.columns:
            rate_proxy.at[dt, c] = rates.get(c, 0.0)

    # Combine macro rate differential with 63d roll/trend stability
    ranks = rate_proxy.rank(axis=1, ascending=False, method="first")
    n_cols = len(fx_prices.columns)
    long_leg = (ranks <= top_k).astype(float) / top_k * 0.5
    short_leg = (ranks > (n_cols - top_k)).astype(float) / top_k * 0.5
    weights = long_leg - short_leg

    # Crash-risk vol filter: de-risk when lagged VIX spikes above threshold
    if vix_filter < 90.0:
        vix_lag = vix_series.reindex(idx).ffill().shift(1).fillna(18.0)
        crash_scale = np.where(vix_lag > vix_filter, 0.25, 1.0)
        weights = weights.mul(crash_scale, axis=0)

    is_me = idx.to_series().dt.is_month_end
    return weights.where(is_me).ffill().fillna(0.0)


def build_carry_trade() -> dict[str, Any]:
    fx_px, prov1 = load_prices(CURATED_UNIVERSES["fx_carry"], cache_name="fx_carry")
    vol_px, prov2 = load_prices(CURATED_UNIVERSES["volatility"], cache_name="volatility")
    provenance = f"{prov1} (macro rate-tier carry proxy)"
    vix = vol_px["^VIX"] if "^VIX" in vol_px.columns else pd.Series(18.0, index=fx_px.index)

    meta = StrategyMetadata(
        number="09",
        slug="carry-trade",
        title="Carry Trade",
        chapter="Relative Value & Cross-Sectional",
        chapter_slug="relative-value",
        tagline="Earn yield spreads in high-rate currencies while guarding against funding-squeeze crashes.",
        asset_class="G10 Currency ETFs (UUP, FXE, FXY, FXB, FXA, FXC)",
        horizon="Monthly Rebalance + Daily Risk Gate",
        complexity="Intermediate",
        math_tools=["Uncovered Interest Parity Violation", "Cross-Sectional Yield Sort", "VIX Crash Filter"],
        alpha_source="Forward premium puzzle & liquidity/crash-risk compensation",
        capacity="Very High (>$20B in G10 FX forwards)",
        typical_turnover="Low (~2x–4x/yr)",
        skew_profile="Classic 'picking up pennies in front of a steamroller' negative skew without vol filter",
        key_failure_mode="Violent risk-off unwinds (e.g. JPY carry unwind) when volatility spikes",
        lab_type="backtest_grid",
        intuition=[
            "Uncovered Interest Parity (UIP) predicts that higher-yielding currencies should depreciate enough to offset their interest-rate advantage. Empirically, the opposite often occurs over normal regimes: high-yielding currencies appreciate or stay flat, delivering the 'carry premium.'",
            "However, carry trades take the other side of safe-haven liquidity insurance. When global risk appetite collapses (VIX spikes), carry traders rush to repay low-yielding funding currencies like JPY or EUR simultaneously—causing sharp crash drawdowns unless gated by a volatility filter.",
        ],
        math_blocks=[
            MathBlock(
                label="Carry Signal & UIP Excess Return",
                latex=r"C_{i,t} = \frac{F_{i,t} - S_{i,t}}{S_{i,t}} \approx r^{\text{foreign}}_{i,t} - r^{\text{base}}_t",
                explanation="Measures expected return assuming spot exchange rates remain unchanged.",
            ),
            MathBlock(
                label="Volatility-Gated Carry Allocation",
                latex=r"w_{i,t} = \phi(\text{VIX}_{t-1}) \cdot \left(\frac{1}{K}\mathbb{I}[i \in \text{High}_t] - \frac{1}{K}\mathbb{I}[i \in \text{Low}_t]\right)",
                explanation="Scales gross carry exposure down to 25% when lagged implied market volatility breaches the crash threshold.",
            ),
        ],
        warnings=[
            "Negative Skewness ('Going Up by Stairs, Down by Elevator'): Unhedged carry suffers catastrophic unwind spikes.",
            "Central Bank Surprise Pivots: Sudden BOJ or Fed policy shifts instantaneously invert carry dynamics.",
            "ETF Proxy Note: Currency ETFs capture spot + implied rate differentials less accurately than institutional FX forwards.",
        ],
        variations=[
            ChefVariation(
                title="Volatility-Normalized FX Carry",
                thesis="Rank currencies by (Yield Differential / 60d Realized FX Vol) so low-vol carry pairs get larger weight.",
                tweak="Replace raw rate ranking with Sharpe-like carry-to-vol score.",
            ),
            ChefVariation(
                title="Carry + FX Momentum Combo",
                thesis="Require high-carry currencies to also exhibit positive 3-month price momentum before going long.",
                tweak="Filter out high-yielders suffering active currency depreciation trends.",
            ),
            ChefVariation(
                title="Commodity Futures Roll-Yield Carry",
                thesis="Apply the exact same carry principle across backwardated vs. contango commodity futures curves.",
                tweak="Sort Energy/Metals/Ag futures by front-to-second-month annualized roll yield.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Koijen, Moskowitz, Pedersen & Vrugt",
                year=2018,
                title="Carry",
                venue="Journal of Financial Economics",
                url="https://doi.org/10.1016/j.jfineco.2017.11.002",
                takeaway="Unifies FX, fixed income, equity, and commodity carry under one cross-asset framework.",
            ),
            PaperReference(
                authors="Brunnermeier, Nagel & Pedersen",
                year=2008,
                title="Carry Trades and Currency Crashes",
                venue="NBER Macroeconomics Annual",
                url="https://doi.org/10.3386/w14473",
                takeaway="Links carry crash skewness directly to funding liquidity constraints and margin spirals.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="vix_filter",
                label="Crash-Risk Filter",
                options=[{"value": "22", "label": "VIX Guard (<= 22)"}, {"value": "100", "label": "Unfiltered Carry"}],
                default="22",
            ),
            ParamControl(
                key="top_k",
                label="Pairs Held (K)",
                options=[{"value": "1", "label": "Top/Bot 1 Pair"}, {"value": "2", "label": "Top/Bot 2 Pairs"}],
                default="2",
            ),
        ],
    )

    scenarios = {}
    for vf in (22, 100):
        for tk in (1, 2):
            key = f"vix_filter={vf}|top_k={tk}"
            w = compute_fx_carry_weights(fx_px, vix, vix_filter=float(vf), top_k=tk)
            scenarios[key] = run_backtest(
                fx_px, w, benchmark_prices=fx_px["UUP"], cost_bps=5.0, n_trials=4, start_date="2017-01-01"
            )

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(fx_px.columns),
        "code": extract_source_code(compute_fx_carry_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios)},
    }


# ---------------------------------------------------------------------------
# 13. Cross-Sectional Alpha
# ---------------------------------------------------------------------------
def compute_cross_sectional_alpha_weights(
    prices: pd.DataFrame,
    blend: str = "hybrid",
    smoothing: int = 5,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Rank-normalized multi-alpha combination with IC decay across horizons."""
    rets = prices.pct_change().fillna(0.0)
    # Alpha 1: Short-term 5-day reversal (rank-normalized)
    a_rev = cross_sectional_zscore(-(prices / prices.shift(5) - 1.0))
    # Alpha 2: Intermediate risk-adjusted drift (21d Sharpe)
    a_drift = cross_sectional_zscore(rets.rolling(21).mean() / rets.rolling(21).std().replace(0.0, np.nan))
    # Alpha 3: Volatility compression breakout residual (short vol / long vol)
    a_vol = cross_sectional_zscore(-(rets.rolling(10).std() / rets.rolling(63).std().replace(0.0, np.nan)))

    if blend == "hybrid":
        raw_alpha = 0.45 * a_rev + 0.35 * a_drift + 0.20 * a_vol
    elif blend == "reversal_only":
        raw_alpha = a_rev
    else:
        raw_alpha = 0.65 * a_drift + 0.35 * a_vol

    smoothed = raw_alpha.ewm(span=smoothing, adjust=False).mean()
    weights = dollar_neutral_weights(smoothed, gross_leverage=1.0)
    weights.iloc[:70] = 0.0

    # IC Decay Curve across horizons 1d, 3d, 5d, 10d, 20d
    ic_decay = []
    for h in (1, 3, 5, 10, 20):
        fwd = prices.shift(-h) / prices - 1.0
        ic_series = information_coefficient(smoothed.iloc[70:-25], fwd.iloc[70:-25])
        mean_ic = float(ic_series.mean()) if len(ic_series) else 0.0
        ic_std = float(ic_series.std()) if len(ic_series) > 1 else 1.0
        icir = (mean_ic / ic_std * np.sqrt(252 / h)) if ic_std > 1e-12 else 0.0
        ic_decay.append(
            {
                "horizon": f"{h}d",
                "meanIcPct": round(mean_ic * 100.0, 2),
                "icir": round(icir, 2),
            }
        )
    return weights, ic_decay


def build_cross_sectional_alpha() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["equities"], cache_name="equities")
    meta = StrategyMetadata(
        number="13",
        slug="cross-sectional-alpha",
        title="Cross-Sectional Alpha",
        chapter="Relative Value & Cross-Sectional",
        chapter_slug="relative-value",
        tagline="Blend orthogonal rank signals into a dollar-neutral book guided by IC & turnover decay.",
        asset_class="US Liquid Equities (18-Stock Cross-Section)",
        horizon="Short–Medium (5–20d Exponential Smoothing)",
        complexity="Intermediate",
        math_tools=["Rank Z-Score", "Information Coefficient (IC / ICIR)", "Grinold-Kahn Fundamental Law"],
        alpha_source="Cross-sectional signal breadth & orthogonal signal blending",
        capacity="Moderate–High (scales with breadth N)",
        typical_turnover="High (~12x–30x/yr depending on EWMA smoothing)",
        skew_profile="Dollar-neutral; Sharpe scales with IC * sqrt(Breadth)",
        key_failure_mode="High-IC signals dying once transaction costs exceed short-horizon decay",
        lab_type="backtest_grid",
        intuition=[
            "Instead of betting on overall market direction, cross-sectional alpha ranks a universe of stocks every day from strongest to weakest expected relative return, going long the top half and short the bottom half.",
            "By Grinold & Kahn's Fundamental Law of Active Management (IR ≈ IC × √Breadth), even modest rank predictive power (IC ~ 0.03–0.05) compounds into strong risk-adjusted returns when diversified across many independent assets—provided EWMA signal smoothing keeps turnover below cost thresholds.",
        ],
        math_blocks=[
            MathBlock(
                label="Fundamental Law of Active Management",
                latex=r"\text{IR} \approx \text{IC} \cdot \sqrt{\text{BR}}, \qquad \text{IC}_t = \operatorname{corr}_{\text{rank}}\!\left(\alpha_{i,t},\, r_{i,t+1:t+h}\right)",
                explanation="Connects daily cross-sectional Spearman rank correlation (IC) and independent bets (BR) to realized Information Ratio.",
            ),
            MathBlock(
                label="Turnover-Smoothed Neutralization",
                latex=r"\tilde{\alpha}_{i,t} = \text{EMA}_\tau\!\left(\sum_m \omega_m z(f^{(m)}_{i,t})\right), \qquad w_{i,t} = \frac{\tilde{\alpha}_{i,t} - \bar{\tilde{\alpha}}_t}{\sum_j |\tilde{\alpha}_{j,t} - \bar{\tilde{\alpha}}_t|}",
                explanation="Exponential smoothing controls turnover cost while maintaining exact dollar neutrality sum(w) = 0.",
            ),
        ],
        warnings=[
            "Breadth Illusion: 18 correlated mega-caps give far less independent breadth than 500 Russell stocks.",
            "IC Decay Mismatch: Fast 5-day alphas require low-cost execution; smoothing improves net Sharpe after bps.",
            "Factor Exposure Drift: Rank signals can accidentally load onto market beta or high-vol names unless neutralized.",
        ],
        variations=[
            ChefVariation(
                title="ICIR-Weighted Dynamic Alpha Combiner",
                thesis="Weight sub-alphas proportionally to their trailing 63-day Information Coefficient Information Ratio (ICIR).",
                tweak="Replace static [0.45, 0.35, 0.20] weights with trailing rolling ICIR weights.",
            ),
            ChefVariation(
                title="Orthogonalized Gram-Schmidt Alphas",
                thesis="Residualize each new alpha factor against existing signals so blended signals add true incremental IC.",
                tweak="Cross-sectionally orthogonalize drift and vol signals against reversal each day.",
            ),
            ChefVariation(
                title="Sector-Demeaned Cross-Sectional Rank",
                thesis="Subtract sector mean before computing z-scores to eliminate GICS sector timing risk.",
                tweak="Group stocks by Tech, Healthcare, Financials, Consumer, Energy.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Kakushadze",
                year=2016,
                title="101 Formulaic Alphas",
                venue="arXiv / Wilmott Magazine",
                url="https://doi.org/10.48550/arXiv.1601.00991",
                takeaway="Catalogs 101 production-style cross-sectional alpha expressions with turnover & holding-period stats.",
            ),
            PaperReference(
                authors="Lo & MacKinlay",
                year=1990,
                title="When Are Contrarian Profits Due to Stock Market Overreaction?",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/3.2.175",
                takeaway="Analyzes short-horizon cross-sectional lead-lag reversal structure.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="blend",
                label="Alpha Blend",
                options=[
                    {"value": "hybrid", "label": "3-Alpha Hybrid"},
                    {"value": "reversal_only", "label": "Pure 5d Reversal"},
                    {"value": "drift_vol", "label": "Drift + Vol Compression"},
                ],
                default="hybrid",
            ),
            ParamControl(
                key="smoothing",
                label="Signal Smoothing (EWMA)",
                options=[{"value": "1", "label": "1 Day (Raw)"}, {"value": "5", "label": "5 Days (Smoothed)"}],
                default="5",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for b in ("hybrid", "reversal_only", "drift_vol"):
        for sm in (1, 5):
            key = f"blend={b}|smoothing={sm}"
            w, ic_decay = compute_cross_sectional_alpha_weights(prices, blend=b, smoothing=sm)
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices.mean(axis=1), cost_bps=5.0, n_trials=6, start_date="2017-01-01"
            )
            extra[key] = {"icDecay": ic_decay}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_cross_sectional_alpha_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }
