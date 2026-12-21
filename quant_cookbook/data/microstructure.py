"""Deterministic microstructure, options pricing, and execution engines."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm


def bsm_price(
    spot: float,
    strike: float,
    t_years: float,
    rate: float,
    vol: float,
    option_type: str = "call",
) -> float:
    """Black-Scholes-Merton European option price."""
    if t_years <= 1e-8:
        intrinsic = max(spot - strike, 0.0) if option_type == "call" else max(strike - spot, 0.0)
        return float(intrinsic)
    vol = max(vol, 1e-6)
    sqrt_t = math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * vol * vol) * t_years) / (vol * sqrt_t)
    d2 = d1 - vol * sqrt_t
    if option_type == "call":
        return float(spot * norm.cdf(d1) - strike * math.exp(-rate * t_years) * norm.cdf(d2))
    return float(strike * math.exp(-rate * t_years) * norm.cdf(-d2) - spot * norm.cdf(-d1))


def bsm_greeks(
    spot: float,
    strike: float,
    t_years: float,
    rate: float,
    vol: float,
    option_type: str = "call",
) -> dict[str, float]:
    """Return exact Black-Scholes-Merton price and first/second-order Greeks."""
    price = bsm_price(spot, strike, t_years, rate, vol, option_type)
    if t_years <= 1e-8:
        itm = (spot > strike) if option_type == "call" else (spot < strike)
        delta = (1.0 if option_type == "call" else -1.0) if itm else 0.0
        return {"price": price, "delta": delta, "gamma": 0.0, "vega": 0.0, "theta": 0.0, "rho": 0.0}

    vol = max(vol, 1e-6)
    sqrt_t = math.sqrt(t_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * vol * vol) * t_years) / (vol * sqrt_t)
    d2 = d1 - vol * sqrt_t
    pdf_d1 = float(norm.pdf(d1))
    disc = math.exp(-rate * t_years)

    delta = float(norm.cdf(d1)) if option_type == "call" else float(norm.cdf(d1) - 1.0)
    gamma = float(pdf_d1 / (spot * vol * sqrt_t))
    vega = float(spot * pdf_d1 * sqrt_t / 100.0)  # per 1% vol move
    if option_type == "call":
        theta = float(
            (-(spot * pdf_d1 * vol) / (2.0 * sqrt_t) - rate * strike * disc * norm.cdf(d2)) / 365.0
        )
        rho = float(strike * t_years * disc * norm.cdf(d2) / 100.0)
    else:
        theta = float(
            (-(spot * pdf_d1 * vol) / (2.0 * sqrt_t) + rate * strike * disc * norm.cdf(-d2)) / 365.0
        )
        rho = float(-strike * t_years * disc * norm.cdf(-d2) / 100.0)
    return {
        "price": round(price, 6),
        "delta": round(delta, 6),
        "gamma": round(gamma, 6),
        "vega": round(vega, 6),
        "theta": round(theta, 6),
        "rho": round(rho, 6),
    }


def simulate_avellaneda_stoikov(
    n_steps: int = 300,
    dt: float = 1.0 / 300.0,
    s0: float = 100.0,
    sigma: float = 2.0,
    gamma: float = 0.1,
    kappa: float = 1.5,
    arrival_a: float = 140.0,
    max_inventory: int = 20,
    seed: int = 42,
) -> dict[str, Any]:
    """Simulate Avellaneda-Stoikov (2008) optimal market making with inventory control."""
    rng = np.random.default_rng(seed)
    mid = s0
    cash = 0.0
    inventory = 0
    rows = []
    fills = 0

    for step in range(n_steps):
        t_rem = max(1.0 - step * dt, dt)
        reservation_price = mid - inventory * gamma * (sigma**2) * t_rem
        optimal_spread = gamma * (sigma**2) * t_rem + (2.0 / gamma) * math.log(1.0 + gamma / kappa)
        half_spread = 0.5 * optimal_spread

        bid = reservation_price - half_spread
        ask = reservation_price + half_spread
        delta_bid = max(mid - bid, 0.0)
        delta_ask = max(ask - mid, 0.0)

        prob_bid = min(arrival_a * math.exp(-kappa * delta_bid) * dt, 0.95)
        prob_ask = min(arrival_a * math.exp(-kappa * delta_ask) * dt, 0.95)

        if inventory < max_inventory and rng.random() < prob_bid:
            inventory += 1
            cash -= bid
            fills += 1
        if inventory > -max_inventory and rng.random() < prob_ask:
            inventory -= 1
            cash += ask
            fills += 1

        pnl = cash + inventory * mid
        rows.append(
            {
                "step": step,
                "mid": round(mid, 4),
                "bid": round(bid, 4),
                "ask": round(ask, 4),
                "reservation": round(reservation_price, 4),
                "inventory": int(inventory),
                "pnl": round(pnl, 4),
            }
        )
        mid += sigma * math.sqrt(dt) * float(rng.normal())

    pnls = pd.Series([r["pnl"] for r in rows])
    diffs = pnls.diff().dropna()
    sharpe = float((diffs.mean() / diffs.std()) * math.sqrt(n_steps)) if diffs.std() > 1e-12 else 0.0
    return {
        "series": rows,
        "summary": {
            "finalPnl": round(float(pnls.iloc[-1]), 2),
            "fills": fills,
            "maxAbsInventory": int(max(abs(r["inventory"]) for r in rows)),
            "episodeSharpe": round(sharpe, 2),
            "avgSpread": round(float(np.mean([r["ask"] - r["bid"] for r in rows])), 4),
        },
    }


def simulate_l2_order_flow(
    n_events: int = 400,
    ofi_threshold: float = 0.28,
    vpin_cutoff: float = 0.72,
    horizon: int = 5,
    seed: int = 108,
) -> dict[str, Any]:
    """Simulate L2 order book imbalance (OFI), microprice, and VPIN toxicity."""
    rng = np.random.default_rng(seed)
    mid = 100.0
    rows = []
    # Latent informed order flow state creates persistent order book imbalance
    latent_flow = 0.0
    buy_vol_buf: list[float] = []
    sell_vol_buf: list[float] = []

    mids = []
    imbalances = []
    vpins = []

    for i in range(n_events):
        latent_flow = 0.72 * latent_flow + float(rng.normal(0.0, 0.45))
        bid_size = float(np.clip(500 + 260 * latent_flow + rng.normal(0, 90), 50, 1500))
        ask_size = float(np.clip(500 - 260 * latent_flow + rng.normal(0, 90), 50, 1500))
        imbalance = (bid_size - ask_size) / (bid_size + ask_size)
        spread = 0.02 + 0.03 * min(abs(latent_flow), 2.0)
        best_bid = mid - 0.5 * spread
        best_ask = mid + 0.5 * spread
        microprice = (best_bid * ask_size + best_ask * bid_size) / (bid_size + ask_size)

        buy_vol = max(10.0, 100.0 + 70.0 * max(latent_flow, -1.2) + rng.normal(0, 20))
        sell_vol = max(10.0, 100.0 - 70.0 * min(latent_flow, 1.2) + rng.normal(0, 20))
        buy_vol_buf.append(buy_vol)
        sell_vol_buf.append(sell_vol)
        if len(buy_vol_buf) > 20:
            buy_vol_buf.pop(0)
            sell_vol_buf.pop(0)
        vpin = float(
            sum(abs(b - s) for b, s in zip(buy_vol_buf, sell_vol_buf))
            / max(sum(b + s for b, s in zip(buy_vol_buf, sell_vol_buf)), 1e-6)
        )

        # Next-tick mid price reacts to true latent order flow + noise
        mid_next = mid + 0.018 * imbalance + 0.012 * latent_flow + float(rng.normal(0, 0.012))
        mids.append(mid)
        imbalances.append(imbalance)
        vpins.append(vpin)
        rows.append(
            {
                "tick": i,
                "mid": round(mid, 4),
                "microprice": round(microprice, 4),
                "imbalance": round(imbalance, 4),
                "vpin": round(vpin, 4),
                "bidSize": round(bid_size, 1),
                "askSize": round(ask_size, 1),
            }
        )
        mid = mid_next

    # Evaluate directional strategy trading on OFI filtered by VPIN toxicity
    equity = 1.0
    trades = 0
    correct = 0
    eq_series = []
    for i in range(n_events - horizon):
        imb = imbalances[i]
        vpin = vpins[i]
        pos = 0.0
        if abs(imb) >= ofi_threshold and vpin <= vpin_cutoff:
            pos = 1.0 if imb > 0 else -1.0
            trades += 1
        fwd_ret = (mids[i + horizon] - mids[i]) / mids[i]
        pnl_step = pos * fwd_ret / horizon - (0.00002 if pos != 0 else 0.0)
        if pos != 0 and pos * fwd_ret > 0:
            correct += 1
        equity *= 1.0 + pnl_step
        eq_series.append(
            {
                "tick": rows[i]["tick"],
                "mid": rows[i]["mid"],
                "microprice": rows[i]["microprice"],
                "imbalance": rows[i]["imbalance"],
                "vpin": rows[i]["vpin"],
                "equity": round(equity, 5),
            }
        )

    return {
        "series": eq_series,
        "summary": {
            "finalEquity": round(equity, 4),
            "signalsTriggered": trades,
            "directionalHitRate": round(correct / max(trades, 1), 4),
            "avgVpin": round(float(np.mean(vpins)), 4),
        },
    }


def almgren_chriss_trajectory(
    total_shares: float = 100_000.0,
    horizon_steps: int = 20,
    risk_aversion: float = 2e-6,
    sigma: float = 0.35,
    eta_temp: float = 2.5e-6,
    gamma_perm: float = 2.5e-7,
) -> dict[str, Any]:
    """Compute closed-form Almgren-Chriss (2001) optimal execution schedule vs TWAP."""
    tau = 1.0
    kappa_tilde = (risk_aversion * (sigma**2)) / max(eta_temp, 1e-12)
    kappa = math.acosh(1.0 + 0.5 * kappa_tilde * (tau**2))

    steps = np.arange(horizon_steps + 1)
    if kappa < 1e-6:
        ac_inventory = total_shares * (1.0 - steps / horizon_steps)
    else:
        ac_inventory = total_shares * (
            np.sinh(kappa * (horizon_steps - steps)) / np.sinh(kappa * horizon_steps)
        )
    twap_inventory = total_shares * (1.0 - steps / horizon_steps)

    ac_trades = -np.diff(ac_inventory)
    twap_trades = -np.diff(twap_inventory)

    def _shortfall_stats(trades: np.ndarray, inventory: np.ndarray) -> tuple[float, float]:
        # Expected shortfall (permanent + temporary cost) & variance of execution cost
        perm_cost = 0.5 * gamma_perm * (total_shares**2)
        temp_cost = float(eta_temp * np.sum((trades / tau) ** 2))
        expected_cost = perm_cost + temp_cost
        variance = float((sigma**2) * tau * np.sum(inventory[1:] ** 2))
        return expected_cost, math.sqrt(variance)

    ac_exp, ac_std = _shortfall_stats(ac_trades, ac_inventory)
    tw_exp, tw_std = _shortfall_stats(twap_trades, twap_inventory)

    schedule = []
    for t in range(horizon_steps):
        schedule.append(
            {
                "slice": int(t + 1),
                "acRemainingPct": round(float(ac_inventory[t + 1] / total_shares * 100.0), 2),
                "twapRemainingPct": round(float(twap_inventory[t + 1] / total_shares * 100.0), 2),
                "acTradeShares": round(float(ac_trades[t]), 0),
                "twapTradeShares": round(float(twap_trades[t]), 0),
            }
        )

    return {
        "schedule": schedule,
        "summary": {
            "acExpectedShortfallUsd": round(ac_exp, 2),
            "acShortfallStdUsd": round(ac_std, 2),
            "twapExpectedShortfallUsd": round(tw_exp, 2),
            "twapShortfallStdUsd": round(tw_std, 2),
            "urgencyKappa": round(kappa, 4),
        },
    }


def simulate_event_study_panel(
    n_events: int = 120,
    window_pre: int = 10,
    window_post: int = 30,
    seed: int = 77,
) -> dict[str, Any]:
    """Generate realistic PEAD (Post-Earnings Announcement Drift) cumulative abnormal returns."""
    rng = np.random.default_rng(seed)
    rel_days = np.arange(-window_pre, window_post + 1)
    buckets = {"positiveSurprise": [], "neutral": [], "negativeSurprise": []}

    for _ in range(n_events):
        surprise = float(rng.normal(0.0, 1.0))
        # Pre-event drift near zero, event-day jump, and gradual post-earnings drift
        daily_abn = rng.normal(0.0, 0.009, size=len(rel_days))
        event_idx = window_pre
        daily_abn[event_idx] += 0.022 * surprise
        for k in range(event_idx + 1, len(rel_days)):
            decay = math.exp(-(k - event_idx) / 16.0)
            daily_abn[k] += 0.0014 * surprise * decay
        car = np.cumsum(daily_abn)
        if surprise >= 0.7:
            buckets["positiveSurprise"].append(car)
        elif surprise <= -0.7:
            buckets["negativeSurprise"].append(car)
        else:
            buckets["neutral"].append(car)

    curve = []
    for idx, day in enumerate(rel_days):
        pos_mean = float(np.mean([c[idx] for c in buckets["positiveSurprise"]]))
        neu_mean = float(np.mean([c[idx] for c in buckets["neutral"]]))
        neg_mean = float(np.mean([c[idx] for c in buckets["negativeSurprise"]]))
        curve.append(
            {
                "day": int(day),
                "positiveCarPct": round(pos_mean * 100.0, 3),
                "neutralCarPct": round(neu_mean * 100.0, 3),
                "negativeCarPct": round(neg_mean * 100.0, 3),
                "spreadCarPct": round((pos_mean - neg_mean) * 100.0, 3),
            }
        )
    return {
        "curve": curve,
        "counts": {k: len(v) for k, v in buckets.items()},
    }
