# The largest holding and the biggest risk

**Try this prompt**

> My world fund is my largest holding. Would trimming it be the best way to reduce the risk of a bad day?

![The supplier is 24% of capital and 43% of historical VaR. The world fund is 40% of capital and 22% of VaR.](../assets/example.svg)

## Sample answer

**I’d test a smaller supplier position first.** The fund holds $40,000 of your $100,000 account, but the $24,000 supplier position contributes nearly twice as much to estimated one-day downside risk.

The historical model puts the one-day 95% loss threshold at $3,000. The supplier accounts for $1,290 of that figure and the fund for $660. A bad day can cost more than $3,000. The 43% beside the supplier describes its share of the model estimate. The chart gives no probability that the stock will fall.

Compare moving $5,000 from each holding into cash in two separate simulations. Keep the date, window and cash destination identical. The contribution ranking alone cannot tell us which sale reduces total risk more. I’d also check whether the world fund owns this supplier.

## Reproduce the reading

Synthetic USD account with complete coverage. Each risk contribution uses the same one-day 95% historical value at risk.

| Position | Market value | Share of VaR | Component VaR |
| --- | ---: | ---: | ---: |
| Supplier | $24,000 | 43% | $1,290 |
| Software | $18,000 | 21% | $630 |
| Health care | $16,000 | 14% | $420 |
| World equity fund | $40,000 | 22% | $660 |
| Cash | $2,000 | 0% | $0 |
| **Total** | **$100,000** | **100%** | **$3,000** |

Use `get_portfolio_holdings` for market values and `get_portfolio_risk` for the threshold, method and contributions. Multiplying $3,000 by 43% gives $1,290. Subtracting that amount from VaR would assume risk stays additive after a sale. Recompute each alternative with `run_portfolio_what_if` using a separate `value_base` of −5000 and the exact ticker for each sale.
