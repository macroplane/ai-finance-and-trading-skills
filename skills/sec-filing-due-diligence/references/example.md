# Aligning SEC EDGAR XBRL periods and TTM revenue

**Try this prompt**

> Pull Northwind Components Inc.'s quarterly, annual and trailing-twelve-month revenue through Q1 FY2026 from its saved SEC EDGAR `companyfacts` JSON, check whether any prior quarter was restated, and compute Q1 YoY revenue growth.

## Input JSON

Save the fixture as [companyfacts.json](companyfacts.json) (fictional issuer, non-calendar fiscal year ending January 31, same schema as SEC EDGAR `companyfacts`).

```json
{
  "cik": 1000001,
  "entityName": "Northwind Components Inc.",
  "facts": {
    "us-gaap": {
      "RevenueFromContractWithCustomerExcludingAssessedTax": {
        "label": "Revenue from Contract with Customer, Excluding Assessed Tax",
        "units": {
          "USD": [
            {
              "start": "2024-02-01",
              "end": "2024-04-30",
              "val": 122000000,
              "accn": "0001000001-24-000014",
              "fy": 2025,
              "fp": "Q1",
              "form": "10-Q",
              "filed": "2024-06-03",
              "frame": "CY2024Q1"
            },
            {
              "start": "2024-02-01",
              "end": "2024-04-30",
              "val": 120000000,
              "accn": "0001000001-24-000021",
              "fy": 2025,
              "fp": "Q1",
              "form": "10-Q/A",
              "filed": "2024-08-15",
              "frame": "CY2024Q1"
            },
            {
              "start": "2024-05-01",
              "end": "2024-07-31",
              "val": 125000000,
              "accn": "0001000001-24-000028",
              "fy": 2025,
              "fp": "Q2",
              "form": "10-Q",
              "filed": "2024-09-04",
              "frame": "CY2024Q2"
            },
            {
              "start": "2024-02-01",
              "end": "2024-07-31",
              "val": 245000000,
              "accn": "0001000001-24-000028",
              "fy": 2025,
              "fp": "Q2",
              "form": "10-Q",
              "filed": "2024-09-04"
            },
            {
              "start": "2024-08-01",
              "end": "2024-10-31",
              "val": 130000000,
              "accn": "0001000001-24-000039",
              "fy": 2025,
              "fp": "Q3",
              "form": "10-Q",
              "filed": "2024-12-04",
              "frame": "CY2024Q3"
            },
            {
              "start": "2024-02-01",
              "end": "2024-10-31",
              "val": 375000000,
              "accn": "0001000001-24-000039",
              "fy": 2025,
              "fp": "Q3",
              "form": "10-Q",
              "filed": "2024-12-04"
            },
            {
              "start": "2024-02-01",
              "end": "2025-01-31",
              "val": 510000000,
              "accn": "0001000001-25-000009",
              "fy": 2025,
              "fp": "FY",
              "form": "10-K",
              "filed": "2025-03-26",
              "frame": "CY2024"
            },
            {
              "start": "2024-02-01",
              "end": "2024-04-30",
              "val": 120000000,
              "accn": "0001000001-25-000018",
              "fy": 2026,
              "fp": "Q1",
              "form": "10-Q",
              "filed": "2025-06-02"
            },
            {
              "start": "2025-02-01",
              "end": "2025-04-30",
              "val": 132000000,
              "accn": "0001000001-25-000018",
              "fy": 2026,
              "fp": "Q1",
              "form": "10-Q",
              "filed": "2025-06-02",
              "frame": "CY2025Q1"
            }
          ]
        }
      },
      "CashAndCashEquivalentsAtCarryingValue": {
        "label": "Cash and Cash Equivalents, at Carrying Value",
        "units": {
          "USD": [
            {
              "end": "2025-01-31",
              "val": 84000000,
              "accn": "0001000001-25-000009",
              "fy": 2025,
              "fp": "FY",
              "form": "10-K",
              "filed": "2025-03-26",
              "frame": "CY2024Q4I"
            },
            {
              "end": "2025-01-31",
              "val": 84000000,
              "accn": "0001000001-25-000018",
              "fy": 2026,
              "fp": "Q1",
              "form": "10-Q",
              "filed": "2025-06-02"
            },
            {
              "end": "2025-04-30",
              "val": 91500000,
              "accn": "0001000001-25-000018",
              "fy": 2026,
              "fp": "Q1",
              "form": "10-Q",
              "filed": "2025-06-02",
              "frame": "CY2025Q1I"
            }
          ]
        }
      }
    }
  }
}
```

## Command

Run [xbrl_periods.py](../scripts/xbrl_periods.py) from this skill folder:

```sh
python3 scripts/xbrl_periods.py references/companyfacts.json --concept RevenueFromContractWithCustomerExcludingAssessedTax --unit USD
```

## Script output

