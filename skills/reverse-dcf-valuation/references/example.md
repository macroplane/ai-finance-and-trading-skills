# What revenue growth does Alderbrook Instruments price in?

**Try this prompt**

> Alderbrook Instruments trades at $48.00 with 60.0 million diluted shares, $320.0 million of net debt, $40.0 million of minority interest, and $900.0 million of trailing revenue. If free cash flow margins (after SBC) ramp from 12.0% to 18.0% over five years, WACC is 9.5%, and terminal growth is 3.0% under year-end discounting, what revenue growth rate is the market already pricing in?

## Input JSON

All monetary inputs are in USD millions and `diluted_shares` is in millions (58.4m basic plus 1.6m from RSUs and in-the-money options via the treasury-stock method; single share class). `net_debt` equals $480.0m total debt minus $160.0m unrestricted cash (excluding $25.0m restricted cash). Operating lease expense stays inside FCF, so operating lease liabilities are excluded from debt.

```json
{"share_price":48.0,"diluted_shares":60.0,"net_debt":320.0,"other_claims":40.0,"base_revenue":900.0,"fcf_margins":[0.12,0.135,0.15,0.165,0.18],"terminal_fcf_margin":0.18,"discount_rate":0.095,"forecast_years":5,"terminal_growth":0.03,"discounting":"year_end"}
```

## Command

Run [the local calculator](../scripts/reverse_dcf.py) from `skills/reverse-dcf-valuation`:

```sh
python3 scripts/reverse_dcf.py <<'JSON'
{"share_price":48.0,"diluted_shares":60.0,"net_debt":320.0,"other_claims":40.0,"base_revenue":900.0,"fcf_margins":[0.12,0.135,0.15,0.165,0.18],"terminal_fcf_margin":0.18,"discount_rate":0.095,"forecast_years":5,"terminal_growth":0.03,"discounting":"year_end"}
JSON
```

## Exact script output

```json
{
  "mode": "reverse",
  "discounting": "year_end",
  "implied_revenue_cagr": 0.094848,
  "implied_revenue_cagr_pct": 9.48,
  "valuation_bridge": {
    "market_cap": 2880.0,
    "net_debt": 320.0,
    "other_claims": 40.0,
    "non_operating_assets": 0.0,
    "enterprise_value": 3240.0,
    "equity_value": 2880.0,
    "equity_value_per_share": 48.0
  },
  "pv_explicit_fcf": 674.7,
  "terminal_fcf": 262.5,
  "terminal_value_undiscounted": 4038.39,
  "pv_terminal_value": 2565.3,
  "terminal_value_share_of_ev": 0.791759,
  "terminal_value_share_of_ev_pct": 79.18,
  "explicit_schedule": [
    {
      "year": 1,
      "discount_period": 1.0,
      "revenue": 985.36,
      "fcf_margin_pct": 12.0,
      "fcf": 118.24,
      "discount_factor": 0.913242,
      "pv_fcf": 107.99
    },
    {
      "year": 2,
      "discount_period": 2.0,
      "revenue": 1078.82,
      "fcf_margin_pct": 13.5,
      "fcf": 145.64,
      "discount_factor": 0.834011,
      "pv_fcf": 121.47
    },
    {
      "year": 3,
      "discount_period": 3.0,
      "revenue": 1181.15,
      "fcf_margin_pct": 15.0,
      "fcf": 177.17,
      "discount_factor": 0.761654,
      "pv_fcf": 134.94
    },
    {
      "year": 4,
      "discount_period": 4.0,
      "revenue": 1293.18,
      "fcf_margin_pct": 16.5,
      "fcf": 213.37,
      "discount_factor": 0.695574,
      "pv_fcf": 148.42
    },
    {
      "year": 5,
      "discount_period": 5.0,
      "revenue": 1415.83,
      "fcf_margin_pct": 18.0,
      "fcf": 254.85,
      "discount_factor": 0.635228,
      "pv_fcf": 161.89
    }
  ],
  "sensitivity": {
    "metric": "implied_revenue_cagr_pct",
    "varies": "discount_rate and terminal_fcf_margin (explicit fcf_margins held fixed)",
    "discount_rates_pct": [
      8.5,
      9.5,
      10.5
    ],
    "terminal_margins_pct": [
      16.0,
      18.0,
      20.0
    ],
    "rows": [
      {
        "discount_rate_pct": 8.5,
        "cells": [
          {
            "terminal_margin_pct": 16.0,
            "implied_revenue_cagr_pct": 7.57,
            "terminal_value_share_of_ev_pct": 79.73
          },
          {
            "terminal_margin_pct": 18.0,
            "implied_revenue_cagr_pct": 5.4,
            "terminal_value_share_of_ev_pct": 81.0
          },
          {
            "terminal_margin_pct": 20.0,
            "implied_revenue_cagr_pct": 3.47,
            "terminal_value_share_of_ev_pct": 82.06
          }
        ]
      },
      {
        "discount_rate_pct": 9.5,
        "cells": [
          {
            "terminal_margin_pct": 16.0,
            "implied_revenue_cagr_pct": 11.7,
            "terminal_value_share_of_ev_pct": 77.79
          },
          {
            "terminal_margin_pct": 18.0,
            "implied_revenue_cagr_pct": 9.48,
            "terminal_value_share_of_ev_pct": 79.18
          },
          {
            "terminal_margin_pct": 20.0,
            "implied_revenue_cagr_pct": 7.52,
            "terminal_value_share_of_ev_pct": 80.34
          }
        ]
      },
      {
        "discount_rate_pct": 10.5,
        "cells": [
          {
            "terminal_margin_pct": 16.0,
            "implied_revenue_cagr_pct": 15.45,
            "terminal_value_share_of_ev_pct": 75.99
          },
          {
            "terminal_margin_pct": 18.0,
            "implied_revenue_cagr_pct": 13.2,
            "terminal_value_share_of_ev_pct": 77.48
          },
          {
            "terminal_margin_pct": 20.0,
            "implied_revenue_cagr_pct": 11.2,
            "terminal_value_share_of_ev_pct": 78.74
          }
        ]
      }
    ]
  }
}
```

