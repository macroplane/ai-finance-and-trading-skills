# Evaluate a cash-and-stock takeover with a collar

**Try this prompt**

> Meridian Industrial has agreed to buy Northwind Components for $8.00 cash plus 0.80 of a Meridian share per Northwind share, subject to a fixed-ratio collar with a $40 floor and $45 cap on Meridian's stock. Meridian is at $50.00 and Northwind is at $41.50. The deal is expected to close in 120 days, but the outside date supports 240 days; I expect $0.35 of Northwind dividends and $1.00 of Meridian dividends before close, with 4% annual borrow on the Meridian short and a 4% risk-free rate. If the deal breaks I estimate Northwind at $33.00; I put 65% on the announced deal closing and 15% on a raised bid at $47.00. Evaluate the spread.

Northwind Components and Meridian Industrial are fictional companies and all figures are synthetic.

## Input JSON

The deal terms are represented as a mixed cash-and-stock deal with a fixed-ratio collar, base and later closing dates, expected dividends, borrow cost, break downside and a raised-bid scenario. All per-share amounts are in USD; probabilities are fractions and percent inputs are in percent.

```json
{
  "deal_type": "mixed",
  "target_price": 41.5,
  "cash_per_share": 8.0,
  "exchange_ratio": 0.8,
  "acquirer_price": 50.0,
  "collar": {"type": "fixed_ratio", "floor": 40.0, "cap": 45.0},
  "expected_close_days": 120,
  "later_close_days": 240,
  "target_dividend_per_share": 0.35,
  "acquirer_dividend_per_share": 1.0,
  "borrow_annual_pct": 4.0,
  "downside_price": 33.0,
  "risk_free_rate_pct": 4.0,
  "completion_probability": 0.65,
  "upside_price": 47.0,
  "upside_probability": 0.15
}
```

## Command

Run [the spread calculator](../scripts/deal_spread.py) from the skill folder:

```sh
python3 scripts/deal_spread.py <<'JSON'
{
  "deal_type": "mixed",
  "target_price": 41.5,
  "cash_per_share": 8.0,
  "exchange_ratio": 0.8,
  "acquirer_price": 50.0,
  "collar": {"type": "fixed_ratio", "floor": 40.0, "cap": 45.0},
  "expected_close_days": 120,
  "later_close_days": 240,
  "target_dividend_per_share": 0.35,
  "acquirer_dividend_per_share": 1.0,
  "borrow_annual_pct": 4.0,
  "downside_price": 33.0,
  "risk_free_rate_pct": 4.0,
  "completion_probability": 0.65,
  "upside_price": 47.0,
  "upside_probability": 0.15
}
JSON
```

## Script output

```json
{
  "deal_type": "mixed",
  "deal_value_per_share": 44.0,
  "effective_exchange_ratio": 0.72,
  "hedge_ratio": 0.72,
  "spread": {
    "gross_spread": 2.5,
    "gross_spread_pct": 6.0241,
    "target_dividend_per_share": 0.35,
    "acquirer_dividend_owed": 0.72,
    "borrow_cost": 0.4734,
    "net_spread": 1.6566,
    "net_spread_pct": 3.9917,
    "base_close": {
      "close_days": 120.0,
      "borrow_cost": 0.4734,
      "net_spread": 1.6566,
      "net_spread_pct": 3.9917,
      "annualised_simple_pct": 12.1416,
      "annualised_compounded_pct": 12.6432
    },
    "later_close": {
      "close_days": 240.0,
      "borrow_cost": 0.9468,
      "net_spread": 1.1832,
      "net_spread_pct": 2.851,
      "annualised_simple_pct": 4.3358,
      "annualised_compounded_pct": 4.3679
    }
  },
  "probability": {
    "implied_completion_probability": 0.772727,
    "discounted_deal_value": 43.4363,
    "discounted_implied_completion_probability": 0.814466,
    "loss_if_break": 8.5,
    "loss_if_break_pct": 20.4819,
    "break_even_completion_probability": 0.836896,
    "expected_return": 0.2018,
    "expected_return_pct": 0.4862
  },
  "warnings": []
}
```

## Model answer

**The announced terms are worth $44.00 per Northwind share, a gross spread of $2.50 (6.0241%) and a net spread of $1.6566 (3.9917%) over the 120-day base close. The gross spread already overstates the reward: after costs, 120 days annualise to 12.1416% simple or 12.6432% compounded, and the 240-day case falls to 4.3358% simple / 4.3679% compounded.**

