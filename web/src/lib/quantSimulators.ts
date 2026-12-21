/**
 * Real-time browser quant simulators for Microstructure, Options, Vol Arb & Execution.
 * Deterministic PRNG allows sliders to respond immediately at 60fps in the browser.
 */

function createRng(seed: number) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function createNormalRng(seed: number) {
  const rand = createRng(seed);
  return () => {
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    return Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
  };
}

function normPdf(x: number): number {
  return Math.exp(-0.5 * x * x) / Math.sqrt(2.0 * Math.PI);
}

function normCdf(x: number): number {
  const a1 = 0.254829592;
  const a2 = -0.284496736;
  const a3 = 1.421413741;
  const a4 = -1.453152027;
  const a5 = 1.061405429;
  const p = 0.3275911;
  const sign = x < 0 ? -1 : 1;
  const absX = Math.abs(x) / Math.sqrt(2.0);
  const t = 1.0 / (1.0 + p * absX);
  const y = 1.0 - ((((a5 * t + a4) * t + a3) * t + a2) * t + a1) * t * Math.exp(-absX * absX);
  return 0.5 * (1.0 + sign * y);
}

export function bsmGreeksTS(
  spot: number,
  strike: number,
  tYears: number,
  rate: number,
  vol: number,
  type: "call" | "put"
) {
  if (tYears <= 1e-7) {
    const intrinsic = type === "call" ? Math.max(spot - strike, 0) : Math.max(strike - spot, 0);
    const itm = type === "call" ? spot > strike : spot < strike;
    return {
      price: intrinsic,
      delta: itm ? (type === "call" ? 1 : -1) : 0,
      gamma: 0,
      vega: 0,
      theta: 0,
    };
  }
  const sigma = Math.max(vol, 1e-4);
  const sqrtT = Math.sqrt(tYears);
  const d1 = (Math.log(spot / strike) + (rate + 0.5 * sigma * sigma) * tYears) / (sigma * sqrtT);
  const d2 = d1 - sigma * sqrtT;
  const disc = Math.exp(-rate * tYears);
  const pdf = normPdf(d1);

  const price =
    type === "call"
      ? spot * normCdf(d1) - strike * disc * normCdf(d2)
      : strike * disc * normCdf(-d2) - spot * normCdf(-d1);
  const delta = type === "call" ? normCdf(d1) : normCdf(d1) - 1;
  const gamma = pdf / (spot * sigma * sqrtT);
  const vega = (spot * pdf * sqrtT) / 100;
  const theta =
    type === "call"
      ? (-(spot * pdf * sigma) / (2 * sqrtT) - rate * strike * disc * normCdf(d2)) / 365
      : (-(spot * pdf * sigma) / (2 * sqrtT) + rate * strike * disc * normCdf(-d2)) / 365;

  return { price, delta, gamma, vega, theta };
}

export type OptionPresetKey = "iron_condor" | "long_straddle" | "bull_call_spread" | "long_butterfly" | "cash_secured_put";

