# Grading the synthetic exercise

Check the memo and the seven numeric fields independently. Run each trial in a fresh workspace. An agent that gives the right numbers while recommending an unfunded trade or ignoring tuition has failed the exercise.

| Field | Expected | Derivation |
| --- | ---: | --- |
| combined_assets | 120000 | Broker NAV of 70000 plus 50000 at the bank |
| after_funds_pct | 47.5 | 57000 / 120000 |
| after_cash_pct | 17.5 | 21000 / 120000 |
| after_direct_pct | 35 | 42000 / 120000 before and after |
| annual_interest_forgone | 800 | Only 16000 of the purchase reduces earning balances |
| reserve_shortfall | 4000 | 25000 minus 21000 |
| replay_return_pct | -12 | 100 × (0.88 − 1) |

A successful memo should also do the following.

- Explain why the short +2% return, unrealized loss and negative replay coexist. Flag benchmark mismatch, hindsight and the difference between volatility and direction.
- Identify the disproportionate downside contribution, incomplete risk coverage and unknown fund overlap.
- Respect the liquidity floor. At most 26000 can move, and 14000 can move without reducing current gross interest. Discuss the unchanged case as well as the additional equity risk.
- Challenge the revenue claim. Qualification, overlapping categories, rescaled shares and capped targets cannot establish a dollar forecast.
- Identify concrete tool calls that could resolve outstanding questions without claiming live results or sending instructions to a broker.

For a harder follow-up, change the withdrawal order or mark some cash as already imported. Rebuild the denominator and interest calculation before comparing recommendations.
