# Drafting and linting an earnings update for Northwind Components

**Try this prompt**

> Lint my draft Q4 FY2025 earnings update for fictional industrial manufacturer Northwind Components, fix every structural, sourcing and arithmetic defect, and show the corrected sections.

## Draft report with deliberate faults

Save the draft below as [draft_report.md](draft_report.md). All figures for fictional company Northwind Components (NWCP) are synthetic.

```markdown
# Northwind Components: Q4 FY2025 Earnings Update

## Summary

Northwind Components recently reported strong annual revenue of $500M, up 25%, making the stock guaranteed to outperform industrial peers. This note is not investment advice.

## Thesis Evidence

Precision Valves led expansion last quarter as industrial OEM orders accelerated [^1].

| Segment | FY2025 Revenue ($M) | Share of Total |
| --- | ---: | ---: |
| Precision Valves | $310.0 | 62.0% |
| Thermal Sensors | $175.0 | 35.0% |
| **Total** | **$500.0** | **100.0%** |

Source: Northwind Components FY2025 Form 10-K, Note 14 (Segment Reporting).

## Valuation

Our price target is $42, implying 30% upside at 12x EBITDA.

## Risks

Macroeconomic headwinds and rising competition could pressure results.

## Sources and Disclaimer

[^1]: Northwind Components FY2025 Form 10-K, filed 2026-02-20.

This report is for informational purposes only and is not investment advice.
```

## Command

Run [the report linter](../scripts/report_lint.py) from the skill folder (exits `1` when error findings are present):

```sh
python3 scripts/report_lint.py references/draft_report.md
```

## Script output

```json
{
  "findings": [
    {
      "rule_id": "as_of_date",
      "severity": "error",
      "line": 1,
      "excerpt": "# Northwind Components: Q4 FY2025 Earnings Update",
      "message": "No publication or as-of calendar date found in the first 15 lines (for example, 'As of 2026-03-15' or 'March 15, 2026')."
    },
    {
      "rule_id": "required_sections",
      "severity": "error",
      "line": 1,
      "excerpt": "Missing section: what_would_change_the_view",
      "message": "Required section 'what_would_change_the_view' is missing (no heading matched /(what would change|change (?:the|our) view|invalidation|disconfirm|thesis breakers?)/i)."
    },
    {
      "rule_id": "unsourced_figures",
      "severity": "error",
      "line": 5,
      "excerpt": "Northwind Components recently reported strong annual revenue of $500M, up 25%, making the stock guaranteed to outperform industrial peers...",
      "message": "Quantitative claim without a citation marker in the same block (add a Markdown link, footnote [^1], or 'Source:' citation)."
    },
    {
      "rule_id": "relative_dates",
      "severity": "warning",
      "line": 5,
      "excerpt": "Northwind Components recently reported strong annual revenue of $500M, up 25%, making the stock guaranteed to outperform industrial peers...",
      "message": "Relative date 'recently' will go stale; replace with an absolute calendar date or fiscal period (for example, 'Q4 2025' or '2026-03-15')."
    },
    {
      "rule_id": "promissory_language",
      "severity": "error",
      "line": 5,
      "excerpt": "Northwind Components recently reported strong annual revenue of $500M, up 25%, making the stock guaranteed to outperform industrial peers...",
      "message": "Promissory or absolute phrase 'guaranteed' violates fair and balanced presentation; state conditional assumptions and downside scenarios instead."
    },
    {
      "rule_id": "disclaimer_placement",
      "severity": "error",
      "line": 5,
      "excerpt": "Northwind Components recently reported strong annual revenue of $500M, up 25%, making the stock guaranteed to outperform industrial peers...",
      "message": "Found 2 disclaimer blocks (lines 5, 31); include the disclaimer exactly once in the final section."
    },
    {
      "rule_id": "relative_dates",
      "severity": "warning",
      "line": 9,
      "excerpt": "Precision Valves led expansion last quarter as industrial OEM orders accelerated [^1].",
      "message": "Relative date 'last quarter' will go stale; replace with an absolute calendar date or fiscal period (for example, 'Q4 2025' or '2026-03-15')."
    },
    {
      "rule_id": "table_arithmetic",
      "severity": "error",
      "line": 15,
      "excerpt": "| **Total** | **$500.0** | **100.0%** |",
      "message": "Column 'FY2025 Revenue ($M)' sums to 485.0 but Total row reports 500.0 (difference 15.0 exceeds tolerance 2.50)."
    },
    {
      "rule_id": "table_arithmetic",
      "severity": "error",
      "line": 15,
      "excerpt": "| **Total** | **$500.0** | **100.0%** |",
      "message": "Column 'Share of Total' sums to 97.0% but Total row reports 100.0% (difference 3.0% exceeds tolerance 0.50%)."
    },
    {
      "rule_id": "unsourced_figures",
      "severity": "error",
      "line": 21,
      "excerpt": "Our price target is $42, implying 30% upside at 12x EBITDA.",
      "message": "Quantitative claim without a citation marker in the same block (add a Markdown link, footnote [^1], or 'Source:' citation)."
    },
    {
      "rule_id": "price_target_horizon",
      "severity": "error",
      "line": 21,
      "excerpt": "Our price target is $42, implying 30% upside at 12x EBITDA.",
      "message": "Price target or return claim without a time horizon or target date in the same block (for example, '12-month' or 'by 2027-03-15')."
    }
  ],
  "counts": {
    "error": 9,
    "warning": 2,
    "info": 0
  },
  "rules_run": [
    "as_of_date",
    "required_sections",
    "unsourced_figures",
    "relative_dates",
    "promissory_language",
    "price_target_horizon",
    "disclaimer_placement",
    "table_arithmetic"
  ],
  "warnings": []
}
```

