"""Chapter 4: Market Microstructure & Execution Strategies (#06, #12, #20)."""

from __future__ import annotations

from typing import Any

from quant_cookbook.data.microstructure import (
    almgren_chriss_trajectory,
    simulate_avellaneda_stoikov,
    simulate_l2_order_flow,
)
from quant_cookbook.strategies.base import (
    ChefVariation,
    MathBlock,
    PaperReference,
    StrategyMetadata,
    extract_source_code,
)


# ---------------------------------------------------------------------------
# 06. Market Making
# ---------------------------------------------------------------------------
def run_market_making_episode(
    gamma: float = 0.10,
    kappa: float = 1.5,
    sigma: float = 2.0,
    max_inventory: int = 20,
) -> dict[str, Any]:
    """Run Avellaneda-Stoikov optimal quoting episode with inventory skew."""
    return simulate_avellaneda_stoikov(
        n_steps=280,
        gamma=gamma,
        kappa=kappa,
        sigma=sigma,
        max_inventory=max_inventory,
        seed=42,
    )


def build_market_making() -> dict[str, Any]:
    meta = StrategyMetadata(
        number="06",
        slug="market-making",
        title="Market Making",
        chapter="Microstructure & Execution",
        chapter_slug="microstructure",
        tagline="Quote bid-ask liquidity while dynamically skewing prices to control inventory risk.",
        asset_class="Limit Order Book Microstructure (Simulated Poisson Tick Stream)",
        horizon="Ultra-Short / Millisecond–Minute",
        complexity="Advanced",
        math_tools=["Avellaneda-Stoikov HJB Control", "Reservation Price", "Poisson Arrival Intensity"],
        alpha_source="Bid-ask spread capture net of adverse selection & inventory risk",
        capacity="High across electronic market makers; constrained by tick speed & toxic flow",
        typical_turnover="Extreme (hundreds to thousands of round-trips per day)",
        skew_profile="High Sharpe in balanced flow; sharp drawdowns when hit by informed directional sweeps",
        key_failure_mode="Adverse selection ('getting run over' by toxic informed order flow)",
        lab_type="market_making",
        intuition=[
            "Market makers stand ready to buy at the bid and sell at the ask, earning the bid-ask spread for providing continuous immediacy. Their core tension is balancing spread capture against inventory risk: holding excessive long or short inventory exposes the book to mid-price drift.",
            "In the Avellaneda-Stoikov (2008) model, the market maker computes a subjective reservation price skewed away from current inventory—lowering both bid and ask when long to attract buyers and deter sellers—while widening optimal spread when volatility or risk aversion increases.",
        ],
        math_blocks=[
            MathBlock(
                label="Reservation (Indifference) Price",
                latex=r"r(s, q, t) = s - q \gamma \sigma^2 (T - t)",
                explanation="Shifts fair value downward when holding positive inventory q > 0, skewing quotes to offload risk.",
            ),
            MathBlock(
                label="Optimal Bid–Ask Spread",
                latex=r"\delta^a + \delta^b = \gamma\sigma^2(T-t) + \frac{2}{\gamma}\ln\!\left(1 + \frac{\gamma}{\kappa}\right)",
                explanation="Balances inventory variance penalty gamma*sigma^2 against order-book fill elasticity kappa.",
            ),
        ],
        warnings=[
            "Adverse Selection: Informed institutional sweeps pick off stale quotes right before mid-price jumps.",
            "Queue Priority & Latency: Real exchange fills depend on FIFO queue position and co-located round-trip latency.",
            "Simulated Microstructure: Live demo uses a stochastic Poisson arrival simulator rather than raw nanosecond exchange PCAP.",
        ],
        variations=[
            ChefVariation(
                title="Guéant-Lehalle Inventory-Bounded Quoting",
                thesis="Solve the HJB ODE with hard inventory bounds [-Q, +Q] so spreads asymmetrically widen as inventory nears limits.",
                tweak="Use asymptotic finite-inventory matrix exponential solution from Guéant et al. (2013).",
            ),
            ChefVariation(
                title="Microprice-Anchored Quoting",
                thesis="Center quotes around the L2 Order-Book Imbalance microprice instead of raw mid-price to dodge toxic flow.",
                tweak="Replace s_t with Stoikov (2018) Markovian microprice estimator.",
            ),
            ChefVariation(
                title="VPIN Toxicity Quote Widening",
                thesis="Automatically widen half-spread or pull passive quotes whenever real-time VPIN flow toxicity breaches the 90th percentile.",
                tweak="Multiply half-spread by (1 + alpha * max(0, VPIN - VPIN_crit)).",
            ),
        ],
        papers=[
            PaperReference(
                authors="Avellaneda & Stoikov",
                year=2008,
                title="High-frequency trading in a limit order book",
                venue="Quantitative Finance",
                url="https://doi.org/10.1080/14697680701381228",
                takeaway="Foundational stochastic-control derivation of reservation price and optimal quoting spread.",
            ),
            PaperReference(
                authors="Stoikov",
                year=2018,
                title="The micro-price: a high-frequency estimator of future prices",
                venue="Quantitative Finance",
                url="https://doi.org/10.1080/14697688.2018.1489139",
                takeaway="Constructs martingale short-horizon fair price conditioned on bid/ask imbalance.",
            ),
        ],
        param_controls=[],
    )

    return {
        "meta": meta,
        "provenance": "simulated_poisson_lob",
        "universe": ["Simulated L1/L2 Continuous Double Auction"],
        "code": extract_source_code(run_market_making_episode),
        "labData": {"baseline": run_market_making_episode()},
    }


