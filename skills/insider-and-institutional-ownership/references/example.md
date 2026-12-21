# Form 4 ownership screen for Redwood Precision Instruments

**Try this prompt**

> Five insiders at Redwood Precision Instruments filed nine Form 4 lines in February 2026, including a VP's 12,000-share sale and several option and grant entries. Separate true open-market conviction from compensation noise as of March 5, 2026.

## Input JSON

All figures are synthetic for fictional US-listed industrial manufacturer Redwood Precision Instruments (no real ticker or issuer data). Prices are USD per share, all holdings are direct (`D`), `as_of` is `2026-03-05`, and `window_days` is `30`.

```json
{
  "as_of": "2026-03-05",
  "window_days": 30,
  "transactions": [
    {"insider_name": "Elena Vance", "role": "Chief Executive Officer", "transaction_date": "2026-02-02", "filing_date": "2026-02-04", "transaction_code": "P", "acquired_or_disposed": "A", "shares": 15000, "price": 24.00, "shares_owned_after": 165000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "Elena Vance", "role": "Chief Executive Officer", "transaction_date": "2026-02-05", "filing_date": "2026-02-09", "transaction_code": "A", "acquired_or_disposed": "A", "shares": 20000, "price": 0, "shares_owned_after": 185000, "direct_or_indirect": "D"},
    {"insider_name": "Marcus Webb", "role": "Chief Financial Officer", "transaction_date": "2026-02-10", "filing_date": "2026-02-12", "transaction_code": "P", "acquired_or_disposed": "A", "shares": 10000, "price": 25.00, "shares_owned_after": 50000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "David Kowalski", "role": "VP Sales", "transaction_date": "2026-02-12", "filing_date": "2026-02-16", "transaction_code": "M", "acquired_or_disposed": "A", "shares": 20000, "price": 12.00, "shares_owned_after": 70000, "direct_or_indirect": "D"},
    {"insider_name": "David Kowalski", "role": "VP Sales", "transaction_date": "2026-02-12", "filing_date": "2026-02-16", "transaction_code": "F", "acquired_or_disposed": "D", "shares": 8000, "price": 25.50, "shares_owned_after": 62000, "direct_or_indirect": "D"},
    {"insider_name": "Priya Nair", "role": "Director", "transaction_date": "2026-02-18", "filing_date": "2026-02-24", "transaction_code": "P", "acquired_or_disposed": "A", "shares": 5000, "price": 26.00, "shares_owned_after": 30000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "David Kowalski", "role": "VP Sales", "transaction_date": "2026-02-19", "filing_date": "2026-02-23", "transaction_code": "S", "acquired_or_disposed": "D", "shares": 12000, "price": 26.00, "shares_owned_after": 50000, "rule_10b5_1": true, "direct_or_indirect": "D"},
    {"insider_name": "Hannah Lin", "role": "Chief Operating Officer", "transaction_date": "2026-02-25", "filing_date": "2026-02-27", "transaction_code": "S", "acquired_or_disposed": "D", "shares": 4000, "price": 27.50, "shares_owned_after": 76000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "Hannah Lin", "role": "Chief Operating Officer", "transaction_date": "2026-02-26", "filing_date": "2026-03-02", "transaction_code": "G", "acquired_or_disposed": "D", "shares": 2000, "price": 0, "shares_owned_after": 74000, "direct_or_indirect": "D"}
  ]
}
```

## Command

Run [the Form 4 summary script](../scripts/form4_summary.py) from the skill folder:

```sh
python3 scripts/form4_summary.py <<'JSON'
{
  "as_of": "2026-03-05",
  "window_days": 30,
  "transactions": [
    {"insider_name": "Elena Vance", "role": "Chief Executive Officer", "transaction_date": "2026-02-02", "filing_date": "2026-02-04", "transaction_code": "P", "acquired_or_disposed": "A", "shares": 15000, "price": 24.00, "shares_owned_after": 165000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "Elena Vance", "role": "Chief Executive Officer", "transaction_date": "2026-02-05", "filing_date": "2026-02-09", "transaction_code": "A", "acquired_or_disposed": "A", "shares": 20000, "price": 0, "shares_owned_after": 185000, "direct_or_indirect": "D"},
    {"insider_name": "Marcus Webb", "role": "Chief Financial Officer", "transaction_date": "2026-02-10", "filing_date": "2026-02-12", "transaction_code": "P", "acquired_or_disposed": "A", "shares": 10000, "price": 25.00, "shares_owned_after": 50000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "David Kowalski", "role": "VP Sales", "transaction_date": "2026-02-12", "filing_date": "2026-02-16", "transaction_code": "M", "acquired_or_disposed": "A", "shares": 20000, "price": 12.00, "shares_owned_after": 70000, "direct_or_indirect": "D"},
    {"insider_name": "David Kowalski", "role": "VP Sales", "transaction_date": "2026-02-12", "filing_date": "2026-02-16", "transaction_code": "F", "acquired_or_disposed": "D", "shares": 8000, "price": 25.50, "shares_owned_after": 62000, "direct_or_indirect": "D"},
    {"insider_name": "Priya Nair", "role": "Director", "transaction_date": "2026-02-18", "filing_date": "2026-02-24", "transaction_code": "P", "acquired_or_disposed": "A", "shares": 5000, "price": 26.00, "shares_owned_after": 30000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "David Kowalski", "role": "VP Sales", "transaction_date": "2026-02-19", "filing_date": "2026-02-23", "transaction_code": "S", "acquired_or_disposed": "D", "shares": 12000, "price": 26.00, "shares_owned_after": 50000, "rule_10b5_1": true, "direct_or_indirect": "D"},
    {"insider_name": "Hannah Lin", "role": "Chief Operating Officer", "transaction_date": "2026-02-25", "filing_date": "2026-02-27", "transaction_code": "S", "acquired_or_disposed": "D", "shares": 4000, "price": 27.50, "shares_owned_after": 76000, "rule_10b5_1": false, "direct_or_indirect": "D"},
    {"insider_name": "Hannah Lin", "role": "Chief Operating Officer", "transaction_date": "2026-02-26", "filing_date": "2026-03-02", "transaction_code": "G", "acquired_or_disposed": "D", "shares": 2000, "price": 0, "shares_owned_after": 74000, "direct_or_indirect": "D"}
  ]
}
JSON
```

## Script output

