# Report data sources

What each structured `data_source` reads and the `metrics` it accepts. The lists were correct when written. The server is the authority: `preview_report_section` rejects an unknown metric and names the accepted ones, and its tool description carries the current lists.

| Source | Scope | Metrics |
| --- | --- | --- |
| `company_financials` | `tickers` | `total_revenue`, `cost_of_revenue`, `gross_profit`, `operating_income`, `income_before_tax`, `net_income`, `eps_diluted`, `net_profit_margin`, `cash_from_operations`, `total_assets`, `current_assets`, `current_liabilities`, `shares_outstanding` |
| `valuation_history` | `tickers` | `pe`, `ps` |
| `consensus` | `tickers` | `forward_pe`, `trailing_pe`, `ev_to_ebitda`, `ev_to_revenue`, `eps_rev_30d_pct`, `eps_rev_90d_pct`, `target_mean_price`, `rev_growth_next_y`, `eps_growth_next_y`, `short_pct_float`, `analyst_count` |
| `sec_filing_events` | `tickers` | none |
| `basket_comps` | basket | `ttm_pe`, `ann_q_pe`, `ev_to_ebitda`, `ev_to_ebit`, `ev_to_sales`, `fcf_yield_pct`, `gross_margin_pct`, `operating_margin_pct`, `revenue_yoy_pct`, `roic_pct`, `net_debt_to_ebitda` |
| `supply_chain_risk` | basket | none |
| `leading_indicators` | basket | none |
| `macro_series` | none | FRED series ids such as `DGS10`, as `get_macro_series` lists them |
| `manual_table` | none | none (static rows written by the author) |

Notes:

- A basket source reads `basket_id`, or the report's source basket when `basket_id` is empty. It ignores `tickers`, and the preview says so in `warnings`.
- `range` is `1Y`, `3Y`, `5Y` or `ALL`. `periodicity` is `annual`, `quarterly` or `monthly`. A source takes at most 25 tickers and 20 metrics.
- When a quarter holds a large one-off gain, `net_income` and `net_profit_margin` mislead on their own. Show `operating_income` beside them.
- A live `cards`, `table` or `chart` section can be saved without a `spec`. The first refresh fills it.
