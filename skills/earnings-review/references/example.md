# Q2 FY2026 earnings review for Alder Industrial Systems

**Try this prompt**

> Fictional industrial-controls manufacturer Alder Industrial Systems just reported Q2 FY2026 revenue of $540M (+12.5% YoY) vs $525M consensus, adjusted diluted EPS of $1.14 vs $1.08 consensus (GAAP EPS $0.82), guided Q3 revenue to $545M–$565M (consensus $560M), and raised FY2026 revenue guidance from $2,170M–$2,210M to $2,180M–$2,220M (consensus $2,205M). Score the release and tell me whether this is a genuine beat-and-raise.

## Input JSON

All dollar totals for fictional company Alder Industrial Systems are in USD millions (`USD_M`) and per-share figures in `USD/share`. Revenue and guidance are on a GAAP basis matching consensus; Adjusted Diluted EPS and operating margin are on management's non-GAAP adjusted basis (with GAAP Diluted EPS included alongside to track the Regulation G reconciliation gap). Year-to-date H1 FY2026 revenue is `$1,060M` (Q1 `$520M` + Q2 `$540M`), with two quarters remaining against `$1,000M` in H2 FY2025. Reported Q2 revenue growth of `+12.5%` includes a `-1.5` pp FX headwind and `+6.0` pp from an acquisition closed two quarters ago.

```json
{
  "metrics": [
    {"name": "Revenue", "unit": "USD_M", "basis": "gaap", "consensus_basis": "gaap", "actual": 540, "consensus": 525, "prior_year": 480, "prior_quarter": 520, "surprise_history": [-2, 4, 5, 6, 12]},
    {"name": "Adjusted Diluted EPS", "unit": "USD/share", "basis": "adjusted", "consensus_basis": "adjusted", "actual": 1.14, "consensus": 1.08, "prior_year": 1.00, "prior_quarter": 1.05, "surprise_history": [0.02, 0.04, 0.03]},
    {"name": "GAAP Diluted EPS", "unit": "USD/share", "basis": "gaap", "actual": 0.82, "prior_year": 0.80, "prior_quarter": 0.78}
  ],
  "guidance": [
    {"name": "Revenue", "period": "Q3 FY2026", "unit": "USD_M", "basis": "gaap", "consensus_basis": "gaap", "low": 545, "high": 565, "consensus": 560},
    {"name": "Revenue", "period": "FY2026", "unit": "USD_M", "basis": "gaap", "consensus_basis": "gaap", "low": 2180, "high": 2220, "prior_low": 2170, "prior_high": 2210, "consensus": 2205}
  ],
  "full_year": {"name": "Revenue", "unit": "USD_M", "guidance_low": 2180, "guidance_high": 2220, "prior_guidance_low": 2170, "prior_guidance_high": 2210, "ytd_actual": 1060, "quarters_remaining": 2, "prior_year_remainder": 1000, "quarter_beat": 15},
  "organic": {"reported_growth_pct": 12.5, "fx_effect_pct": -1.5, "acquisition_effect_pct": 6.0},
  "margin": {"basis": "adjusted", "current_revenue": 540, "current_operating_income": 113.4, "prior_revenue": 480, "prior_operating_income": 96.0}
}
```

## Command

Run [the earnings scorecard script](../scripts/earnings_scorecard.py) from the skill folder:

