"""Chapter 3: Derivatives, Volatility & Event-Driven Strategies (#07, #10, #11)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from quant_cookbook.data.market_data import CURATED_UNIVERSES, load_prices
from quant_cookbook.data.microstructure import bsm_greeks, bsm_price, simulate_event_study_panel
from quant_cookbook.engine.backtest import BacktestResult
from quant_cookbook.metrics.performance import drawdown_series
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
# 07. Event-Driven (PEAD Event Study + Idiosyncratic Earnings Shock Backtest)
# ---------------------------------------------------------------------------
def compute_event_driven_pead(
    prices: pd.DataFrame,
    shock_z_thresh: float = 2.2,
    hold_days: int = 15,
) -> tuple[BacktestResult, dict[str, Any]]:
    """Detect idiosyncratic shock events (>|2.2| sigma vs SPY) and ride post-event drift."""
    rets = prices.pct_change().fillna(0.0)
    mkt = rets.mean(axis=1)
    idio = rets.sub(mkt, axis=0)
    idio_std = idio.rolling(60, min_periods=20).std().shift(1).replace(0.0, np.nan)
    shock_z = (idio / idio_std).fillna(0.0)

    # Event-triggered holding matrix: enter day after shock for `hold_days`
    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    for col in prices.columns:
        z_arr = shock_z[col].to_numpy()
        w_arr = np.zeros(len(z_arr))
        i = 60
        while i < len(z_arr):
            if abs(z_arr[i]) >= shock_z_thresh:
                dir_sign = 1.0 if z_arr[i] > 0 else -1.0
                end = min(i + hold_days, len(z_arr))
                w_arr[i:end] += dir_sign
                i = end  # non-overlapping event hold
            else:
                i += 1
        weights[col] = w_arr

    # Cap gross leverage to 1.0
    abs_sum = weights.abs().sum(axis=1).clip(lower=1.0)
    weights = weights.div(abs_sum, axis=0)

    from quant_cookbook.engine.backtest import run_backtest

    bt = run_backtest(
        prices,
        weights,
        benchmark_prices=prices.mean(axis=1),
        cost_bps=5.0,
        n_trials=4,
        start_date="2017-01-01",
    )
    event_panel = simulate_event_study_panel(n_events=160, window_pre=10, window_post=hold_days, seed=77)
    return bt, event_panel


def build_event_driven() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["equities"], cache_name="equities")
    meta = StrategyMetadata(
        number="07",
        slug="event-driven",
        title="Event-Driven",
        chapter="Derivatives, Volatility & Events",
        chapter_slug="derivatives-events",
        tagline="Capture Post-Earnings Announcement Drift (PEAD) & corporate-event spread payoffs.",
        asset_class="Single-Name US Equities (Corporate Catalyst Events)",
        horizon="Event Window (5–30 Trading Days)",
        complexity="Intermediate",
        math_tools=["Cumulative Abnormal Return (CAR)", "Standardized Unexpected Earnings", "Event Study Windows"],
        alpha_source="Institutional analyst revision lag & deal-completion risk premia",
        capacity="Moderate ($200M–$2B depending on catalyst liquidity)",
        typical_turnover="Moderate (~6x–12x/yr)",
        skew_profile="PEAD is positively skewed; Merger Arbitrage exhibits short-put deal-break tail risk",
        key_failure_mode="Crowded deal breaks (antitrust blocks) or fading idiosyncratic guidance reversals",
        lab_type="event_study",
        intuition=[
            "Event-driven quants focus on discrete corporate catalysts—quarterly earnings surprises, M&A announcements, index rebalances, and share buybacks—where institutional mandates or risk limits slow price adjustment.",
            "In Post-Earnings Announcement Drift (PEAD), stocks beating consensus expectations continue drifting upward for 15–45 days as analysts revise forward estimates and mutual funds gradually accumulate positions.",
        ],
        math_blocks=[
            MathBlock(
                label="Cumulative Abnormal Return (CAR)",
                latex=r"\text{AR}_{i,\tau} = r_{i,\tau} - \hat{\beta}_i r_{m,\tau}, \qquad \text{CAR}_i(\tau_1, \tau_2) = \sum_{\tau=\tau_1}^{\tau_2} \text{AR}_{i,\tau}",
                explanation="Measures market-adjusted cumulative excess drift across relative event days tau around catalyst date tau = 0.",
            ),
            MathBlock(
                label="Standardized Idiosyncratic Surprise",
                latex=r"z^{\text{event}}_{i,t} = \frac{r_{i,t} - \bar{r}_{m,t}}{\hat{\sigma}^{\text{idio}}_{i,t-1}}, \qquad \text{hold } [t+1, t+H]",
                explanation="Triggers directional drift positions following extreme >2 sigma idiosyncratic catalyst shocks.",
            ),
        ],
        warnings=[
            "Merger Arb Short-Put Risk: Mitchell & Pulvino (2001) proved merger arbitrage behaves like selling OTM market puts during recessions.",
            "Index Inclusion Decay: Front-running S&P 500 additions has compressed sharply as passive liquidity desks anticipate changes.",
            "Earnings Noise Proxy: Price-shock proxies mix true earnings surprises with M&A/FDA/litigation news.",
        ],
        variations=[
            ChefVariation(
                title="Merger Arbitrage Cash-Deal Spread",
                thesis="Buy target stock at P_t < P_offer and earn annualized spread when probability of antitrust clearance is mispriced.",
                tweak="Size deal positions by (Expected Spread) / (Downside Deal-Break Gap).",
            ),
            ChefVariation(
                title="Russell / S&P Index Rebalance Front-Run",
                thesis="Provide liquidity around forced passive index-fund MOC rebalance imbalances.",
                tweak="Trade announcement-to-effective-date spread and unwind at rebalance close.",
            ),
            ChefVariation(
                title="NLP Earnings-Call Tone Surprise",
                thesis="Combine quantitative EPS surprise with FinBERT sentiment delta from Q&A transcripts.",
                tweak="Filter out beats accompanied by cautious management guidance tone.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Bernard & Thomas",
                year=1989,
                title="Post-Earnings-Announcement Drift: Delayed Price Response or Risk Premium?",
                venue="Journal of Accounting Research",
                url="https://doi.org/10.2307/2491062",
                takeaway="Establishes delayed market price response to standardized earnings surprises (SUE).",
            ),
            PaperReference(
                authors="Mitchell & Pulvino",
                year=2001,
                title="Characteristics of Risk and Return in Risk Arbitrage",
                venue="The Journal of Finance",
                url="https://doi.org/10.1111/0022-1082.00401",
                takeaway="Shows merger arbitrage carries nonlinear crash exposure akin to uncovered index puts.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="shock_z",
                label="Surprise Shock Threshold",
                options=[{"value": "2.0", "label": "2.0σ (Broader)"}, {"value": "2.6", "label": "2.6σ (Extreme)"}],
                default="2.0",
            ),
            ParamControl(
                key="hold_days",
                label="Post-Event Hold Window",
                options=[{"value": "15", "label": "15 Days"}, {"value": "30", "label": "30 Days"}],
                default="15",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for sz in (2.0, 2.6):
        for hd in (15, 30):
            key = f"shock_z={sz}|hold_days={hd}"
            bt, panel = compute_event_driven_pead(prices, shock_z_thresh=sz, hold_days=hd)
            scenarios[key] = bt
            extra[key] = {"eventStudy": panel}

    return {
        "meta": meta,
        "provenance": f"{provenance} + simulated PEAD CAR curve",
        "universe": list(prices.columns),
        "code": extract_source_code(compute_event_driven_pead),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 10. Volatility Arbitrage (VRP + Delta-Hedged Gamma Scalping)
# ---------------------------------------------------------------------------
def compute_vrp_strategy(
    spy_vix_prices: pd.DataFrame,
    vrp_threshold: float = 0.03,
    mode: str = "short_vrp",
) -> tuple[BacktestResult, list[dict[str, Any]]]:
    """Trade the Volatility Risk Premium (VIX vs. realized 21d SPY volatility) via delta-hedged variance proxy."""
    spy = spy_vix_prices["SPY"]
    vix = spy_vix_prices["^VIX"] / 100.0  # annualized implied vol decimal
    spy_ret = spy.pct_change().fillna(0.0)
    rv_21 = spy_ret.rolling(21).std() * np.sqrt(252)
    vrp_spread = (vix - rv_21).shift(1).fillna(0.0)  # strictly lagged signal!

    # Synthetic 1-month delta-hedged variance swap / straddle daily P&L proxy:
    # Short variance earns (IV^2 - RV_daily^2) * vega_scale; Long gamma earns opposite
    daily_rv_sq = (spy_ret**2) * 252.0
    iv_sq_lag = (vix.shift(1).fillna(vix.iloc[0])) ** 2
    # Scale variance spread into realistic portfolio-return units (~10% vol)
    short_var_ret = (iv_sq_lag - daily_rv_sq) * 0.20

    if mode == "short_vrp":
        pos = np.where(vrp_spread >= vrp_threshold, 1.0, 0.25)
        strat_gross = pd.Series(pos, index=spy.index) * short_var_ret
    else:  # adaptive long/short vol timing
        pos = np.where(vrp_spread >= vrp_threshold, 1.0, np.where(vrp_spread < -0.01, -0.75, 0.0))
        strat_gross = pd.Series(pos, index=spy.index) * short_var_ret

    pos_s = pd.Series(pos, index=spy.index)
    turnover = pos_s.diff().abs().fillna(0.0)
    # Include daily delta-hedging re-balance friction
    hedge_fric = pos_s.abs() * 0.00015
    gross_adj = strat_gross - hedge_fric
    net = gross_adj - turnover * (5.0 / 10_000.0)

    mask = spy.index >= pd.Timestamp("2017-01-01")
    gross_adj = gross_adj.loc[mask]
    net = net.loc[mask]
    turnover = turnover.loc[mask]
    bench = spy_ret.loc[mask]
    dummy_w = pd.DataFrame({"VRP_EXPOSURE": pos_s.loc[mask]}, index=gross_adj.index)

    bt = BacktestResult(
        gross_returns=gross_adj,
        net_returns=net,
        benchmark_returns=bench,
        effective_weights=dummy_w,
        turnover=turnover,
        equity_curve=(1.0 + net).cumprod(),
        benchmark_curve=(1.0 + bench).cumprod(),
        drawdown=drawdown_series(net),
        cost_bps=5.0,
        borrow_bps_annual=0.0,
        periods_per_year=252,
        n_trials=4,
    )

    # Compact VRP spread history for interactive display
    vrp_df = pd.DataFrame({"iv": vix * 100.0, "rv": rv_21 * 100.0, "vrp": (vix - rv_21) * 100.0}).dropna()
    vrp_df = vrp_df.loc[vrp_df.index >= pd.Timestamp("2017-01-01")]
    step = max(1, len(vrp_df) // 180)
    vrp_series = [
        {
            "date": dt.strftime("%Y-%m-%d"),
            "iv": round(float(row["iv"]), 2),
            "rv": round(float(row["rv"]), 2),
            "vrp": round(float(row["vrp"]), 2),
        }
        for dt, row in vrp_df.iloc[::step].iterrows()
    ]
    return bt, vrp_series


def build_volatility_arbitrage() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["volatility"], cache_name="volatility")
    meta = StrategyMetadata(
        number="10",
        slug="volatility-arbitrage",
        title="Volatility Arbitrage",
        chapter="Derivatives, Volatility & Events",
        chapter_slug="derivatives-events",
        tagline="Harvest the Implied-vs-Realized Volatility Risk Premium (VRP) with delta hedging.",
        asset_class="Equity Index Volatility (SPY Realized vs. ^VIX Implied)",
        horizon="Daily Delta-Hedged (21d Variance Horizon)",
        complexity="Advanced",
        math_tools=["Delta-Hedged Gamma Scalping", "Variance Risk Premium", "BSM Greek Neutralization"],
        alpha_source="Structural demand for crash insurance inflating option implied volatility",
        capacity="High (index options & VIX futures/variance swaps)",
        typical_turnover="Daily delta-hedging (~15x–30x notional churn)",
        skew_profile="Strong steady carry interrupted by extreme volatility spikes (e.g., Feb 2018 Volmageddon, Mar 2020)",
        key_failure_mode="Unbounded jump-diffusion variance losses when delta hedging breaks down in market gaps",
        lab_type="volatility_arb",
        intuition=[
            "Equity index options consistently trade at an implied volatility higher than subsequent realized volatility—the Volatility Risk Premium (VRP)—because asset managers systematically overpay for portfolio crash protection.",
            "Delta-hedging a short option or variance position isolates pure volatility mispricing: the trader collects theta/variance carry if realized variance stays below implied variance, while paying quadratic gamma losses during sudden market jumps.",
        ],
        math_blocks=[
            MathBlock(
                label="Delta-Hedged Gamma–Theta P&L",
                latex=r"d\Pi_t \approx \frac{1}{2}\Gamma S_t^2 \left[\left(\frac{dS_t}{S_t}\right)^2 - \sigma_{\text{imp}}^2\,dt\right]",
                explanation="Fundamental BSM hedging identity: delta-neutral option P&L depends strictly on realized squared returns vs. implied variance.",
            ),
            MathBlock(
                label="Variance Risk Premium Signal",
                latex=r"\text{VRP}_t = \text{VIX}_t - \hat{\sigma}^{\text{RV}}_{t,21}, \qquad w_t = \text{sgn}(\text{VRP}_{t-1})\;\text{gated by threshold}",
                explanation="Enters short-variance carry selectively when implied premium richly compensates crash tail risk.",
            ),
        ],
        warnings=[
            "Volmageddon Tail Risk: Short-variance strategies suffered >80% losses in Feb 2018 and Mar 2020 during violent gamma squeezes.",
            "Discrete Hedging Error: Gap openings prevent continuous delta hedging, turning gamma convexity against short-vol books.",
            "Model Proxy Note: Backtest models daily delta-hedged variance swap P&L from real ^VIX and SPY returns.",
        ],
        variations=[
            ChefVariation(
                title="Dispersion Trading (Index vs. Constituents)",
                thesis="Sell expensive index implied volatility while buying cheaper single-stock option variance to hedge systemic tail risk.",
                tweak="Trade correlation risk premium across SPX vs. top-30 constituents.",
            ),
            ChefVariation(
                title="VIX Futures Term-Structure Carry",
                thesis="Short front-month VIX futures when VIX curve is in steep contango (>5%), flipping long in backwardation.",
                tweak="Gate exposure using VIX/VIX3M ratio < 0.92.",
            ),
            ChefVariation(
                title="HAR-RV Realized Volatility Forecasting",
                thesis="Forecast future realized vol using daily/weekly/monthly Heterogeneous Autoregressive (HAR) regression.",
                tweak="Replace trailing 21d RV with HAR-RV forecast inside VRP spread.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Bakshi & Kapadia",
                year=2003,
                title="Delta-Hedged Gains and the Negative Market Volatility Risk Premium",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/hhg002",
                takeaway="Proves negative volatility risk premium directly from delta-hedged S&P option returns.",
            ),
            PaperReference(
                authors="Carr & Madan",
                year=1998,
                title="Towards a Theory of Volatility Trading",
                venue="Risk Books",
                url="https://www.researchgate.net/publication/2350925_Towards_a_Theory_of_Volatility_Trading",
                takeaway="Derives static option replication of log-contracts and exact variance swap valuation.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="vrp_thresh",
                label="Min VRP Spread",
                options=[{"value": "0.02", "label": "2.0 vol pts"}, {"value": "0.05", "label": "5.0 vol pts"}],
                default="0.02",
            ),
            ParamControl(
                key="mode",
                label="VRP Regime Mode",
                options=[
                    {"value": "short_vrp", "label": "Always Short VRP (Scaled)"},
                    {"value": "adaptive", "label": "Two-Sided VRP Timing"},
                ],
                default="adaptive",
            ),
        ],
    )

    scenarios = {}
    extra = {}
    for vt in (0.02, 0.05):
        for md in ("short_vrp", "adaptive"):
            key = f"vrp_thresh={vt}|mode={md}"
            bt, vrp_series = compute_vrp_strategy(prices, vrp_threshold=vt, mode=md)
            scenarios[key] = bt
            extra[key] = {"vrpSeries": vrp_series}

    return {
        "meta": meta,
        "provenance": f"{provenance} (real SPY & ^VIX variance spread)",
        "universe": ["SPY", "^VIX"],
        "code": extract_source_code(compute_vrp_strategy),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios, extra_per_scenario=extra)},
    }


# ---------------------------------------------------------------------------
# 11. Options Strategies (Multi-Leg Payoffs & Greeks Workbench)
# ---------------------------------------------------------------------------
def build_options_payoff_surface(
    spot: float = 100.0,
    iv: float = 0.22,
    dte_days: int = 30,
    rate: float = 0.04,
) -> dict[str, Any]:
    """Compute BSM payoff curves and Greeks across canonical multi-leg option structures."""
    t_years = max(dte_days, 1) / 365.0
    spots = np.linspace(spot * 0.78, spot * 1.22, 45)
    presets = {}

    structures = {
        "iron_condor": [
            {"type": "put", "strike": 90.0, "qty": 1.0},
            {"type": "put", "strike": 95.0, "qty": -1.0},
            {"type": "call", "strike": 105.0, "qty": -1.0},
            {"type": "call", "strike": 110.0, "qty": 1.0},
        ],
        "long_straddle": [
            {"type": "call", "strike": 100.0, "qty": 1.0},
            {"type": "put", "strike": 100.0, "qty": 1.0},
        ],
        "bull_call_spread": [
            {"type": "call", "strike": 98.0, "qty": 1.0},
            {"type": "call", "strike": 106.0, "qty": -1.0},
        ],
        "long_butterfly": [
            {"type": "call", "strike": 94.0, "qty": 1.0},
            {"type": "call", "strike": 100.0, "qty": -2.0},
            {"type": "call", "strike": 106.0, "qty": 1.0},
        ],
    }

    for name, legs in structures.items():
        entry_cost = sum(
            leg["qty"] * bsm_price(spot, leg["strike"], t_years, rate, iv, leg["type"])
            for leg in legs
        )
        greeks_now = {"delta": 0.0, "gamma": 0.0, "vega": 0.0, "theta": 0.0}
        for leg in legs:
            g = bsm_greeks(spot, leg["strike"], t_years, rate, iv, leg["type"])
            for k in greeks_now:
                greeks_now[k] += leg["qty"] * g[k]

        curve = []
        for s_val in spots:
            expiry_val = sum(
                leg["qty"] * bsm_price(float(s_val), leg["strike"], 1e-7, rate, iv, leg["type"])
                for leg in legs
            )
            mtm_val = sum(
                leg["qty"] * bsm_price(float(s_val), leg["strike"], t_years, rate, iv, leg["type"])
                for leg in legs
            )
            curve.append(
                {
                    "spot": round(float(s_val), 2),
                    "expiryPnl": round(expiry_val - entry_cost, 3),
                    "t0Pnl": round(mtm_val - entry_cost, 3),
                }
            )
        presets[name] = {
            "entryCost": round(entry_cost, 3),
            "greeks": {k: round(v, 4) for k, v in greeks_now.items()},
            "curve": curve,
        }
    return presets


def build_options_strategies() -> dict[str, Any]:
    meta = StrategyMetadata(
        number="11",
        slug="options-strategies",
        title="Options Strategies",
        chapter="Derivatives, Volatility & Events",
        chapter_slug="derivatives-events",
        tagline="Shape non-linear convexity, income, and tail-risk payoffs using multi-leg BSM Greeks.",
        asset_class="Equity & Index Options (BSM Analytical Workbench)",
        horizon="Option Expiration Cycle (7–60 DTE)",
        complexity="Intermediate",
        math_tools=["Black-Scholes-Merton PDE", "First/Second-Order Greeks", "Multi-Leg Payoff Engineering"],
        alpha_source="Skew mispricing, structured convexity, and risk-transfer income",
        capacity="High in liquid SPX / SPY / QQQ option chains",
        typical_turnover="Expiration-cycle rolls (monthly/weekly)",
        skew_profile="Customizable (Iron Condor = short vol/range; Straddle = long convexity)",
        key_failure_mode="Pin risk, volatility crush/expansion shocks, and wide multi-leg bid-ask spreads",
        lab_type="options",
        intuition=[
            "Unlike linear spot or futures positions, options allow quants to engineer virtually any payoff profile over future spot price, realized volatility, and time decay.",
            "Combining strikes and expirations lets a book isolate desired exposures—such as earning bounded theta income inside an Iron Condor, targeting pure direction with capped risk in a Bull Call Spread, or capturing explosive move convexity via a Long Straddle.",
        ],
        math_blocks=[
            MathBlock(
                label="Black-Scholes-Merton Pricing",
                latex=r"C(S,t) = S\Phi(d_1) - Ke^{-r\tau}\Phi(d_2), \qquad d_{1,2} = \frac{\ln(S/K) + (r \pm \tfrac{1}{2}\sigma^2)\tau}{\sigma\sqrt{\tau}}",
                explanation="Closed-form European option valuation linking spot S, strike K, time tau, rate r, and implied vol sigma.",
            ),
            MathBlock(
                label="Taylor Expansion of Option P&L",
                latex=r"\Delta V \approx \Delta\,\delta S + \tfrac{1}{2}\Gamma\,(\delta S)^2 + \Theta\,\delta t + \mathcal{V}\,\delta\sigma",
                explanation="Decomposes portfolio risk cleanly across directional Delta, convexity Gamma, time decay Theta, and volatility sensitivity Vega.",
            ),
        ],
        warnings=[
            "Volatility Skew Neglect: Constant-sigma BSM ignores real-market implied volatility skew across OTM puts and calls.",
            "Multi-Leg Execution Friction: Crossing bid-ask spreads on 4-leg Iron Condors can consume 15%–25% of expected edge.",
            "Pin & Assignment Risk: Short strikes near expiration face sudden gamma spikes and dividend/early-exercise risk.",
        ],
        variations=[
            ChefVariation(
                title="Systematic Cash-Secured Put-Write (PUT Index)",
                thesis="Continuously sell 30-day ATM/slightly-OTM index puts collateralized by T-bills to harvest equity & VRP premia.",
                tweak="Roll monthly at delta = -0.30 with strict drawdown stop.",
            ),
            ChefVariation(
                title="Calendar Spread Term-Structure Play",
                thesis="Sell expensive short-dated front-month event vol while buying cheaper back-month vol at the same strike.",
                tweak="Exploit earnings/FOMC front-month IV kink before event crush.",
            ),
            ChefVariation(
                title="Tail-Risk Put-Ratio Backspread",
                thesis="Finance 2x far-OTM long puts by selling 1x near-ATM put for cheap crash convexity.",
                tweak="Target net-zero upfront debit with explosive payoff below -15% market shocks.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Black & Scholes",
                year=1973,
                title="The Pricing of Options and Corporate Liabilities",
                venue="Journal of Political Economy",
                url="https://doi.org/10.1086/260062",
                takeaway="Derives dynamic replication argument and foundational BSM pricing PDE.",
            ),
            PaperReference(
                authors="Merton",
                year=1973,
                title="Theory of Rational Option Pricing",
                venue="The Bell Journal of Economics and Management Science",
                url="https://doi.org/10.2307/3003143",
                takeaway="Generalizes option bounds, continuous dividends, and no-arbitrage pricing.",
            ),
        ],
        param_controls=[],
    )

    return {
        "meta": meta,
        "provenance": "analytical_bsm_engine",
        "universe": ["SPX / SPY Option Chain Model"],
        "code": extract_source_code(build_options_payoff_surface),
        "labData": {"presets": build_options_payoff_surface()},
    }