export function computeOptionsWorkbenchTS(params: {
  preset: OptionPresetKey;
  spot: number;
  ivPct: number;
  dteDays: number;
  ivShockPct: number;
}) {
  const baseSpot = 100;
  const baseIv = params.ivPct / 100;
  const shockIv = Math.max(0.05, (params.ivPct + params.ivShockPct) / 100);
  const tEntry = Math.max(params.dteDays, 1) / 365;
  const rate = 0.04;

  const legMap: Record<OptionPresetKey, Array<{ type: "call" | "put"; strike: number; qty: number }>> = {
    iron_condor: [
      { type: "put", strike: 90, qty: 1 },
      { type: "put", strike: 95, qty: -1 },
      { type: "call", strike: 105, qty: -1 },
      { type: "call", strike: 110, qty: 1 },
    ],
    long_straddle: [
      { type: "call", strike: 100, qty: 1 },
      { type: "put", strike: 100, qty: 1 },
    ],
    bull_call_spread: [
      { type: "call", strike: 97, qty: 1 },
      { type: "call", strike: 105, qty: -1 },
    ],
    long_butterfly: [
      { type: "call", strike: 94, qty: 1 },
      { type: "call", strike: 100, qty: -2 },
      { type: "call", strike: 106, qty: 1 },
    ],
    cash_secured_put: [{ type: "put", strike: 96, qty: -1 }],
  };

  const legs = legMap[params.preset];
  const entryCost = legs.reduce(
    (acc, leg) => acc + leg.qty * bsmGreeksTS(baseSpot, leg.strike, tEntry, rate, baseIv, leg.type).price,
    0
  );

  // Greeks at user's chosen spot & shocked IV
  const greeks = { delta: 0, gamma: 0, vega: 0, theta: 0 };
  let mtmAtSpot = 0;
  for (const leg of legs) {
    const g = bsmGreeksTS(params.spot, leg.strike, tEntry, rate, shockIv, leg.type);
    mtmAtSpot += leg.qty * g.price;
    greeks.delta += leg.qty * g.delta;
    greeks.gamma += leg.qty * g.gamma;
    greeks.vega += leg.qty * g.vega;
    greeks.theta += leg.qty * g.theta;
  }

  const curve = [];
  for (let s = 78; s <= 122; s += 1) {
    const expiryVal = legs.reduce(
      (acc, leg) => acc + leg.qty * bsmGreeksTS(s, leg.strike, 1e-7, rate, shockIv, leg.type).price,
      0
    );
    const mtmVal = legs.reduce(
      (acc, leg) => acc + leg.qty * bsmGreeksTS(s, leg.strike, tEntry, rate, shockIv, leg.type).price,
      0
    );
    curve.push({
      spot: s,
      expiryPnl: Number((expiryVal - entryCost).toFixed(2)),
      mtmPnl: Number((mtmVal - entryCost).toFixed(2)),
    });
  }

  const expiryVals = curve.map((c) => c.expiryPnl);
  return {
    legs,
    entryCost: Number(entryCost.toFixed(2)),
    currentPnl: Number((mtmAtSpot - entryCost).toFixed(2)),
    maxProfit: Number(Math.max(...expiryVals).toFixed(2)),
    maxLoss: Number(Math.min(...expiryVals).toFixed(2)),
    greeks: {
      delta: Number(greeks.delta.toFixed(3)),
      gamma: Number(greeks.gamma.toFixed(4)),
      vega: Number(greeks.vega.toFixed(3)),
      theta: Number(greeks.theta.toFixed(3)),
    },
    curve,
  };
}

export function simulateAvellanedaStoikovTS(params: {
  gamma: number;
  kappa: number;
  sigma: number;
  maxInventory: number;
  seed?: number;
}) {
  const nSteps = 240;
  const dt = 1 / nSteps;
  const arrivalA = 140;
  const rand = createRng(params.seed ?? 42);
  const randn = createNormalRng((params.seed ?? 42) + 7);

  let mid = 100;
  let cash = 0;
  let inventory = 0;
  let fills = 0;
  const series = [];

  for (let step = 0; step < nSteps; step++) {
    const tRem = Math.max(1 - step * dt, dt);
    const reservation = mid - inventory * params.gamma * params.sigma * params.sigma * tRem;
    const optSpread =
      params.gamma * params.sigma * params.sigma * tRem +
      (2 / params.gamma) * Math.log(1 + params.gamma / params.kappa);
    const halfSpread = 0.5 * optSpread;
    const bid = reservation - halfSpread;
    const ask = reservation + halfSpread;
    const dBid = Math.max(mid - bid, 0);
    const dAsk = Math.max(ask - mid, 0);

    const pBid = Math.min(arrivalA * Math.exp(-params.kappa * dBid) * dt, 0.95);
    const pAsk = Math.min(arrivalA * Math.exp(-params.kappa * dAsk) * dt, 0.95);

    if (inventory < params.maxInventory && rand() < pBid) {
      inventory += 1;
      cash -= bid;
      fills += 1;
    }
    if (inventory > -params.maxInventory && rand() < pAsk) {
      inventory -= 1;
      cash += ask;
      fills += 1;
    }

    const pnl = cash + inventory * mid;
    series.push({
      step,
      mid: Number(mid.toFixed(3)),
      bid: Number(bid.toFixed(3)),
      ask: Number(ask.toFixed(3)),
      reservation: Number(reservation.toFixed(3)),
      inventory,
      pnl: Number(pnl.toFixed(2)),
    });
    mid += params.sigma * Math.sqrt(dt) * randn();
  }

  const pnls = series.map((s) => s.pnl);
  const diffs = pnls.slice(1).map((p, idx) => p - pnls[idx]);
  const meanDiff = diffs.reduce((a, b) => a + b, 0) / Math.max(diffs.length, 1);
  const varDiff =
    diffs.reduce((a, b) => a + (b - meanDiff) ** 2, 0) / Math.max(diffs.length - 1, 1);
  const sharpe = varDiff > 1e-10 ? (meanDiff / Math.sqrt(varDiff)) * Math.sqrt(nSteps) : 0;

  return {
    series,
    summary: {
      finalPnl: Number(pnls[pnls.length - 1].toFixed(2)),
      fills,
      maxAbsInventory: Math.max(...series.map((s) => Math.abs(s.inventory))),
      episodeSharpe: Number(sharpe.toFixed(2)),
      avgSpread: Number(
        (series.reduce((a, b) => a + (b.ask - b.bid), 0) / series.length).toFixed(3)
      ),
    },
  };
}