```sh
python3 scripts/earnings_scorecard.py <<'JSON'
{
  "metrics": [
    {"name": "Revenue", "unit": "USD_M", "basis": "gaap", "consensus_basis": "gaap", "actual": 540, "consensus": 525, "prior_year": 480, "prior_quarter": 520, "surprise_history": [-2, 4, 5, 6, 12]},
    {"name": "Adjusted Diluted EPS", "unit": "USD/share", "basis": "adjusted", "consensus_basis": "adjusted", "actual": 1.14, "consensus": 1.08, "prior_year": 1.00, "prior_quarter": 1.05, "surprise_history": [0.02, 0.04, 0.03]},
    {"name": "GAAP Diluted EPS", "unit": "USD/share", "basis": "gaap", "actual": 0.82, "prior_year": 0.80, "prior_quarter": 0.78}
  ],
  "guidance": [
    {"name": "Revenue", "period": "Q3 FY2026", "unit": "USD_M", "basis": "gaap", "consensus_basis": "gaap", "low": 545, "high": 565, "consensus": 560},
    {"name": "Revenue", "period": "FY2026", "unit": "USD_M", "basis": "gaap", "consensus_basis": "gaap", "low": 2180, "high": 2220, "prior_low": 2170, "prior_high": 2210, "consensus": 2205}
  ],
  "full_year": {"name": "Revenue", "unit": "USD_M", "guidance_low": 2180, "guidance_high": 2220, "prior_guidance_low": 2170, "prior_guidance_high": 2210, "ytd_actual": 1060, "quarters_remaining": 2, "prior_year_remainder": 1000, "quarter_beat": 15},
  "organic": {"reported_growth_pct": 12.5, "fx_effect_pct": -1.5, "acquisition_effect_pct": 6.0},
  "margin": {"basis": "adjusted", "current_revenue": 540, "current_operating_income": 113.4, "prior_revenue": 480, "prior_operating_income": 96.0}
}
JSON
```

## Script output

```json
{
  "metrics": [
    {
      "name": "Revenue",
      "unit": "USD_M",
      "basis": "gaap",
      "consensus_basis": "gaap",
      "actual": 540.0,
      "consensus": 525.0,
      "surprise": 15.0,
      "surprise_pct": 2.86,
      "yoy_change": 60.0,
      "yoy_growth_pct": 12.5,
      "qoq_change": 20.0,
      "qoq_growth_pct": 3.85,
      "standardized_surprise": 3.0,
      "surprise_history_count": 5,
      "surprise_history_std": 5.0
    },
    {
      "name": "Adjusted Diluted EPS",
      "unit": "USD/share",
      "basis": "adjusted",
      "consensus_basis": "adjusted",
      "actual": 1.14,
      "consensus": 1.08,
      "surprise": 0.06,
      "surprise_pct": 5.56,
      "yoy_change": 0.14,
      "yoy_growth_pct": 14.0,
      "qoq_change": 0.09,
      "qoq_growth_pct": 8.57,
      "standardized_surprise": null,
      "surprise_history_count": 3,
      "surprise_history_std": null
    },
    {
      "name": "GAAP Diluted EPS",
      "unit": "USD/share",
      "basis": "gaap",
      "consensus_basis": null,
      "actual": 0.82,
      "consensus": null,
      "surprise": null,
      "surprise_pct": null,
      "yoy_change": 0.02,
      "yoy_growth_pct": 2.5,
      "qoq_change": 0.04,
      "qoq_growth_pct": 5.13,
      "standardized_surprise": null,
      "surprise_history_count": null,
      "surprise_history_std": null
    }
  ],
  "guidance": [
    {
      "name": "Revenue",
      "period": "Q3 FY2026",
      "unit": "USD_M",
      "basis": "gaap",
      "consensus_basis": "gaap",
      "low": 545.0,
      "high": 565.0,
      "midpoint": 555.0,
      "range_width": 20.0,
      "range_width_pct": 3.6,
      "prior_midpoint": null,
      "midpoint_change": null,
      "midpoint_change_pct": null,
      "vs_consensus": -5.0,
      "vs_consensus_pct": -0.89
    },
    {
      "name": "Revenue",
      "period": "FY2026",
      "unit": "USD_M",
      "basis": "gaap",
      "consensus_basis": "gaap",
      "low": 2180.0,
      "high": 2220.0,
      "midpoint": 2200.0,
      "range_width": 40.0,
      "range_width_pct": 1.82,
      "prior_midpoint": 2190.0,
      "midpoint_change": 10.0,
      "midpoint_change_pct": 0.46,
      "vs_consensus": -5.0,
      "vs_consensus_pct": -0.23
    }
  ],
  "full_year": {
    "name": "Revenue",
    "unit": "USD_M",
    "guidance_low": 2180.0,
    "guidance_high": 2220.0,
    "guidance_midpoint": 2200.0,
    "ytd_actual": 1060.0,
    "quarters_remaining": 2,
    "implied_remainder": {
      "low": 1120.0,
      "midpoint": 1140.0,
      "high": 1160.0
    },
    "implied_per_quarter": {
      "low": 560.0,
      "midpoint": 570.0,
      "high": 580.0
    },
    "prior_year_remainder": 1000.0,
    "implied_remainder_growth_pct": {
      "low": 12.0,
      "midpoint": 14.0,
      "high": 16.0
    },
    "prior_guidance_midpoint": 2190.0,
    "guidance_midpoint_change": 10.0,
    "quarter_beat": 15.0,
    "raise_minus_beat": -5.0
  },
  "organic": {
    "reported_growth_pct": 12.5,
    "fx_effect_pct": -1.5,
    "acquisition_effect_pct": 6.0,
    "organic_growth_pct": 8.0
  },
  "margin": {
    "basis": "adjusted",
    "current_revenue": 540.0,
    "current_operating_income": 113.4,
    "prior_revenue": 480.0,
    "prior_operating_income": 96.0,
    "current_margin_pct": 21.0,
    "prior_margin_pct": 20.0,
    "margin_change_bps": 100.0,
    "revenue_change": 60.0,
    "operating_income_change": 17.4,
    "incremental_margin_pct": 29.0
  },
  "warnings": [
    "Adjusted Diluted EPS: surprise_history has 3 observation(s); at least 4 are required for standardized surprise",
    "Revenue (full_year): guidance midpoint change (10.0) is smaller than the quarter beat (15.0), implying a -5.0 cut to the remaining 2 quarter(s)"
  ]
}
```