## Sample answer

**At $48.00 per share, Alderbrook Instruments prices in a 9.48% annual revenue CAGR over the next five years** under the stated assumptions (SBC-adjusted FCF margin ramping from 12.0% to 18.0%, 9.5% WACC, 3.0% terminal growth, year-end discounting). That requires Year 5 revenue to reach $1,415.83m (up 57% from $900.0m) and Year 5 FCF to reach $254.85m.

**Facts vs. assumptions**
- *Reported / supplied figures*: $48.00 share price, 60.0m diluted shares ($2,880.0m market cap), $320.0m net debt, $40.0m minority interest ($3,240.0m implied enterprise value), and $900.0m trailing revenue.
- *Assumptions*: 5-year explicit horizon, year-end discounting, SBC-adjusted FCF margins of 12.0% / 13.5% / 15.0% / 16.5% / 18.0%, 18.0% terminal FCF margin, 9.5% WACC, and 3.0% terminal growth.

**Terminal value fragility and sensitivity**
Terminal value accounts for **79.18% of enterprise value** ($2,565.30m of $3,240.00m). Because continuing value dominates a 5-year model, modest changes in WACC or terminal margin move the implied growth bar dramatically (holding the explicit margin path fixed):

| WACC \ Terminal FCF margin | 16.0% | 18.0% | 20.0% |
| --- | ---: | ---: | ---: |
| 8.5% | 7.57% | 5.40% | 3.47% |
| 9.5% | 11.70% | **9.48%** | 7.52% |
| 10.5% | 15.45% | 13.20% | 11.20% |

**How to test whether 9.48% is demanding**
Compare 9.48% against Alderbrook's 5-year organic revenue CAGR, 2–3 year consensus revenue estimates, and the empirical base rate for ~$1B industrial manufacturers (upper-single-digit 5-year nominal CAGR is achievable for share gainers, whereas the 10.5% WACC / 16% margin corner at 15.45% sits in a low-probability tail).
- *Evidence that expectations are too low*: sustained double-digit organic order backlog growth, successful price increases without volume loss, and operating leverage pushing SBC-adjusted FCF margins above 18% ahead of Year 5.
- *Evidence that expectations are too high*: order deceleration toward mid-single-digit industrial GDP growth, working-capital or capex absorption stalling FCF margins near 14–16%, or rising cost of capital pushing WACC toward 10.5%.

## Check the arithmetic

1. **EV-to-equity bridge**:
   - Market cap = `$48.00 × 60.0m = $2,880.00m`.
   - Implied EV = `$2,880.00m + $320.00m (net debt) + $40.00m (other claims) - $0.00m (non-operating assets) = $3,240.00m`.
2. **Explicit cash flows at `g = 0.0948482977` (9.4848%) and `r = 0.095` (year-end)**:
   - Year 1: `Rev_1 = 900 × 1.0948482977 = $985.36m`; `FCF_1 = 985.3635 × 0.12 = $118.24m`; `PV_1 = 118.2436 / 1.095^1 = $107.99m`.
   - Year 2: `Rev_2 = 985.3635 × 1.0948482977 = $1,078.82m`; `FCF_2 = 1078.8235 × 0.135 = $145.64m`; `PV_2 = 145.6412 / 1.095^2 = $121.47m`.
   - Year 3: `Rev_3 = $1,181.15m`; `FCF_3 = 1181.1481 × 0.15 = $177.17m`; `PV_3 = 177.1722 / 1.095^3 = $134.94m`.
   - Year 4: `Rev_4 = $1,293.18m`; `FCF_4 = 1293.1780 × 0.165 = $213.37m`; `PV_4 = 213.3744 / 1.095^4 = $148.42m`.
   - Year 5: `Rev_5 = $1,415.83m`; `FCF_5 = 1415.8337 × 0.18 = $254.85m`; `PV_5 = 254.8501 / 1.095^5 = $161.89m`.
   - Sum of unrounded explicit PVs = `107.9850 + 121.4663 + 134.9439 + 148.4177 + 161.8878 = $674.70m` (adding the five rounded lines gives $674.71m due to $0.01 rounding).
3. **Gordon Growth terminal value**:
   - `FCF_6 = Rev_5 × (1 + 0.03) × 0.18 = 1415.8337 × 1.03 × 0.18 = $262.50m` (`262.4956`).
   - `TV_5 = 262.4956 / (0.095 - 0.03) = 262.4956 / 0.065 = $4,038.39m`.
   - `PV(TV) = 4038.3934 / 1.095^5 = 4038.3934 × 0.63522767 = $2,565.30m`.
4. **Reconciliation to share price**:
   - `EV = 674.7008 + 2565.2992 = $3,240.00m`.
   - `Terminal value share of EV = 2565.2992 / 3240.0000 = 0.791759` (`79.18%`).
   - `Equity value = 3240.00 - 320.00 - 40.00 = $2,880.00m`; per share = `2880.00 / 60.0 = $48.00`.
