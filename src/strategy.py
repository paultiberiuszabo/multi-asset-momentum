"""Trend-following strategy: signal -> position sizes -> daily returns after costs."""
import numpy as np
import pandas as pd

TRADING_DAYS = 252


def month_end_dates(prices):
    """Last trading day of each complete month (the final, unfinished month is dropped)."""
    days = prices.index.to_series()
    return pd.DatetimeIndex(days.groupby(days.dt.to_period("M")).last())[:-1]


def momentum_signal(prices, lookbacks=(1, 3, 12)):
    """Average sign of the past 1-, 3- and 12-month returns, measured at each month-end.

    +1 = every lookback is up (long), -1 = every lookback is down (short).
    An ETF without enough history gets NaN, so it is simply not traded yet.
    """
    monthly = prices.loc[month_end_dates(prices)]
    signs = [np.sign(monthly / monthly.shift(k) - 1) for k in lookbacks]
    return sum(signs) / len(signs)  # NaN if any lookback is missing


def target_weights(prices, lookbacks=(1, 3, 12), vol_window=60, target_vol=0.10, max_gross=3.0):
    """Portfolio weights decided at each month-end t, using prices up to t only."""
    signal = momentum_signal(prices, lookbacks)
    returns = prices.pct_change(fill_method=None)
    weights = pd.DataFrame(0.0, index=signal.index, columns=prices.columns)

    for t in signal.index:
        s = signal.loc[t].dropna()
        if s.abs().sum() == 0:
            continue  # nothing to trade: stay in cash

        # 1. Risk estimate from the last 60 trading days ending at t
        recent = returns.loc[:t, s.index].tail(vol_window)
        cov = recent.cov() * TRADING_DAYS
        vol = np.sqrt(np.diag(cov))

        # 2. Inverse-volatility sizing: calm assets get bigger positions
        w = s / vol

        # 3. Scale the whole book so its estimated volatility is 10%
        w = w * target_vol / np.sqrt(w @ cov @ w)

        # 4. Leverage limit: sum of absolute weights at most 3
        gross = w.abs().sum()
        if gross > max_gross:
            w = w * max_gross / gross

        weights.loc[t, s.index] = w
    return weights


def backtest(prices, weights, cost_bps=5, lag=1, cash_rate=None):
    """Turn month-end weights into daily net returns.

    lag=1: decide at the close of day t, trade at the close of the NEXT trading day.
    Between rebalances we hold the positions and let the weights drift with prices.
    cash_rate: optional annual T-bill rate, earned on idle cash and paid on borrowed cash.
    Returns (daily net returns, turnover at each rebalance).
    """
    returns = prices.pct_change(fill_method=None).fillna(0.0)
    if cash_rate is None:
        cash_daily = pd.Series(0.0, index=prices.index)
    else:  # yesterday's known rate is earned today
        cash_daily = cash_rate.reindex(prices.index).ffill().shift(1).fillna(0.0) / TRADING_DAYS

    trade_pos = prices.index.get_indexer(weights.index) + lag
    end_pos = np.append(trade_pos[1:], len(prices) - 1)
    held = pd.Series(0.0, index=prices.columns)  # weights just before trading
    pieces, turnover = [], {}

    for (t, w), start, end in zip(weights.iterrows(), trade_pos, end_pos):
        if start >= end:
            continue  # no days left to hold this position
        days = slice(start + 1, end + 1)  # first return is earned the day AFTER the trade
        growth = (1 + returns.iloc[days]).cumprod()
        cash_growth = (1 + cash_daily.iloc[days]).cumprod()

        # Value of 1 euro invested at the trade
        value = 1 + (growth - 1) @ w + (1 - w.sum()) * (cash_growth - 1)
        daily = value / value.shift(1, fill_value=1.0) - 1

        # Cost = 5 bp of the amount traded, charged on the first day held
        traded = (w - held).abs().sum()
        daily.iloc[0] -= traded * cost_bps / 1e4
        turnover[t] = traded

        held = w * growth.iloc[-1] / value.iloc[-1]  # drifted weights at the next trade
        pieces.append(daily)

    return pd.concat(pieces), pd.Series(turnover)


def fixed_weights(prices, mix, dates):
    """Same weights at every rebalance, e.g. {'SPY': 0.6, 'IEF': 0.4}."""
    row = pd.Series(mix).reindex(prices.columns).fillna(0.0)
    return pd.DataFrame([row] * len(dates), index=dates)