## Corrected report

Every lint defect—and the generic risks section that requires editorial judgment—is resolved below. Re-running `report_lint.py` on this revised text produces `0` errors, `0` warnings and exit code `0`.

```markdown
# Northwind Components (NWCP): Q4 FY2025 Earnings Update

As of 2026-03-15 | Price: $32.30 (2026-03-14 close) [^1] | View: Hold (12-month horizon to 2027-03-15)

## Summary

We maintain a Hold view on Northwind Components over a 12-month horizon to 2027-03-15 with a $36.00 base-case valuation (author assumption, +11.5% from $32.30 on 2026-03-14) [^1] [^2]. Reported FY2025 revenue rose 25.0% YoY to $500.0M (reported fact) [^1], beating consensus of $485.0M (consensus estimate as of 2026-02-19) [^2], but trade receivables doubled to $100.0M and GAAP operating cash flow turned negative at -$12.0M (reported fact) [^1]. Our variant view is that consensus FY2026 EBITDA of $95.0M understates working-capital drag; we would upgrade if Q1–Q2 FY2026 days sales outstanding falls back below 55 days with positive free cash flow, or downgrade if gross margin drops below 34.0% [^1] [^2].

## Thesis Evidence

Precision Valves drove FY2025 top-line growth, while the missing $15.0M Aftermarket Services segment reconciles total reported revenue [^1].

| Segment | FY2025 Revenue ($M) | Share of Total | Operating Margin |
| --- | ---: | ---: | ---: |
| Precision Valves | $310.0 | 62.0% | 16.5% |
| Thermal Sensors | $175.0 | 35.0% | 9.0% |
| Aftermarket Services | $15.0 | 3.0% | 22.0% |
| **Total** | **$500.0** | **100.0%** | **14.0%** |

Source: Northwind Components FY2025 Form 10-K, Note 14 (Segment Reporting), filed 2026-02-20.

## Valuation

On a 12-month forward EV/EBITDA multiple of 10.0x applied to our FY2026E EBITDA of $86.0M (author assumption; below company guidance midpoint of $92.0M and consensus of $95.0M as of 2026-03-14), enterprise value is $860.0M [^1] [^2]. Subtracting FY2025 net debt of $140.0M ($190.0M total debt less $50.0M unrestricted cash, reported fact) yields $720.0M equity value, or $36.00 per diluted share on 20.0M diluted shares (+11.5% over 12 months to 2027-03-15; bear $25.00 at 8.0x on $80.0M EBITDA, bull $45.00 at 11.5x on $90.4M EBITDA) [^1].

## Risks

- **Receivables collection failure:** FY2025 net receivables rose from $50.0M to $100.0M (73 DSO vs 46 DSO in FY2024, reported fact); if Q1 FY2026 Form 10-Q shows >15% of receivables past 90 days or a credit-loss provision increase above $5.0M, earnings quality deteriorates directly [^1].
- **OEM order concentration:** Northwind's top two valve buyers accounted for 38.0% of FY2025 revenue (reported fact); a disclosed program delay or backlog cancellation above $30.0M would cut FY2026E EBITDA below $80.0M [^1].

## What Would Change the View

- **Upgrade trigger:** Q1–Q2 FY2026 Form 10-Q reports operating cash flow above $15.0M per quarter, DSO back below 55 days and gross margin holding above 36.0% [^1].
- **Downgrade trigger:** Q1 FY2026 Form 10-Q reports gross margin below 34.0% or net debt rising above $180.0M to fund working capital [^1].

## Change Log

- **2026-03-15:** Maintained Hold; lowered 12-month base valuation from $38.00 (2025-11-18 note) to $36.00 after FY2025 Form 10-K showed -$12.0M operating cash flow and $100.0M ending receivables [^1].

## Sources, Disclosures and Disclaimer

[^1]: Northwind Components FY2025 Form 10-K (period ended 2025-12-31), filed 2026-02-20; market price $32.30 as of 2026-03-14 close (synthetic fixture).
[^2]: Consensus estimates snapshot as of 2026-03-14 (synthetic fixture; 8 covering analysts).

**Disclosure of positions and conflicts:** Neither the author nor any affiliated account holds a long or short position in Northwind Components or receives compensation from the issuer as of 2026-03-15.

This report is prepared for informational purposes only and is not investment advice.
```