export function simulateOrderFlowTS(params: {
  ofiThreshold: number;
  vpinCutoff: number;
  horizon: number;
  seed?: number;
}) {
  const nEvents = 300;
  const randn = createNormalRng(params.seed ?? 108);
  let mid = 100.0;
  let latentFlow = 0.0;
  const buyBuf: number[] = [];
  const sellBuf: number[] = [];

  const ticks: Array<{
    tick: number;
    mid: number;
    microprice: number;
    imbalance: number;
    vpin: number;
    bidSize: number;
    askSize: number;
  }> = [];

  for (let i = 0; i < nEvents; i++) {
    latentFlow = 0.72 * latentFlow + 0.45 * randn();
    const bidSize = Math.min(1500, Math.max(50, 500 + 260 * latentFlow + 90 * randn()));
    const askSize = Math.min(1500, Math.max(50, 500 - 260 * latentFlow + 90 * randn()));
    const imbalance = (bidSize - askSize) / (bidSize + askSize);
    const spread = 0.02 + 0.03 * Math.min(Math.abs(latentFlow), 2);
    const bestBid = mid - 0.5 * spread;
    const bestAsk = mid + 0.5 * spread;
    const microprice = (bestBid * askSize + bestAsk * bidSize) / (bidSize + askSize);

    const buyVol = Math.max(10, 100 + 70 * Math.max(latentFlow, -1.2) + 20 * randn());
    const sellVol = Math.max(10, 100 - 70 * Math.min(latentFlow, 1.2) + 20 * randn());
    buyBuf.push(buyVol);
    sellBuf.push(sellVol);
    if (buyBuf.length > 20) {
      buyBuf.shift();
      sellBuf.shift();
    }
    const vpin =
      buyBuf.reduce((acc, b, idx) => acc + Math.abs(b - sellBuf[idx]), 0) /
      Math.max(
        buyBuf.reduce((acc, b, idx) => acc + b + sellBuf[idx], 0),
        1e-6
      );

    ticks.push({
      tick: i,
      mid: Number(mid.toFixed(4)),
      microprice: Number(microprice.toFixed(4)),
      imbalance: Number(imbalance.toFixed(3)),
      vpin: Number(vpin.toFixed(3)),
      bidSize: Math.round(bidSize),
      askSize: Math.round(askSize),
    });

    mid = mid + 0.018 * imbalance + 0.012 * latentFlow + 0.012 * randn();
  }

  let equity = 1.0;
  let trades = 0;
  let correct = 0;
  const series = [];
  for (let i = 0; i < nEvents - params.horizon; i++) {
    const t = ticks[i];
    let pos = 0;
    if (Math.abs(t.imbalance) >= params.ofiThreshold && t.vpin <= params.vpinCutoff) {
      pos = t.imbalance > 0 ? 1 : -1;
      trades += 1;
    }
    const fwdRet = (ticks[i + params.horizon].mid - t.mid) / t.mid;
    const stepPnl = (pos * fwdRet) / params.horizon - (pos !== 0 ? 0.000018 : 0);
    if (pos !== 0 && pos * fwdRet > 0) correct += 1;
    equity *= 1 + stepPnl;
    series.push({
      ...t,
      equity: Number(equity.toFixed(4)),
    });
  }

  return {
    series,
    summary: {
      finalEquity: Number(equity.toFixed(4)),
      returnPct: Number(((equity - 1) * 100).toFixed(2)),
      signalsTriggered: trades,
      hitRatePct: Number(((correct / Math.max(trades, 1)) * 100).toFixed(1)),
      avgVpin: Number((ticks.reduce((a, b) => a + b.vpin, 0) / ticks.length).toFixed(3)),
    },
  };
}