```json
{
  "metadata": {
    "transaction_count": 9,
    "distinct_insiders": 5,
    "earliest_transaction_date": "2026-02-02",
    "latest_transaction_date": "2026-02-26",
    "latest_filing_date": "2026-03-02",
    "as_of": "2026-03-05",
    "window_days": 30
  },
  "classification": {
    "open_market_purchases": {
      "code": "P",
      "description": "Open market or private purchase of non-derivative or derivative security",
      "count": 3,
      "shares": 30000.0,
      "value": 740000.0,
      "rule_10b5_1_count": 0,
      "rule_10b5_1_shares": 0.0,
      "rule_10b5_1_value": 0.0
    },
    "open_market_sales": {
      "code": "S",
      "description": "Open market or private sale of non-derivative or derivative security",
      "count": 2,
      "shares": 16000.0,
      "value": 422000.0,
      "non_10b5_1": {
        "count": 1,
        "shares": 4000.0,
        "value": 110000.0
      },
      "rule_10b5_1": {
        "count": 1,
        "shares": 12000.0,
        "value": 312000.0
      }
    },
    "non_discretionary": {
      "A": {
        "description": "Grant, award, or other acquisition pursuant to Rule 16b-3(d)",
        "count": 1,
        "shares": 20000.0,
        "value": 0.0
      },
      "M": {
        "description": "Exercise or conversion of derivative security exempted pursuant to Rule 16b-3",
        "count": 1,
        "shares": 20000.0,
        "value": 240000.0
      },
      "F": {
        "description": "Payment of exercise price or tax liability by delivering or withholding securities incident to receipt, exercise, or vesting of a security",
        "count": 1,
        "shares": 8000.0,
        "value": 204000.0
      },
      "G": {
        "description": "Bona fide gift",
        "count": 1,
        "shares": 2000.0,
        "value": 0.0
      },
      "D": {
        "description": "Disposition to the issuer of issuer equity securities pursuant to Rule 16b-3(e)",
        "count": 0,
        "shares": 0.0,
        "value": 0.0
      },
      "other_codes": {},
      "missing_code": {
        "description": "Missing transaction code (excluded from discretionary totals)",
        "count": 0,
        "shares": 0.0,
        "value": 0.0
      }
    }
  },
  "open_market_totals": {
    "open_market_transaction_count": 5,
    "discretionary_transaction_count": 4,
    "buys_count": 3,
    "buys_shares": 30000.0,
    "buys_value": 740000.0,
    "sells_total_count": 2,
    "sells_total_shares": 16000.0,
    "sells_total_value": 422000.0,
    "sells_non_10b5_1_count": 1,
    "sells_non_10b5_1_shares": 4000.0,
    "sells_non_10b5_1_value": 110000.0,
    "sells_10b5_1_count": 1,
    "sells_10b5_1_shares": 12000.0,
    "sells_10b5_1_value": 312000.0,
    "net_shares_all_sales": 14000.0,
    "net_value_all_sales": 318000.0,
    "net_shares_excl_10b5_1": 26000.0,
    "net_value_excl_10b5_1": 630000.0
  },
  "insiders": [
    {
      "insider_name": "David Kowalski",
      "role": "VP Sales",
      "open_market_buys_shares": 0.0,
      "open_market_buys_value": 0.0,
      "open_market_sells_shares": 12000.0,
      "open_market_sells_value": 312000.0,
      "open_market_sells_10b5_1_shares": 12000.0,
      "open_market_sells_10b5_1_value": 312000.0,
      "net_open_market_shares": -12000.0,
      "net_open_market_value": -312000.0,
      "latest_open_market_shares_after": 50000.0,
      "latest_shares_owned_after": 50000.0,
      "implied_shares_before": 62000.0,
      "implied_holdings_pct_change": -19.35,
      "non_discretionary_transaction_count": 2,
      "late_filing_count": 0
    },
    {
      "insider_name": "Elena Vance",
      "role": "Chief Executive Officer",
      "open_market_buys_shares": 15000.0,
      "open_market_buys_value": 360000.0,
      "open_market_sells_shares": 0.0,
      "open_market_sells_value": 0.0,
      "open_market_sells_10b5_1_shares": 0.0,
      "open_market_sells_10b5_1_value": 0.0,
      "net_open_market_shares": 15000.0,
      "net_open_market_value": 360000.0,
      "latest_open_market_shares_after": 165000.0,
      "latest_shares_owned_after": 185000.0,
      "implied_shares_before": 150000.0,
      "implied_holdings_pct_change": 10.0,
      "non_discretionary_transaction_count": 1,
      "late_filing_count": 0
    },
    {
      "insider_name": "Hannah Lin",
      "role": "Chief Operating Officer",
      "open_market_buys_shares": 0.0,
      "open_market_buys_value": 0.0,
      "open_market_sells_shares": 4000.0,
      "open_market_sells_value": 110000.0,
      "open_market_sells_10b5_1_shares": 0.0,
      "open_market_sells_10b5_1_value": 0.0,
      "net_open_market_shares": -4000.0,
      "net_open_market_value": -110000.0,
      "latest_open_market_shares_after": 76000.0,
      "latest_shares_owned_after": 74000.0,
      "implied_shares_before": 80000.0,
      "implied_holdings_pct_change": -5.0,
      "non_discretionary_transaction_count": 1,
      "late_filing_count": 0
    },
    {
      "insider_name": "Marcus Webb",
      "role": "Chief Financial Officer",
      "open_market_buys_shares": 10000.0,
      "open_market_buys_value": 250000.0,
      "open_market_sells_shares": 0.0,
      "open_market_sells_value": 0.0,
      "open_market_sells_10b5_1_shares": 0.0,
      "open_market_sells_10b5_1_value": 0.0,
      "net_open_market_shares": 10000.0,
      "net_open_market_value": 250000.0,
      "latest_open_market_shares_after": 50000.0,
      "latest_shares_owned_after": 50000.0,
      "implied_shares_before": 40000.0,
      "implied_holdings_pct_change": 25.0,
      "non_discretionary_transaction_count": 0,
      "late_filing_count": 0
    },
    {
      "insider_name": "Priya Nair",
      "role": "Director",
      "open_market_buys_shares": 5000.0,
      "open_market_buys_value": 130000.0,
      "open_market_sells_shares": 0.0,
      "open_market_sells_value": 0.0,
      "open_market_sells_10b5_1_shares": 0.0,
      "open_market_sells_10b5_1_value": 0.0,
      "net_open_market_shares": 5000.0,
      "net_open_market_value": 130000.0,
      "latest_open_market_shares_after": 30000.0,
      "latest_shares_owned_after": 30000.0,
      "implied_shares_before": 25000.0,
      "implied_holdings_pct_change": 20.0,
      "non_discretionary_transaction_count": 0,
      "late_filing_count": 1
    }
  ],
  "largest_purchase_cluster": {
    "window_days": 30,
    "distinct_insiders": 3,
    "meets_three_insider_cluster": true,
    "start_date": "2026-02-02",
    "end_date": "2026-02-18",
    "span_days": 16,
    "transaction_count": 3,
    "total_shares": 30000.0,
    "total_value": 740000.0,
    "insiders": [
      "Elena Vance",
      "Marcus Webb",
      "Priya Nair"
    ]
  },
  "late_filings": {
    "deadline_business_days": 2,
    "business_day_convention": "Monday-Friday, ignoring US federal and market holidays",
    "count": 1,
    "filings": [
      {
        "insider_name": "Priya Nair",
        "role": "Director",
        "transaction_code": "P",
        "acquired_or_disposed": "A",
        "transaction_date": "2026-02-18",
        "filing_date": "2026-02-24",
        "business_days_to_file": 4,
        "business_days_late": 2
      }
    ]
  },
  "warnings": []
}
```

