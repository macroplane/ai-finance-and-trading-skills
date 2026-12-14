# Why did a mortgage payment reduce net worth by only $200?

> I paid $1,000 from savings. Where did the other $800 go? My retirement plan also appears twice.

The $800 paid down principal. Savings fell by $1,000 and debt fell by $800. The $200 of interest accounts for the decline in net worth.

| USD | Before | After |
| --- | ---: | ---: |
| Brokerage | 65,000 | 65,000 |
| Locked retirement plan in two portfolios | 25,000 | 25,000 |
| Savings | 10,000 | 9,000 |
| Property | 300,000 | 300,000 |
| Total assets | 400,000 | 399,000 |
| Mortgage owed | 180,000 | 179,200 |
| Card owed | 2,000 | 2,000 |
| Net worth | 218,000 | 217,800 |

Home equity increased to $120,800. It is already included in the balance sheet. The plan contributes $25,000 once. Its holdings are unknown, so the full investment risk cannot be determined. No write is needed to explain a payment that was already posted.

## Verify offline

Feed this synthetic `get_net_worth_history` result to `python3 scripts/net_worth.py` from the installed skill directory.

```json
{"currency":"USD","points":[
  {"date":"2026-06-01","assets":400000,"liabilities":182000,"net_worth":218000},
  {"date":"2026-06-02","assets":399000,"liabilities":181200,"net_worth":217800}
]}
```

The change is −$200, or −0.09% after rounding. The two balance-sheet closes alone cannot prove the cause. Confirm the paired payment entries and the interest amount with `get_financial_account_history`.

## If the payment still needs recording

Only after an explicit request and checking that the payment is absent, the synthetic input to `change_financial_account` would look like this. Substitute the latest account IDs, versions and a fresh retry key. This example assumes unrestricted savings and a confirmed split.

```json
{"operation":"payment","confirm":true,"key":"synthetic-payment-001","date":"2026-06-02","account_id":"fac_savings","version":"fav_savings","target_id":"fac_mortgage","target_version":"fav_mortgage","amount":1000,"interest":200}
```

## Optional recurring record

For a synthetic owner who explicitly authorized monthly tracking on June 2, 2026 and whose loan terms have already been verified, first reread both balances. Use the latest loan version and the available same-currency paying account.

```json
{"operation":"schedule","confirm":true,"key":"synthetic-schedule-001","account_id":"fac_mortgage","version":"fav_after_payment","frequency":"monthly","first_due":"2026-07-02","funding_id":"fac_savings"}
```

Check the next date and both posted legs before considering a manual entry.

## Interest-only example

A synthetic loan of 60,000 at 4% has monthly interest of 200. For a confirmed interest-only payment from a same-currency deposit, both `amount` and `interest` are 200. The debt stays at 60,000. A forecast with `annual_principal` of 6,000 in June leaves 54,000 after the first June and reduces the next interest to 180. Recording the forecast alone never changes the ledger.
