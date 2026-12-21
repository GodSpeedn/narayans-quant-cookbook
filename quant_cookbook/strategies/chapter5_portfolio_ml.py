"""Chapter 5: Portfolio Construction, Regimes & Machine Learning Alpha (#16, #17, #18, #19)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from scipy.optimize import minimize
from scipy.spatial.distance import squareform
from sklearn.covariance import LedoitWolf
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.mixture import GaussianMixture

from quant_cookbook.data.market_data import CURATED_UNIVERSES, load_prices
from quant_cookbook.engine.backtest import (
    BacktestResult,
    cross_sectional_zscore,
    dollar_neutral_weights,
    run_backtest,
    vol_target_weights,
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
# 16. Risk Parity (ERC vs. Inverse-Vol vs. 1/N)
# ---------------------------------------------------------------------------
def _solve_erc_weights(cov: np.ndarray) -> np.ndarray:
    """Solve Equal Risk Contribution weights via SLSQP optimization."""
    n = cov.shape[0]
    w0 = np.ones(n) / n
    bounds = [(0.02, 0.70) for _ in range(n)]
    cons = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

    def obj(w: np.ndarray) -> float:
        port_var = float(w @ cov @ w)
        if port_var <= 1e-14:
            return 0.0
        mrc = cov @ w
        rc = w * mrc
        target = port_var / n
        return float(np.sum((rc - target) ** 2))

    res = minimize(obj, w0, method="SLSQP", bounds=bounds, constraints=cons)
    if res.success and np.all(np.isfinite(res.x)):
        w = np.maximum(res.x, 0.0)
        return w / np.sum(w)
    vols = np.sqrt(np.maximum(np.diag(cov), 1e-10))
    inv = 1.0 / vols
    return inv / np.sum(inv)


def compute_risk_parity_weights(
    prices: pd.DataFrame,
    method: str = "erc",
    target_vol: float = 0.10,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Monthly rebalanced Equal Risk Contribution / Inverse-Vol / Equal-Weight portfolio."""
    rets = prices.pct_change().fillna(0.0)
    cols = list(prices.columns)
    weights = pd.DataFrame(np.nan, index=prices.index, columns=cols)
    win = 126
    latest_rc: list[dict[str, Any]] = []

    is_me = prices.index.to_series().dt.is_month_end
    for idx in range(win, len(prices)):
        if bool(is_me.iloc[idx]) or idx == win:
            hist = rets.iloc[idx - win : idx].to_numpy()
            cov = np.cov(hist.T) * 252.0
            if method == "erc":
                w = _solve_erc_weights(cov)
            elif method == "inv_vol":
                vols = np.sqrt(np.maximum(np.diag(cov), 1e-10))
                w = (1.0 / vols) / np.sum(1.0 / vols)
            else:
                w = np.ones(len(cols)) / len(cols)
            weights.iloc[idx] = w
            # Record risk contribution breakdown at latest rebalance
            port_var = float(w @ cov @ w) or 1e-10
            rc_pct = (w * (cov @ w)) / port_var * 100.0
            latest_rc = [
                {
                    "asset": cols[j],
                    "weightPct": round(float(w[j] * 100.0), 2),
                    "riskPct": round(float(rc_pct[j]), 2),
                }
                for j in range(len(cols))
            ]

    weights = weights.ffill().fillna(0.0)
    if target_vol > 0:
        weights = vol_target_weights(weights, prices, target_vol=target_vol, vol_window=20, max_leverage=1.8)
    return weights, latest_rc