## Model answer

**Headline beat, mixed quality — this is an implied second-half cut, not a clean beat-and-raise.**

- **Reported vs consensus (matched bases):** Q2 GAAP revenue of `$540.0M` beat `$525.0M` consensus by `+$15.0M` (`+2.86%`, `SUE = +3.00` against five prior surprises with sample std `$5.0M`). Adjusted diluted EPS of `$1.14` beat `$1.08` adjusted consensus by `+$0.06` (`+5.56%`, `+14.0%` YoY); `standardized_surprise` is `null` because only three prior EPS surprises were supplied (below the 4-observation floor).
- **Guidance implies an H2 cut and a Q4 hockey stick:** Management raised FY2026 revenue guidance midpoint by `+$10.0M` (`$2,190.0M -> $2,200.0M`, still `-$5.0M` or `-0.23%` below consensus `$2,205.0M`), which is `$5.0M` less than Q2's `+$15.0M` beat (`raise_minus_beat = -$5.0M`). Subtracting `$1,060.0M` H1 actuals leaves an implied H2 midpoint of `$1,140.0M` (`$570.0M/quarter`, `+14.0%` YoY vs `$1,000.0M` H2 FY2025). With Q3 guided to a `$555.0M` midpoint (`-$5.0M` / `-0.89%` below consensus `$560.0M`), hitting the FY midpoint requires `$585.0M` in Q4 (`+$30.0M` or `+5.41%` QoQ).
- **Operating quality checks:** Almost half of reported `+12.5%` top-line growth came from M&A (`+6.0` pp), leaving `+8.0%` organic growth after adding back the `-1.5` pp FX drag. Adjusted operating margin expanded `+100 bps` YoY (`20.0% -> 21.0%`) on `+29.0%` incremental margin (`+$17.4M` OI on `+$60.0M` revenue). However, GAAP diluted EPS grew only `+2.5%` YoY (`$0.80 -> $0.82`), widening the non-GAAP add-back gap from `$0.20` to `$0.32/share`.
- **Pending Form 10-Q checks and what would change the view:** Before upgrading estimates, verify in the Q2 Form 10-Q and Regulation G reconciliation: (1) what drove the `+$0.12/share` jump in non-GAAP add-backs (acquisition amortization vs recurring restructuring), (2) effective tax rate, diluted share count and below-the-line interest/other income behind the `+$0.06` EPS beat, (3) Q2 operating cash flow and receivables/inventory growth vs `$540M` sales, (4) backlog/book-to-bill supporting a `$585M` Q4 ramp, and (5) any new demand or customer caveats in Item 1A Risk Factors. Strong Q3 bookings above 1.0x book-to-bill and cash conversion matching adjusted net income would clear the H2 skepticism; flat orders or rising receivables would point to Q2 pull-forward.

