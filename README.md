# Multi-asset momentum

A trend-following strategy on nine ETFs, tested after costs from March 2007 to December 2026.

## The question

If you buy what has been rising and short what has been falling, across stocks, bonds, gold, commodities, real estate and the dollar, do you make money after costs? And does it help when stock markets fall?

**Short answer:** it made 4.3% a year with a Sharpe ratio of 0.42, which is worse than SPY (0.62) and 60/40 (0.76). But it was almost uncorrelated with SPY (−0.04) and made money in 2008 (+15.7%) and 2022 (+14.6%), when both benchmarks lost.

## Why it matters for a trader

- Trend-following is one of the most widely used systematic strategies, and its flows move futures and ETF markets.
- An uncorrelated return can be worth adding to a portfolio even if its own Sharpe is modest.
- The strategy trades about 19 times its capital per year, so execution cost decides whether it works.

## How it works

1. **Signal.** At each month-end $t$, take the sign of the past 1-, 3- and 12-month returns of ETF $i$ and average them. The result runs from −1 (all down, short) to +1 (all up, long).

```math
s_{i,t} = \frac{1}{3}\sum_{k \in \{1,3,12\}} \text{sign}\left(\frac{P_{i,t}}{P_{i,t-k}} - 1\right)
```

2. **Inverse-volatility sizing.** Divide by each ETF's volatility over the last 60 trading days, so calm assets get larger positions and no single ETF dominates the risk.

```math
w_{i,t} \propto \frac{s_{i,t}}{\sigma_{i,t}}
```

3. **Volatility target.** Scale all weights so the estimated portfolio volatility $\sqrt{w^\top \Sigma_t w}$ is 10% a year. $\Sigma_t$ is the covariance of the same 60 days.
4. **Leverage cap.** If the absolute weights add up to more than 3, shrink them to 3. This happened in 8% of months.
5. **Trade one day later.** Decide at the month-end close, trade at the next day's close, and earn returns from the day after that. No future data is used, and a test checks it.
6. **Costs.** Pay 5 basis points (0.05%) on every dollar traded. Between rebalances, weights drift with prices.

## Data

- Daily closes adjusted for dividends and splits, from Yahoo Finance through `yfinance`, downloaded on 24 December 2026. Last price: 23 December 2026.
- ETFs: SPY (US stocks), EFA (developed markets), EEM (emerging markets), TLT (long Treasuries), IEF (7–10 year Treasuries), GLD (gold), DBC (commodities), VNQ (real estate), UUP (US dollar).
- **Start date.** The signal needs 12 months of history. Eight ETFs have it from the end of February 2007, when the test starts. Yahoo's UUP prices begin on 1 March 2007, so UUP joins, and **the full nine-ETF sample begins, at the end of March 2008**.
- Raw prices are not in this repo. They are downloaded on the first run.

## Results

March 2007 to December 2026, after costs. SPY and 60/40 (60% SPY, 40% IEF, rebalanced monthly) use the same backtest code and costs. Sharpe ratios use a zero risk-free rate.

| | Momentum | SPY | 60/40 |
|---|---|---|---|
| Annual return | 4.3% | 10.7% | 8.1% |
| Volatility | 11.6% | 19.6% | 11.0% |
| Sharpe | 0.42 | 0.62 | 0.76 |
| Sortino | 0.59 | 0.87 | 1.09 |
| Max drawdown | −24.0% | −55.2% | −32.2% |
| 2008 | +15.7% | −36.8% | −17.7% |
| 2020 | +6.3% | +18.3% | +16.6% |
| 2022 | +14.6% | −18.2% | −16.6% |

![Growth of $1](figures/growth.png)
![Stress years](figures/stress_years.png)
![Drawdowns](figures/drawdown.png)

**The edge is not steady.** Sharpe by period:

| | Momentum | SPY | 60/40 |
|---|---|---|---|
| 2007–2013 | 0.78 | 0.38 | 0.59 |
| 2014–2019 | −0.08 | 0.92 | 1.21 |
| 2020–2026 | 0.51 | 0.76 | 0.75 |

### Robustness: lookbacks

