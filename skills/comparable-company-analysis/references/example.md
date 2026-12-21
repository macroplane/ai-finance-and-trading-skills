# Comparable company analysis for Cinder Motion Systems

**Try this prompt**

> Cinder Motion Systems trades at $40/share (about 4.0x EV/Sales), well below industrial automation peers around 5.3x EV/Sales. Run a clean comps analysis with diluted shares, lease-consistent EV, calendarised CY2026 estimates and a growth-adjusted check to test whether Cinder is genuinely undervalued.

## Input JSON

All figures for fictional industrial motion-control company **Cinder Motion Systems** and five fictional US GAAP peers are in `USD` `millions` (share counts in millions; prices, strikes and conversion prices in `USD` per share) as of `2026-03-15`, calendarised to December (`target_calendar_month: 12`). All six companies report under US GAAP ASC 842 (`ebitda_before_lease_expense: false`), so operating `lease_liabilities` are excluded from Enterprise Value. Cinder's `total_debt` (`$320M`) includes its `$100M` face-value convertible bond (`conversion_price: $25`, `treat_as: "equity"`).

```json
{
  "currency": "USD", "unit": "millions", "target_calendar_month": 12, "as_of_date": "2026-03-15",
  "subject": {
    "name": "Cinder Motion Systems", "price": 40, "basic_shares": 45,
    "dilutive_securities": {"options": [{"count": 4, "strike": 20}, {"count": 2, "strike": 50}], "rsus": 1, "convertibles": [{"face_value": 100, "conversion_price": 25, "treat_as": "equity"}]},
    "cash_and_investments": 160, "total_debt": 320, "preferred_equity": 40, "noncontrolling_interest": 20, "lease_liabilities": 60, "ebitda_before_lease_expense": false,
    "fiscal_year_end_month": 12, "fy1": {"revenue": 550, "ebitda": 110, "ebit": 88, "net_income": 65}, "fy2": {"revenue": 594, "ebitda": 121, "ebit": 96, "net_income": 72},
    "revenue_growth": 0.08, "ebitda_margin": 0.20, "estimate_date": "2026-03-01"
  },
  "peers": [
    {"name": "Alden Robotics", "price": 50, "basic_shares": 40, "cash_and_investments": 200, "total_debt": 300, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 50, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 12, "fy1": {"revenue": 600, "ebitda": 105, "ebit": 84, "net_income": 80}, "fy2": {"revenue": 636, "ebitda": 114, "ebit": 92, "net_income": 88}, "revenue_growth": 0.06, "ebitda_margin": 0.175, "estimate_date": "2026-03-05"},
    {"name": "Bramwell Controls", "price": 60, "basic_shares": 58, "dilutive_securities": {"rsus": 2}, "cash_and_investments": 200, "total_debt": 700, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 80, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 9, "fy1": {"revenue": 800, "ebitda": 195, "ebit": 122, "net_income": 117}, "fy2": {"revenue": 880, "ebitda": 215, "ebit": 134, "net_income": 129}, "revenue_growth": 0.10, "ebitda_margin": 0.2439, "estimate_date": "2026-03-02"},
    {"name": "Crestline Automation", "price": 80, "basic_shares": 68, "dilutive_securities": {"warrants": [{"count": 4, "strike": 40}]}, "cash_and_investments": 200, "total_debt": 271, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 60, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 6, "fy1": {"revenue": 1000, "ebitda": 240, "ebit": 160, "net_income": 130}, "fy2": {"revenue": 1140, "ebitda": 295, "ebit": 180, "net_income": 150}, "revenue_growth": 0.14, "ebitda_margin": 0.25, "estimate_date": "2026-02-28"},
    {"name": "Denholm Sensors", "price": 100, "basic_shares": 70, "cash_and_investments": 200, "total_debt": 237, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 45, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 3, "fy1": {"revenue": 1000, "ebitda": 200, "ebit": 160, "net_income": 136}, "fy2": {"revenue": 1180, "ebitda": 236, "ebit": 188, "net_income": 168}, "revenue_growth": 0.18, "ebitda_margin": 0.20, "estimate_date": "2026-03-10"},
    {"name": "Eldridge Vision", "price": 30, "basic_shares": 95, "dilutive_securities": {"options": [{"count": 10, "strike": 15}]}, "cash_and_investments": 150, "total_debt": 150, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 30, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 12, "fy1": {"revenue": 400, "ebitda": 40, "ebit": -10, "net_income": -25}, "fy2": {"revenue": 488, "ebitda": 60, "ebit": 5, "net_income": -8}, "revenue_growth": 0.22, "ebitda_margin": 0.10, "estimate_date": "2026-03-08"}
  ]
}
```

