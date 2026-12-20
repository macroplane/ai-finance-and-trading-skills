# Size the loss of a third of a customer's orders

Synthetic figures in USD millions. Every company is fictional.

## Prompt

“Harbor Cloud said it will cut capital spending. Northwind Components sells to them. How exposed is Northwind?”

## Evidence gathered

Three records link the pair. The latest filing-backed one gives Harbor Cloud as 35% of Northwind's FY2025 revenue. An older record shows 41% for FY2024. A third, marked ended, describes a 2023 design win. Use 35% and keep 41% as the trend: the dependence is falling. Cedar Systems is disclosed at 15%. Elm Mobile at 8% is an estimate from an earnings-call remark, below the 10% disclosure threshold.

## Input and run

[exposure.json](exposure.json) holds FY2025 revenue of 400, operating income of 60, the three customers and a 30% cut in Harbor Cloud's purchases with a 45% decremental margin.

```sh
python3 scripts/customer_exposure.py references/exposure.json
```

The calculator is [customer_exposure.py](../scripts/customer_exposure.py). It prints:

```json
{
  "concentration": {
    "named_share_pct": 58.0,
    "disclosed_share_pct": 50.0,
    "estimated_share_pct": 8.0,
    "unnamed_share_pct": 42.0,
    "largest_customer": "Harbor Cloud",
    "largest_share_pct": 35.0,
    "top_3_share_pct": 58.0,
    "hhi_lower_bound": 1514.0,
    "equivalent_equal_customers": 6.61
  },
  "shock": {
    "customer": "Harbor Cloud",
    "basis": "disclosed",
    "change_pct": -30.0,
    "customer_revenue": 140.0,
    "revenue_change": -42.0,
    "revenue_change_pct": -10.5,
    "operating_income_change": -18.9,
    "operating_income_after": 41.1,
    "operating_margin_before_pct": 15.0,
    "operating_margin_after_pct": 11.48,
    "operating_income_change_pct": -31.5,
    "break_even_change_pct": -95.24
  },
  "warnings": [
    "estimated shares are assumptions: label every figure that depends on them"
  ]
}
```

## Sample answer

Northwind's FY2025 filing discloses Harbor Cloud at 35% of revenue, or 140 of 400. A 30% cut in Harbor Cloud's purchases removes 42 of revenue, 10.5% of the total. That part rests on a disclosed share.

The profit effect rests on an assumption. At a 45% decremental margin, operating income falls 18.9, from 60 to 41.1, a 31.5% decline, and the operating margin moves from 15.0% to 11.5%. A 10% fall in revenue becomes a 31% fall in operating income because fixed costs stay. Operating income would reach zero only if Harbor Cloud's purchases fell about 95%.

Half of revenue is disclosed by customer, 8% is my estimate and 42% is unnamed. This is a first-order sensitivity. It assumes Harbor Cloud cuts purchases in line with its spending, with no inventory correction and no replacement orders. A capital spending cut is also not a cut in this product line: the next evidence is Harbor Cloud's guidance by category and Northwind's next quarterly backlog.

## Check the arithmetic

- Harbor Cloud revenue: 400 × 35% = 140. Change: 140 × −30% = −42. Share of total: −42 ÷ 400 = −10.5%.
- Operating income change: −42 × 45% = −18.9. After: 60 − 18.9 = 41.1. Change: −18.9 ÷ 60 = −31.5%.
- Margin before: 60 ÷ 400 = 15.0%. After: 41.1 ÷ (400 − 42) = 41.1 ÷ 358 = 11.48%.
- Break-even: 60 ÷ (140 × 45%) = 60 ÷ 63 = 95.24%, so a 95.24% decline.
- Concentration: 35² + 15² + 8² = 1,225 + 225 + 64 = 1,514. Equivalent equal customers: 10,000 ÷ 1,514 = 6.61. Named 35 + 15 + 8 = 58. Disclosed 35 + 15 = 50. Unnamed 100 − 58 = 42.
