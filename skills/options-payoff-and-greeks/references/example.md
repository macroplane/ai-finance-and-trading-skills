# Northwind Components call spread

**Try this prompt**

> Northwind Components is trading at $102. I am considering buying one $100 call at $5.00 and selling one $105 call at $2.00, both expiring in three months (0.25 years). The risk-free rate is 4%, the dividend yield is 0%, and implied volatility is 30% for both legs. What can I lose, where do I break even, and what are the greeks?

Northwind Components is a fictional company; all figures are synthetic.

## JSON input

[call_spread.json](call_spread.json)

```json
{
  "legs": [
    {"type": "call", "side": "long", "strike": 100, "quantity": 1, "premium": 5.0, "implied_volatility": 0.30},
    {"type": "call", "side": "short", "strike": 105, "quantity": 1, "premium": 2.0, "implied_volatility": 0.30}
  ],
  "underlying_prices": [95, 100, 102, 103, 105, 110],
  "spot": 102,
  "time_to_expiry": 0.25,
  "risk_free_rate": 0.04,
  "dividend_yield": 0.0
}
```

## Reproduce

From this skill folder:

```sh
python3 scripts/option_legs.py references/call_spread.json
```

Exact output:

```json
{
  "net_premium": 300.0,
  "net_premium_type": "debit",
  "break_even_points": [
    103.0
  ],
  "max_profit": 200.0,
  "max_profit_unbounded": false,
  "max_profit_note": null,
  "max_loss": -300.0,
  "max_loss_unbounded": false,
  "max_loss_note": "Bounded: the underlying cannot fall below zero.",
  "payoff_grid": [
    {
      "underlying": 95.0,
      "pnl": -300.0
    },
    {
      "underlying": 100.0,
      "pnl": -300.0
    },
    {
      "underlying": 102.0,
      "pnl": -100.0
    },
    {
      "underlying": 103.0,
      "pnl": 0.0
    },
    {
      "underlying": 105.0,
      "pnl": 200.0
    },
    {
      "underlying": 110.0,
      "pnl": 200.0
    }
  ],
  "pricing": {
    "market": {
      "spot": 102.0,
      "time_to_expiry": 0.25,
      "risk_free_rate": 0.04,
      "dividend_yield": 0.0
    },
    "units": {
      "delta": "per $1 move in the underlying",
      "gamma": "change in delta per $1 move in the underlying",
      "vega": "per 1 percentage-point change in implied volatility",
      "theta": "per calendar day",
      "rho": "per 1 percentage-point change in risk-free rate"
    },
    "per_leg": [
      {
        "index": 0,
        "type": "call",
        "side": "long",
        "quantity": 1.0,
        "strike": 100.0,
        "multiplier": 100.0,
        "implied_volatility": 0.3,
        "theoretical_price": 7.6241,
        "position_value": 762.41,
        "delta": 60.7836,
        "gamma": 2.5116,
        "vega": 19.5982,
        "theta": -3.8175,
        "rho": 13.5938
      },
      {
        "index": 1,
        "type": "call",
        "side": "short",
        "quantity": 1.0,
        "strike": 105.0,
        "multiplier": 100.0,
        "implied_volatility": 0.3,
        "theoretical_price": 5.2281,
        "position_value": -522.81,
        "delta": -47.943,
        "gamma": -2.604,
        "vega": -20.319,
        "theta": 3.8187,
        "rho": -10.9184
      }
    ],
    "position": {
      "theoretical_value": 239.6,
      "mark_to_market_pnl": -60.4,
      "delta": 12.8406,
      "gamma": -0.0924,
      "vega": -0.7208,
      "theta": 0.0012,
      "rho": 2.6754
    }
  }
}
```

## Sample answer

**Maximum loss is $300 per spread** (the $300 net debit) if Northwind Components is at or below $100 on the expiration date. **Break-even is $103.00 at expiry.** To profit, Northwind must be above $103.00 at expiry (three months out, modeled as T = 0.25 years; use the contract's exact expiration timestamp); maximum profit is $200 per spread if it is at or above $105.00 at expiry. Both outcomes are bounded, so the `max_loss_unbounded` and `max_profit_unbounded` flags are false.

The position is a long $100/$105 call spread bought for a $3.00 net debit per share, or $300 per contract. At the $102 spot, the BSM theoretical value is $239.60, a mark-to-market loss of $60.40; the expiry grid's -$100 at $102 is the payoff only if expiry were today, not today's value. Position delta is +12.84, gamma -0.09, vega -$0.72 per 1-point change in implied volatility, theta +$0.0012 per calendar day (the long and short thetas nearly offset), and rho +$2.68 per 1 percentage-point rate change. The short $105 call is an American-style contract: it can be assigned early around an ex-dividend date, and if the stock pins near $105 at expiry the short leg can be assigned while the long expires. Margin, bid-ask spreads and commissions are not in the model; reprice if IV or time to expiry changes.

## Check the arithmetic

- Multiplier is 100 and quantity is 1 contract per leg. Long call debit = $5.00 × 100 = $500. Short call credit = $2.00 × 100 = $200. Net premium = $500 - $200 = $300 debit.
- At S = 95 or 100, both calls expire worthless: long loses $500, short keeps $200, net -$300. At S = 103, long call intrinsic = 103 - 100 = $3.00 per share, so long P&L = (3 - 5) × 100 = -$200; short call is out of the money and keeps $200; net 0. Thus break-even = 100 + 3 = $103.
- At S = 105, long P&L = (5 - 5) × 100 = $0; short P&L = (2 - 0) × 100 = +$200; net +$200. Above 105, the long gains $100 per $1 rise and the short loses $100 per $1 rise, so net stays +$200. Maximum profit = width ($5.00) - debit ($3.00) = $2.00 per share × 100 = $200.
- BSM inputs: S = 102, r = 0.04, q = 0, T = 0.25, sigma = 0.30, so sigma × sqrt(T) = 0.30 × 0.5 = 0.15. For K = 100: d1 = (ln(102/100) + (0.04 + 0.045) × 0.25) / 0.15 = 0.27368, d2 = 0.12368; N(d1) = 0.60784, N(d2) = 0.54922. Call = 102 × 0.60784 - 100 × exp(-0.01) × 0.54922 = 7.6241. For K = 105: d1 = -0.05158, d2 = -0.20158; N(d1) = 0.47943, N(d2) = 0.42012; call = 102 × 0.47943 - 105 × exp(-0.01) × 0.42012 = 5.2281. Net theoretical value = 100 × (7.6241 - 5.2281) = $239.60, so mark-to-market P&L = $239.60 - $300.00 = -$60.40.
- Position delta = 100 × (0.60784 - 0.47943) = 12.8406; gamma = 100 × (0.02512 - 0.02604) = -0.0924; vega = 100 × (19.5982 - 20.3190) / 100 = -0.7208 per volatility point; theta = 100 × (-13.9339 + 13.9384) / 365 = +0.0012 per day; rho = 100 × (13.5938 - 10.9184) / 100 = +2.6754 per percentage point.
