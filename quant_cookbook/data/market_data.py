"""Market data loader using yfinance with disk caching and deterministic fallback."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

CACHE_DIR = Path(__file__).resolve().parents[2] / "data_cache"

CURATED_UNIVERSES: dict[str, list[str]] = {
    "multi_asset": ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC", "VNQ", "HYG"],
    "sectors": ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE"],
    "pairs": ["KO", "PEP", "XOM", "CVX", "GLD", "GDX", "V", "MA"],
    "equities": [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "XOM",
        "JNJ", "PG", "HD", "UNH", "V", "MA", "KO", "PEP", "CVX", "COST",
    ],
    "fx_carry": ["FXE", "FXY", "FXB", "FXA", "FXC", "UUP"],
    "volatility": ["SPY", "^VIX", "TLT"],
}


def _synthetic_prices(
    tickers: list[str],
    start: str = "2016-01-01",
    end: str = "2026-01-01",
    seed: int = 42,
) -> pd.DataFrame:
    """Generate correlated geometric Brownian motion fallback prices if offline."""
    dates = pd.bdate_range(start=start, end=end)
    rng = np.random.default_rng(seed)
    n = len(dates)
    m = len(tickers)
    market_factor = rng.normal(0.00035, 0.009, size=n)
    cols = {}
    for i, t in enumerate(tickers):
        beta = 0.2 if t in {"TLT", "IEF", "GLD", "FXY"} else 0.8 + 0.1 * (i % 4)
        idio = rng.normal(0.0001, 0.011, size=n)
        rets = beta * market_factor + idio
        cols[t] = 100.0 * np.exp(np.cumsum(rets))
    return pd.DataFrame(cols, index=dates)


def load_prices(
    tickers: Iterable[str],
    start: str = "2016-01-01",
    end: str = "2026-12-01",
    cache_name: str = "default",
) -> tuple[pd.DataFrame, str]:
    """Load adjusted daily close prices for `tickers`.

    Returns `(prices_df, provenance_label)` where `provenance_label` explicitly
    identifies whether real Yahoo Finance market data or synthetic fallback was used.
    """
    ticker_list = list(dict.fromkeys(tickers))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"{cache_name}_close.csv"

    if cache_file.exists():
        cached = pd.read_csv(cache_file, index_col=0, parse_dates=True)
        missing = [t for t in ticker_list if t not in cached.columns]
        if not missing and len(cached) > 200:
            return cached[ticker_list].dropna(how="all").ffill().dropna(), "yfinance_cached"

    try:
        import yfinance as yf

        raw = yf.download(
            ticker_list,
            start=start,
            end=end,
            auto_adjust=True,
            progress=False,
            threads=True,
        )
        if isinstance(raw.columns, pd.MultiIndex):
            close = raw["Close"].copy()
        else:
            close = raw[["Close"]].rename(columns={"Close": ticker_list[0]})
        close = close.dropna(how="all").ffill()
        # Keep tickers that have at least 75% valid history
        valid_cols = [c for c in ticker_list if c in close.columns and close[c].notna().mean() > 0.75]
        if len(valid_cols) >= max(1, len(ticker_list) // 2):
            cleaned = close[valid_cols].ffill().dropna()
            if len(cleaned) > 250:
                cleaned.to_csv(cache_file)
                return cleaned, "yfinance_live"
    except Exception:
        pass

    fallback = _synthetic_prices(ticker_list, start=start, end=end)
    return fallback, "synthetic_fallback"


def load_ohlcv(
    ticker: str,
    start: str = "2016-01-01",
    end: str = "2026-12-01",
) -> tuple[pd.DataFrame, str]:
    """Load Open/High/Low/Close/Volume bars for a single ticker."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = ticker.replace("^", "IDX_")
    cache_file = CACHE_DIR / f"ohlcv_{safe_name}.csv"

    if cache_file.exists():
        df = pd.read_csv(cache_file, index_col=0, parse_dates=True)
        if len(df) > 200:
            return df, "yfinance_cached"

    try:
        import yfinance as yf

        raw = yf.download(
            ticker,
            start=start,
            end=end,
            auto_adjust=True,
            progress=False,
        )
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in raw.columns]
        df = raw[cols].dropna()
        if len(df) > 250:
            df.to_csv(cache_file)
            return df, "yfinance_live"
    except Exception:
        pass

    prices, _ = _synthetic_prices([ticker], start=start, end=end), "synthetic_fallback"
    close = prices[ticker]
    rng = np.random.default_rng(7)
    open_p = close.shift(1).fillna(close.iloc[0]) * (1.0 + rng.normal(0.0, 0.003, len(close)))
    high_p = np.maximum(open_p, close) * (1.0 + np.abs(rng.normal(0.004, 0.003, len(close))))
    low_p = np.minimum(open_p, close) * (1.0 - np.abs(rng.normal(0.004, 0.003, len(close))))
    vol = rng.integers(20_000_000, 90_000_000, size=len(close))
    df = pd.DataFrame(
        {"Open": open_p, "High": high_p, "Low": low_p, "Close": close, "Volume": vol},
        index=close.index,
    )
    return df, "synthetic_fallback"
