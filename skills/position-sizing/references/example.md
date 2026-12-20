# Sizing a long position with costs, FX and a heat limit

**Try this prompt**

> Northwind Components is quoted in GBP at 40.00. I want to buy it with a 36.00 stop and a 52.00 target. My account is $200,000 and I will risk 0.75% of equity per trade. Include 0.02 GBP fee and 0.03 GBP slippage per share, convert at $1.27 per GBP, and note $1,460 of risk already open with a 1.25% portfolio heat limit and a 10% single-position notional cap. I estimate a 40% win chance with a 3-to-1 payoff.

Northwind Components, Harbor Logistics and Cedar Health are fictional companies and all figures are synthetic.

## Input

The same JSON is in [input.json](input.json).

```json
{
  "account_equity": 200000,
  "risk_pct": 0.75,
  "direction": "long",
  "entry": 40,
  "stop": 36,
  "target": 52,
  "lot_size": 1,
  "tick_size": 0.01,
  "fee_per_share": 0.02,
  "slippage_per_share": 0.03,
  "fx_rate": 1.27,
  "max_position_pct": 10,
  "max_heat_pct": 1.25,
  "existing_positions": [
    {"symbol": "Harbor Logistics", "risk_amount": 820},
    {"symbol": "Cedar Health", "risk_amount": 640}
  ],
  "win_probability": 0.4,
  "payoff_ratio": 3
}
```

## Run it

From the skill folder:

```sh
python3 scripts/position_size.py < references/input.json
```

The [script](../scripts/position_size.py) is Python 3 standard library only, uses no network and rounds only at output.

```json
{
  "direction": "long",
  "account_equity": 200000,
  "risk_pct": 0.75,
  "risk_budget": 1500,
  "fx_rate": 1.27,
  "entry": 40,
  "stop": 36,
  "target": 52,
  "risk_per_share": 4,
  "fee_per_share": 0.02,
  "slippage_per_share": 0.03,
  "risk_per_share_with_costs": 4.05,
  "lot_size": 1,
  "risk_based_shares": 291,
  "shares": 291,
  "notional_cap_applied": false,
  "notional_local": 11640,
  "notional_account": 14782.8,
  "position_pct_of_equity": 7.39,
  "planned_loss_at_stop": 1478.28,
  "actual_amount_at_risk": 1496.76,
  "actual_risk_pct_of_equity": 0.75,
  "reward_to_risk": 3,
  "breakeven_win_rate": 0.25,
  "breakeven_win_rate_pct": 25,
  "portfolio": {
    "existing_risk": 1460,
    "new_position_risk": 1496.76,
    "portfolio_heat": 2956.76,
    "portfolio_heat_pct_of_equity": 1.48,
    "max_heat_pct": 1.25,
    "heat_limit": 2500,
    "heat_limit_breached": true,
    "heat_exceeded_by": 456.76
  },
  "kelly": {
    "win_probability": 0.4,
    "payoff_ratio": 3,
    "full_kelly_fraction": 0.2,
    "full_kelly_pct": 20,
    "half_kelly_fraction": 0.1,
    "half_kelly_pct": 10,
    "warning": "Full Kelly fraction 20.00% exceeds the stated risk budget of 0.75% per trade (half-Kelly is 10.00%). Cap the position at the stated budget, never full Kelly."
  },
  "warnings": [
    "Portfolio heat 2956.76 (1.48% of equity) exceeds the 1.25% limit (2500.00) by 456.76.",
    "Full Kelly fraction 20.00% exceeds the stated risk budget of 0.75% per trade (half-Kelly is 10.00%). Cap the position at the stated budget, never full Kelly."
  ]
}
```

## Sample answer

**Using the stated 0.75% risk budget, the stop supports at most 291 shares, costing 11,640 GBP or $14,782.80 (7.39% of equity). Including costs, the planned loss at the stop is $1,496.76, which is 0.75% of equity. That size breaches the 1.25% portfolio heat limit by $456.76, so the heat limit allows only 202 shares.**