| Lookback (months) | Annual return | Sharpe | Max drawdown | Turnover per year |
|---|---|---|---|---|
| 1 | −0.1% | 0.05 | −41.7% | 24.9x |
| 3 | 3.4% | 0.35 | −34.8% | 15.5x |
| 6 | 5.3% | 0.52 | −22.0% | 11.5x |
| 12 | 5.6% | 0.54 | −27.2% | 8.9x |
| **1/3/12 (used)** | **4.3%** | **0.42** | **−24.0%** | **19.0x** |
| 3/6/12 | 6.1% | 0.57 | −22.6% | 12.7x |

The 1-month signal adds trading but almost no return. I kept 1/3/12, the original choice, because switching to the best row after seeing the results would be overfitting.

### Robustness: costs

| Cost per dollar traded | Annual return | Sharpe |
|---|---|---|
| 0 bp | 5.3% | 0.51 |
| **5 bp (used)** | **4.3%** | **0.42** |
| 10 bp | 3.3% | 0.34 |
| 20 bp | 1.4% | 0.18 |
| 50 bp | −4.3% | −0.31 |

**Timing matters too.** Trading at the same close that produces the signal would give a Sharpe of 0.56. Waiting one day gives 0.42, and that is the number reported here.

### Could it be luck?

The stationary bootstrap rebuilds 5,000 alternative histories from random blocks of days. The average block is 2.8 days, chosen by `optimal_block_length`.

- 95% range for the Sharpe ratio: **−0.01 to 0.85**, so the estimate is very uncertain even with almost 20 years of data.
- With the average return removed (no edge), 2.6% of histories still reach 0.42. The result is probably not pure luck, but the evidence is not overwhelming.

![Bootstrap](figures/bootstrap_sharpe.png)

The full quantstats report is in `reports/tearsheet.html` (download it and open it in a browser).

## Limitations

- **One history.** The claim that it helps when stocks fall rests mainly on two years, 2008 and 2022.
- **Hindsight in the ETF list.** These nine funds were picked knowing they survived and became liquid.
- **Short selling is free here.** Real shorts pay a borrow fee.
- **Financing is left out of the main result.** Earning the T-bill rate on idle cash and paying it on borrowed cash gives a Sharpe of 0.45, so the effect is small.
- **Volatility is estimated from the past.** Realised volatility was 11.6%, above the 10% target, because risk jumps faster than a 60-day window can follow.
- **The bootstrap uses short blocks**, so it does not fully capture trends or regimes that last for months.
- **Taxes and market impact are ignored.**

## How to run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py
pytest
```

`run_all.py` takes about a minute and rewrites `figures/`, `results/` and `reports/`. `momentum_story.ipynb` tells the same story step by step. Yahoo revises adjusted prices, so a later download may move the numbers slightly.

## Interview questions

**1. Why run a strategy with a lower Sharpe than SPY?**
Because of what it adds to a portfolio. Its correlation with SPY is −0.04 and it gained in 2008 and 2022. On its own, I would not choose it over SPY.

**2. Why would trends exist at all?**
Usual explanations: investors react slowly to news and then herd, and some large players (hedgers, central banks) trade for reasons other than profit. It may also be a reward for losing money in sharp reversals.

**3. How do you know there is no look-ahead bias?**
Weights at $t$ use prices up to $t$, and the trade happens one day later. A test scrambles every price after $t$ and checks that no weight up to $t$ changes.

**4. Why size by inverse volatility?**
With equal dollars, EEM would dominate and IEF would barely matter. Dividing by volatility makes each position's stand-alone risk similar for the same signal. It still ignores correlation, so stock-heavy months can be concentrated.

**5. What would kill this strategy?**
Long stretches without lasting trends, and high costs. It made nothing in 2014–2019 (Sharpe −0.08), and at 20 bp the Sharpe falls to 0.18.

## References

- Moskowitz, Ooi and Pedersen (2012), "Time Series Momentum", *Journal of Financial Economics*.
- Hurst, Ooi and Pedersen, "A Century of Evidence on Trend-Following Investing", AQR.
- Politis and Romano (1994), "The Stationary Bootstrap", *Journal of the American Statistical Association*.
- Libraries: [quantstats](https://github.com/ranaroussi/quantstats), [arch](https://github.com/bashtage/arch), [yfinance](https://github.com/ranaroussi/yfinance).

## Licence

MIT, see `LICENSE`.