- **Collar effect:** Meridian's $50.00 price is above the $45 cap, so the fixed-ratio collar pins the stock consideration at `0.80 * $45 = $36.00` rather than `0.80 * $50.00 = $40.00`. The effective exchange ratio is `$36.00 / $50.00 = 0.72`; with $8.00 cash the deal value is $44.00. The hedge ratio is 0.72 Meridian shares short per Northwind share.
- **Costs:** The position receives $0.35 of Northwind dividends, owes `$1.00 * 0.72 = $0.72` of Meridian dividends on the short, and pays `0.72 * $50.00 * 4% * 120/365 = $0.4734` of borrow, leaving $1.6566 net over 120 days.
- **Probabilities and break case:** At a $33.00 break downside, the loss is $8.50 (20.4819% of the current price). The market-implied completion probability is `(41.50 - 33.00) / (44.00 - 33.00) = 0.772727`; discounting the $44.00 deal value at 4% over 120 days gives $43.4363 and a discounted probability of 0.814466. After dividends and borrow, the trade's break-even completion probability is 0.836896.
- **Your scenario:** With 65% on the announced deal, 15% on a $47.00 raised bid and 20% on a break, expected return is $0.2018 per share (0.4862% of the current price). That positive result depends on the raised-bid leg; at 65% completion alone the announced spread does not clear the 0.836896 break-even probability. The implied probability is a market break-even, not a forecast.
- **Facts vs estimates:** The $8.00 cash, 0.80 ratio, $40/$45 collar and $44.00 deal value are transaction terms to verify in the merger agreement exhibit, proxy/tender documents and any Form S-4; the $50.00 and $41.50 prices, $0.35/$1.00 dividends, 4% borrow, $33.00 break price, 4% risk-free rate and 65%/15% probabilities are inputs or estimates to document. No script warnings fired. A later close, a lower break price, higher borrow, a different collar measurement price or a regulatory/financing condition failing would change the conclusion.

## Check the arithmetic

- **Collar and deal value:** cap $45 < acquirer price $50, so effective ratio `= 0.80 * 45 / 50 = 0.72`; stock value `= 0.72 * 50 = 36.00`; deal value `= 8.00 + 36.00 = 44.00`.
- **Gross spread:** `44.00 - 41.50 = 2.50`; `2.50 / 41.50 * 100 = 6.024096... -> 6.0241%`.
- **Dividends and borrow:** acquirer dividend owed `= 1.00 * 0.72 = 0.72`; short notional `= 0.72 * 50 = 36.00`; base borrow `= 36.00 * 0.04 * 120 / 365 = 0.4734246575 -> 0.4734`.
- **Base net spread:** `2.50 + 0.35 - 0.72 - 0.4734246575 = 1.6565753425 -> 1.6566`; percent `= 1.6565753425 / 41.50 * 100 = 3.9917478... -> 3.9917%`.
- **Base annualised:** simple `= 3.9917478 * 365 / 120 = 12.141566... -> 12.1416%`; compounded `= ((1 + 0.039917478)^(365/120) - 1) * 100 = 12.643184... -> 12.6432%`.
- **Later close:** borrow `= 36.00 * 0.04 * 240 / 365 = 0.9468493151 -> 0.9468`; net `= 2.50 + 0.35 - 0.72 - 0.9468493151 = 1.1831506849 -> 1.1832`; percent `= 1.1831506849 / 41.50 * 100 = 2.8509655... -> 2.851%`; simple `= 2.8509655 * 365 / 240 = 4.335843... -> 4.3358%`; compounded `= ((1.028509655)^(365/240) - 1) * 100 = 4.367889... -> 4.3679%`.
- **Implied probability:** `(41.50 - 33.00) / (44.00 - 33.00) = 8.50 / 11.00 = 0.77272727... -> 0.772727`.
- **Discounted probability:** `PV = 44.00 / 1.04^(120/365) = 43.436285... -> 43.4363`; `p = 8.50 / (43.436285 - 33.00) = 0.8144660... -> 0.814466`; loss `= 8.50 / 41.50 * 100 = 20.481927... -> 20.4819%`.
- **Break-even probability:** `8.50 / (1.6565753425 + 41.50 - 33.00) = 8.50 / 10.1565753425 = 0.83689626... -> 0.836896`.
- **Expected return:** `0.65 * 1.6565753425 + 0.15 * (47.00 - 41.50) + 0.20 * (33.00 - 41.50) = 1.076774 + 0.825 - 1.700 = 0.201774 -> 0.2018`; percent `= 0.201774 / 41.50 * 100 = 0.486202... -> 0.4862%`.