# ---------------------------------------------------------------------------
# 12. Order-Flow Signals
# ---------------------------------------------------------------------------
def run_order_flow_replay(
    ofi_threshold: float = 0.28,
    vpin_cutoff: float = 0.72,
    horizon: int = 5,
) -> dict[str, Any]:
    """Evaluate L2 Order Book Imbalance, Microprice, and VPIN toxicity filtering."""
    return simulate_l2_order_flow(
        n_events=360,
        ofi_threshold=ofi_threshold,
        vpin_cutoff=vpin_cutoff,
        horizon=horizon,
        seed=108,
    )


def build_order_flow_signals() -> dict[str, Any]:
    meta = StrategyMetadata(
        number="12",
        slug="order-flow-signals",
        title="Order-Flow Signals",
        chapter="Microstructure & Execution",
        chapter_slug="microstructure",
        tagline="Predict sub-second price pressure from L2 order-book imbalance, microprice, and VPIN toxicity.",
        asset_class="L2 Limit Order Book Tick Replay (Simulated Microstructure)",
        horizon="Tick / Seconds",
        complexity="Advanced",
        math_tools=["Order Book Imbalance (OBI)", "Weighted Microprice", "VPIN Flow Toxicity"],
        alpha_source="Supply/demand queue asymmetry & informed institutional order splitting",
        capacity="Low–Moderate (microstructure latency sensitive)",
        typical_turnover="Very High (tick-level signal horizon)",
        skew_profile="High directional hit rate over short horizons; vulnerable to spoofing & latency races",
        key_failure_mode="Quote stuffing / spoofing illusions & crossing half-spreads faster than alpha decays",
        lab_type="order_flow",
        intuition=[
            "Before a trade even prints, the resting Limit Order Book reveals near-term price pressure: if 1,200 shares sit on the best bid while only 120 remain on the best ask, aggressive buyers or cancellations are likely to lift the ask next.",
            "Combining Order-Book Imbalance (OBI) and volume-weighted Microprice with VPIN (Volume-Synchronized Probability of Informed Trading) helps distinguish benign liquidity imbalances from toxic one-way institutional sweeps.",
        ],
        math_blocks=[
            MathBlock(
                label="Order-Book Imbalance & Microprice",
                latex=r"\rho_t = \frac{V^b_t - V^a_t}{V^b_t + V^a_t}, \qquad P^{\text{micro}}_t = \frac{P^b_t V^a_t + P^a_t V^b_t}{V^b_t + V^a_t}",
                explanation="Shifts fair price closer to the thinner side of the top-of-book quote.",
            ),
            MathBlock(
                label="VPIN Flow Toxicity Metric",
                latex=r"\text{VPIN}_t = \frac{\sum_{\tau=1}^{n} |V^B_\tau - V^S_\tau|}{\sum_{\tau=1}^{n} (V^B_\tau + V^S_\tau)}",
                explanation="Measures order-flow imbalance across equal-volume buckets to flag toxic informed trading waves.",
            ),
        ],
        warnings=[
            "Spoofing & Fleeting Quotes: Resting depth can vanish milliseconds before an order arrives ('ghost liquidity').",
            "Spread Crossing Cost: Signals predicting < 1 tick of drift lose money if executed via market orders.",
            "Simulated Tick Stream: Live interactive replay uses calibrated latent informed-flow dynamics.",
        ],
        variations=[
            ChefVariation(
                title="Cont-Kukanov-Stoikov Multi-Level OFI",
                thesis="Measure net signed changes in bid/ask queue sizes across levels 1–5 (additions, cancellations, executions).",
                tweak="Regress 1-second mid-price changes on multi-level OFI vectors.",
            ),
            ChefVariation(
                title="Hawkes Self-Exciting Trade Clustering",
                thesis="Model buy and sell market-order arrivals as coupled Hawkes point processes to forecast momentum bursts.",
                tweak="Track asymmetric buy-vs-sell branching intensity lambda_B(t) - lambda_S(t).",
            ),
            ChefVariation(
                title="Queue-Reactive Passive Posting",
                thesis="Instead of crossing the spread on OFI signals, join the thick queue side passively to earn spread + drift.",
                tweak="Post limit orders when OBI confirms protective queue backing.",
            ),
        ],
        papers=[
            PaperReference(
                authors="Cont, Kukanov & Stoikov",
                year=2014,
                title="The Price Impact of Order Book Events",
                venue="Journal of Financial Econometrics",
                url="https://doi.org/10.1093/jjfinec/nbt003",
                takeaway="Demonstrates strong linear relation between Order Flow Imbalance (OFI) and short-term price changes.",
            ),
            PaperReference(
                authors="Easley, López de Prado & O'Hara",
                year=2012,
                title="Flow Toxicity and Liquidity in a High-frequency World",
                venue="The Review of Financial Studies",
                url="https://doi.org/10.1093/rfs/hhs053",
                takeaway="Introduces VPIN in volume-time to detect toxic order flow prior to liquidity crashes.",
            ),
            PaperReference(
                authors="Stoikov",
                year=2018,
                title="The micro-price: a high-frequency estimator of future prices",
                venue="Quantitative Finance",
                url="https://doi.org/10.1080/14697688.2018.1489139",
                takeaway="Derives state-dependent microprice from L1 imbalance and spread.",
            ),
        ],
        param_controls=[],
    )

    return {
        "meta": meta,
        "provenance": "simulated_l2_order_flow",
        "universe": ["Simulated L2 Limit Order Book"],
        "code": extract_source_code(run_order_flow_replay),
        "labData": {"baseline": run_order_flow_replay()},
    }