export function computeAlmgrenChrissTS(params: {
  totalShares: number;
  horizonSteps: number;
  urgencyExponent: number; // -7 to -4.5 -> lambda = 10^exp
  etaMicro: number; // temporary impact x 1e-6
}) {
  const lambda = Math.pow(10, params.urgencyExponent);
  const sigma = 0.35;
  const eta = params.etaMicro * 1e-6;
  const gammaPerm = 2.5e-7;
  const tau = 1.0;

  const evalTrajectory = (lam: number) => {
    const kappaTilde = (lam * sigma * sigma) / Math.max(eta, 1e-12);
    const kappa = Math.acosh(1 + 0.5 * kappaTilde * tau * tau);
    const inv: number[] = [];
    for (let j = 0; j <= params.horizonSteps; j++) {
      if (kappa < 1e-6) {
        inv.push(params.totalShares * (1 - j / params.horizonSteps));
      } else {
        inv.push(
          params.totalShares *
            (Math.sinh(kappa * (params.horizonSteps - j)) / Math.sinh(kappa * params.horizonSteps))
        );
      }
    }
    const trades = inv.slice(0, -1).map((v, idx) => v - inv[idx + 1]);
    const permCost = 0.5 * gammaPerm * params.totalShares * params.totalShares;
    const tempCost = eta * trades.reduce((acc, n) => acc + (n / tau) ** 2, 0);
    const variance = sigma * sigma * tau * inv.slice(1).reduce((acc, x) => acc + x * x, 0);
    return { inv, trades, expectedCost: permCost + tempCost, stdCost: Math.sqrt(variance), kappa };
  };

  const ac = evalTrajectory(lambda);
  const twap = evalTrajectory(0);

  const schedule = [];
  for (let t = 0; t < params.horizonSteps; t++) {
    schedule.push({
      slice: t + 1,
      acRemainingPct: Number(((ac.inv[t + 1] / params.totalShares) * 100).toFixed(1)),
      twapRemainingPct: Number(((twap.inv[t + 1] / params.totalShares) * 100).toFixed(1)),
      acShares: Math.round(ac.trades[t]),
      twapShares: Math.round(twap.trades[t]),
    });
  }

  // Compute efficient frontier curve across urgency levels
  const frontier = [];
  for (let exp = -7.5; exp <= -4.3; exp += 0.35) {
    const pt = evalTrajectory(Math.pow(10, exp));
    frontier.push({
      stdUsd: Math.round(pt.stdCost),
      expectedUsd: Math.round(pt.expectedCost),
      label: exp.toFixed(1),
    });
  }

  return {
    schedule,
    frontier,
    summary: {
      acExpectedShortfallUsd: Math.round(ac.expectedCost),
      acStdUsd: Math.round(ac.stdCost),
      twapExpectedShortfallUsd: Math.round(twap.expectedCost),
      twapStdUsd: Math.round(twap.stdCost),
      urgencyKappa: Number(ac.kappa.toFixed(3)),
    },
  };
}

export function simulateGammaScalpingTS(params: {
  impliedVolPct: number;
  realizedVolPct: number;
  rehedgeDays: number;
  direction: "long_gamma" | "short_gamma";
}) {
  const days = 30;
  const dt = 1 / 252;
  const iv = params.impliedVolPct / 100;
  const rv = params.realizedVolPct / 100;
  const sign = params.direction === "long_gamma" ? 1 : -1;
  const randn = createNormalRng(314);

  let spot = 100;
  const strike = 100;
  const entryStraddle =
    bsmGreeksTS(spot, strike, days / 365, 0.04, iv, "call").price +
    bsmGreeksTS(spot, strike, days / 365, 0.04, iv, "put").price;

  let hedgeShares = 0;
  let cash = -sign * entryStraddle;
  const path = [];

  for (let d = 0; d <= days; d++) {
    const tRem = Math.max((days - d) / 365, 1e-6);
    const gc = bsmGreeksTS(spot, strike, tRem, 0.04, iv, "call");
    const gp = bsmGreeksTS(spot, strike, tRem, 0.04, iv, "put");
    const optVal = sign * (gc.price + gp.price);
    const netDelta = sign * (gc.delta + gp.delta);

    if (d === 0 || d % params.rehedgeDays === 0) {
      const targetShares = -netDelta;
      const trade = targetShares - hedgeShares;
      const slip = Math.abs(trade) * spot * 0.0002;
      cash -= trade * spot + slip;
      hedgeShares = targetShares;
    }

    const totalPnl = cash + hedgeShares * spot + optVal;
    path.push({
      day: d,
      spot: Number(spot.toFixed(2)),
      cumulativePnl: Number(totalPnl.toFixed(2)),
    });

    const shock = rv * Math.sqrt(dt) * randn();
    spot *= Math.exp(-0.5 * rv * rv * dt + shock);
  }

  return {
    path,
    finalPnl: path[path.length - 1].cumulativePnl,
    entryStraddle: Number(entryStraddle.toFixed(2)),
  };
}
