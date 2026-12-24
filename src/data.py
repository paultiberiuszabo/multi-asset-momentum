"""Download daily prices from Yahoo Finance and keep a local copy."""
from pathlib import Path

import pandas as pd
import yfinance as yf

TICKERS = ["SPY", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC", "VNQ", "UUP"]
DATA_DIR = Path(__file__).resolve().parents[1] / "data"  # gitignored


def load_prices(tickers=TICKERS, start="2004-01-01", end="2026-12-24", name="prices"):
    """Daily closes adjusted for dividends and splits, one column per ticker.

    `end` is exclusive, so the last price is 23 Dec 2026.
    The first call downloads the data; later calls read the local copy.
    """
    path = DATA_DIR / f"{name}.csv"
    if path.exists():
        return pd.read_csv(path, index_col=0, parse_dates=True)

    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False,
                      threads=False)
    prices = raw["Close"][tickers]

    missing = [t for t in tickers if prices[t].dropna().empty]
    if missing:  # stop loudly rather than backtest on incomplete data
        raise RuntimeError(f"No data downloaded for: {missing}")

    DATA_DIR.mkdir(exist_ok=True)
    prices.to_csv(path)
    return prices