## Command

Run [the comps calculator](../scripts/comps.py) from the skill folder:

```sh
python3 scripts/comps.py <<'JSON'
{
  "currency": "USD", "unit": "millions", "target_calendar_month": 12, "as_of_date": "2026-03-15",
  "subject": {
    "name": "Cinder Motion Systems", "price": 40, "basic_shares": 45,
    "dilutive_securities": {"options": [{"count": 4, "strike": 20}, {"count": 2, "strike": 50}], "rsus": 1, "convertibles": [{"face_value": 100, "conversion_price": 25, "treat_as": "equity"}]},
    "cash_and_investments": 160, "total_debt": 320, "preferred_equity": 40, "noncontrolling_interest": 20, "lease_liabilities": 60, "ebitda_before_lease_expense": false,
    "fiscal_year_end_month": 12, "fy1": {"revenue": 550, "ebitda": 110, "ebit": 88, "net_income": 65}, "fy2": {"revenue": 594, "ebitda": 121, "ebit": 96, "net_income": 72},
    "revenue_growth": 0.08, "ebitda_margin": 0.20, "estimate_date": "2026-03-01"
  },
  "peers": [
    {"name": "Alden Robotics", "price": 50, "basic_shares": 40, "cash_and_investments": 200, "total_debt": 300, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 50, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 12, "fy1": {"revenue": 600, "ebitda": 105, "ebit": 84, "net_income": 80}, "fy2": {"revenue": 636, "ebitda": 114, "ebit": 92, "net_income": 88}, "revenue_growth": 0.06, "ebitda_margin": 0.175, "estimate_date": "2026-03-05"},
    {"name": "Bramwell Controls", "price": 60, "basic_shares": 58, "dilutive_securities": {"rsus": 2}, "cash_and_investments": 200, "total_debt": 700, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 80, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 9, "fy1": {"revenue": 800, "ebitda": 195, "ebit": 122, "net_income": 117}, "fy2": {"revenue": 880, "ebitda": 215, "ebit": 134, "net_income": 129}, "revenue_growth": 0.10, "ebitda_margin": 0.2439, "estimate_date": "2026-03-02"},
    {"name": "Crestline Automation", "price": 80, "basic_shares": 68, "dilutive_securities": {"warrants": [{"count": 4, "strike": 40}]}, "cash_and_investments": 200, "total_debt": 271, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 60, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 6, "fy1": {"revenue": 1000, "ebitda": 240, "ebit": 160, "net_income": 130}, "fy2": {"revenue": 1140, "ebitda": 295, "ebit": 180, "net_income": 150}, "revenue_growth": 0.14, "ebitda_margin": 0.25, "estimate_date": "2026-02-28"},
    {"name": "Denholm Sensors", "price": 100, "basic_shares": 70, "cash_and_investments": 200, "total_debt": 237, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 45, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 3, "fy1": {"revenue": 1000, "ebitda": 200, "ebit": 160, "net_income": 136}, "fy2": {"revenue": 1180, "ebitda": 236, "ebit": 188, "net_income": 168}, "revenue_growth": 0.18, "ebitda_margin": 0.20, "estimate_date": "2026-03-10"},
    {"name": "Eldridge Vision", "price": 30, "basic_shares": 95, "dilutive_securities": {"options": [{"count": 10, "strike": 15}]}, "cash_and_investments": 150, "total_debt": 150, "preferred_equity": 0, "noncontrolling_interest": 0, "lease_liabilities": 30, "ebitda_before_lease_expense": false, "fiscal_year_end_month": 12, "fy1": {"revenue": 400, "ebitda": 40, "ebit": -10, "net_income": -25}, "fy2": {"revenue": 488, "ebitda": 60, "ebit": 5, "net_income": -8}, "revenue_growth": 0.22, "ebitda_margin": 0.10, "estimate_date": "2026-03-08"}
  ]
}
JSON
```