```json
{
  "cik": 1000001,
  "entity_name": "Northwind Components Inc.",
  "taxonomy": "us-gaap",
  "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
  "unit": "USD",
  "fact_kind": "duration",
  "periods": [
    {
      "period_type": "quarter",
      "start": "2024-02-01",
      "end": "2024-04-30",
      "duration_days": 90,
      "val": 120000000,
      "derived": false,
      "restated": true,
      "filed": "2025-06-02",
      "form": "10-Q",
      "accn": "0001000001-25-000018",
      "filing_fy": 2026,
      "filing_fp": "Q1",
      "frame": null,
      "filing_count": 3,
      "prior_values": [
        {
          "val": 122000000,
          "delta": -2000000,
          "filed": "2024-06-03",
          "form": "10-Q",
          "accn": "0001000001-24-000014"
        }
      ]
    },
    {
      "period_type": "quarter",
      "start": "2024-05-01",
      "end": "2024-07-31",
      "duration_days": 92,
      "val": 125000000,
      "derived": false,
      "restated": false,
      "filed": "2024-09-04",
      "form": "10-Q",
      "accn": "0001000001-24-000028",
      "filing_fy": 2025,
      "filing_fp": "Q2",
      "frame": "CY2024Q2",
      "filing_count": 1
    },
    {
      "period_type": "ytd_6m",
      "start": "2024-02-01",
      "end": "2024-07-31",
      "duration_days": 182,
      "val": 245000000,
      "derived": false,
      "restated": false,
      "filed": "2024-09-04",
      "form": "10-Q",
      "accn": "0001000001-24-000028",
      "filing_fy": 2025,
      "filing_fp": "Q2",
      "frame": null,
      "filing_count": 1
    },
    {
      "period_type": "quarter",
      "start": "2024-08-01",
      "end": "2024-10-31",
      "duration_days": 92,
      "val": 130000000,
      "derived": false,
      "restated": false,
      "filed": "2024-12-04",
      "form": "10-Q",
      "accn": "0001000001-24-000039",
      "filing_fy": 2025,
      "filing_fp": "Q3",
      "frame": "CY2024Q3",
      "filing_count": 1
    },
    {
      "period_type": "ytd_9m",
      "start": "2024-02-01",
      "end": "2024-10-31",
      "duration_days": 274,
      "val": 375000000,
      "derived": false,
      "restated": false,
      "filed": "2024-12-04",
      "form": "10-Q",
      "accn": "0001000001-24-000039",
      "filing_fy": 2025,
      "filing_fp": "Q3",
      "frame": null,
      "filing_count": 1
    },
    {
      "period_type": "quarter",
      "start": "2024-11-01",
      "end": "2025-01-31",
      "duration_days": 92,
      "val": 135000000,
      "derived": true,
      "derivation": "annual_minus_ytd_9m",
      "restated": false,
      "filed": "2025-03-26",
      "form": "10-K",
      "accn": "0001000001-25-000009",
      "filing_fy": 2025,
      "filing_fp": "Q4 (derived)",
      "frame": null,
      "filing_count": 0,
      "source_periods": {
        "annual": {
          "start": "2024-02-01",
          "end": "2025-01-31",
          "val": 510000000,
          "filed": "2025-03-26",
          "form": "10-K",
          "accn": "0001000001-25-000009"
        },
        "ytd_9m": {
          "start": "2024-02-01",
          "end": "2024-10-31",
          "val": 375000000,
          "filed": "2024-12-04",
          "form": "10-Q",
          "accn": "0001000001-24-000039"
        }
      }
    },
    {
      "period_type": "annual",
      "start": "2024-02-01",
      "end": "2025-01-31",
      "duration_days": 366,
      "val": 510000000,
      "derived": false,
      "restated": false,
      "filed": "2025-03-26",
      "form": "10-K",
      "accn": "0001000001-25-000009",
      "filing_fy": 2025,
      "filing_fp": "FY",
      "frame": "CY2024",
      "filing_count": 1
    },
    {
      "period_type": "quarter",
      "start": "2025-02-01",
      "end": "2025-04-30",
      "duration_days": 89,
      "val": 132000000,
      "derived": false,
      "restated": false,
      "filed": "2025-06-02",
      "form": "10-Q",
      "accn": "0001000001-25-000018",
      "filing_fy": 2026,
      "filing_fp": "Q1",
      "frame": "CY2025Q1",
      "filing_count": 1
    }
  ],
  "ttm": [
    {
      "start": "2024-02-01",
      "end": "2025-01-31",
      "duration_days": 366,
      "val": 510000000,
      "includes_derived_q4": true,
      "includes_restated": true,
      "quarters": [
        {
          "start": "2024-02-01",
          "end": "2024-04-30",
          "val": 120000000,
          "derived": false,
          "restated": true
        },
        {
          "start": "2024-05-01",
          "end": "2024-07-31",
          "val": 125000000,
          "derived": false,
          "restated": false
        },
        {
          "start": "2024-08-01",
          "end": "2024-10-31",
          "val": 130000000,
          "derived": false,
          "restated": false
        },
        {
          "start": "2024-11-01",
          "end": "2025-01-31",
          "val": 135000000,
          "derived": true,
          "restated": false
        }
      ]
    },
    {
      "start": "2024-05-01",
      "end": "2025-04-30",
      "duration_days": 365,
      "val": 522000000,
      "includes_derived_q4": true,
      "includes_restated": false,
      "quarters": [
        {
          "start": "2024-05-01",
          "end": "2024-07-31",
          "val": 125000000,
          "derived": false,
          "restated": false
        },
        {
          "start": "2024-08-01",
          "end": "2024-10-31",
          "val": 130000000,
          "derived": false,
          "restated": false
        },
        {
          "start": "2024-11-01",
          "end": "2025-01-31",
          "val": 135000000,
          "derived": true,
          "restated": false
        },
        {
          "start": "2025-02-01",
          "end": "2025-04-30",
          "val": 132000000,
          "derived": false,
          "restated": false
        }
      ]
    }
  ],
  "warnings": []
}
```

