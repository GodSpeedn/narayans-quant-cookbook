"""Chapter 1: Directional & Price-Action Alpha Strategies (#01, #02, #05, #14, #15)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from quant_cookbook.data.market_data import CURATED_UNIVERSES, load_ohlcv, load_prices
from quant_cookbook.engine.backtest import run_backtest, vol_target_weights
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
# 01. Momentum
# ---------------------------------------------------------------------------
def compute_momentum_weights(
    prices: pd.DataFrame,
    lookback: int = 252,
    skip_days: int = 21,
    top_k: int = 4,
    vol_scaled: bool = True,
) -> pd.DataFrame:
    """12-1M cross-sectional + time-series momentum with optional vol scaling."""
    # Signal uses strictly lagged prices up to t - skip_days vs t - lookback
    mom = prices.shift(skip_days) / prices.shift(lookback) - 1.0
    ranks = mom.rank(axis=1, ascending=False, method="first")
    long_mask = (ranks <= top_k) & (mom > 0.0)
    raw = long_mask.astype(float)
    row_sum = raw.sum(axis=1).replace(0.0, np.nan)
    weights = raw.div(row_sum, axis=0).fillna(0.0)
    # Rebalance monthly (month-end signal) to avoid daily noise churn
    monthly_mask = weights.index.to_series().dt.is_month_end
    weights = weights.where(monthly_mask).ffill().fillna(0.0)
    if vol_scaled:
        weights = vol_target_weights(weights, prices, target_vol=0.12, vol_window=20, max_leverage=1.5)
    return weights


def build_momentum() -> dict[str, Any]:
    prices, provenance = load_prices(CURATED_UNIVERSES["multi_asset"], cache_name="multi_asset")
    meta = StrategyMetadata(
        number="01",
        slug="momentum",
        title="Momentum",
        chapter="Directional & Price-Action Alpha",
        chapter_slug="directional",
        tagline="Ride persistent medium-term winners while skipping short-term reversal noise.",
        asset_class="Global Multi-Asset ETFs (SPY, QQQ, IWM, EFA, EEM, TLT, IEF, GLD, DBC, VNQ, HYG)",
        horizon="Monthly Rebalance (3–12M Lookback)",
        complexity="Core",
        math_tools=["Cross-Sectional Ranking", "12-1M Return Signal", "Inverse-Vol Scaling"],
        alpha_source="Behavioral under-reaction & institutional herding",
        capacity="High (>$10B across liquid ETFs/futures)",
        typical_turnover="Low–Moderate (~1.5x–3x/yr)",
        skew_profile="Negatively skewed (momentum crashes on sharp market rebounds)",
        key_failure_mode="Momentum crashes during violent V-shaped bear-market reversals (e.g. Mar 2009, Nov 2020)",
        lab_type="backtest_grid",
        intuition=[
            "Momentum exploits the empirical tendency of assets that outperformed over the past 3–12 months to continue outperforming over the next 1–3 months. Behavioral finance attributes this to investor under-reaction to new fundamentals (anchoring and confirmation bias), followed by delayed institutional capital flows and trend chasing.",
            "Crucially, classic equity and multi-asset momentum skips the most recent 1 month (21 trading days) to avoid short-term microstructure bid-ask bounce and liquidity-driven reversal, and applies volatility scaling to limit exposure during turbulent regime shifts.",
        ],
        math_blocks=[
            MathBlock(
                label="12-1M Formation Signal",
                latex=r"s_{i,t} = \frac{P_{i, t - \Delta_{\text{skip}}}}{P_{i, t - L}} - 1",
                explanation="Cumulative return over lookback L (e.g., 252 trading days) skipping the most recent month (21 days) to avoid short-term reversal.",
            ),
            MathBlock(
                label="Volatility-Managed Sizing",
                latex=r"w_{i,t} = \mathbb{I}\!\left[\text{rank}(s_{i,t}) \le K,\; s_{i,t} > 0\right] \cdot \frac{\sigma^*}{\hat{\sigma}_{p,t}}",
                explanation="Equal-weight top-K positive winners scaled dynamically by backward-looking realized portfolio volatility.",
            ),
        ],
        warnings=[
            "Momentum Crashes: Following deep bear markets, high-beta losers rebound violently while defensive winners lag—producing sharp left-tail drawdowns.",
            "Crowding Risk: Factor crowding compresses alpha and amplifies coordinated de-leveraging unwinds.",
            "Skip-Period Sensitivity: Dropping the 1-month skip in single stocks often mixes momentum with short-term mean reversion.",
        ],
        variations=[
            ChefVariation(
                title="Residual (Idiosyncratic) Momentum",
                thesis="Rank stocks by Fama-French / market-hedged alpha residuals rather than raw returns to eliminate beta-timing momentum crashes.",
                tweak="Regress rolling 36M returns on SPY/sectors and compute z-score of residual return.",
            ),
            ChefVariation(
                title="Dual Momentum (Absolute + Relative)",
                thesis="Require winners to beat both peers (relative) and T-bills/cash (absolute), rotating to Treasuries when risk assets trend down.",
                tweak="Already approximated via the s_{i,t} > 0 cash filter; combine with TLT safe-harbor fallback.",
            ),
            ChefVariation(
                title="Dynamic Crash Volatility Scaling",
                thesis="Scale exposure down faster when market volatility spikes, capturing Daniel & Moskowitz (2016) crash protection.",
                tweak="Multiply weights by min(1.5, sigma* / realized_vol_20d) evaluated on strictly lagged returns.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Jegadeesh & Titman",
                year=1993,
                title="Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency",
                venue="The Journal of Finance",
                url="https://doi.org/10.1111/j.1540-6261.1993.tb04702.x",
                takeaway="Foundational documentation of 3-to-12-month equity momentum persistence.",
            ),
            PaperReference(
                authors="Moskowitz, Ooi & Pedersen",
                year=2012,
                title="Time Series Momentum",
                venue="Journal of Financial Economics",
                url="https://www.sciencedirect.com/science/article/pii/S0304405X11002613",
                takeaway="Demonstrates time-series momentum across 58 liquid futures & FX contracts.",
            ),
            PaperReference(
                authors="Daniel & Moskowitz",
                year=2016,
                title="Momentum Crashes",
                venue="Journal of Financial Economics",
                url="https://doi.org/10.1016/j.jfineco.2015.12.002",
                takeaway="Explains panic-rebound momentum crashes and proposes dynamic vol-managed scaling.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="lookback",
                label="Lookback Window (L)",
                options=[
                    {"value": "126", "label": "6 Months (126d)"},
                    {"value": "252", "label": "12 Months (252d)"},
                ],
                default="252",
            ),
            ParamControl(
                key="top_k",
                label="Top Winners Held (K)",
                options=[
                    {"value": "3", "label": "Top 3"},
                    {"value": "5", "label": "Top 5"},
                ],
                default="3",
            ),
            ParamControl(
                key="vol_scaled",
                label="Vol-Managed Sizing",
                options=[
                    {"value": "1", "label": "On (12% Target)"},
                    {"value": "0", "label": "Off (Unscaled)"},
                ],
                default="1",
            ),
        ],
    )

    scenarios = {}
    for lb in (126, 252):
        for k in (3, 5):
            for vs in (1, 0):
                key = f"lookback={lb}|top_k={k}|vol_scaled={vs}"
                w = compute_momentum_weights(prices, lookback=lb, skip_days=21, top_k=k, vol_scaled=bool(vs))
                scenarios[key] = run_backtest(
                    prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=8, start_date="2017-06-01"
                )

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_momentum_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios)},
    }


# ---------------------------------------------------------------------------
# 02. Mean Reversion
# ---------------------------------------------------------------------------
def compute_mean_reversion_weights(
    prices: pd.DataFrame,
    window: int = 20,
    entry_z: float = 1.5,
    exit_z: float = 0.25,
) -> pd.DataFrame:
    """Bollinger / Ornstein-Uhlenbeck Z-score state-machine mean reversion."""
    ma = prices.rolling(window).mean()
    sd = prices.rolling(window).std().replace(0.0, np.nan)
    z = (prices - ma) / sd

    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    for col in prices.columns:
        pos = 0.0
        z_vals = z[col].to_numpy()
        out = np.zeros(len(z_vals))
        for i, val in enumerate(z_vals):
            if np.isnan(val):
                pos = 0.0
            elif pos == 0.0:
                if val <= -entry_z:
                    pos = 1.0
                elif val >= entry_z:
                    pos = -1.0
            elif pos > 0.0 and val >= -exit_z:
                pos = 0.0
            elif pos < 0.0 and val <= exit_z:
                pos = 0.0
            out[i] = pos
        weights[col] = out
    # Equal-risk across basket assets
    return weights / max(len(prices.columns), 1)


def build_mean_reversion() -> dict[str, Any]:
    prices, provenance = load_prices(["SPY", "QQQ", "IWM", "TLT", "GLD"], cache_name="mr_basket")
    meta = StrategyMetadata(
        number="02",
        slug="mean-reversion",
        title="Mean Reversion",
        chapter="Directional & Price-Action Alpha",
        chapter_slug="directional",
        tagline="Provide liquidity against short-term price overshoots toward equilibrium.",
        asset_class="Liquid ETFs & Mean-Reverting Spreads",
        horizon="Swing (2–15 Trading Days)",
        complexity="Core",
        math_tools=["Z-Score State Machine", "Ornstein-Uhlenbeck Half-Life", "Bollinger Bands"],
        alpha_source="Liquidity provision & short-horizon overreaction",
        capacity="Moderate (sensitive to spread & market impact)",
        typical_turnover="High (~15x–35x/yr)",
        skew_profile="Positive win rate (~60%), negative skew (rare large trend blowups)",
        key_failure_mode="Structural regime break / catching a falling knife during unhedged trends",
        lab_type="backtest_grid",
        intuition=[
            "Short-horizon prices frequently overshoot fair value when forced liquidations, ETF flows, or retail panic temporarily overwhelm order-book depth. Mean-reversion traders effectively act as multi-day liquidity providers, buying sharp dips and selling sharp spikes as inventory pressures dissipate.",
            "Using a hysteretic state machine (enter at |z| >= entry_z, exit only when z normalizes inside exit_z) dramatically cuts whipsaw turnover compared to naive threshold flipping.",
        ],
        math_blocks=[
            MathBlock(
                label="Ornstein-Uhlenbeck Dynamics",
                latex=r"dX_t = \theta(\mu - X_t)\,dt + \sigma\,dW_t, \qquad t_{1/2} = \frac{\ln 2}{\theta}",
                explanation="Continuous-time mean-reverting process whose half-life dictates optimal rolling lookback and holding horizon.",
            ),
            MathBlock(
                label="Hysteretic Z-Score Signal",
                latex=r"z_t = \frac{P_t - \hat{\mu}_{t,W}}{\hat{\sigma}_{t,W}}, \qquad \text{enter } \pm 1 \text{ if } |z_t| \ge z_{\text{in}},\; \text{exit if } |z_t| \le z_{\text{out}}",
                explanation="Requires prices to stretch past entry_z and mean-revert back inside exit_z before flattening.",
            ),
        ],
        warnings=[
            "Falling-Knife Tail Risk: Mean reversion sells into breakouts; without regime or stop filters, structural trend shifts cause severe drawdowns.",
            "Non-Stationarity: Assets that drift strongly in bull markets generate persistent short-side losses unless demeaned or traded relative to peers.",
            "Turnover Drag: High trade frequency makes net P&L highly sensitive to bid-ask spread and commission bps.",
        ],
        variations=[
            ChefVariation(
                title="Connors RSI(2) Short-Term Pullback",
                thesis="Enter long-only oversold pullbacks when RSI(2) < 10 exclusively above the 200-day SMA.",
                tweak="Gate short signals off in bull trends (P > SMA_200) to avoid shorting upward equity drift.",
            ),
            ChefVariation(
                title="OU Half-Life Adaptive Window",
                thesis="Estimate AR(1) coefficient phi daily and set rolling window W = round(2 * ln(2)/(-ln(phi))).",
                tweak="Filter out trades whenever estimated half-life exceeds 30 trading days.",
            ),
            ChefVariation(
                title="EWMA Volatility-Normalized Z-Score",
                thesis="Replace equal-weighted rolling moments with exponentially weighted mean/std to react faster after vol shocks.",
                tweak="Use span=W/2 for fast equilibrium tracking during regime transitions.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Lo & MacKinlay",
                year=1990,
                title="When Are Contrarian Profits Due to Stock Market Overreaction?",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/3.2.175",
                takeaway="Decomposes contrarian profits into cross-serial covariance vs. pure single-asset overreaction.",
            ),
            PaperReference(
                authors="Avellaneda & Lee",
                year=2010,
                title="Statistical Arbitrage in the U.S. Equities Market",
                venue="Quantitative Finance",
                url="https://doi.org/10.1080/14697680903124632",
                takeaway="Formalizes Ornstein-Uhlenbeck s-score thresholds for systematic mean reversion.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="window",
                label="Rolling Window (W)",
                options=[{"value": "15", "label": "15 Days"}, {"value": "30", "label": "30 Days"}],
                default="15",
            ),
            ParamControl(
                key="entry_z",
                label="Entry Z-Score",
                options=[{"value": "1.25", "label": "1.25σ"}, {"value": "1.75", "label": "1.75σ"}],
                default="1.75",
            ),
            ParamControl(
                key="exit_z",
                label="Exit Z-Score",
                options=[{"value": "0.0", "label": "0.0σ (Mean)"}, {"value": "0.5", "label": "0.5σ (Early)"}],
                default="0.0",
            ),
        ],
    )

    scenarios = {}
    for w_len in (15, 30):
        for ez in (1.25, 1.75):
            for xz in (0.0, 0.5):
                key = f"window={w_len}|entry_z={ez}|exit_z={xz}"
                w = compute_mean_reversion_weights(prices, window=w_len, entry_z=ez, exit_z=xz)
                scenarios[key] = run_backtest(
                    prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=8, start_date="2017-01-01"
                )

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_mean_reversion_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios)},
    }


# ---------------------------------------------------------------------------
# 05. Trend Following
# ---------------------------------------------------------------------------
def compute_trend_following_weights(
    prices: pd.DataFrame,
    fast_span: int = 20,
    slow_span: int = 120,
    target_vol: float = 0.12,
) -> pd.DataFrame:
    """Volatility-targeted multi-asset CTA EMA crossover trend follower."""
    fast_ema = prices.ewm(span=fast_span, adjust=False).mean()
    slow_ema = prices.ewm(span=slow_span, adjust=False).mean()
    vol = prices.pct_change().ewm(span=30, adjust=False).std() * np.sqrt(252)
    # Continuous trend strength normalized by asset volatility (risk-adjusted trend)
    raw_signal = (fast_ema - slow_ema) / (prices * vol.replace(0.0, np.nan))
    scaled_sig = np.tanh(raw_signal * 3.0).fillna(0.0)
    # Inverse-vol weighting per asset before portfolio vol targeting
    inv_vol = (1.0 / vol.replace(0.0, np.nan)).fillna(0.0)
    inv_vol = inv_vol.div(inv_vol.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)
    weights = scaled_sig * inv_vol
    return vol_target_weights(weights, prices, target_vol=target_vol, vol_window=20, max_leverage=2.0)


def build_trend_following() -> dict[str, Any]:
    prices, provenance = load_prices(
        ["SPY", "QQQ", "TLT", "IEF", "GLD", "DBC", "EFA", "EEM"], cache_name="trend_cta"
    )
    meta = StrategyMetadata(
        number="05",
        slug="trend-following",
        title="Trend Following",
        chapter="Directional & Price-Action Alpha",
        chapter_slug="directional",
        tagline="Capture multi-month macro trends across equities, rates, and commodities with crisis alpha.",
        asset_class="Multi-Asset Futures / ETFs (Equities, Bonds, Commodities, FX)",
        horizon="Medium–Long Term (1–6 Months)",
        complexity="Core",
        math_tools=["Exponential Moving Averages", "Tanh Signal Compression", "Volatility Targeting"],
        alpha_source="Macro policy inertia, slow institutional rebalancing & tail convexity",
        capacity="Very High (>$50B globally in CTA futures)",
        typical_turnover="Low (~2x–4x/yr)",
        skew_profile="Positively skewed ('Crisis Alpha' during sustained bear markets like 2022)",
        key_failure_mode="Choppy sideways range-bound markets generating repeated whipsaws",
        lab_type="backtest_grid",
        intuition=[
            "CTA Trend Following monitors directional drift across uncorrelated asset classes—equities, sovereign bonds, gold, and commodities—and takes both long and short positions scaled inversely by realized volatility.",
            "Because trends persist when central banks shift rate cycles or macro shocks unfold over months (like the 2022 bond/equity selloff), trend following naturally exhibits positive convexity ('crisis alpha'), acting as a portfolio diversifier when 60/40 portfolios suffer.",
        ],
        math_blocks=[
            MathBlock(
                label="Vol-Normalized Crossover",
                latex=r"s_{i,t} = \tanh\!\left(\alpha \cdot \frac{\text{EMA}_{\text{fast}}(P_{i,t}) - \text{EMA}_{\text{slow}}(P_{i,t})}{P_{i,t}\hat{\sigma}_{i,t}}\right)",
                explanation="Compresses volatility-adjusted trend strength smoothly into [-1, +1] to curb outlier spikes.",
            ),
            MathBlock(
                label="CTA Risk Parity Sizing",
                latex=r"w_{i,t} = \frac{s_{i,t} / \hat{\sigma}_{i,t}}{\sum_j 1/\hat{\sigma}_{j,t}} \cdot \min\!\left(L_{\max},\frac{\sigma^*}{\hat{\sigma}_{p,t}}\right)",
                explanation="Balances risk contribution across commodities, bonds, and equities regardless of asset volatility.",
            ),
        ],
        warnings=[
            "Whipsaw Bleeding: Sideways, mean-reverting macro regimes slowly erode capital via false breakout signals.",
            "V-Shaped Reversals: Flash crashes and abrupt central-bank pivots hit slow moving averages before positions flip.",
            "Interest-Rate Carry Drag: Shorting positive-carry assets requires overcoming yield/roll drag.",
        ],
        variations=[
            ChefVariation(
                title="Multi-Speed Ensemble (Fast + Medium + Slow)",
                thesis="Blend 3 crossover pairs (8/24, 16/64, 32/128) to smooth turnover and reduce single-lookback luck.",
                tweak="Average tanh signals across 3 horizons before portfolio vol targeting.",
            ),
            ChefVariation(
                title="Long-Only Defensive Equity + Bond Trend",
                thesis="Convert CTA signals to long-only cash-rotating rules for tax-advantaged or long-only mandates.",
                tweak="Clamp negative signals to 0 and park idle weight in short-duration T-bills (SHY/BIL).",
            ),
            ChefVariation(
                title="Kalman Adaptive Trend Slope",
                thesis="Estimate local linear velocity via a Kalman filter rather than fixed-lag EMAs.",
                tweak="Use state [level, slope] with adaptive observation noise proportional to ATR.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Hurst, Ooi & Pedersen",
                year=2017,
                title="A Century of Evidence on Trend-Following Investing",
                venue="The Journal of Portfolio Management",
                url="https://doi.org/10.3905/jpm.2017.44.1.015",
                takeaway="Validates positive risk-adjusted trend performance and crisis alpha across 1880–2016.",
            ),
            PaperReference(
                authors="Baltas & Kosowski",
                year=2013,
                title="Momentum Strategies in Futures Markets and Trend-following Funds",
                venue="SSRN / EDHEC-Risk",
                url="https://doi.org/10.2139/ssrn.1968996",
                takeaway="Examines capacity, volatility estimators, and rebalancing frequency in CTA portfolios.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="fast_span",
                label="Fast EMA Span",
                options=[{"value": "15", "label": "Fast (15d)"}, {"value": "30", "label": "Medium (30d)"}],
                default="15",
            ),
            ParamControl(
                key="slow_span",
                label="Slow EMA Span",
                options=[{"value": "90", "label": "90 Days"}, {"value": "150", "label": "150 Days"}],
                default="90",
            ),
            ParamControl(
                key="target_vol",
                label="Portfolio Vol Target",
                options=[{"value": "0.1", "label": "10% Vol"}, {"value": "0.15", "label": "15% Vol"}],
                default="0.1",
            ),
        ],
    )

    scenarios = {}
    for fs in (15, 30):
        for ss in (90, 150):
            for tv in (0.10, 0.15):
                key = f"fast_span={fs}|slow_span={ss}|target_vol={tv}"
                w = compute_trend_following_weights(prices, fast_span=fs, slow_span=ss, target_vol=tv)
                scenarios[key] = run_backtest(
                    prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=8, start_date="2017-01-01"
                )

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_trend_following_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios)},
    }


# ---------------------------------------------------------------------------
# 14. Intraday Reversal
# ---------------------------------------------------------------------------
def run_intraday_gap_reversal(
    ohlcv_spy: pd.DataFrame,
    ohlcv_qqq: pd.DataFrame,
    gap_z_threshold: float = 1.0,
    fade_direction: str = "fade",
    cost_bps: float = 2.0,
) -> dict[str, Any]:
    """Backtest overnight gap fade (open-to-close intraday reversal) vs holding overnight."""
    # Align SPY and QQQ OHLCV bars
    common_idx = ohlcv_spy.index.intersection(ohlcv_qqq.index)
    spy = ohlcv_spy.loc[common_idx]
    qqq = ohlcv_qqq.loc[common_idx]

    frames = {"SPY": spy, "QQQ": qqq}
    port_gross = pd.Series(0.0, index=common_idx)
    turnovers = pd.Series(0.0, index=common_idx)

    for sym, df in frames.items():
        prev_close = df["Close"].shift(1)
        overnight_ret = (df["Open"] / prev_close - 1.0).fillna(0.0)
        intraday_ret = (df["Close"] / df["Open"] - 1.0).fillna(0.0)
        # Strictly lagged rolling gap volatility up to yesterday's gap (shift(1))
        gap_vol = overnight_ret.shift(1).rolling(20, min_periods=10).std().replace(0.0, np.nan)
        gap_z = (overnight_ret / gap_vol).fillna(0.0)

        if fade_direction == "fade":
            # Signal observed at Open_t (strictly prior to Open->Close_t return!)
            pos = np.where(gap_z.abs() >= gap_z_threshold, -np.sign(gap_z), 0.0)
        else:
            pos = np.where(gap_z.abs() >= gap_z_threshold, np.sign(gap_z), 0.0)

        pos_s = pd.Series(pos, index=common_idx) * 0.5  # 50% per ETF
        # Enter at Open_t, exit at Close_t -> round-trip turnover is 2 * |pos| on active days
        port_gross += pos_s * intraday_ret
        turnovers += pos_s.abs() * 2.0

    bench_ret = spy["Close"].pct_change().fillna(0.0)
    return {
        "gross_returns": port_gross,
        "turnover": turnovers,
        "benchmark_returns": bench_ret,
        "cost_bps": cost_bps,
    }


def build_intraday_reversal() -> dict[str, Any]:
    spy_df, prov1 = load_ohlcv("SPY")
    qqq_df, prov2 = load_ohlcv("QQQ")
    provenance = prov1 if prov1 == prov2 else f"{prov1}/{prov2}"

    meta = StrategyMetadata(
        number="14",
        slug="intraday-reversal",
        title="Intraday Reversal",
        chapter="Directional & Price-Action Alpha",
        chapter_slug="directional",
        tagline="Fade extreme overnight opening gaps caused by retail imbalances and dealer hedging.",
        asset_class="Index ETFs (SPY, QQQ Open-to-Close)",
        horizon="Intraday (Open-to-Close Single Session)",
        complexity="Intermediate",
        math_tools=["Overnight vs. Intraday Decomposition", "Gap Z-Score", "Slippage Breakeven Analysis"],
        alpha_source="Opening auction order imbalances & tug-of-war liquidity shock",
        capacity="Low–Moderate (auction liquidity & slippage bound)",
        typical_turnover="Very High (~120x–250x/yr — round-trip daily)",
        skew_profile="High turnover; fragile net edge if execution slippage > 3–5 bps",
        key_failure_mode="Transaction costs and opening-spread slippage rapidly destroy thin gross intraday alpha",
        lab_type="backtest_grid",
        intuition=[
            "Equity returns behave dramatically differently overnight (close-to-open) versus intraday (open-to-close). Retail market-on-open orders, news reactions, and overnight futures hedging create opening auction dislocations that frequently partially revert during regular trading hours.",
            "This recipe tests fading large overnight gaps at the cash open and closing flat at the market close—and uses the Transaction Cost slider to expose how violently high-turnover intraday edges erode once realistic spread + slippage exceed even 5 bps.",
        ],
        math_blocks=[
            MathBlock(
                label="Overnight–Intraday Return Split",
                latex=r"r^{\text{gap}}_t = \frac{O_t}{C_{t-1}} - 1, \qquad r^{\text{day}}_t = \frac{C_t}{O_t} - 1",
                explanation="Decomposes daily return cleanly; decision at Open_t relies solely on O_t and historical close data <= t-1.",
            ),
            MathBlock(
                label="Gap Fade Execution Rule",
                latex=r"w_t = -\operatorname{sgn}\!\left(r^{\text{gap}}_t\right)\cdot \mathbb{I}\!\left(\frac{|r^{\text{gap}}_t|}{\hat{\sigma}^{\text{gap}}_{t-1}} \ge z_{\text{th}}\right), \qquad r^{\text{net}}_t = w_t r^{\text{day}}_t - 2|w_t|c",
                explanation="Pays full round-trip execution cost 2|w_t|c on every active session because positions flatten before close.",
            ),
        ],
        warnings=[
            "Cost Sensitivity: With ~200 round-trips per year, just 5 bps of slippage wipes out 20% of annualized gross return!",
            "Macro News Continuation: Fading gaps driven by CPI, FOMC, or earnings shocks carries severe adverse selection.",
            "Opening Auction Execution: Paper open prices ignore real market-impact slippage in the first 60 seconds.",
        ],
        variations=[
            ChefVariation(
                title="First-30-Minute VWAP Reversal",
                thesis="Wait 30 minutes for institutional price discovery instead of fading immediately at the noisy 9:30 auction.",
                tweak="Measure excess move from prior close to 10:00 AM against 20-day ATR before entering.",
            ),
            ChefVariation(
                title="Long-Only Overnight Hold vs. Intraday Fade",
                thesis="Lou, Polk & Skouras (2019) document that most equity risk premium accrues overnight while intraday drifts flat/mean-reverting.",
                tweak="Hold long overnight and allocate selectively intraday only on extreme negative gap z < -1.5.",
            ),
            ChefVariation(
                title="VIX-Gated Gap Fade",
                thesis="Pause gap fading when VIX > 30 so systemic crisis gap-downs do not get caught in cascades.",
                tweak="Require VIX_{t-1} < 28 before entering contrarian long gap fades.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Lou, Polk & Skouras",
                year=2019,
                title="A Tug of War: Overnight Versus Intraday Expected Returns",
                venue="Journal of Financial Economics",
                url="https://doi.org/10.1016/j.jfineco.2019.03.011",
                takeaway="Establishes persistent client-heterogeneity divergence between overnight and intraday returns.",
            ),
            PaperReference(
                authors="Nagel",
                year=2012,
                title="Evaporating Liquidity",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/hhs066",
                takeaway="Connects short-term reversal returns directly to liquidity provision and market maker risk bearing.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="gap_z",
                label="Gap Z-Score Threshold",
                options=[{"value": "0.75", "label": "0.75σ (Frequent)"}, {"value": "1.25", "label": "1.25σ (Selective)"}],
                default="1.25",
            ),
            ParamControl(
                key="mode",
                label="Gap Signal Mode",
                options=[{"value": "fade", "label": "Fade Gap (Reversal)"}, {"value": "follow", "label": "Follow Gap (Momentum)"}],
                default="fade",
            ),
        ],
    )

    from quant_cookbook.engine.backtest import BacktestResult
    from quant_cookbook.metrics.performance import drawdown_series

    scenarios = {}
    for gz in (0.75, 1.25):
        for mode in ("fade", "follow"):
            res_dict = run_intraday_gap_reversal(spy_df, qqq_df, gap_z_threshold=gz, fade_direction=mode)
            gross = res_dict["gross_returns"]
            turn = res_dict["turnover"]
            bench = res_dict["benchmark_returns"]
            # Trim to 2017+
            mask = gross.index >= pd.Timestamp("2017-01-01")
            gross = gross.loc[mask]
            turn = turn.loc[mask]
            bench = bench.loc[mask]
            dummy_w = pd.DataFrame({"INTRA": turn * 0.5}, index=gross.index)
            net = gross - turn * (5.0 / 10_000.0)
            bt = BacktestResult(
                gross_returns=gross,
                net_returns=net,
                benchmark_returns=bench,
                effective_weights=dummy_w,
                turnover=turn,
                equity_curve=(1.0 + net).cumprod(),
                benchmark_curve=(1.0 + bench).cumprod(),
                drawdown=drawdown_series(net),
                cost_bps=5.0,
                borrow_bps_annual=0.0,
                periods_per_year=252,
                n_trials=4,
            )
            scenarios[f"gap_z={gz}|mode={mode}"] = bt

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": ["SPY", "QQQ"],
        "code": extract_source_code(run_intraday_gap_reversal),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios)},
    }


# ---------------------------------------------------------------------------
# 15. Breakout Trading
# ---------------------------------------------------------------------------
def compute_breakout_weights(
    prices: pd.DataFrame,
    channel_window: int = 55,
    exit_window: int = 20,
    atr_squeeze_filter: bool = True,
) -> pd.DataFrame:
    """Donchian Channel breakout with volatility contraction filter & trailing exit."""
    upper = prices.rolling(channel_window).max().shift(1)
    lower = prices.rolling(channel_window).min().shift(1)
    exit_low = prices.rolling(exit_window).min().shift(1)
    exit_high = prices.rolling(exit_window).max().shift(1)

    vol_short = prices.pct_change().rolling(15).std()
    vol_long = prices.pct_change().rolling(90).std()
    vol_ok = (vol_short <= vol_long * 1.15) if atr_squeeze_filter else pd.DataFrame(True, index=prices.index, columns=prices.columns)

    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    for col in prices.columns:
        px = prices[col].to_numpy()
        up = upper[col].to_numpy()
        lo = lower[col].to_numpy()
        ex_l = exit_low[col].to_numpy()
        ex_h = exit_high[col].to_numpy()
        ok = vol_ok[col].to_numpy()
        pos = 0.0
        out = np.zeros(len(px))
        for i in range(len(px)):
            if np.isnan(up[i]) or np.isnan(ex_l[i]):
                pos = 0.0
            elif pos == 0.0:
                if bool(ok[i]):
                    if px[i] > up[i]:
                        pos = 1.0
                    elif px[i] < lo[i]:
                        pos = -1.0
            elif pos > 0.0 and px[i] < ex_l[i]:
                pos = 0.0
            elif pos < 0.0 and px[i] > ex_h[i]:
                pos = 0.0
            out[i] = pos
        weights[col] = out

    weights = weights / max(len(prices.columns), 1)
    return vol_target_weights(weights, prices, target_vol=0.12, vol_window=20, max_leverage=1.5)


def build_breakout_trading() -> dict[str, Any]:
    prices, provenance = load_prices(["SPY", "QQQ", "GLD", "USO", "TLT", "DBC"], cache_name="breakout")
    meta = StrategyMetadata(
        number="15",
        slug="breakout-trading",
        title="Breakout Trading",
        chapter="Directional & Price-Action Alpha",
        chapter_slug="directional",
        tagline="Enter directional expansions out of volatility squeezes using Donchian channel breakouts.",
        asset_class="Liquid Macro ETFs (Equities, Gold, Oil, Bonds, Commodities)",
        horizon="Swing–Position (2–10 Weeks)",
        complexity="Core",
        math_tools=["Donchian Price Channels", "Volatility Compression Filter", "Asymmetric Trailing Exit"],
        alpha_source="Range-bound equilibrium breakouts & stop-run order cascades",
        capacity="High across index futures, FX, and commodity ETFs",
        typical_turnover="Low–Moderate (~4x–8x/yr)",
        skew_profile="Low win rate (~38%–45%), high positive skew (small stops, large trend winners)",
        key_failure_mode="False breakouts ('bull/bear traps') during range-bound choppy regimes",
        lab_type="backtest_grid",
        intuition=[
            "Prices often coil inside tight consolidation ranges as buyers and sellers reach temporary equilibrium and implied/realized volatility compresses. When new information tips the balance, stop-loss orders clustered just outside the range trigger cascading momentum.",
            "Classic Turtle-style Donchian breakout systems accept a sub-50% win rate in exchange for highly asymmetric payoff profiles: tight trailing exits cut losers quickly while asymmetric channel exits let winners run.",
        ],
        math_blocks=[
            MathBlock(
                label="Donchian Channel Boundaries",
                latex=r"U_{t,N} = \max_{1 \le k \le N} P_{t-k}, \qquad L_{t,N} = \min_{1 \le k \le N} P_{t-k}",
                explanation="Strictly lagged N-day high/low breakout bounds evaluated prior to current close.",
            ),
            MathBlock(
                label="Volatility Contraction Filter",
                latex=r"\text{Enter if } \left(P_t > U_{t,N} \;\lor\; P_t < L_{t,N}\right) \;\land\; \hat{\sigma}_{t,15} \le 1.15\,\hat{\sigma}_{t,90}",
                explanation="Filters out exhausted late-stage breakouts that occur after volatility has already spiked.",
            ),
        ],
        warnings=[
            "Low Win-Rate Psychology: Expect 55%+ losing trades; profitability depends entirely on cutting false breakouts fast.",
            "Slippage at Stop Levels: Clustered market orders around obvious highs/lows cause adverse fill slippage.",
            "Over-Fitted Lookbacks: Classic 20/55 Turtle rules degrade in crowded equity indices without multi-asset diversification.",
        ],
        variations=[
            ChefVariation(
                title="Opening Range Breakout (ORB) Intraday",
                thesis="Define the high/low over the first 5–30 minutes of trading and trade high-RVOL breakouts intraday.",
                tweak="Require Relative Volume > 1.5x before entering opening-range expansions.",
            ),
            ChefVariation(
                title="Bollinger-Keltner Volatility Squeeze",
                thesis="Enter breakouts only immediately after Bollinger Bands compress inside Keltner ATR Channels.",
                tweak="Trigger breakout signal only within 5 bars of squeeze release.",
            ),
            ChefVariation(
                title="Chandelier ATR Trailing Exit",
                thesis="Replace N-day opposite-channel exits with HighestHigh - k * ATR(14) for smoother profit lock-in.",
                tweak="Adapt k between 2.5x and 3.5x ATR based on asset trendiness.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Brock, Lakonishok & LeBaron",
                year=1992,
                title="Simple Technical Trading Rules and the Stochastic Properties of Stock Returns",
                venue="The Journal of Finance",
                url="https://doi.org/10.1111/j.1540-6261.1992.tb04681.x",
                takeaway="Landmark empirical test of range-breakout and moving-average rules vs. null models.",
            ),
            PaperReference(
                authors="Faber",
                year=2007,
                title="A Quantitative Approach to Tactical Asset Allocation",
                venue="The Journal of Wealth Management",
                url="https://doi.org/10.3905/jwm.2007.674809",
                takeaway="Demonstrates drawdown mitigation via systematic multi-asset trend/breakout timing.",
            ),
        ],
        param_controls=[
            ParamControl(
                key="channel",
                label="Breakout Channel (N)",
                options=[{"value": "20", "label": "Fast (20d/10d)"}, {"value": "55", "label": "Turtle (55d/20d)"}],
                default="55",
            ),
            ParamControl(
                key="squeeze",
                label="Volatility Squeeze Filter",
                options=[{"value": "1", "label": "On (Vol <= 1.15x LT)"}, {"value": "0", "label": "Off (Pure Breakout)"}],
                default="1",
            ),
        ],
    )

    scenarios = {}
    for ch, ex in ((20, 10), (55, 20)):
        for sq in (1, 0):
            key = f"channel={ch}|squeeze={sq}"
            w = compute_breakout_weights(prices, channel_window=ch, exit_window=ex, atr_squeeze_filter=bool(sq))
            scenarios[key] = run_backtest(
                prices, w, benchmark_prices=prices["SPY"], cost_bps=5.0, n_trials=4, start_date="2017-01-01"
            )

    return {
        "meta": meta,
        "provenance": provenance,
        "universe": list(prices.columns),
        "code": extract_source_code(compute_breakout_weights),
        "labData": {"scenarios": serialize_backtest_scenarios(scenarios)},
    }