## Script output

```json
{
  "currency": "USD",
  "unit": "millions",
  "target_calendar_month": 12,
  "quartile_method": "linear_interpolation_hyndman_fan_type_7",
  "subject": {
    "name": "Cinder Motion Systems",
    "price": 40.0,
    "ebitda_before_lease_expense": false,
    "shares": {
      "basic_shares": 45.0,
      "option_net_shares": 2.0,
      "warrant_net_shares": 0.0,
      "rsu_shares": 1.0,
      "convertible_shares": 4.0,
      "diluted_shares": 52.0
    },
    "valuation": {
      "equity_value": 2080.0,
      "adjusted_debt": 220.0,
      "converted_debt_removed": 100.0,
      "preferred_equity": 40.0,
      "noncontrolling_interest": 20.0,
      "lease_in_ev": 0.0,
      "cash_and_investments": 160.0,
      "ev_bridge": 120.0,
      "enterprise_value": 2200.0
    },
    "calendarised": {
      "fiscal_year_end_month": 12,
      "target_calendar_month": 12,
      "months_fy1": 12,
      "months_fy2": 0,
      "weight_fy1": 1.0,
      "weight_fy2": 0.0,
      "revenue": 550.0,
      "ebitda": 110.0,
      "ebit": 88.0,
      "earnings_basis": "net_income",
      "net_income": 65.0,
      "eps": null
    },
    "operating_metrics": {
      "revenue_growth": 0.08,
      "ebitda_margin": 0.2
    },
    "multiples": {
      "ev_sales": {
        "value": 4.0,
        "reason": null
      },
      "ev_ebitda": {
        "value": 20.0,
        "reason": null
      },
      "ev_ebit": {
        "value": 25.0,
        "reason": null
      },
      "pe": {
        "value": 32.0,
        "reason": null
      }
    }
  },
  "peers": [
    {
      "name": "Alden Robotics",
      "price": 50.0,
      "ebitda_before_lease_expense": false,
      "shares": {
        "basic_shares": 40.0,
        "option_net_shares": 0.0,
        "warrant_net_shares": 0.0,
        "rsu_shares": 0.0,
        "convertible_shares": 0.0,
        "diluted_shares": 40.0
      },
      "valuation": {
        "equity_value": 2000.0,
        "adjusted_debt": 300.0,
        "converted_debt_removed": 0.0,
        "preferred_equity": 0.0,
        "noncontrolling_interest": 0.0,
        "lease_in_ev": 0.0,
        "cash_and_investments": 200.0,
        "ev_bridge": 100.0,
        "enterprise_value": 2100.0
      },
      "calendarised": {
        "fiscal_year_end_month": 12,
        "target_calendar_month": 12,
        "months_fy1": 12,
        "months_fy2": 0,
        "weight_fy1": 1.0,
        "weight_fy2": 0.0,
        "revenue": 600.0,
        "ebitda": 105.0,
        "ebit": 84.0,
        "earnings_basis": "net_income",
        "net_income": 80.0,
        "eps": null
      },
      "operating_metrics": {
        "revenue_growth": 0.06,
        "ebitda_margin": 0.175
      },
      "multiples": {
        "ev_sales": {
          "value": 3.5,
          "reason": null
        },
        "ev_ebitda": {
          "value": 20.0,
          "reason": null
        },
        "ev_ebit": {
          "value": 25.0,
          "reason": null
        },
        "pe": {
          "value": 25.0,
          "reason": null
        }
      }
    },
    {
      "name": "Bramwell Controls",
      "price": 60.0,
      "ebitda_before_lease_expense": false,
      "shares": {
        "basic_shares": 58.0,
        "option_net_shares": 0.0,
        "warrant_net_shares": 0.0,
        "rsu_shares": 2.0,
        "convertible_shares": 0.0,
        "diluted_shares": 60.0
      },
      "valuation": {
        "equity_value": 3600.0,
        "adjusted_debt": 700.0,
        "converted_debt_removed": 0.0,
        "preferred_equity": 0.0,
        "noncontrolling_interest": 0.0,
        "lease_in_ev": 0.0,
        "cash_and_investments": 200.0,
        "ev_bridge": 500.0,
        "enterprise_value": 4100.0
      },
      "calendarised": {
        "fiscal_year_end_month": 9,
        "target_calendar_month": 12,
        "months_fy1": 9,
        "months_fy2": 3,
        "weight_fy1": 0.75,
        "weight_fy2": 0.25,
        "revenue": 820.0,
        "ebitda": 200.0,
        "ebit": 125.0,
        "earnings_basis": "net_income",
        "net_income": 120.0,
        "eps": null
      },
      "operating_metrics": {
        "revenue_growth": 0.1,
        "ebitda_margin": 0.2439
      },
      "multiples": {
        "ev_sales": {
          "value": 5.0,
          "reason": null
        },
        "ev_ebitda": {
          "value": 20.5,
          "reason": null
        },
        "ev_ebit": {
          "value": 32.8,
          "reason": null
        },
        "pe": {
          "value": 30.0,
          "reason": null
        }
      }
    },
    {
      "name": "Crestline Automation",
      "price": 80.0,
      "ebitda_before_lease_expense": false,
      "shares": {
        "basic_shares": 68.0,
        "option_net_shares": 0.0,
        "warrant_net_shares": 2.0,
        "rsu_shares": 0.0,
        "convertible_shares": 0.0,
        "diluted_shares": 70.0
      },
      "valuation": {
        "equity_value": 5600.0,
        "adjusted_debt": 271.0,
        "converted_debt_removed": 0.0,
        "preferred_equity": 0.0,
        "noncontrolling_interest": 0.0,
        "lease_in_ev": 0.0,
        "cash_and_investments": 200.0,
        "ev_bridge": 71.0,
        "enterprise_value": 5671.0
      },
      "calendarised": {
        "fiscal_year_end_month": 6,
        "target_calendar_month": 12,
        "months_fy1": 6,
        "months_fy2": 6,
        "weight_fy1": 0.5,
        "weight_fy2": 0.5,
        "revenue": 1070.0,
        "ebitda": 267.5,
        "ebit": 170.0,
        "earnings_basis": "net_income",
        "net_income": 140.0,
        "eps": null
      },
      "operating_metrics": {
        "revenue_growth": 0.14,
        "ebitda_margin": 0.25
      },
      "multiples": {
        "ev_sales": {
          "value": 5.3,
          "reason": null
        },
        "ev_ebitda": {
          "value": 21.2,
          "reason": null
        },
        "ev_ebit": {
          "value": 33.3588,
          "reason": null
        },
        "pe": {
          "value": 40.0,
          "reason": null
        }
      }
    },
    {
      "name": "Denholm Sensors",
      "price": 100.0,
      "ebitda_before_lease_expense": false,
      "shares": {
        "basic_shares": 70.0,
        "option_net_shares": 0.0,
        "warrant_net_shares": 0.0,
        "rsu_shares": 0.0,
        "convertible_shares": 0.0,
        "diluted_shares": 70.0
      },
      "valuation": {
        "equity_value": 7000.0,
        "adjusted_debt": 237.0,
        "converted_debt_removed": 0.0,
        "preferred_equity": 0.0,
        "noncontrolling_interest": 0.0,
        "lease_in_ev": 0.0,
        "cash_and_investments": 200.0,
        "ev_bridge": 37.0,
        "enterprise_value": 7037.0
      },
      "calendarised": {
        "fiscal_year_end_month": 3,
        "target_calendar_month": 12,
        "months_fy1": 3,
        "months_fy2": 9,
        "weight_fy1": 0.25,
        "weight_fy2": 0.75,
        "revenue": 1135.0,
        "ebitda": 227.0,
        "ebit": 181.0,
        "earnings_basis": "net_income",
        "net_income": 160.0,
        "eps": null
      },
      "operating_metrics": {
        "revenue_growth": 0.18,
        "ebitda_margin": 0.2
      },
      "multiples": {
        "ev_sales": {
          "value": 6.2,
          "reason": null
        },
        "ev_ebitda": {
          "value": 31.0,
          "reason": null
        },
        "ev_ebit": {
          "value": 38.8785,
          "reason": null
        },
        "pe": {
          "value": 43.75,
          "reason": null
        }
      }
    },
    {
      "name": "Eldridge Vision",
      "price": 30.0,
      "ebitda_before_lease_expense": false,
      "shares": {
        "basic_shares": 95.0,
        "option_net_shares": 5.0,
        "warrant_net_shares": 0.0,
        "rsu_shares": 0.0,
        "convertible_shares": 0.0,
        "diluted_shares": 100.0
      },
      "valuation": {
        "equity_value": 3000.0,
        "adjusted_debt": 150.0,
        "converted_debt_removed": 0.0,
        "preferred_equity": 0.0,
        "noncontrolling_interest": 0.0,
        "lease_in_ev": 0.0,
        "cash_and_investments": 150.0,
        "ev_bridge": 0.0,
        "enterprise_value": 3000.0
      },
      "calendarised": {
        "fiscal_year_end_month": 12,
        "target_calendar_month": 12,
        "months_fy1": 12,
        "months_fy2": 0,
        "weight_fy1": 1.0,
        "weight_fy2": 0.0,
        "revenue": 400.0,
        "ebitda": 40.0,
        "ebit": -10.0,
        "earnings_basis": "net_income",
        "net_income": -25.0,
        "eps": null
      },
      "operating_metrics": {
        "revenue_growth": 0.22,
        "ebitda_margin": 0.1
      },
      "multiples": {
        "ev_sales": {
          "value": 7.5,
          "reason": null
        },
        "ev_ebitda": {
          "value": 75.0,
          "reason": null
        },
        "ev_ebit": {
          "value": null,
          "reason": "Calendarised EBIT is zero or negative"
        },
        "pe": {
          "value": null,
          "reason": "Calendarised net income is zero or negative"
        }
      }
    }
  ],
  "peer_statistics": {
    "multiples": {
      "ev_sales": {
        "count_used": 5,
        "excluded_count": 0,
        "min": 3.5,
        "q1": 5.0,
        "median": 5.3,
        "q3": 6.2,
        "max": 7.5
      },
      "ev_ebitda": {
        "count_used": 5,
        "excluded_count": 0,
        "min": 20.0,
        "q1": 20.5,
        "median": 21.2,
        "q3": 31.0,
        "max": 75.0
      },
      "ev_ebit": {
        "count_used": 4,
        "excluded_count": 1,
        "min": 25.0,
        "q1": 30.85,
        "median": 33.0794,
        "q3": 34.7387,
        "max": 38.8785
      },
      "pe": {
        "count_used": 4,
        "excluded_count": 1,
        "min": 25.0,
        "q1": 28.75,
        "median": 35.0,
        "q3": 40.9375,
        "max": 43.75
      }
    },
    "operating_metrics": {
      "revenue_growth": {
        "count_used": 5,
        "excluded_count": 0,
        "min": 0.06,
        "q1": 0.1,
        "median": 0.14,
        "q3": 0.18,
        "max": 0.22
      },
      "ebitda_margin": {
        "count_used": 5,
        "excluded_count": 0,
        "min": 0.1,
        "q1": 0.175,
        "median": 0.2,
        "q3": 0.2439,
        "max": 0.25
      }
    }
  },
  "implied_subject_valuation": {
    "ev_sales": {
      "available": true,
      "q1": {
        "peer_multiple": 5.0,
        "implied_enterprise_value": 2750.0,
        "implied_equity_value": 2630.0,
        "implied_price_per_share": 50.5769,
        "vs_current_price": 0.2644
      },
      "median": {
        "peer_multiple": 5.3,
        "implied_enterprise_value": 2915.0,
        "implied_equity_value": 2795.0,
        "implied_price_per_share": 53.75,
        "vs_current_price": 0.3438
      },
      "q3": {
        "peer_multiple": 6.2,
        "implied_enterprise_value": 3410.0,
        "implied_equity_value": 3290.0,
        "implied_price_per_share": 63.2692,
        "vs_current_price": 0.5817
      }
    },
    "ev_ebitda": {
      "available": true,
      "q1": {
        "peer_multiple": 20.5,
        "implied_enterprise_value": 2255.0,
        "implied_equity_value": 2135.0,
        "implied_price_per_share": 41.0577,
        "vs_current_price": 0.0264
      },
      "median": {
        "peer_multiple": 21.2,
        "implied_enterprise_value": 2332.0,
        "implied_equity_value": 2212.0,
        "implied_price_per_share": 42.5385,
        "vs_current_price": 0.0635
      },
      "q3": {
        "peer_multiple": 31.0,
        "implied_enterprise_value": 3410.0,
        "implied_equity_value": 3290.0,
        "implied_price_per_share": 63.2692,
        "vs_current_price": 0.5817
      }
    },
    "ev_ebit": {
      "available": true,
      "q1": {
        "peer_multiple": 30.85,
        "implied_enterprise_value": 2714.8,
        "implied_equity_value": 2594.8,
        "implied_price_per_share": 49.9,
        "vs_current_price": 0.2475
      },
      "median": {
        "peer_multiple": 33.0794,
        "implied_enterprise_value": 2910.9882,
        "implied_equity_value": 2790.9882,
        "implied_price_per_share": 53.6729,
        "vs_current_price": 0.3418
      },
      "q3": {
        "peer_multiple": 34.7387,
        "implied_enterprise_value": 3057.0083,
        "implied_equity_value": 2937.0083,
        "implied_price_per_share": 56.4809,
        "vs_current_price": 0.412
      }
    },
    "pe": {
      "available": true,
      "q1": {
        "peer_multiple": 28.75,
        "implied_equity_value": 1868.75,
        "implied_price_per_share": 35.9375,
        "vs_current_price": -0.1016
      },
      "median": {
        "peer_multiple": 35.0,
        "implied_equity_value": 2275.0,
        "implied_price_per_share": 43.75,
        "vs_current_price": 0.0938
      },
      "q3": {
        "peer_multiple": 40.9375,
        "implied_equity_value": 2660.9375,
        "implied_price_per_share": 51.1719,
        "vs_current_price": 0.2793
      }
    }
  },
  "growth_regression": {
    "available": true,
    "peer_count": 5,
    "slope": 23.0,
    "intercept": 2.28,
    "r_squared": 0.964,
    "subject_revenue_growth": 0.08,
    "subject_actual_ev_sales": 4.0,
    "subject_fitted_ev_sales": 4.12,
    "subject_residual_ev_sales": -0.12,
    "subject_implied_enterprise_value": 2266.0,
    "subject_implied_equity_value": 2146.0,
    "subject_implied_price_per_share": 41.2692,
    "subject_vs_current_price": 0.0317
  },
  "warnings": [
    "Cinder Motion Systems: convertible(s) treated as equity under if-converted method; verify P/E earnings include after-tax convertible interest add-back (ASC 260-10-45).",
    "Eldridge Vision: P/E is null (Calendarised net income is zero or negative).",
    "Eldridge Vision: EV/EBIT is null (Calendarised EBIT is zero or negative).",
    "Growth-adjusted OLS regression uses 5 peer(s) (< 6); slope, intercept and R^2 have low statistical reliability."
  ]
}
```

