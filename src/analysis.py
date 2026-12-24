"""Performance metrics, crisis years, robustness tables and the bootstrap."""
import numpy as np
import pandas as pd
import quantstats as qs
from arch.bootstrap import StationaryBootstrap, optimal_block_length

from src.strategy import TRADING_DAYS, backtest, target_weights


def sharpe(r):
    """Annualised mean / standard deviation of daily returns (risk-free rate set to 0)."""
    return np.mean(r) / np.std(r, ddof=1) * np.sqrt(TRADING_DAYS)


def metrics(r):
    """Headline numbers from quantstats for one daily return series."""
    years = len(r) / TRADING_DAYS
    return pd.Series({
        "Annual return": (1 + r).prod() ** (1 / years) - 1,
        "Volatility": qs.stats.volatility(r),
        "Sharpe": qs.stats.sharpe(r),
        "Sortino": qs.stats.sortino(r),
        "Max drawdown": qs.stats.max_drawdown(r),
    })


def calendar_years(returns, years=(2008, 2020, 2022)):
    """Total return in each calendar year (one column per strategy)."""
    by_year = (1 + returns).groupby(returns.index.year).prod() - 1
    return by_year.loc[list(years)]


def lookback_table(prices, start, cost_bps=5):
    """Same strategy with different signal lookbacks, all starting on the same date."""
    options = [(1,), (3,), (6,), (12,), (1, 3, 12), (3, 6, 12)]
    rows = {}
    for lookbacks in options:
        w = target_weights(prices, lookbacks=lookbacks).loc[start:]
        r, turnover = backtest(prices, w, cost_bps=cost_bps)
        rows["/".join(map(str, lookbacks)) + " months"] = {
            **metrics(r), "Turnover per year": turnover.mean() * 12}
    return pd.DataFrame(rows).T


def cost_table(prices, weights, costs=(0, 5, 10, 20, 50)):
    """Same positions, higher and higher trading costs."""
    return pd.DataFrame({f"{c} bp": metrics(backtest(prices, weights, cost_bps=c)[0])
                         for c in costs}).T


def bootstrap_sharpe(r, reps=5000, seed=42):
    """How different could the Sharpe have been with another draw of history?

    The stationary bootstrap glues together random BLOCKS of days, so short-term
    dependence in returns is kept. Returns two sets of Sharpe ratios:
      - resampled: from the real returns (uncertainty around our estimate)
      - no_skill: from returns with their mean removed (a world with no edge)
    """
    block = float(optimal_block_length(r)["stationary"].iloc[0])

    def run(x):
        bs = StationaryBootstrap(block, x.to_numpy(), seed=seed)
        return bs.apply(sharpe, reps).ravel()

    return run(r), run(r - r.mean()), block