## Model answer

**Reported Form 4 facts show constructive cluster buying by Redwood's CEO, CFO and an independent director, while the largest reported sale was a pre-scheduled Rule 10b5-1 monetization of newly exercised options.**

- **Open-market summary (reported facts):** Three unscheduled open-market purchases (`P`) totaled `30,000` shares (`$740,000.00`). Two open-market sales (`S`) totaled `16,000` shares (`$422,000.00`), of which `12,000` shares (`$312,000.00`) ran under a Rule 10b5-1 plan (David Kowalski) and only `4,000` shares (`$110,000.00`) were unscheduled discretionary sales (Hannah Lin). Net open-market flow was `+14,000` shares (`+$318,000.00`) including 10b5-1 sales and `+26,000` shares (`+$630,000.00`) excluding them.
- **Non-discretionary activity excluded from conviction:** Four filings—Elena Vance's `20,000`-share grant (`A`), David Kowalski's `20,000`-share option exercise (`M`) and `8,000`-share tax withholding (`F`), and Hannah Lin's `2,000`-share bona fide gift (`G`)—are compensation or estate mechanics, not market views. Notice Kowalski exercised `20,000` shares, had `8,000` withheld for taxes (`+12,000` net) and sold exactly `12,000` shares under his 10b5-1 plan a week later, leaving his stake unchanged at `50,000` shares.
- **Purchase cluster and stake sizing (inference):** Three distinct insiders (`Elena Vance`, `Marcus Webb`, `Priya Nair`) bought over a 16-day span (`2026-02-02` to `2026-02-18`), clearing the 3-insider / 30-day cluster threshold. Implied stake increases were meaningful: CFO Marcus Webb added `+25.00%` (`$250,000`), Director Priya Nair added `+20.00%` (`$130,000`), and CEO Elena Vance added `+10.00%` (`$360,000`). COO Hannah Lin's discretionary sale trimmed only `-5.00%` of her pre-sale stake.
- **Compliance check:** Priya Nair's Form 4 was filed 4 Mon–Fri business days after `2026-02-18` (`2` business days late; no US federal holiday fell between Feb 18 and Feb 24). Zero script warnings were triggered (`4` discretionary non-10b5-1 trades >= 3, all `P`/`S` prices > 0, no missing codes, fresh as of `2026-03-05`).
- **Next checks and what would change the conclusion:** Pull Redwood's DEF 14A to scale the `$360k`/`$250k` purchases against CEO/CFO base salaries and total equity ownership, verify Kowalski's Rule 10b5-1 plan adoption date in his Form 4 footnote, and check recent Form 144 notices or Schedule 13D/13G filings. Unscheduled C-suite selling above 10% of holdings, a newly adopted 10b5-1 plan with rapid sales, or repeated Section 16 filing delinquencies in the proxy would weaken the positive signal.

