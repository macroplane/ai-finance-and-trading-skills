# Reading a negative backtest

**Try this prompt**

> My backtest shows a loss under every strategy. Is the model predicting a loss next year? Which strategy held up best?

![Three synthetic strategies start at zero. Minimum variance ends at −3%, current weights at −9% and equal weight at −16%.](../assets/example.svg)

## Sample answer

**No.** The chart shows how three ways of weighting today’s holdings would have performed over the same past year. Minimum variance lost the least in this replay. A hypothetical $10,000 ended at $9,700, compared with $9,100 at current weights and $8,400 at equal weights.

The current-weights line finished down 9%, but it fell further along the way. From its March high of 1.08 to November’s 0.88, it lost **18.5%**. That distinction matters if you might need to sell before the end.

The test uses today’s holdings with hindsight. I’d check dated holdings, trading costs and a second window before treating that ranking as durable. To see what you personally earned, I’d use the broker performance report for the same dates.

## Reproduce the reading

These synthetic values are indexed to 1 at the start. Each row represents a hypothetical strategy before fees. The chart joins month-end observations, so intramonth losses could be larger.

| Strategy | Start | Mar | Jun | Sep | Nov | Dec |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Minimum variance | 1.00 | 1.03 | 0.97 | 1.02 | 0.96 | 0.97 |
| Current weights | 1.00 | 1.08 | 0.93 | 1.00 | 0.88 | 0.91 |
| Equal weight | 1.00 | 1.10 | 0.87 | 0.94 | 0.81 | 0.84 |

- Cumulative return at current weights is `0.91 / 1.00 − 1 = −9%`.
- The largest observed month-end drawdown at current weights is `0.88 / 1.08 − 1 ≈ −18.5%`.
- For live data use `run_portfolio_backtest`, inspect the universe and costs, and read the full report’s drawdown metric. A displayed curve can omit intermediate observations. Use `get_portfolio_review` for actual returns.