# ---------------------------------------------------------------------------
# 20. Execution Algorithms
# ---------------------------------------------------------------------------
def run_execution_schedule(
    total_shares: float = 100_000.0,
    horizon_steps: int = 20,
    risk_aversion: float = 2e-6,
) -> dict[str, Any]:
    """Compute Almgren-Chriss optimal implementation-shortfall trajectory vs TWAP."""
    return almgren_chriss_trajectory(
        total_shares=total_shares,
        horizon_steps=horizon_steps,
        risk_aversion=risk_aversion,
    )


def build_execution_algorithms() -> dict[str, Any]:
    meta = StrategyMetadata(
        number="20",
        slug="execution-algorithms",
        title="Execution Algorithms",
        chapter="Microstructure & Execution",
        chapter_slug="microstructure",
        tagline="Minimize Implementation Shortfall by balancing market impact against price volatility risk.",
        asset_class="Institutional Parent Order Execution (TWAP, VWAP & Almgren-Chriss)",
        horizon="Intraday Execution Horizon (T Slices)",
        complexity="Intermediate",
        math_tools=["Almgren-Chriss Mean-Variance Control", "Permanent & Temporary Impact", "TWAP / VWAP Benchmarks"],
        alpha_source="Slippage reduction & alpha preservation during portfolio rebalancing",
        capacity="Universal (essential infrastructure for every systematic fund)",
        typical_turnover="N/A — executes parent orders from upstream alpha strategies",
        skew_profile="Trades off deterministic market impact against timing-variance uncertainty",
        key_failure_mode="Static schedules signaling predictable footprints to predatory HFT liquidity seekers",
        lab_type="execution",
        intuition=[
            "Generating alpha on paper is meaningless if trading a large parent order moves the market against you. Execution too fast incurs steep temporary market impact; trading too slowly exposes unexecuted inventory to adverse price drift and volatility.",
            "Almgren & Chriss (2001) solve this classic mean-variance execution tradeoff in closed form: as urgency / risk aversion (lambda) rises, the optimal schedule front-loads execution exponentially relative to flat TWAP.",
        ],
        math_blocks=[
            MathBlock(
                label="Implementation Shortfall Objective",
                latex=r"\min_{\{n_k\}} \;\mathbb{E}[\text{IS}] + \lambda\,\text{Var}[\text{IS}], \qquad \mathbb{E}[\text{IS}] = \frac{1}{2}\gamma X^2 + \eta \sum_{k=1}^T \left(\frac{n_k}{\tau}\right)^2",
                explanation="Balances permanent impact (gamma), quadratic temporary impact (eta), and holding variance across T slices.",
            ),
            MathBlock(
                label="Closed-Form Almgren-Chriss Trajectory",
                latex=r"x_j = X \cdot \frac{\sinh\!\big(\kappa(T - j)\big)}{\sinh(\kappa T)}, \qquad \cosh(\kappa\tau) = 1 + \frac{\lambda\sigma^2\tau^2}{2\eta}",
                explanation="Collapses smoothly to linear TWAP as lambda -> 0 and front-loads exponentially as urgency kappa grows.",
            ),
        ],
        warnings=[
            "Intraday Volume U-Shape: Pure TWAP ignores higher open/close liquidity; real equities require VWAP U-curve weighting.",
            "Predatory Footprint Detection: Deterministic slice intervals can be spotted and front-run by HFT flow trackers.",
            "Information Leakage in Dark Pools: Routing aggressively across lit and dark venues risks adverse selection.",
        ],
        variations=[
            ChefVariation(
                title="Intraday U-Curve VWAP Schedule",
                thesis="Scale execution rate proportionally to expected historical volume profile V_t (high at Open/Close, low at midday).",
                tweak="Evaluate Almgren-Chriss in volume-clock time instead of wall-clock time.",
            ),
            ChefVariation(
                title="Adaptive Percentage-of-Volume (POV) with Alpha Tilt",
                thesis="Slow down buying when short-term Order-Book Imbalance turns unfavorable and accelerate when liquidity pools.",
                tweak="Modulate baseline participation rate +/- 30% using microprice signal.",
            ),
            ChefVariation(
                title="Reinforcement Learning Child-Order Placement",
                thesis="Learn dynamic limit-vs-market child order routing policies from L2 queue states.",
                tweak="Optimize expected Implementation Shortfall via tabular/DQN state over [inventory, time_left, spread, OBI].",
            ),
        ],
        papers=[
            PaperReference(
                authors="Almgren & Chriss",
                year=2001,
                title="Optimal Execution of Portfolio Transactions",
                venue="The Journal of Risk",
                url="https://doi.org/10.21314/JOR.2001.041",
                takeaway="Derives the foundational efficient frontier of expected execution cost vs. cost variance.",
            ),
            PaperReference(
                authors="Bertsimas & Lo",
                year=1998,
                title="Optimal Control of Execution Costs",
                venue="Journal of Financial Markets",
                url="https://doi.org/10.1016/S1386-4181(97)00012-8",
                takeaway="Introduces dynamic programming formulation for multi-period optimal liquidation.",
            ),
        ],
        param_controls=[],
    )

    return {
        "meta": meta,
        "provenance": "analytical_almgren_chriss",
        "universe": ["Single Parent Order Execution Model"],
        "code": extract_source_code(run_execution_schedule),
        "labData": {"baseline": run_execution_schedule()},
    }