## Check the arithmetic

- **Revenue (GAAP):** Surprise `= 540 - 525 = +15.0` (`15 / 525 * 100 = +2.8571% -> 2.86%`). YoY `= (540 - 480) / 480 * 100 = +12.50%`. QoQ `= (540 - 520) / 520 * 100 = +3.8462% -> 3.85%`. History `[-2, 4, 5, 6, 12]` has mean `25 / 5 = 5`, squared deviations `[49, 1, 0, 1, 49]` summing to `100`, sample variance `100 / (5 - 1) = 25`, sample std `sqrt(25) = 5.0`, so `SUE = 15 / 5.0 = 3.0000`.
- **Adjusted Diluted EPS:** Surprise `= 1.14 - 1.08 = +0.06` (`0.06 / 1.08 * 100 = +5.5556% -> 5.56%`). YoY `= (1.14 - 1.00) / 1.00 * 100 = +14.00%`. QoQ `= (1.14 - 1.05) / 1.05 * 100 = +8.5714% -> 8.57%`. History has `3 < 4` observations, so `standardized_surprise = null`.
- **GAAP Diluted EPS:** YoY `= (0.82 - 0.80) / 0.80 * 100 = +2.50%`. QoQ `= (0.82 - 0.78) / 0.78 * 100 = +5.1282% -> 5.13%`. GAAP-to-adjusted spread widened from `$1.00 - $0.80 = $0.20` to `$1.14 - $0.82 = $0.32/share`.
- **Guidance:** Q3 midpoint `= (545 + 565) / 2 = 555.0`, width `= 20.0` (`20 / 555 * 100 = 3.60%`), vs consensus `= 555 - 560 = -5.0` (`-5 / 560 * 100 = -0.89%`). FY2026 midpoint `= (2180 + 2220) / 2 = 2200.0`, prior midpoint `= (2170 + 2210) / 2 = 2190.0`, change `= +10.0` (`10 / 2190 * 100 = +0.46%`), width `= 40.0` (`40 / 2200 * 100 = 1.82%`), vs consensus `= 2200 - 2205 = -5.0` (`-5 / 2205 * 100 = -0.23%`).
- **Implied full-year remainder:** `FY low/mid/high - YTD (1060) = 1120 / 1140 / 1160`. Divided by `2` remaining quarters `= 560 / 570 / 580` per quarter. Implied H2 YoY growth vs `$1,000M`: `(1120 - 1000) / 1000 = +12.0%`, `(1140 - 1000) / 1000 = +14.0%`, `(1160 - 1000) / 1000 = +16.0%`. Beat-vs-raise check: `10.0 - 15.0 = -5.0` (implied H2 cut). Implied Q4 midpoint `= 1140 - 555 = 585.0`.
- **Organic growth bridge:** `12.5 - (-1.5) - 6.0 = 8.0%`.
- **Adjusted operating margin:** Current `= 113.4 / 540 * 100 = 21.00%`; prior `= 96.0 / 480 * 100 = 20.00%`; change `= (0.21 - 0.20) * 10000 = +100.0 bps`; incremental margin `= (113.4 - 96.0) / (540 - 480) * 100 = 17.4 / 60.0 * 100 = 29.00%`.