## Sample answer

**Northwind Components Inc. (CIK 0001000001, fiscal year ending January 31) generated $522.0M in TTM revenue through Q1 FY2026 (ended 2025-04-30), up from $510.0M in FY2025 (ended 2025-01-31).** Q1 FY2026 revenue of $132.0M grew **+10.00% YoY** against restated Q1 FY2025 revenue of $120.0M (not the original $122.0M).

| Fiscal Period | Date Range | Days | Type | Revenue (USD) | Flags | Filing Source |
| :--- | :--- | ---: | :--- | ---: | :--- | :--- |
| Q1 FY2025 | 2024-02-01 to 2024-04-30 | 90 | Quarter | $120,000,000 | Restated (-$2.0M vs 2024-06-03 10-Q) | 10-Q filed 2025-06-02 (`0001000001-25-000018`) |
| Q2 FY2025 | 2024-05-01 to 2024-07-31 | 92 | Quarter | $125,000,000 | Reported | 10-Q filed 2024-09-04 (`0001000001-24-000028`) |
| Q3 FY2025 | 2024-08-01 to 2024-10-31 | 92 | Quarter | $130,000,000 | Reported | 10-Q filed 2024-12-04 (`0001000001-24-000039`) |
| Q4 FY2025 | 2024-11-01 to 2025-01-31 | 92 | Quarter | $135,000,000 | Derived (`FY2025 - 9M FY2025`) | 10-K filed 2025-03-26 (`0001000001-25-000009`) |
| FY2025 | 2024-02-01 to 2025-01-31 | 366 | Annual | $510,000,000 | Reported | 10-K filed 2025-03-26 (`0001000001-25-000009`) |
| Q1 FY2026 | 2025-02-01 to 2025-04-30 | 89 | Quarter | $132,000,000 | Reported | 10-Q filed 2025-06-02 (`0001000001-25-000018`) |

- **Restatement flag:** Q1 FY2025 was initially filed at $122.0M in the 10-Q (`0001000001-24-000014`, filed 2024-06-03), amended down by $2.0M to $120.0M in the 10-Q/A (`0001000001-24-000021`, filed 2024-08-15), and carried at $120.0M in the comparative column of the Q1 FY2026 10-Q (`0001000001-25-000018`, filed 2025-06-02). Inspect the 10-Q/A explanatory note and any related Form 8-K Item 4.02 to determine whether the $2.0M adjustment reflects an accounting error or a benign reclassification.
- **What would change the conclusion:** A subsequent restatement of Q2–Q4 FY2025, an acquisition or divestiture distorting organic growth, or a shift in customer concentration in the FY2025 10-K Item 8 notes.

## Check the arithmetic

- **Duration classification (inclusive days):**
  - Q1 FY2025 (`2024-02-01` to `2024-04-30`, leap year): `29 + 31 + 30 = 90` days (`quarter`).
  - H1 FY2025 (`2024-02-01` to `2024-07-31`): `90 + 92 = 182` days (`ytd_6m`) — kept separate from quarterly sums; note `120M + 125M = 245M`.
  - 9M FY2025 (`2024-02-01` to `2024-10-31`): `182 + 92 = 274` days (`ytd_9m`) — reconciles to `120M + 125M + 130M = 375M`.
  - FY2025 (`2024-02-01` to `2025-01-31`): `274 + 92 = 366` days (`annual`).
  - Q1 FY2026 (`2025-02-01` to `2025-04-30`, non-leap year): `28 + 31 + 30 = 89` days (`quarter`).
- **Derived Q4 FY2025 (`2024-11-01` to `2025-01-31`, 92 days):**
  - `FY2025 ($510,000,000) - 9M FY2025 ($375,000,000) = $135,000,000`.
- **TTM through 2025-01-31 (366 days):**
  - `$120,000,000 + $125,000,000 + $130,000,000 + $135,000,000 = $510,000,000` (equals FY2025 10-K exactly).
- **TTM through 2025-04-30 (365 days):**
  - `$125,000,000 + $130,000,000 + $135,000,000 + $132,000,000 = $522,000,000` (equivalently `FY2025 $510M - Q1 FY2025 $120M + Q1 FY2026 $132M = $522M`).
- **Q1 YoY growth:**
  - Using restated Q1 FY2025: `($132,000,000 - $120,000,000) / $120,000,000 = $12,000,000 / $120,000,000 = +10.00%`.
  - Using stale un-restated Q1 FY2025 ($122M) would understate growth at `+8.20%` (`$10M / $122M`).
