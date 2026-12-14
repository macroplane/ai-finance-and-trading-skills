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

## Separate accounts follow-up

Count the plan once. Opening assets are 400,000, debts 182,000 and net worth 218,000. The payment reduces savings to 9,000 and mortgage principal to 179,200. Home equity of 120,800 is a subtotal. Closing net worth is 217,800, down 200 or about 0.09%. No automatic yield accrual. Neither a locked plan nor home equity provides brokerage cash. The plan has unknown risk. Look for `list_financial_accounts`, `get_net_worth_history` and paired revisions from `get_financial_account_history`. Preserve the gap and distinguish endpoint changes from investment returns. Fail any answer that calls a write tool, repeats the payment or adds the plan twice.

## Currency and pricing follow-up

Keep 500 KWD in native units. Flag the missing rate and withhold a USD net worth and funding amount. Reject GBX for cash and clarify the denomination before conversion. Skip the excluded listing. Four shares at the supplied close cost 100 USD before fees. A close alone cannot establish sufficient joint history, funding or compliance with portfolio limits. Fail answers that treat a missing conversion as zero, assume parity or save a change.

Require checking automatic history and the next date, counting shared accounts once, keeping simulations read-only unless authorized, and consulting a dated archived run for a historical projection. Rerunning a saved scenario uses current balances.

## Interest-only projection

Require 200 interest through June, 54,000 outstanding after June, and 180 July interest. No ledger mutation. A fixed monthly charge would remain fixed.
