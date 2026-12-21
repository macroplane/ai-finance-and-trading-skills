# Report data sources

What each structured `data_source` reads and the `metrics` it accepts. The lists were correct when written. The server is the authority: `preview_report_section` rejects an unknown metric and names the accepted ones, and its tool description carries the current lists.

| Source | Reads | Metrics |
| --- | --- | --- |
| `company_financials` | `tickers`, `range`, `periodicity` | `total_revenue`, `cost_of_revenue`, `gross_profit`, `operating_income`, `income_before_tax`, `net_income`, `eps_diluted`, `net_profit_margin`, `cash_from_operations`, `total_assets`, `current_assets`, `current_liabilities`, `shares_outstanding` |
| `valuation_history` | the first of `tickers`, `range` | `pe`, `ps` |
| `consensus` | `tickers` | `forward_pe`, `trailing_pe`, `ev_to_ebitda`, `ev_to_revenue`, `eps_rev_30d_pct`, `eps_rev_90d_pct`, `target_mean_price`, `rev_growth_next_y`, `eps_growth_next_y`, `short_pct_float`, `analyst_count` |
| `sec_filing_events` | `tickers` or a basket, `limit` | none |
| `basket_comps` | a basket, `limit` | `ttm_pe`, `ann_q_pe`, `ev_to_ebitda`, `ev_to_ebit`, `ev_to_sales`, `fcf_yield_pct`, `gross_margin_pct`, `operating_margin_pct`, `revenue_yoy_pct`, `roic_pct`, `net_debt_to_ebitda`, `drawdown_1y_pct` |
| `supply_chain_risk` | a basket, `range`, `limit` | none |
| `leading_indicators` | `indicator`, and a basket for two of the three indicators | none |
| `macro_series` | `metrics` only | `DGS3MO`, `DGS2`, `DGS10`, `T10Y2Y`, `SOFR`, `FEDFUNDS`, `UNRATE`, `CPIAUCSL`, `DTWEXBGS`, `DCOILWTICO`, `GACDFSA066MSFRBPHI` |
| `manual_table` | `custom_columns`, `custom_rows` | none (static rows written by the author) |

Notes:

- "A basket" means `basket_id`, or the report's source basket when `basket_id` is empty. A report with no source basket needs `basket_id`.
- A field a source does not read has no effect, and the preview says so in `warnings`. Basket sources ignore `tickers`. Ticker sources ignore `basket_id`. Only `company_financials`, `valuation_history` and `supply_chain_risk` read `range`.
- `valuation_history` charts one company. Extra tickers are dropped, so use one section per company.
- `basket_comps` as a table shows every company in the basket, up to 100, unless `limit` is set. As a chart it shows the first 25. When rows are cut, the Median row says how many are shown. The medians always cover the whole basket.
- `leading_indicators` takes `indicator`: `hyperscaler_capex` (the default), `taiwan_monthly` or `institutional_flows`. `hyperscaler_capex` is one market-wide series of hyperscaler and neocloud capital spending. It is the same for every basket and ignores `basket_id`. The other two read the basket.
- `macro_series` renders only as a table. Each row is the latest observation of a series and its change, so it shows no history and `range` does nothing. For a chart of a series over time, use a `query_recipe`.
- `range` is `1Y`, `3Y`, `5Y` or `ALL`. `periodicity` is `annual`, `quarterly` or `monthly`. A source takes at most 25 tickers and 20 metrics, and `limit` is at most 100.
- `basket_comps` and `consensus` can show different EV-to-sales figures for the same company. One uses trailing revenue and the other a forward estimate. Name the basis in the caption, and do not put the two in one column.
- When a quarter holds a large one-off gain, `net_income` and `net_profit_margin` mislead on their own. Show `operating_income` beside them.
- A live `cards`, `table` or `chart` section can be saved without a `spec`. The first refresh fills it.