def build_risk_parity() -> dict[str, Any]:
    prices, provenance = load_prices(["SPY", "TLT", "IEF", "GLD", "DBC"], cache_name="risk_parity")
    meta = StrategyMetadata(
        number="16",
        slug="risk-parity",
        title="Risk Parity",
        chapter="Portfolio Construction, Regimes & ML",
        chapter_slug="portfolio-ml",
        tagline="Allocate capital so Equities, Bonds, Gold, and Commodities contribute equal portfolio risk.",
        asset_class="Multi-Asset Balanced Basket (SPY, TLT, IEF, GLD, DBC)",
        horizon="Monthly Rebalance (126d Covariance Window)",
        complexity="Intermediate",
        math_tools=["Equal Risk Contribution (ERC)", "Marginal Risk Contribution", "Volatility Targeting"],
        alpha_source="Structural diversification across growth/inflation macro regimes & leverage aversion",
        capacity="Very High (>$100B Bridgewater All-Weather style)",
        typical_turnover="Low (~1x–2x/yr)",
        skew_profile="Smooth high Sharpe in normal rate regimes; vulnerable when stocks & bonds fall together (2022)",
        key_failure_mode="Positive stock–bond correlation inflation shocks (simultaneous equity + duration selloffs)",
        lab_type="risk_parity",
        intuition=[
            "A traditional 60/40 equity-bond portfolio appears balanced in dollar terms, yet equities are 3–4x more volatile than bonds—meaning equities actually drive over 85% of total portfolio variance.",
            "Risk Parity solves for weights where every asset class contributes identically to total portfolio risk, often applying modest leverage to low-volatility defensive bonds so all macro environments (growth, recession, inflation, deflation) carry balanced risk.",
        ],
        math_blocks=[
            MathBlock(
                label="Euler Risk Contribution Decomposition",
                latex=r"\text{RC}_i(\mathbf{w}) = w_i \frac{\partial \sigma_p}{\partial w_i} = \frac{w_i (\Sigma \mathbf{w})_i}{\sqrt{\mathbf{w}^\top \Sigma \mathbf{w}}}, \qquad \sum_{i=1}^N \text{RC}_i = \sigma_p",
                explanation="Decomposes total volatility exactly into per-asset marginal risk contributions.",
            ),
            MathBlock(
                label="Equal Risk Contribution Objective",
                latex=r"\min_{\mathbf{w} \ge 0} \sum_{i=1}^N \sum_{j=1}^N \left(w_i(\Sigma \mathbf{w})_i - w_j(\Sigma \mathbf{w})_j\right)^2 \quad \text{s.t. } \mathbf{1}^\top \mathbf{w} = 1",
                explanation="Finds unique convex solution where every asset contributes exactly 1/N of portfolio variance.",
            ),
        ],
        warnings=[
            "Inflation & Rate-Hike Shock (2022): When central banks tighten aggressively, stocks and bonds correlate positively and both drop together.",
            "Leverage Requirement: Unlevered Risk Parity holds heavy bond exposure and lags bull equity markets unless vol-targeted.",
            "Correlation Instability: Moving from Inverse-Vol to full ERC relies on rolling covariance stability.",
        ],
        variations=[
            ChefVariation(
                title="Hierarchical Equal Risk Contribution (HERC)",
                thesis="Cluster correlated assets first (e.g., TLT & IEF inside Rates cluster) before equalizing risk across clusters.",
                tweak="Prevent double-counting two Treasury ETFs inside the risk budget.",
            ),
            ChefVariation(
                title="Dynamic Equity-Bond Correlation Guard",
                thesis="Detect positive stock-bond correlation regimes and rotate duration weight into commodities/T-bills.",
                tweak="Cut TLT risk budget by 50% when rolling 63d corr(SPY, TLT) > +0.25.",
            ),
            ChefVariation(
                title="Macro Quadrant All-Weather Tilt",
                thesis="Assign 25% risk budget explicitly across Growth Up, Growth Down, Inflation Up, and Inflation Down baskets.",
                tweak="Group ETFs into macro buckets prior to ERC optimization.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Maillard, Roncalli & Teïletche",
                year=2010,
                title="The Properties of Equally Weighted Risk Contribution Portfolios",
                venue="The Journal of Portfolio Management",
                url="https://doi.org/10.3905/jpm.2010.36.4.060",
                takeaway="Establishes existence, uniqueness, and volatility ordering: sigma_MV <= sigma_ERC <= sigma_1/N.",
            ),
            PaperReference(
                authors="Asness, Frazzini & Pedersen",
                year=2012,
                title="Leverage Aversion and Risk Parity",
                venue="Financial Analysts Journal",
                url="https://doi.org/10.2469/faj.v68.n1.1",
                takeaway="Connects Risk Parity excess risk-adjusted returns to institutional leverage aversion.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="method",
                label="Risk Allocation Rule",
                options=[
                    {"value": "erc", "label": "Equal Risk Contribution (ERC)"},
                    {"value": "inv_vol", "label": "Inverse Volatility"},
                    {"value": "equal", "label": "Naive 1/N Equal Weight"},
                ],
                default="erc",
            ),
            ParamControl(
                key="target_vol",
                label="Volatility Target",
                options=[{"value": "0.08", "label": "8% Target Vol"}, {"value": "0.12", "label": "12% Target Vol"}],
                default="0.1",
            ),
        ],
    )

    # Note: align option value "0.1" vs "0.08"/"0.12" cleanly
    meta.param_controls[1].options[0]["value"] = "0.08"
    meta.param_controls[1].options[1]["value"] = "0.12"
    meta.param_controls[1] = ParamControl(
        key="target_vol",
        label="Volatility Target",
        options=[{"value": "0.08", "label": "8% Target Vol"}, {"value": "0.12", "label": "12% Target Vol"}],
        default="0.08",
    )

    scenarios = {}
    extra = {}
    for m in ("erc", "inv_vol", "equal"):
        for tv in (0.08, 0.12):
            key = f"method={m}|target_vol={tv}"
            w, rc = compute_risk_parity_weights(prices, method=m, target_vol=tv)
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=6, start_date="2017-01-01"
            )
            extra[key] = {"riskContributions": rc}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_risk_parity_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 17. Portfolio Optimization (Markowitz vs. Ledoit-Wolf vs. HRP)