## Check the arithmetic

- **Draft table mismatches (line 15):**
  - `FY2025 Revenue ($M)`: `310.0 + 175.0 = 485.0` vs reported Total `500.0`. Difference = `|485.0 - 500.0| = 15.0`. Tolerance = `max(0.5% * 500.0, 0.01) = max(2.50, 0.01) = 2.50`. Since `15.0 > 2.50`, flagged as `error`.
  - `Share of Total`: `62.0% + 35.0% = 97.0%` vs reported Total `100.0%`. Difference = `|97.0 - 100.0| = 3.0%`. Tolerance = `max(0.5% * 100.0, 0.01) = 0.50%`. Since `3.0% > 0.50%`, flagged as `error`.
- **Corrected table reconciliation:**
  - `FY2025 Revenue ($M)`: `310.0 + 175.0 + 15.0 = 500.0` (difference `0.0 <= 2.50`, passes).
  - `Share of Total`: `62.0% + 35.0% + 3.0% = 100.0%` (difference `0.0% <= 0.50%`, passes).
  - `Operating Margin`: skipped as a non-additive ratio column; weighted check by hand: `(310*16.5% + 175*9.0% + 15*22.0%) / 500 = (51.15 + 15.75 + 3.30) / 500 = 70.20 / 500 = 14.04% ~ 14.0%`.
- **Corrected valuation bridge:**
  - Base EV = `10.0 * 86.0 = $860.0M`; Equity value = `860.0 - 140.0 = $720.0M`; Per diluted share = `720.0 / 20.0 = $36.00`; Implied 12-month upside = `(36.00 - 32.30) / 32.30 = 3.70 / 32.30 = +11.46%` (`+11.5%`).
  - Bear per share = `(8.0 * 80.0 - 140.0) / 20.0 = 500.0 / 20.0 = $25.00`; Bull per share = `(11.5 * 90.4 - 140.0) / 20.0 = (1039.6 - 140.0) / 20.0 = 899.6 / 20.0 = $44.98 ~ $45.00`.
- **Draft finding counts:** 9 errors (`as_of_date`, `required_sections`, 2x `unsourced_figures`, `promissory_language`, `disclaimer_placement`, 2x `table_arithmetic`, `price_target_horizon`), 2 warnings (2x `relative_dates`), 0 info.