The 291-share size comes from the $1,500 risk budget. Each share risks 4.00 GBP to the stop plus 0.05 GBP of round-trip fee and slippage, or 4.05 GBP = $5.1435 at 1.27 USD/GBP. $1,500 / $5.1435 = 291.63, rounded down to 291 shares. The 10% notional cap ($20,000) would allow 393 shares, so it does not bind. A 52.00 target gives 12.00 GBP of reward against 4.00 GBP of stop distance, a reward-to-risk multiple of 3.0, so the break-even win rate is 1 / (1 + 3) = 25%.

The 40% win probability and 3:1 payoff are the user's assumptions. They imply a full Kelly fraction of 0.4 - 0.6 / 3 = 0.20 (20%), far above the stated 0.75% risk budget; even half-Kelly (10%) exceeds it. Full Kelly is not a sizing recommendation, and small errors in either estimate move it sharply.

Facts are the $200,000 equity, the GBP quote, the 40.00/36.00/52.00 price levels and the $1,460 existing risk; the win probability, payoff ratio, costs, FX rate and stop's executability are assumptions to verify. A knock-out gap, earnings release, wider spread or a stronger dollar would make the realised loss exceed $1,496.76. Northwind is a stock, so the 36.00 stop is not a guaranteed exit.

If the heat limit is binding, $2,500 - $1,460 = $1,040 of remaining risk allows floor($1,040 / $5.1435) = 202 shares, with actual risk $1,038.99 and total heat $2,498.99. This is the size consistent with the user's stated constraints, not a recommendation to trade.

## Check the arithmetic

- Risk budget: 200,000 × 0.75 / 100 = 1,500 USD.
- Stop distance: 40 − 36 = 4.00 GBP. Round-trip costs: 0.02 + 0.03 = 0.05 GBP. Total risk per share: 4.00 + 0.05 = 4.05 GBP.
- Account-currency risk per share: 4.05 × 1.27 = 5.1435 USD.
- Shares: floor(1,500 / 5.1435) = floor(291.632...) = 291. Check: 291 × 5.1435 = 1,496.7585 USD, under 1,500; 292 × 5.1435 = 1,501.902 USD, over budget.
- Notional: 291 × 40 = 11,640 GBP; 11,640 × 1.27 = 14,782.80 USD; 14,782.80 / 200,000 = 7.3914%, reported as 7.39%.
- Notional cap: 10% × 200,000 = 20,000 USD; floor(20,000 / (40 × 1.27)) = floor(393.70) = 393 shares, above 291, so no cap.
- Planned loss at the stop: 291 × 4 × 1.27 = 1,478.28 USD. Actual risk with costs: 291 × 4.05 × 1.27 = 1,496.7585, reported as 1,496.76 USD; 1,496.7585 / 200,000 = 0.7484%, reported as 0.75%.
- Reward-to-risk: (52 − 40) / (40 − 36) = 12 / 4 = 3. Break-even win rate: 1 / (1 + 3) = 0.25, or 25%.
- Portfolio heat: existing 820 + 640 = 1,460 USD; 1,460 + 1,496.7585 = 2,956.7585, reported as 2,956.76 USD; / 200,000 = 1.4784%, reported as 1.48%. Limit: 1.25% × 200,000 = 2,500 USD. Excess: 2,956.7585 − 2,500 = 456.7585, reported as 456.76 USD.
- Kelly: 0.4 − (1 − 0.4) / 3 = 0.4 − 0.2 = 0.20 full Kelly; half is 0.10. The budget fraction is 0.75 / 100 = 0.0075, so both exceed it.
- Heat-limited size: (2,500 − 1,460) / 5.1435 = 202.196..., floor 202 shares; 202 × 5.1435 = 1,038.987 USD, reported as 1,038.99; heat 1,460 + 1,038.987 = 2,498.987, under 2,500.
