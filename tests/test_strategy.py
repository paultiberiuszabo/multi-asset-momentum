import numpy as np
import pandas as pd
import pytest

from src.strategy import backtest, momentum_signal, target_weights


@pytest.fixture
def prices():
    """Three years of made-up prices for four assets (tests need no internet)."""
    rng = np.random.default_rng(0)
    days = pd.bdate_range("2018-01-01", "2020-12-31")
    vol = np.array([0.012, 0.008, 0.004, 0.010])
    moves = rng.normal(0.0002, vol, size=(len(days), 4))
    return pd.DataFrame(100 * np.cumprod(1 + moves, axis=0), index=days, columns=list("ABCD"))


def test_no_look_ahead(prices):
    """Changing every price after t must not change any weight up to t."""
    t = pd.Timestamp("2019-12-31")
    changed = prices.copy()
    after = changed.index > t
    changed.loc[after] *= np.random.default_rng(1).uniform(0.5, 2, size=(after.sum(), 4))
    before, now = target_weights(prices), target_weights(changed)
    pd.testing.assert_frame_equal(before.loc[:t], now.loc[:t])
    assert not before.loc[t:].iloc[1:].equals(now.loc[t:].iloc[1:])  # later ones do change


def test_signal_direction():
    days = pd.bdate_range("2018-01-01", "2019-12-31")
    up = np.linspace(100, 200, len(days))
    signal = momentum_signal(pd.DataFrame({"up": up, "down": up[::-1]}, index=days)).iloc[-1]
    assert signal["up"] == 1 and signal["down"] == -1


def test_volatility_target_and_leverage_cap(prices):
    w = target_weights(prices)
    assert w.abs().sum(axis=1).max() <= 3 + 1e-9
    t = w.index[-1]
    cov = prices.pct_change().loc[:t].tail(60).cov() * 252
    if w.loc[t].abs().sum() < 3 - 1e-9:  # cap not active: estimated volatility is exactly 10%
        assert np.sqrt(w.loc[t] @ cov @ w.loc[t]) == pytest.approx(0.10)


def test_trade_timing_and_costs():
    """A jump on the trade day itself is not earned; a jump the day after is."""
    days = pd.bdate_range("2020-01-01", periods=6)
    prices = pd.DataFrame({"A": [100, 100, 110, 121, 121, 121.0]}, index=days)
    weights = pd.DataFrame({"A": [1.0]}, index=[days[1]])  # decide day 1, trade at close of day 2
    r, turnover = backtest(prices, weights, cost_bps=5)
    assert r.index[0] == days[3]
    assert r.iloc[0] == pytest.approx(0.10 - 0.0005)  # day-3 jump minus 5 bp cost
    assert turnover.iloc[0] == 1.0
