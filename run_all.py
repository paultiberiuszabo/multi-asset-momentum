"""Run the whole project: python run_all.py. Writes figures/, results/ and reports/."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
import quantstats as qs

from src import analysis, plots
from src.data import load_prices
from src.strategy import backtest, fixed_weights, momentum_signal, target_weights

ROOT = Path(__file__).resolve().parent
for folder in ("figures", "results", "reports"):
    (ROOT / folder).mkdir(exist_ok=True)

prices = load_prices()
tbill = load_prices(["^IRX"], name="tbill")["^IRX"] / 100

# Start when 8 of the 9 ETFs have a 12-month signal; UUP joins as soon as it has one too
n_assets = momentum_signal(prices).notna().sum(axis=1)
start = n_assets[n_assets >= 8].index[0]
all_nine = n_assets[n_assets == 9].index[0]

weights = target_weights(prices).loc[start:]
momentum, turnover = backtest(prices, weights)
spy, _ = backtest(prices, fixed_weights(prices, {"SPY": 1.0}, weights.index))
sixty_forty, _ = backtest(prices, fixed_weights(prices, {"SPY": 0.6, "IEF": 0.4}, weights.index))
returns = pd.DataFrame({"Momentum": momentum, "SPY": spy, "60/40": sixty_forty})

summary = returns.apply(analysis.metrics)
crisis = analysis.calendar_years(returns)
lookbacks = analysis.lookback_table(prices, start)
costs = analysis.cost_table(prices, weights)
financed = analysis.metrics(backtest(prices, weights, cash_rate=tbill)[0])
same_close = analysis.metrics(backtest(prices, weights, lag=0)[0])
resampled, no_skill, block = analysis.bootstrap_sharpe(momentum)
observed = analysis.sharpe(momentum)

facts = pd.Series({
    "first signal": start.date(), "first signal with all 9 ETFs": all_nine.date(),
    "first return": returns.index[0].date(), "last return": returns.index[-1].date(),
    "average gross exposure": weights.abs().sum(axis=1).mean(),
    "share of months at 3x cap": (weights.abs().sum(axis=1) > 2.999).mean(),
    "average net exposure": weights.sum(axis=1).mean(),
    "turnover per year": turnover.mean() * 12,
    "correlation with SPY": momentum.corr(spy),
    "Sharpe if traded at the signal's own close": same_close["Sharpe"],
    "Sharpe with T-bill financing": financed["Sharpe"],
    "annual return with T-bill financing": financed["Annual return"],
    "bootstrap block length (days)": block,
    "bootstrap Sharpe 2.5%": np.quantile(resampled, 0.025),
    "bootstrap Sharpe 97.5%": np.quantile(resampled, 0.975),
    "p-value vs no skill": np.mean(no_skill >= observed),
})
subperiods = pd.DataFrame({
    label: returns.loc[a:b].apply(analysis.sharpe)
    for label, a, b in [("2007-2013", "2007", "2013"), ("2014-2019", "2014", "2019"),
                        ("2020-2026", "2020", "2026")]}).T

tables = {"summary": summary, "stress_years": crisis, "lookbacks": lookbacks, "costs": costs,
          "subperiod_sharpe": subperiods, "facts": facts.to_frame("value")}
for name, table in tables.items():
    table.to_csv(ROOT / "results" / f"{name}.csv")
    print(f"\n== {name} ==\n{table.to_string()}")

figures = {"growth": plots.growth_chart(returns), "drawdown": plots.drawdown_chart(returns),
           "stress_years": plots.crisis_chart(crisis),
           "bootstrap_sharpe": plots.bootstrap_chart(resampled, no_skill, observed)}
for name, fig in figures.items():
    fig.savefig(ROOT / "figures" / f"{name}.png")

qs.reports.html(momentum, benchmark=spy.rename("SPY"), title="Multi-asset momentum",
                output=str(ROOT / "reports" / "tearsheet.html"))