# ---------------------------------------------------------------------------
def _hrp_weights(cov: pd.DataFrame) -> np.ndarray:
    """López de Prado (2016) Hierarchical Risk Parity recursive bisection."""
    corr = cov.copy()
    vols = np.sqrt(np.diag(cov))
    corr_mat = cov.to_numpy() / np.outer(vols, vols)
    corr_mat = np.clip(corr_mat, -1.0, 1.0)
    dist = np.sqrt(np.maximum(0.5 * (1.0 - corr_mat), 0.0))
    np.fill_diagonal(dist, 0.0)
    link = linkage(squareform(dist, checks=False), method="single")

    # Quasi-diagonalization order
    n = len(cov)
    sort_ix = [int(link[-1, 0]), int(link[-1, 1])]
    while any(x >= n for x in sort_ix):
        new_ix = []
        for x in sort_ix:
            if x >= n:
                row = int(x - n)
                new_ix.extend([int(link[row, 0]), int(link[row, 1])])
            else:
                new_ix.append(x)
        sort_ix = new_ix

    # Recursive bisection
    cov_arr = cov.to_numpy()
    w = np.ones(n)
    clusters = [sort_ix]
    while clusters:
        next_clusters = []
        for cl in clusters:
            if len(cl) <= 1:
                continue
            mid = len(cl) // 2
            c0, c1 = cl[:mid], cl[mid:]
            next_clusters.extend([c0, c1])

            def _cluster_var(items: list[int]) -> float:
                sub = cov_arr[np.ix_(items, items)]
                iv = 1.0 / np.maximum(np.diag(sub), 1e-10)
                iv /= np.sum(iv)
                return float(iv @ sub @ iv)

            v0, v1 = _cluster_var(c0), _cluster_var(c1)
            alpha = 1.0 - v0 / max(v0 + v1, 1e-12)
            w[c0] *= alpha
            w[c1] *= 1.0 - alpha
        clusters = next_clusters
    return w / np.sum(w)


def compute_portfolio_optimization_weights(
    prices: pd.DataFrame,
    estimator: str = "hrp",
    max_weight: float = 0.35,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[dict[str, Any]]]:
    """Compare Sample Markowitz, Ledoit-Wolf Shrinkage, and HRP out-of-sample."""
    rets = prices.pct_change().fillna(0.0)
    cols = list(prices.columns)
    n_assets = len(cols)
    weights = pd.DataFrame(np.nan, index=prices.index, columns=cols)
    win = 252
    is_me = prices.index.to_series().dt.is_month_end
    latest_alloc: list[dict[str, Any]] = []
    frontier_pts: list[dict[str, Any]] = []

    for idx in range(win, len(prices)):
        if bool(is_me.iloc[idx]) or idx == win:
            hist = rets.iloc[idx - win : idx]
            mu_vec = hist.mean().to_numpy() * 252.0
            sample_cov = hist.cov().to_numpy() * 252.0
            if estimator == "hrp":
                lw_cov = LedoitWolf().fit(hist.to_numpy()).covariance_ * 252.0
                w = _hrp_weights(pd.DataFrame(lw_cov, index=cols, columns=cols))
            else:
                cov = (
                    LedoitWolf().fit(hist.to_numpy()).covariance_ * 252.0
                    if estimator == "shrinkage"
                    else sample_cov
                )
                # Regularized Mean-Variance (Sharpe-oriented) with box constraints
                bounds = [(0.0, max_weight) for _ in range(n_assets)]
                cons = {"type": "eq", "fun": lambda x: np.sum(x) - 1.0}
                res = minimize(
                    lambda x: float(2.5 * (x @ cov @ x) - mu_vec @ x),
                    np.ones(n_assets) / n_assets,
                    method="SLSQP",
                    bounds=bounds,
                    constraints=cons,
                )
                w = np.maximum(res.x, 0.0) if res.success else np.ones(n_assets) / n_assets
                w /= np.sum(w)
            weights.iloc[idx] = w
            latest_alloc = [
                {"asset": cols[j], "weightPct": round(float(w[j] * 100.0), 2)}
                for j in range(n_assets)
            ]

            if idx >= len(prices) - 35:
                # Generate sample efficient frontier curve on latest window
                lw = LedoitWolf().fit(hist.to_numpy()).covariance_ * 252.0
                frontier_pts = []
                for risk_av in np.linspace(0.5, 12.0, 14):
                    res_f = minimize(
                        lambda x, ra=risk_av: float(ra * (x @ lw @ x) - mu_vec @ x),
                        np.ones(n_assets) / n_assets,
                        method="SLSQP",
                        bounds=[(0.0, max_weight) for _ in range(n_assets)],
                        constraints={"type": "eq", "fun": lambda x: np.sum(x) - 1.0},
                    )
                    if res_f.success:
                        wf = res_f.x
                        frontier_pts.append(
                            {
                                "volPct": round(float(np.sqrt(wf @ lw @ wf) * 100.0), 2),
                                "retPct": round(float((mu_vec @ wf) * 100.0), 2),
                            }
                        )

    return weights.ffill().fillna(0.0), latest_alloc, frontier_pts