## Model answer

**Cinder Motion Systems is not meaningfully cheap against peers—its apparent EV/Sales discount (`4.00x` vs `5.30x` peer median) is almost entirely explained by slower revenue growth (`8.0%` vs `14.0%` peer median).** All figures below are as of `2026-03-15` in `USD` `millions` (per-share figures in `USD`), calendarised to December on a US GAAP ASC 842 basis (operating leases excluded from EV across all six companies). Balance-sheet inputs and prices are reported facts; CY2026 revenue, EBITDA, EBIT and net income are forward estimates; quartile and OLS bridges are analytical outputs.

- **Subject dilution and EV bridge:** Cinder's `45.0M` basic shares expand to `52.0M` diluted shares (`+2.0M` net ITM options, `+1.0M` RSUs, `+4.0M` if-converted shares from the `$100M` convertible at `$25`; out-of-the-money `$50` options add `0`). Equity value is `$2,080.0M`. Removing the converted `$100M` from `$320M` total debt leaves `$220.0M` adjusted debt; adding `$40.0M` preferred and `$20.0M` noncontrolling interest and subtracting `$160.0M` cash gives an EV bridge of `$120.0M` and EV of `$2,200.0M`.
- **Peer multiples (linear interpolation, Hyndman & Fan Type 7; nulls excluded):**
  - `EV/Sales` (`n=5`): Q1 `5.00x`, median `5.30x`, Q3 `6.20x` -> implies `$50.58–$63.27/sh` (median `$53.75`, `+34.4%`).
  - `EV/EBITDA` (`n=5`, note Eldridge's `75.0x` outlier does not distort the median): Q1 `20.50x`, median `21.20x`, Q3 `31.00x` -> implies `$41.06–$63.27/sh` (median `$42.54`, `+6.3%`).
  - `EV/EBIT` (`n=4`, Eldridge excluded for negative EBIT): Q1 `30.85x`, median `33.08x`, Q3 `34.74x` -> implies `$49.90–$56.48/sh` (median `$53.67`, `+34.2%`).
  - `P/E` (`n=4`, Eldridge excluded for negative net income): Q1 `28.75x`, median `35.00x`, Q3 `40.94x` -> implies `$35.94–$51.17/sh` (median `$43.75`, `+9.4%`).
- **Growth-adjusted EV/Sales check:** Across the 5 peers, `EV/Sales = 2.28 + 23.0 × revenue_growth` (`R² = 0.9640`, directional warning because `5 < 6` peers). At Cinder's `8.0%` revenue growth, the fitted multiple is `4.12x` (residual `-0.12x`), bridging to `$41.27/sh` (`+3.2%`), right alongside the EV/EBITDA median (`$42.54`) and P/E median (`$43.75`).
- **Warnings and verification before acting:** (1) Confirm whether Cinder's `$65M` net income estimate already adds back after-tax interest on the `$100M` if-converted bond (ASC 260-10-45); if not, Cinder's true P/E is slightly lower than `32.0x`. (2) Peer medians only describe where these five peers trade—run an intrinsic cross-check (e.g., reverse DCF) to test whether `20–21x` EV/EBITDA is rich for the entire sector. (3) Cinder's higher implied value on EV/EBIT (`$53.67`) reflects lower D&A intensity (`20%` of EBITDA vs `33–37%` for Bramwell and Crestline); check whether Cinder is under-investing in capex.
- **What would change the conclusion:** Evidence of sustainable revenue acceleration toward `12–14%` (which would lift the growth-adjusted multiple toward `5.0–5.5x` EV/Sales) or higher-margin software mix expansion above `24%` EBITDA margin without rising dilution.

## Check the arithmetic

- **Cinder diluted shares and EV:**
  - ITM options (`$40 > $20`): `4 - 4 × (20 / 40) = 2.0M`; OTM options (`$40 <= $50`): `0`.
  - RSUs: `1.0M`. Convertible (`$40 > $25`, `"equity"`): `100 / 25 = 4.0M` shares; debt removed = `$100M`.
  - Diluted shares = `45 + 2 + 1 + 4 = 52.0M`; Equity Value = `40 × 52 = $2,080.0M`.
  - Adjusted debt = `320 - 100 = $220.0M`; Leases in EV = `0` (`ebitda_before_lease_expense = false`).
  - EV bridge = `220 + 40 + 20 + 0 - 160 = $120.0M`; EV = `2,080 + 120 = $2,200.0M`.
  - Multiples: `EV/Sales = 2200/550 = 4.0`, `EV/EBITDA = 2200/110 = 20.0`, `EV/EBIT = 2200/88 = 25.0`, `P/E = 2080/65 = 32.0`.
- **Non-December peer calendarisation (to December, `T = 12`):**
  - Bramwell (`m = 9`): `months_fy1 = ((9 - 12 - 1) % 12) + 1 = 9`, weights `0.75 / 0.25`. Revenue = `0.75(800) + 0.25(880) = 820.0`; EBITDA = `0.75(195) + 0.25(215) = 200.0`; EV = `60 × (58 + 2) + 700 - 200 = 4,100.0`; `EV/Sales = 4100/820 = 5.0`, `EV/EBITDA = 4100/200 = 20.5`.
  - Crestline (`m = 6`): weights `0.50 / 0.50`. Net warrants = `4 - 4 × (40/80) = 2.0` -> `70.0M` diluted shares -> Equity = `5,600.0`, EV = `5,671.0`. Revenue = `0.5(1000 + 1140) = 1,070.0`, EBITDA = `0.5(240 + 295) = 267.5`, `EV/Sales = 5671/1070 = 5.3`, `EV/EBITDA = 5671/267.5 = 21.2`.
  - Denholm (`m = 3`): weights `0.25 / 0.75`. Revenue = `0.25(1000) + 0.75(1180) = 1,135.0`, EBITDA = `0.25(200) + 0.75(236) = 227.0`, EV = `7,037.0`, `EV/Sales = 6.2`, `EV/EBITDA = 31.0`.
- **Peer quartiles (Hyndman & Fan Type 7, `h = (n - 1) × p`):**
  - `EV/Sales` sorted (`n = 5`): `[3.5, 5.0, 5.3, 6.2, 7.5]` -> `h = 1, 2, 3` -> Q1 `5.0`, median `5.3`, Q3 `6.2`.
  - `P/E` sorted (`n = 4`, Eldridge excluded): `[25.0, 30.0, 40.0, 43.75]`. Q1 (`h = 0.75`): `25 + 0.75(30 - 25) = 28.75`; median (`h = 1.5`): `(30 + 40)/2 = 35.0`; Q3 (`h = 2.25`): `40 + 0.25(43.75 - 40) = 40.9375`.
- **Implied subject bridge (EV/EBITDA median `21.2x`):**
  - Implied EV = `21.2 × 110 = $2,332.0M`; Implied Equity = `2,332.0 - 120.0 = $2,212.0M`; Implied Price = `2,212.0 / 52.0 = $42.5385/sh` (`+6.35%`).
- **OLS growth regression (`EV/Sales` on `revenue_growth`, `n = 5`):**
  - Pairs: `(0.06, 3.5), (0.10, 5.0), (0.14, 5.3), (0.18, 6.2), (0.22, 7.5)`; means `x̄ = 0.14`, `ȳ = 5.50`.
  - `S_xx = (-0.08)² + (-0.04)² + 0² + 0.04² + 0.08² = 0.0160`.
  - `S_xy = (-0.08)(-2.0) + (-0.04)(-0.5) + 0 + (0.04)(0.7) + (0.08)(2.0) = 0.16 + 0.02 + 0.028 + 0.16 = 0.3680`.
  - `S_yy = (-2.0)² + (-0.5)² + (-0.2)² + 0.7² + 2.0² = 8.78`.
  - `slope = 0.3680 / 0.0160 = 23.0`; `intercept = 5.50 - 23.0(0.14) = 2.28`; `R² = 0.368² / (0.016 × 8.78) = 0.135424 / 0.14048 = 0.9640`.
  - Subject (`g = 0.08`): fitted `EV/Sales = 2.28 + 23.0(0.08) = 4.12x`; implied EV = `4.12 × 550 = 2,266.0`; implied equity = `2,266.0 - 120.0 = 2,146.0`; implied price = `2,146.0 / 52.0 = $41.2692/sh` (`+3.17%`).
