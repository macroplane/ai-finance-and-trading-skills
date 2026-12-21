# Attribute a long-short basket

Synthetic figures. Every company is fictional.

## Prompt

“My grid basket is up while the utilities ETF gained 5%. Is the theme working, or is it one stock?”

## Input

[holdings.json](holdings.json) has the shape `get_basket_holdings` returns, trimmed to the fields the attribution uses.

| Position | Side | Weight | Six-month return |
| --- | --- | --- | --- |
| Northwind Transformers | Long | 30% | +20% |
| Harbor Cable | Long | 25% | −10% |
| Cedar Switchgear | Long | 20% | +5% |
| Elm Turbines | Long | 15% | not available |
| Dune Utilities | Short | 10% | −30% |

## Run

```sh
python3 scripts/basket_attribution.py references/holdings.json --benchmark 5
```

The calculator is [basket_attribution.py](../scripts/basket_attribution.py). The headline fields it prints:

```json
{
  "exposures": {"long_pct": 90.0, "short_pct": 10.0, "net_pct": 80.0, "gross_pct": 100.0},
  "concentration": {"positions": 5, "effective_positions": 4.44, "largest_weight_pct": 30.0, "top_5_share_of_gross_pct": 100.0},
  "coverage_pct": 85.0,
  "return_on_covered_pp": 7.5,
  "positions_helping": 3,
  "positions_hurting": 1,
  "benchmark_return_pct": 5.0,
  "excess_pp": 2.5
}
```

Contributions: Northwind +6.0, Dune short +3.0, Cedar +1.0, Harbor −2.5. Elm Turbines has no return and is excluded.

## Sample answer

On the 85% of the basket with prices, positions added 7.5 percentage points over six months against 5% for the ETF, an excess of 2.5 points. That is not yet evidence the theme is working.

Northwind Transformers supplied 6.0 of the 7.5 points. Remove it and the remaining priced positions added 1.5 points, below the ETF. The short in Dune Utilities added 3.0 points because the stock fell 30%. Harbor Cable, a quarter of the basket, lost 10% and cost 2.5 points. So one long and one short carry the result, and the second-largest holding moved against the theme.

Two gaps limit the conclusion. Elm Turbines is 15% of the basket and has no six-month return, so the figure leaves out a sixth of the capital. The basket is 80% net long with a short leg, so comparing it with a long-only ETF mixes a theme view with lower market exposure. These are price returns in each listing's currency. The short excludes borrow cost and dividends owed.

The theme would look real if several holdings beat the ETF over the next two quarters. Today the evidence supports a view on Northwind.

## Check the arithmetic

- Exposure: long 30 + 25 + 20 + 15 = 90. Short 10. Net 90 − 10 = 80. Gross 90 + 10 = 100.
- Contributions: 30 × 20 ÷ 100 = +6.0. 25 × −10 ÷ 100 = −2.5. 20 × 5 ÷ 100 = +1.0. Short: −10 × −30 ÷ 100 = +3.0.
- Return on covered weights: 6.0 − 2.5 + 1.0 + 3.0 = 7.5 points. Coverage: (30 + 25 + 20 + 10) ÷ 100 = 85%.
- Excess: 7.5 − 5.0 = 2.5 points. Without Northwind: 7.5 − 6.0 = 1.5 points.
- Effective positions: 100² ÷ (30² + 25² + 20² + 15² + 10²) = 10,000 ÷ 2,250 = 4.44.