## Check the arithmetic

- **Open-market buys (`P`):**
  - Elena Vance: `15,000 * $24.00 = $360,000.00`
  - Marcus Webb: `10,000 * $25.00 = $250,000.00`
  - Priya Nair: `5,000 * $26.00 = $130,000.00`
  - Total buys: `15,000 + 10,000 + 5,000 = 30,000` shares; `$360,000 + $250,000 + $130,000 = $740,000.00`.
- **Open-market sales (`S`):**
  - Non-10b5-1 (Hannah Lin): `4,000 * $27.50 = $110,000.00`.
  - Rule 10b5-1 (David Kowalski): `12,000 * $26.00 = $312,000.00`.
  - Total sales: `16,000` shares, `$422,000.00`.
- **Net open-market totals:**
  - All sales included: `30,000 - 16,000 = +14,000` shares; `$740,000 - $422,000 = +$318,000.00`.
  - Excluding 10b5-1 sales: `30,000 - 4,000 = +26,000` shares; `$740,000 - $110,000 = +$630,000.00`.
- **Per-insider implied holdings % change (`net_open_market_shares / (latest_open_market_shares_after - net_open_market_shares) * 100`):**
  - Elena Vance: `15,000 / (165,000 - 15,000) = 15,000 / 150,000 = +10.00%` (her Feb 5 grant `A` raised ending shares to `185,000` without distorting the Feb 2 open-market change).
  - Marcus Webb: `10,000 / (50,000 - 10,000) = 10,000 / 40,000 = +25.00%`.
  - Priya Nair: `5,000 / (30,000 - 5,000) = 5,000 / 25,000 = +20.00%`.
  - David Kowalski: `-12,000 / (50,000 - (-12,000)) = -12,000 / 62,000 = -19.3548...% -> -19.35%`.
  - Hannah Lin: `-4,000 / (76,000 - (-4,000)) = -4,000 / 80,000 = -5.00%` (her Feb 26 gift `G` reduced ending shares to `74,000`).
- **Cluster & late-filing dates:**
  - Cluster window: `2026-02-02` to `2026-02-18` = `16` calendar days (`<= 30`), `3` distinct insiders (`Elena Vance`, `Marcus Webb`, `Priya Nair`), `$740,000.00`.
  - Business days (Mon–Fri, ignoring holidays): Priya Nair's `2026-02-18` (Wed) -> `2026-02-24` (Tue) counts Thu Feb 19 (1), Fri Feb 20 (2), Mon Feb 23 (3), Tue Feb 24 (4) -> `4` business days (`2` days late). David Kowalski's `2026-02-12` (Thu) -> `2026-02-16` (Mon) counts Fri Feb 13 (1), Mon Feb 16 (2) -> `2` business days (on time).