def build_portfolio_optimization() -> dict[str, Any]:
    prices, provenance = load_prices(
        ["SPY", "QQQ", "EFA", "EEM", "TLT", "GLD", "VNQ", "HYG"], cache_name="port_opt"
    )
    meta = StrategyMetadata(
        number="17",
        slug="portfolio-optimization",
        title="Portfolio Optimization",
        chapter="Portfolio Construction, Regimes & ML",
        chapter_slug="portfolio-ml",
        tagline="Compare Markowitz Mean-Variance, Ledoit-Wolf Shrinkage, and Hierarchical Risk Parity (HRP).",
        asset_class="Multi-Asset Portfolio Allocation (8 Global ETFs)",
        horizon="Monthly Rebalance (252d Covariance Estimation)",
        complexity="Intermediate",
        math_tools=["Quadratic Programming", "Ledoit-Wolf Covariance Shrinkage", "Hierarchical Clustering (HRP)"],
        alpha_source="Estimation-error reduction & hierarchical covariance stability out-of-sample",
        capacity="Very High (core institutional allocation engine)",
        typical_turnover="Low–Moderate (~1.5x–5x/yr)",
        skew_profile="Sample Markowitz concentrates heavily & turns over fast; Shrinkage and HRP stabilize OOS Sharpe",
        key_failure_mode="Markowitz 'error maximization' amplifying noisy sample expected-return estimates",
        lab_type="portfolio_opt",
        intuition=[
            "Classic Markowitz Mean-Variance optimization solves for the mathematically optimal risk-return frontier, yet in practice inverting a noisy sample covariance matrix amplifies estimation error—causing extreme, unstable weight swings ('error maximization').",
            "Regularizing the covariance matrix with Ledoit-Wolf Shrinkage or discarding unstable matrix inversion altogether via Hierarchical Risk Parity (HRP, López de Prado 2016) dramatically improves out-of-sample robustness and lowers turnover.",
        ],
        math_blocks=[
            MathBlock(
                label="Markowitz Quadratic Objective",
                latex=r"\min_{\mathbf{w}} \;\frac{\lambda}{2}\mathbf{w}^\top \hat{\Sigma} \mathbf{w} - \hat{\boldsymbol{\mu}}^\top \mathbf{w} \quad \text{s.t. } \mathbf{1}^\top \mathbf{w}=1,\; 0 \le w_i \le w_{\max}",
                explanation="Finds optimal Sharpe tradeoff on the efficient frontier subject to box concentration limits.",
            ),
            MathBlock(
                label="Ledoit-Wolf Linear Shrinkage & HRP",
                latex=r"\hat{\Sigma}_{\text{LW}} = (1-\delta)\hat{\Sigma}_{\text{sample}} + \delta \mathbf{F}, \qquad w_{\text{HRP}} \text{ via tree bisection}",
                explanation="Shrinks extreme eigenvalues toward a structured target F, or allocates recursively along correlation clusters.",
            ),
        ],
        warnings=[
            "Garbage In, Garbage Out: Expected return inputs dominate MVO sensitivity far more than covariance estimation.",
            "Condition Number Trap: Correlated assets (e.g., SPY & QQQ) produce near-singular covariance matrices without shrinkage or bounds.",
            "Turnover Blowup: Unconstrained Markowitz flips weights wildly between consecutive monthly rebalances.",
        ],
        variations=[
            ChefVariation(
                title="Black-Litterman Equilibrium + Views",
                thesis="Anchor expected returns to market-cap equilibrium via reverse optimization and blend subjective/alpha views by confidence Omega.",
                tweak="Compute pi = delta * Sigma * w_mkt before updating posterior mean.",
            ),
            ChefVariation(
                title="CVaR (Expected Shortfall) Optimization",
                thesis="Replace symmetric variance with tail Conditional Value-at-Risk (95% CVaR) via linear programming.",
                tweak="Minimize tail loss directly for skewed credit or options portfolios.",
            ),
            ChefVariation(
                title="Fractional Kelly Portfolio Sizing",
                thesis="Maximize expected log-wealth growth E[log(1 + w^T r)] scaled by 0.25x–0.50x to guard against parameter uncertainty.",
                tweak="Cap leverage using half-Kelly growth-variance quadratic approximation.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Markowitz",
                year=1952,
                title="Portfolio Selection",
                venue="The Journal of Finance",
                url="https://doi.org/10.1111/j.1540-6261.1952.tb01525.x",
                takeaway="Founded modern portfolio theory and mean-variance efficient frontier optimization.",
            ),
            PaperReference(
                authors="Ledoit & Wolf",
                year=2004,
                title="Honey, I Shrunk the Sample Covariance Matrix",
                venue="The Journal of Portfolio Management",
                url="https://doi.org/10.3905/jpm.2004.110",
                takeaway="Derives optimal analytical shrinkage intensity pulling noisy sample covariances toward constant-correlation target.",
            ),
            PaperReference(
                authors="López de Prado",
                year=2016,
                title="Building Diversified Portfolios that Outperform Out of Sample",
                venue="The Journal of Portfolio Management",
                url="https://doi.org/10.3905/jpm.2016.42.4.059",
                takeaway="Introduces Hierarchical Risk Parity (HRP) using graph theory and quasi-diagonalization.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="estimator",
                label="Portfolio Optimizer",
                options=[
                    {"value": "hrp", "label": "Hierarchical Risk Parity (HRP)"},
                    {"value": "shrinkage", "label": "Ledoit-Wolf Shrinkage MVO"},
                    {"value": "sample", "label": "Sample Markowitz MVO"},
                ],
                default="hrp",
            ),
            ParamControl(
                key="max_weight",
                label="Max Single Asset Cap",
                options=[{"value": "0.25", "label": "25% Cap"}, {"value": "0.45", "label": "45% Cap"}],
                default="0.25",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for est in ("hrp", "shrinkage", "sample"):
        for mw in (0.25, 0.45):
            key = f"estimator={est}|max_weight={mw}"
            w, alloc, frontier = compute_portfolio_optimization_weights(prices, estimator=est, max_weight=mw)
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=6, start_date="2017-06-01"
            )
            extra[key] = {"allocation": alloc, "frontier": frontier}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_portfolio_optimization_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 18. Regime Switching (Causal Gaussian Mixture / HMM Volatility Regimes)
# ---------------------------------------------------------------------------
def compute_regime_switching_weights(
    prices: pd.DataFrame,
    n_regimes: int = 2,
    defensive_mode: str = "bonds_gold",
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Strictly causal expanding/rolling Gaussian regime model switching SPY <-> TLT/GLD."""
    spy_ret = prices["SPY"].pct_change().fillna(0.0)
    feat = pd.DataFrame(
        {
            "ret_21": spy_ret.rolling(21).mean() * 252.0,
            "vol_21": spy_ret.rolling(21).std() * np.sqrt(252.0),
            "vol_63": spy_ret.rolling(63).std() * np.sqrt(252.0),
        }
    ).fillna(0.0)

    n = len(prices)
    w_df = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    crisis_prob = np.zeros(n)

    # Fit GMM periodically every 21 days strictly on trailing window [t-504 : t]
    # and predict regime probability causally day-by-day without refit look-ahead
    gmm = None
    crisis_cluster = 1
    win = 400
    for idx in range(win, n):
        if (idx - win) % 21 == 0 or gmm is None:
            hist_x = feat.iloc[max(63, idx - 756) : idx].to_numpy()
            model = GaussianMixture(n_components=n_regimes, covariance_type="full", random_state=42, n_init=3)
            model.fit(hist_x)
            # Identify stress/crisis cluster strictly as cluster with highest mean volatility
            vol_means = model.means_[:, 1]
            crisis_cluster = int(np.argmax(vol_means))
            calm_cluster = int(np.argmin(vol_means))
            gmm = (model, crisis_cluster, calm_cluster)

        model, c_idx, calm_idx = gmm
        probs = model.predict_proba(feat.iloc[idx : idx + 1].to_numpy())[0]
        p_crisis = float(probs[c_idx])
        crisis_prob[idx] = p_crisis

    # Smooth regime probability slightly to reduce daily flicker
    p_smooth = pd.Series(crisis_prob, index=prices.index).ewm(span=5, adjust=False).mean()
    risk_on = (1.0 - p_smooth).clip(0.0, 1.0)
    w_df["SPY"] = risk_on
    if defensive_mode == "bonds_gold":
        w_df["TLT"] = (1.0 - risk_on) * 0.6
        w_df["GLD"] = (1.0 - risk_on) * 0.4
    else:
        w_df["TLT"] = 0.0
        w_df["GLD"] = 0.0  # stays in cash

    w_df.iloc[:win] = 0.0

    # Compact timeline for regime visualization
    timeline = []
    step = max(1, (n - win) // 180)
    for idx in range(win, n, step):
        timeline.append(
            {
                "date": prices.index[idx].strftime("%Y-%m-%d"),
                "spyPrice": round(float(prices["SPY"].iloc[idx]), 2),
                "crisisProbPct": round(float(p_smooth.iloc[idx] * 100.0), 1),
            }
        )
    return w_df, timeline


def build_regime_switching() -> dict[str, Any]:
    prices, provenance = load_prices(["SPY", "TLT", "GLD"], cache_name="regime_assets")
    meta = StrategyMetadata(
        number="18",
        slug="regime-switching",
        title="Regime Switching",
        chapter="Portfolio Construction, Regimes & ML",
        chapter_slug="portfolio-ml",
        tagline="Infer hidden Bull vs. High-Vol Crisis states dynamically and rotate into defensive hedges.",
        asset_class="Macro Rotation (SPY ↔ TLT / GLD / Cash)",
        horizon="Daily Filtered Probability (Rolling 3-Year Fit)",
        complexity="Advanced",
        math_tools=["Gaussian Mixture / HMM Filtering", "Volatility Clustering", "Dynamic Defensive Rotation"],
        alpha_source="Volatility persistence & state-dependent equity/bond conditional return distributions",
        capacity="Very High across index futures & sovereign ETFs",
        typical_turnover="Moderate (~6x–12x/yr)",
        skew_profile="Truncates severe market crash drawdowns (2020, 2022) at cost of whipsaw drag",
        key_failure_mode="Label switching or rapid volatility flicker triggering false defensive exits",
        lab_type="regime_switching",
        intuition=[
            "Financial markets do not generate returns from a single stationary Gaussian distribution. Instead, returns switch abruptly between calm, low-volatility bull expansions and turbulent, high-volatility crisis regimes where correlations spike.",
            "By fitting a causal latent-state mixture / Hidden Markov model on trailing return and multi-horizon volatility features, a regime allocator dynamically shifts capital from equities (SPY) into safe-haven Treasuries and Gold (TLT/GLD) as crisis probability rises.",
        ],
        math_blocks=[
            MathBlock(
                label="Latent State Mixture & Filtering",
                latex=r"p(\mathbf{x}_t) = \sum_{k=1}^{K} \pi_k\,\mathcal{N}(\mathbf{x}_t \mid \boldsymbol{\mu}_k, \Sigma_k), \qquad P(S_t = \text{Crisis} \mid \mathbf{x}_{1:t})",
                explanation="Estimates real-time probability of residing in the high-volatility stress cluster strictly from past observations.",
            ),
            MathBlock(
                label="Probability-Weighted Allocation",
                latex=r"w^{\text{SPY}}_t = 1 - \tilde{p}^{\text{crisis}}_t, \qquad w^{\text{def}}_t = \tilde{p}^{\text{crisis}}_t \cdot (0.6\,\text{TLT} + 0.4\,\text{GLD})",
                explanation="Blends equity and defensive exposure smoothly rather than jumping via brittle binary thresholds.",
            ),
        ],
        warnings=[
            "Look-Ahead Label Leakage: Fitting an HMM over the full 10-year sample leaks future crises into early regime labels—always refit strictly causally!",
            "Transition Lag: Regime detectors recognize crises after initial volatility expands, leaving exposure to the very first gap-down day.",
            "2022 Bond Duration Risk: Rotating from SPY into TLT failed to protect during the 2022 inflation rate-hike regime.",
        ],
        variations=[
            ChefVariation(
                title="Sticky Transition Matrix HMM (Viterbi/Forward Filter)",
                thesis="Impose high self-transition persistence (A_ii = 0.96) inside a formal discrete HMM to cut false whipsaws.",
                tweak="Run forward algorithm only (never backward smoothing) to preserve causality.",
            ),
            ChefVariation(
                title="Macro Credit-Spread + Yield-Curve Regime",
                thesis="Augment price volatility with HYG–IEF credit spreads and 10Y–2Y slope to detect macro recessions earlier.",
                tweak="Add trailing 21d HYG/IEF ratio return as feature 4.",
            ),
            ChefVariation(
                title="Online Bayesian Changepoint Detection (BOCPD)",
                thesis="Track exact posterior distribution over run-length since last structural regime break (Adams & MacKay 2007).",
                tweak="Trigger defensive shift whenever short run-length probability spikes > 0.6.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Hamilton",
                year=1989,
                title="A New Approach to the Economic Analysis of Nonstationary Time Series and the Business Cycle",
                venue="Econometrica",
                url="https://doi.org/10.2307/1912559",
                takeaway="Introduced Markov regime-switching econometric models to macroeconomics and finance.",
            ),
            PaperReference(
                authors="Ang & Bekaert",
                year=2002,
                title="International Asset Allocation with Regime Shifts",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/15.4.1137",
                takeaway="Demonstrates significant economic gains from dynamic regime-dependent portfolio allocation.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="n_regimes",
                label="Latent Regimes (K)",
                options=[{"value": "2", "label": "2 States (Calm/Crisis)"}, {"value": "3", "label": "3 States (Bull/Chop/Crisis)"}],
                default="2",
            ),
            ParamControl(
                key="defensive",
                label="Crisis Hedge Asset",
                options=[
                    {"value": "bonds_gold", "label": "60% TLT / 40% GLD"},
                    {"value": "cash", "label": "Cash (0% Risk)"},
                ],
                default="bonds_gold",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for nr in (2, 3):
        for dm in ("bonds_gold", "cash"):
            key = f"n_regimes={nr}|defensive={dm}"
            w, timeline = compute_regime_switching_weights(prices, n_regimes=nr, defensive_mode=dm)
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=4, start_date="2018-01-01"
            )
            extra[key] = {"regimeTimeline": timeline}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_regime_switching_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 19. Machine Learning Alpha (Purged Walk-Forward Ridge vs. GBDT)
# ---------------------------------------------------------------------------
def compute_ml_alpha_weights(
    prices: pd.DataFrame,
    model_type: str = "ridge",
    regularization: str = "high",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Purged walk-forward cross-sectional ML predicting 5-day rank excess returns."""
    rets = prices.pct_change().fillna(0.0)
    # 8 strictly backward-looking cross-sectional features
    feats = {
        "Rev_5d": cross_sectional_zscore(-(prices / prices.shift(5) - 1.0)),
        "Drift_21d": cross_sectional_zscore(prices / prices.shift(21) - 1.0),
        "Mom_63d": cross_sectional_zscore(prices / prices.shift(63) - 1.0),
        "Mom_126_21": cross_sectional_zscore(prices.shift(21) / prices.shift(126) - 1.0),
        "Vol_21d": cross_sectional_zscore(-rets.rolling(21).std()),
        "Vol_Ratio": cross_sectional_zscore(-(rets.rolling(10).std() / rets.rolling(63).std().replace(0.0, np.nan))),
        "Sharpe_63d": cross_sectional_zscore(rets.rolling(63).mean() / rets.rolling(63).std().replace(0.0, np.nan)),
        "High_Dist": cross_sectional_zscore(prices / prices.rolling(63).max().replace(0.0, np.nan) - 1.0),
    }
    feat_names = list(feats.keys())
    cols = list(prices.columns)
    n_dates = len(prices)

    # Target: next 5-day forward cross-sectional rank return (strictly shifted during training!)
    fwd_5 = (prices.shift(-5) / prices - 1.0)
    target_cs = fwd_5.sub(fwd_5.mean(axis=1), axis=0)

    # Pre-flatten feature panel indexed by date index t
    preds = pd.DataFrame(0.0, index=prices.index, columns=cols)
    in_sample_preds = pd.DataFrame(0.0, index=prices.index, columns=cols)
    latest_importances = [1.0 / len(feat_names)] * len(feat_names)

    start_idx = 400
    train_len = 252
    purge_gap = 7  # >= 5-day target horizon + 2d buffer to guarantee zero label leakage!
    retrain_step = 21

    model = None
    X_tr = None
    y_tr = None
    for idx in range(start_idx, n_dates):
        if (idx - start_idx) % retrain_step == 0 or model is None:
            tr_end = idx - purge_gap
            tr_start = max(130, tr_end - train_len)
            # Sample every 5th day inside training window to avoid overlapping label autocorrelation
            x_rows = []
            y_rows = []
            for t in range(tr_start, tr_end, 5):
                y_t = target_cs.iloc[t]
                if y_t.isna().any():
                    continue
                x_t = np.column_stack([feats[fn].iloc[t].to_numpy() for fn in feat_names])
                x_rows.append(x_t)
                y_rows.append(y_t.to_numpy())
            if x_rows:
                X_tr = np.vstack(x_rows)
                y_tr = np.concatenate(y_rows)
                if model_type == "ridge":
                    alpha_val = 200.0 if regularization == "high" else 5.0
                    model = Ridge(alpha=alpha_val)
                else:
                    max_depth = 2 if regularization == "high" else 5
                    n_iter = 35 if regularization == "high" else 90
                    model = HistGradientBoostingRegressor(
                        max_depth=max_depth, max_iter=n_iter, learning_rate=0.05, random_state=42
                    )
                model.fit(X_tr, y_tr)
                if model_type == "ridge":
                    abs_coef = np.abs(model.coef_)
                    s = float(np.sum(abs_coef)) or 1.0
                    latest_importances = (abs_coef / s).tolist()
                else:
                    # Permutation-free fast variance sensitivity across feature columns
                    base_pred = model.predict(X_tr)
                    imps = []
                    for j in range(X_tr.shape[1]):
                        x_perm = X_tr.copy()
                        x_perm[:, j] = 0.0
                        imps.append(float(np.std(base_pred - model.predict(x_perm))))
                    s = sum(imps) or 1.0
                    latest_importances = [v / s for v in imps]

                # Track recent in-sample fit score strictly for overfitting gap comparison
                is_hat = model.predict(X_tr[-len(cols) :])
                in_sample_preds.iloc[idx] = is_hat

        if model is not None:
            x_now = np.column_stack([feats[fn].iloc[idx].to_numpy() for fn in feat_names])
            preds.iloc[idx] = model.predict(x_now)

    # Smooth weekly predictions to keep turnover tradable
    smoothed_pred = preds.ewm(span=5, adjust=False).mean()
    weights = dollar_neutral_weights(smoothed_pred, gross_leverage=1.0)
    weights.iloc[:start_idx] = 0.0

    # Measure OOS IC across 5d forward horizon
    oos_ic = information_coefficient(smoothed_pred.iloc[start_idx:-6], fwd_5.iloc[start_idx:-6])
    mean_oos_ic = float(oos_ic.mean()) if len(oos_ic) else 0.0

    # Measure In-Sample IC on final training window to highlight Overfitting Gap!
    is_corr_val = 0.0
    if model is not None and X_tr is not None and y_tr is not None:
        is_pred_all = model.predict(X_tr)
        is_corr_val = float(np.corrcoef(is_pred_all, y_tr)[0, 1])

    diag = {
        "inSampleCorrPct": round(is_corr_val * 100.0, 2),
        "oosIcPct": round(mean_oos_ic * 100.0, 2),
        "featureImportance": [
            {"feature": fn, "importancePct": round(float(imp * 100.0), 1)}
            for fn, imp in sorted(zip(feat_names, latest_importances), key=lambda x: -x[1])
        ],
    }
    return weights, diag


def build_machine_learning_alpha() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["equities"], cache_name="equities")
    meta = StrategyMetadata(
        number="19",
        slug="machine-learning-alpha",
        title="Machine Learning Alpha",
        chapter="Portfolio Construction, Regimes & ML",
        chapter_slug="portfolio-ml",
        tagline="Predict cross-sectional returns with Purged Walk-Forward Ridge vs. Gradient Boosted Trees.",
        asset_class="US Liquid Equities (8 Cross-Sectional Features)",
        horizon="Weekly Horizon (5d Target + 7d Purge Gap)",
        complexity="Advanced",
        math_tools=["Purged Walk-Forward CV", "L2 Ridge vs. GBDT", "Overfitting Gap Diagnostics"],
        alpha_source="Nonlinear cross-sectional feature interactions & regularized shrinkage",
        capacity="Moderate–High (depends on feature turnover & execution speed)",
        typical_turnover="Moderate–High (~12x–25x/yr)",
        skew_profile="Strong regularization beats complex trees out-of-sample in low-SNR financial data",
        key_failure_mode="Massive in-sample overfitting when deep models memorize market noise without purging",
        lab_type="ml_alpha",
        intuition=[
            "Financial return series have notoriously low signal-to-noise ratios and non-stationary regimes. Standard random K-Fold cross-validation catastrophically leaks overlapping forward labels between train and test splits.",
            "This recipe enforces a strict Purged Walk-Forward pipeline (leaving a 7-day embargo gap >= the 5-day prediction horizon) and lets recruiters compare heavily regularized Ridge regression against shallow vs. deep Gradient Boosted Trees—highlighting the In-Sample vs. Out-of-Sample overfitting gap directly!",
        ],
        math_blocks=[
            MathBlock(
                label="Purged Walk-Forward Objective",
                latex=r"\min_{\theta}\;\sum_{t \in [T_0, t_k - \Delta_{\text{purge}}]} \mathcal{L}\!\left(y_{i,t+5},\, f_\theta(\mathbf{z}_{i,t})\right) + \alpha\,\Omega(\theta)",
                explanation="Enforces embargo gap Delta_purge >= label horizon so no future return leaks into model training.",
            ),
            MathBlock(
                label="Signal-to-Noise Regularization Lesson",
                latex=r"\text{Gap}_{\text{overfit}} = \text{IC}_{\text{in-sample}} - \text{IC}_{\text{OOS}}",
                explanation="Deep unregularized trees achieve huge in-sample IC while often decaying out-of-sample relative to strong shrinkage.",
            ),
        ],
        warnings=[
            "Overfitting Trap: Notice how 'Low Regularization' GBDT prints high In-Sample correlation while losing edge Out-of-Sample!",
            "Overlapping Label Leakage: Sampling overlapping 5-day labels daily inflates effective sample size unless purged or sub-sampled.",
            "Non-Stationarity: Feature signs flip across macro inflation/rate regimes, requiring periodic walk-forward refitting.",
        ],
        variations=[
            ChefVariation(
                title="Triple-Barrier Meta-Labeling",
                thesis="Use a primary momentum/reversal model for trade direction, and train a secondary ML classifier solely to size bets P(profitable before stop-loss).",
                tweak="Separate side prediction from confidence bet-sizing (López de Prado 2018).",
            ),
            ChefVariation(
                title="SHAP Rolling Feature Attribution",
                thesis="Track rolling out-of-sample Shapley feature importance across time to detect decaying alpha signals early.",
                tweak="Retire features whose 12-month OOS marginal SHAP contribution turns negative.",
            ),
            ChefVariation(
                title="Macro-Conditioned Ridge Ensemble",
                thesis="Ensemble Ridge predictions across 3 rolling window lengths (6M, 1Y, 3Y) weighted by recent OOS IC.",
                tweak="Combine fast adaptation with stable multi-year covariance priors.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Gu, Kelly & Xiu",
                year=2020,
                title="Empirical Asset Pricing via Machine Learning",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/hhaa009",
                takeaway="Landmark empirical benchmark comparing linear shrinkage, trees, and neural nets in cross-sectional equity prediction.",
            ),
            PaperReference(
                authors="López de Prado",
                year=2018,
                title="Advances in Financial Machine Learning (Purged K-Fold & Meta-Labeling)",
                venue="Wiley",
                url="https://onlinelibrary.wiley.com/doi/book/10.1002/9781119482086",
                takeaway="Establishes purged cross-validation, embargoing, and sample uniqueness for financial ML.",
            ),
            PaperReference(
                authors="Bailey & López de Prado",
                year=2014,
                title="The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality",
                venue="The Journal of Portfolio Management",
                url="https://doi.org/10.3905/jpm.2014.40.5.094",
                takeaway="Provides closed-form statistical adjustment for backtest multiple-testing bias.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="model",
                label="ML Estimator",
                options=[
                    {"value": "ridge", "label": "Ridge Regression (Linear)"},
                    {"value": "gbdt", "label": "HistGradientBoosting (Trees)"},
                ],
                default="ridge",
            ),
            ParamControl(
                key="reg",
                label="Regularization Strength",
                options=[
                    {"value": "high", "label": "High Reg (Anti-Overfit)"},
                    {"value": "low", "label": "Low Reg (Complex Fit)"},
                ],
                default="high",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for mt in ("ridge", "gbdt"):
        for reg in ("high", "low"):
            key = f"model={mt}|reg={reg}"
            w, diag = compute_ml_alpha_weights(prices, model_type=mt, regularization=reg)
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices.mean(axis=1), cost_bps=5.0, n_trials=4, start_date="2018-01-01"
            )
            extra[key] = {"mlDiagnostics": diag}

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_ml_alpha_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }
