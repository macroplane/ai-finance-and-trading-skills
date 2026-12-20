# Capital structure and dilution review for Redwood Photonics

**Try this prompt**

> Redwood Photonics trades at $20 with 100M cover-page basic shares, $180M in total cash (including $30M restricted), and $80M of trailing GAAP EBITDA. Map who stands ahead of common equity, build the fully diluted share count across a price ladder, test its 2027–2029 maturity wall, and check its cash runway and equity raise risk.

## Input JSON

All dollar totals for fictional optical-networking hardware manufacturer Redwood Photonics are in USD millions, share counts are in millions, and per-share prices (`price`, `strike`, `conversion_price`) are in USD per share, as of early 2026 (`as_of_year = 2026`). The 2.50% convertible notes are included at contractual principal face value ($180M) in `debt` for leverage and maturity analysis and in `convertibles` for dilution testing.

```json
{
  "as_of_year": 2026, "price": 20, "basic_shares": 100, "rsus": 5,
  "options": [{"name": "Employee options ($12 strike)", "count": 10, "strike": 12}, {"name": "Executive options ($25 strike)", "count": 6, "strike": 25}],
  "warrants": [{"name": "Financing warrants ($16 strike)", "count": 5, "strike": 16}],
  "convertibles": [{"name": "2.50% Convertible Notes due 2029", "face": 180, "conversion_price": 24, "coupon_pct": 2.5}],
  "debt": [
    {"name": "Senior Unsecured Notes", "amount": 100, "maturity_year": 2027, "rate_pct": 7.0, "rate_type": "fixed", "secured": false},
    {"name": "Senior Secured Term Loan B", "amount": 220, "maturity_year": 2028, "rate_pct": 8.5, "rate_type": "floating", "secured": true},
    {"name": "2.50% Convertible Notes due 2029", "amount": 180, "maturity_year": 2029, "rate_pct": 2.5, "rate_type": "fixed", "secured": false}
  ],
  "cash": 150, "restricted_cash": 30, "undrawn_revolver": 100, "revolver_maturity_year": 2028, "lease_liabilities": 40,
  "ebitda": 80, "ebit": 36, "interest_expense": 30, "target_runway_months": 24, "revenue": 400, "sbc": 36, "buybacks": 12,
  "quarterly_cash_flows": [
    {"period": "2025-Q1", "operating_cash_flow": 4, "capex": 10}, {"period": "2025-Q2", "operating_cash_flow": -8, "capex": 10},
    {"period": "2025-Q3", "operating_cash_flow": -20, "capex": 10}, {"period": "2025-Q4", "operating_cash_flow": -32, "capex": 10}
  ],
  "share_count_history": {"start_date": "2021-12-31", "start_shares": 85, "end_date": "2025-12-31", "end_shares": 100}
}
```

## Command

Run [the capital structure calculator](../scripts/capital_structure.py) from the skill folder:

```sh
python3 scripts/capital_structure.py <<'JSON'
{
  "as_of_year": 2026, "price": 20, "basic_shares": 100, "rsus": 5,
  "options": [{"name": "Employee options ($12 strike)", "count": 10, "strike": 12}, {"name": "Executive options ($25 strike)", "count": 6, "strike": 25}],
  "warrants": [{"name": "Financing warrants ($16 strike)", "count": 5, "strike": 16}],
  "convertibles": [{"name": "2.50% Convertible Notes due 2029", "face": 180, "conversion_price": 24, "coupon_pct": 2.5}],
  "debt": [
    {"name": "Senior Unsecured Notes", "amount": 100, "maturity_year": 2027, "rate_pct": 7.0, "rate_type": "fixed", "secured": false},
    {"name": "Senior Secured Term Loan B", "amount": 220, "maturity_year": 2028, "rate_pct": 8.5, "rate_type": "floating", "secured": true},
    {"name": "2.50% Convertible Notes due 2029", "amount": 180, "maturity_year": 2029, "rate_pct": 2.5, "rate_type": "fixed", "secured": false}
  ],
  "cash": 150, "restricted_cash": 30, "undrawn_revolver": 100, "revolver_maturity_year": 2028, "lease_liabilities": 40,
  "ebitda": 80, "ebit": 36, "interest_expense": 30, "target_runway_months": 24, "revenue": 400, "sbc": 36, "buybacks": 12,
  "quarterly_cash_flows": [
    {"period": "2025-Q1", "operating_cash_flow": 4, "capex": 10}, {"period": "2025-Q2", "operating_cash_flow": -8, "capex": 10},
    {"period": "2025-Q3", "operating_cash_flow": -20, "capex": 10}, {"period": "2025-Q4", "operating_cash_flow": -32, "capex": 10}
  ],
  "share_count_history": {"start_date": "2021-12-31", "start_shares": 85, "end_date": "2025-12-31", "end_shares": 100}
}
JSON
```

## Script output

```json
{
  "as_of_year": 2026,
  "dilution": {
    "current": {
      "price": 20.0,
      "basic_shares": 100.0,
      "rsu_shares": 5.0,
      "option_net_shares": 4.0,
      "warrant_net_shares": 1.0,
      "convertible_shares": 0.0,
      "fully_diluted_shares": 110.0,
      "incremental_shares": 10.0,
      "dilution_pct": 10.0,
      "ownership_dilution_pct": 9.09,
      "basic_market_cap": 2000.0,
      "diluted_market_cap": 2200.0,
      "converted_face": 0.0,
      "converted_interest_saved": 0.0
    },
    "ladder": [
      {
        "price_multiplier": 0.5,
        "price": 10.0,
        "rsu_shares": 5.0,
        "option_net_shares": 0.0,
        "warrant_net_shares": 0.0,
        "convertible_shares": 0.0,
        "fully_diluted_shares": 105.0,
        "incremental_shares": 5.0,
        "dilution_pct": 5.0,
        "ownership_dilution_pct": 4.76,
        "diluted_market_cap": 1050.0,
        "converted_interest_saved": 0.0
      },
      {
        "price_multiplier": 0.75,
        "price": 15.0,
        "rsu_shares": 5.0,
        "option_net_shares": 2.0,
        "warrant_net_shares": 0.0,
        "convertible_shares": 0.0,
        "fully_diluted_shares": 107.0,
        "incremental_shares": 7.0,
        "dilution_pct": 7.0,
        "ownership_dilution_pct": 6.54,
        "diluted_market_cap": 1605.0,
        "converted_interest_saved": 0.0
      },
      {
        "price_multiplier": 1.0,
        "price": 20.0,
        "rsu_shares": 5.0,
        "option_net_shares": 4.0,
        "warrant_net_shares": 1.0,
        "convertible_shares": 0.0,
        "fully_diluted_shares": 110.0,
        "incremental_shares": 10.0,
        "dilution_pct": 10.0,
        "ownership_dilution_pct": 9.09,
        "diluted_market_cap": 2200.0,
        "converted_interest_saved": 0.0
      },
      {
        "price_multiplier": 1.5,
        "price": 30.0,
        "rsu_shares": 5.0,
        "option_net_shares": 7.0,
        "warrant_net_shares": 2.3333,
        "convertible_shares": 7.5,
        "fully_diluted_shares": 121.8333,
        "incremental_shares": 21.8333,
        "dilution_pct": 21.83,
        "ownership_dilution_pct": 17.92,
        "diluted_market_cap": 3655.0,
        "converted_interest_saved": 4.5
      },
      {
        "price_multiplier": 2.0,
        "price": 40.0,
        "rsu_shares": 5.0,
        "option_net_shares": 9.25,
        "warrant_net_shares": 3.0,
        "convertible_shares": 7.5,
        "fully_diluted_shares": 124.75,
        "incremental_shares": 24.75,
        "dilution_pct": 24.75,
        "ownership_dilution_pct": 19.84,
        "diluted_market_cap": 4990.0,
        "converted_interest_saved": 4.5
      }
    ]
  },
  "leverage": {
    "funded_debt": 500.0,
    "lease_liabilities": 40.0,
    "total_debt": 540.0,
    "unrestricted_cash": 150.0,
    "restricted_cash": 30.0,
    "net_debt": 390.0,
    "funded_net_debt": 350.0,
    "total_debt_to_ebitda": 6.75,
    "net_debt_to_ebitda": 4.88,
    "ebit_to_interest": 1.2,
    "ebitda_to_interest": 2.67
  },
  "debt_profile": {
    "weighted_avg_rate_pct": 6.04,
    "floating_debt": 220.0,
    "fixed_debt": 280.0,
    "floating_share_pct": 44.0,
    "secured_debt": 220.0,
    "unsecured_debt": 280.0,
    "secured_share_pct": 44.0,
    "annual_run_rate_interest": 30.2,
    "floating_rate_shock_100bps": 2.2
  },
  "maturity_wall": [
    {
      "year": 2027,
      "years_ahead": 1,
      "maturing_amount": 100.0,
      "secured_maturing": 0.0,
      "cumulative_maturing": 100.0,
      "revolver_available": 100.0,
      "cumulative_fcf_contribution": 0.0,
      "liquidity_available": 250.0,
      "headroom_or_shortfall": 150.0,
      "has_shortfall": false
    },
    {
      "year": 2028,
      "years_ahead": 2,
      "maturing_amount": 220.0,
      "secured_maturing": 220.0,
      "cumulative_maturing": 320.0,
      "revolver_available": 0.0,
      "cumulative_fcf_contribution": 0.0,
      "liquidity_available": 150.0,
      "headroom_or_shortfall": -170.0,
      "has_shortfall": true
    },
    {
      "year": 2029,
      "years_ahead": 3,
      "maturing_amount": 180.0,
      "secured_maturing": 0.0,
      "cumulative_maturing": 500.0,
      "revolver_available": 0.0,
      "cumulative_fcf_contribution": 0.0,
      "liquidity_available": 150.0,
      "headroom_or_shortfall": -350.0,
      "has_shortfall": true
    }
  ],
  "cash_flow_and_runway": {
    "quarters_count": 4,
    "quarterly_fcf": [
      {
        "period": "2025-Q1",
        "operating_cash_flow": 4.0,
        "capex": 10.0,
        "fcf": -6.0
      },
      {
        "period": "2025-Q2",
        "operating_cash_flow": -8.0,
        "capex": 10.0,
        "fcf": -18.0
      },
      {
        "period": "2025-Q3",
        "operating_cash_flow": -20.0,
        "capex": 10.0,
        "fcf": -30.0
      },
      {
        "period": "2025-Q4",
        "operating_cash_flow": -32.0,
        "capex": 10.0,
        "fcf": -42.0
      }
    ],
    "trailing_fcf": -96.0,
    "annualized_fcf": -96.0,
    "avg_quarterly_fcf": -24.0,
    "is_burning": true,
    "avg_monthly_burn": 8.0,
    "runway_months": 18.75,
    "worst_quarter_runway_months": 10.71,
    "quarterly_fcf_range": 36.0,
    "quarterly_fcf_cv": 0.6455,
    "high_burn_dispersion": true
  },
  "equity_raise": {
    "target_runway_months": 24.0,
    "raise_discount_pct": 0.0,
    "issue_price": 20.0,
    "funding_needed": 42.0,
    "raise_pct_of_basic_market_cap": 2.1,
    "raise_pct_of_diluted_market_cap": 1.91,
    "new_shares_issued": 2.1,
    "post_raise_dilution_pct": 1.87
  },
  "historical_dilution_and_sbc": {
    "share_count_history": {
      "start_date": "2021-12-31",
      "end_date": "2025-12-31",
      "days": 1461,
      "years": 4.0,
      "total_share_change_pct": 17.65,
      "annualized_net_dilution_pct": 4.15
    },
    "sbc": 36.0,
    "revenue": 400.0,
    "sbc_pct_of_revenue": 9.0,
    "sbc_pct_of_basic_market_cap": 1.8,
    "fcf_less_sbc": -132.0,
    "buybacks": 12.0,
    "buyback_yield_pct": 0.6,
    "net_buybacks_after_sbc": -24.0,
    "sbc_offset_by_buybacks_pct": 33.33
  },
  "warnings": [
    "total_debt includes lease_liabilities; verify whether trailing EBITDA deducts operating lease rent (US GAAP ASC 842) or excludes it (IFRS 16).",
    "Quarterly free cash flow varies widely across reported quarters; average burn and runway may mask working-capital swings, seasonality, or accelerating cash burn.",
    "Undrawn revolver matures in 2028, the same year as scheduled debt maturities; excluded from year-end liquidity (check exact maturity dates and springing maturities).",
    "Maturity wall liquidity shortfall before refinancing in year(s): 2028, 2029."
  ]
}
```

## Model answer

**Redwood Photonics faces an accelerating cash burn, a 2028 refinancing wall, and steep upside dilution that is hidden by its 100M basic share count.**

- **Capital structure priority stack (reported principal facts):** `$220.0M` Senior Secured Term Loan B (floating `8.5%`, due `2028`, `44.0%` of funded debt) ranks ahead of `$100.0M` Senior Unsecured Notes (fixed `7.0%`, due `2027`) and `$180.0M` 2.50% Convertible Notes (fixed `2.5%`, due `2029`, conversion price `$24`). Adding `$40.0M` of lease liabilities gives `$540.0M` total debt (`$390.0M` net debt after `$150.0M` unrestricted cash; `$30.0M` restricted cash excluded). Weighted average coupon is `6.04%` (`$30.2M` annual run-rate interest), with `44.0%` floating (`+$2.2M/yr` per `+100 bps` unhedged rate move).
- **Leverage and coverage:** `Total Debt / EBITDA` is `6.75x` and `Net Debt / EBITDA` is `4.88x` (confirm ASC 842 operating lease rent treatment in GAAP EBITDA before comparing to peers). `EBIT / Interest` is thin at `1.20x` (`EBITDA / Interest = 2.67x`), leaving little cushion against rate hikes or margin slippage.
- **Maturity wall and liquidity:** The `$100.0M` 2027 notes are covered (`+$150.0M` headroom using `$150.0M` unrestricted cash plus `$100.0M` undrawn revolver maturing in 2028, assuming no covenant freeze or springing maturity). In `2028`, the revolver itself matures alongside the `$220.0M` secured TLB, creating a `-$170.0M` cumulative shortfall (`-$350.0M` through `2029`) before accounting for ongoing operating burn.
- **Burn dispersion, runway, and raise sizing (estimates from trailing rate):** Trailing four-quarter FCF is `-$96.0M` (`-$24.0M/qtr`, `$8.0M/mo` average burn), implying `18.75` months of unrestricted cash runway. However, quarterly FCF worsened every quarter (`-$6M`, `-$18M`, `-$30M`, `-$42M`; `CV = 0.6455`, flagged for wide dispersion): at Q4's `-$42M` run rate (`$14.0M/mo`), unrestricted cash lasts only `10.71` months—inside the 12-month going-concern zone (check Note 1/2 and credit agreement covenants). At average burn, funding 24 months of operating runway requires `$42.0M` (`2.10%` of basic market cap at `$20` with zero discount), excluding debt maturities and any 10%–25% follow-on discount.
- **Dilution across prices and historical creep:** At `$20`, fully diluted shares are `110.0M` (`+10.00%` over basic: `5.0M` RSUs, `4.0M` net employee options, `1.0M` net warrants; convertibles out of the money). At `$30` (`1.5x`), both the `$25` executive options and `$24` convertibles (`7.5M` shares, saving `$4.5M/yr` pre-tax interest) cross in the money, lifting diluted shares to `121.8333M` (`+21.83%` over basic; do not double-count the `$180M` convertible face in net debt at `$30+`). Over the prior four years, net share count compounded at `4.15%/yr` (`85M` to `100M`), as `$12.0M` of buybacks offset only `33.33%` of `$36.0M` SBC (`9.00%` of revenue; `FCF less SBC = -$132.0M`).
- **What would change the conclusion:** Verified working-capital reversal cutting quarterly burn back toward `-$10M` or turning FCF positive, an early revolver extension beyond 2029 with no springing-maturity trap, or refinancing the 2027/2028 maturities without distressed equity issuance. Check the Form S-3 / Rule 424(b) filings for an active ATM and the DEF 14A for remaining incentive-plan pool overhang before sizing any position.

## Check the arithmetic

- **Diluted shares at `$20` (1.0x) and `$30` (1.5x):**
  - At `$20`: basic `100` + RSUs `5` + `$12` options `10 * (1 - 12/20) = 4.0` + `$25` options `0` (OTM) + `$16` warrants `5 * (1 - 16/20) = 1.0` + `$24` convertibles `0` (OTM) = `110.0M` (`+10.00%` over basic; `10 / 110 = 9.09%` ownership dilution).
  - At `$30`: basic `100` + RSUs `5` + `$12` options `10 * (1 - 12/30) = 6.0` + `$25` options `6 * (1 - 25/30) = 1.0` (options total `7.0`) + `$16` warrants `5 * (1 - 16/30) = 2.3333` + `$24` convertibles `180 / 24 = 7.5` = `121.8333M` (`21.8333 / 100 = 21.83%`; `21.8333 / 121.8333 = 17.92%` ownership dilution); pre-tax coupon saved = `180 * 2.5% = $4.50M`.
- **Debt, leverage, and weighted average rate:**
  - `funded_debt = 100 + 220 + 180 = 500.0`; `total_debt = 500 + 40 = 540.0`; `net_debt = 540 - 150 = 390.0` (restricted `$30M` excluded).
  - `Total Debt / EBITDA = 540 / 80 = 6.75x`; `Net Debt / EBITDA = 390 / 80 = 4.875 -> 4.88x`; `EBIT / Interest = 36 / 30 = 1.20x`; `EBITDA / Interest = 80 / 30 = 2.6667 -> 2.67x`.
  - `weighted_avg_rate = (100 * 7.0 + 220 * 8.5 + 180 * 2.5) / 500 = (700 + 1870 + 450) / 500 = 3020 / 500 = 6.04%`; `floating_share = 220 / 500 = 44.00%`; `+100 bps` shock = `220 * 0.01 = $2.20M`.
- **Maturity wall (as of 2026; positive FCF contribution = `0` because annualized FCF is `-96`):**
  - `2027`: cumulative maturing `100`; revolver (`2028 > 2027`) available `+100` -> liquidity `150 + 100 = 250`; headroom `250 - 100 = +150`.
  - `2028`: cumulative maturing `100 + 220 = 320`; revolver matures in `2028` (`0` available at year-end) -> liquidity `150`; shortfall `150 - 320 = -170`.
  - `2029`: cumulative maturing `320 + 180 = 500`; liquidity `150`; shortfall `150 - 500 = -350`.
- **Quarterly FCF, dispersion, runway, and 24-month equity raise:**
  - Quarterly FCFs: `4 - 10 = -6`, `-8 - 10 = -18`, `-20 - 10 = -30`, `-32 - 10 = -42`; sum = `-96.0`; mean = `-24.0/qtr`; `avg_monthly_burn = 24 / 3 = 8.0M/mo`.
  - Sample variance = `((18^2 + 6^2 + (-6)^2 + (-18)^2) / 3) = 720 / 3 = 240`; `std_dev = sqrt(240) = 15.4919`; `CV = 15.4919 / 24 = 0.6455 > 0.50` (flagged).
  - `runway_months = 150 / 8.0 = 18.75`; worst-quarter (`-42/qtr = 14.0/mo`) runway = `150 / 14 = 10.71` months.
  - 24-month funding gap = `8.0 * 24 - 150 = 42.0`; `42 / 2000 = 2.10%` of basic market cap; `42 / 20 = 2.1M` new shares; `2.1 / (110 + 2.1) = 1.87%` post-raise dilution.
- **Historical dilution and SBC:**
  - `2021-12-31` to `2025-12-31` = `1461` days (`1461 / 365.25 = 4.0000` years); `((100 / 85) ^ (1 / 4) - 1) * 100 = 4.15%/yr`.
  - `SBC / Revenue = 36 / 400 = 9.00%`; `Buybacks / SBC = 12 / 36 = 33.33%`; `FCF - SBC = -96 - 36 = -132.0`.
