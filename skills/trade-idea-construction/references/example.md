# Short trade-idea plan for Crestline Industrial

**Try this prompt**

> Our research on fictional industrial distributor Crestline Industrial (CRST, USD, trading at $100.00) shows channel inventory at its top three distributors rose 28% year-on-year while management guided to 6% FY2026 organic growth. Consensus sits at 14.0x FY2026E EV/EBITDA ($7.14 EPS) and assumes 150 bps of margin expansion. Turn this into a dated, falsifiable short trade plan over the next 180 calendar days (two earnings releases), assuming 36% annualised volatility, 25 bps round-trip execution cost, 4.5% annual borrow and a 2.0% dividend yield.

## Input JSON

All prices for fictional issuer Crestline Industrial (`CRST`) are in USD. The short targets `$76.00` (10.5x trough EBITDA on an inventory destocking reset), sets the stop at `$112.00` (where two consecutive quarters of accelerating backlog and margin expansion would break the destocking claim), uses a 180-calendar-day review-by horizon, and includes a gap-through squeeze scenario at `$118.00` strictly beyond the stop.

```json
{
  "direction": "short",
  "entry": 100.0,
  "target": 76.0,
  "stop": 112.0,
  "horizon_days": 180,
  "annual_volatility": 0.36,
  "costs": {
    "round_trip_bps": 25,
    "borrow_annual_pct": 4.5,
    "dividend_yield_pct": 2.0
  },
  "scenarios": [
    {"name": "thesis_plays_out", "price": 76.0, "probability": 0.40},
    {"name": "partial_derating", "price": 88.0, "probability": 0.25},
    {"name": "status_quo", "price": 100.0, "probability": 0.15},
    {"name": "squeeze_above_stop", "price": 118.0, "probability": 0.20}
  ]
}
```

## Command

Run [the trade-plan calculator](../scripts/trade_plan.py) from the skill folder:

```sh
python3 scripts/trade_plan.py <<'JSON'
{
  "direction": "short",
  "entry": 100.0,
  "target": 76.0,
  "stop": 112.0,
  "horizon_days": 180,
  "annual_volatility": 0.36,
  "costs": {
    "round_trip_bps": 25,
    "borrow_annual_pct": 4.5,
    "dividend_yield_pct": 2.0
  },
  "scenarios": [
    {"name": "thesis_plays_out", "price": 76.0, "probability": 0.40},
    {"name": "partial_derating", "price": 88.0, "probability": 0.25},
    {"name": "status_quo", "price": 100.0, "probability": 0.15},
    {"name": "squeeze_above_stop", "price": 118.0, "probability": 0.20}
  ]
}
JSON
```

## Script output

```json
{
  "inputs": {
    "direction": "short",
    "entry": 100.0,
    "target": 76.0,
    "stop": 112.0,
    "horizon_days": 180.0
  },
  "payoff": {
    "reward_pct": 24.0,
    "risk_pct": 12.0,
    "reward_to_risk": 2.0,
    "break_even_win_rate": 0.3333
  },
  "costs": {
    "round_trip_pct": 0.25,
    "borrow_drag_pct": 2.2192,
    "dividend_drag_pct": 0.9863,
    "total_cost_drag_pct": 3.4555,
    "net_reward_pct": 20.5445,
    "net_risk_pct": 15.4555,
    "net_reward_to_risk": 1.3293,
    "break_even_win_rate_after_costs": 0.4293
  },
  "no_edge_baseline": {
    "baseline_win_probability": 0.3333,
    "required_edge": 0.096,
    "explanation": "Under a zero-drift martingale, P(target before stop) = 0.3333 yields 0% gross EV; positive net EV requires defending a win probability strictly above 0.4293 (at least +0.096 above the no-edge baseline just to clear 3.4555% cost drag)."
  },
  "volatility": {
    "source": "annual_volatility",
    "annual_volatility": 0.36,
    "daily_volatility": 0.0227,
    "closes_count": null
  },
  "reachability": {
    "horizon_years": 0.4932,
    "horizon_volatility": 0.2528,
    "horizon_volatility_pct": 25.2809,
    "target_distance_horizon_vol": 1.0856,
    "stop_distance_horizon_vol": 0.4483,
    "stop_distance_daily_vol": 4.9973,
    "target_touch_probability": 0.3171,
    "target_terminal_probability": 0.1687,
    "stop_touch_probability": 0.6165,
    "stop_terminal_probability": 0.2828
  },
  "scenarios": {
    "expected_price": 91.0,
    "expected_return_pct": 9.0,
    "expected_return_after_costs_pct": 5.5445,
    "has_outcome_beyond_stop": true,
    "probability_at_or_beyond_stop": 0.2,
    "items": [
      {
        "name": "thesis_plays_out",
        "price": 76.0,
        "probability": 0.4,
        "return_pct": 24.0,
        "weighted_return_pct": 9.6
      },
      {
        "name": "partial_derating",
        "price": 88.0,
        "probability": 0.25,
        "return_pct": 12.0,
        "weighted_return_pct": 3.0
      },
      {
        "name": "status_quo",
        "price": 100.0,
        "probability": 0.15,
        "return_pct": 0.0,
        "weighted_return_pct": 0.0
      },
      {
        "name": "squeeze_above_stop",
        "price": 118.0,
        "probability": 0.2,
        "return_pct": -18.0,
        "weighted_return_pct": -3.6
      }
    ]
  },
  "warnings": []
}
```

## Model answer

**Short Crestline Industrial (`CRST`, USD) at `$100.00`, target `$76.00`, stop `$112.00`, review-by 180 calendar days (2026-10-12 from 2026-04-15), conditional on confirmed short locate and borrow at or below 4.5%.** Recording this trade plan is separate from position sizing and separate from placing an order.

- **Claim and disproof observable:** Crestline's 6% organic growth guidance relies on distributor restocking rather than end-market pull-through (supplied fact: channel inventory at top three distributors up 28% YoY); destocking over Q2–Q3 FY2026 will force a guidance cut and gross-margin contraction. **Disproved if** Q2 FY2026 Form 10-Q shows organic order growth `>= 6%` alongside flat-to-falling distributor inventory days and gross margin expanding `>= 100 bps` YoY.
- **Catalyst and variant view:** Primary catalysts are Q2 FY2026 earnings (expected 2026-07-28) and Q3 FY2026 earnings (expected 2026-10-08). Consensus (14.0x FY2026E EV/EBITDA, `$7.14` EPS, `+150 bps` margin expansion) prices uninterrupted demand; our variant view models a 2–3 quarter destocking air pocket resetting the multiple toward 10.5x trough EBITDA (`$76.00`, analyst estimate).
- **Levels and review-by date:** Entry `$100.00` (current close); target `$76.00` (`+24.0%` gross reward, anchored to 10.5x trough EBITDA); stop `$112.00` (`-12.0%` gross risk, price level consistent with guidance beat and consensus upward revision invalidating the destocking claim, sitting `5.00` daily sigma away from entry); time stop at 180 calendar days (exit and reassess if neither barrier is hit after Q3 earnings).
- **Payoff, costs and required edge:** Headline reward-to-risk is `2.00:1` (`33.33%` gross break-even), which equals the zero-edge martingale `baseline_win_probability` (`0.3333`) and provides no free edge. Horizon cost drag is `3.46%` (`0.25%` round-trip + `2.22%` pro-rata borrow + `0.99%` pro-rata dividend owed), compressing `net_reward_to_risk` from `2.00` to `1.33` (`+20.54%` net reward vs `-15.46%` net risk) and lifting `break_even_win_rate_after_costs` to `42.93%` — requiring at least `+9.60` percentage points (`required_edge = 0.0960`) above the zero-edge baseline just to break even. Scenario-weighted expected return is `+9.00%` gross and `+5.54%` after costs (with `20%` weight on a `$118.00` gap-through squeeze beyond the `$112.00` stop).
- **Reachability and omitted costs:** At `36%` annualised vol (`25.28%` 180-day horizon vol), `$76.00` is `1.09` horizon sigma away (`31.71%` driftless touch probability vs `16.87%` terminal) while `$112.00` is `0.45` horizon sigma away (`61.65%` driftless touch probability). Costs not in the script: short-rebate/margin financing spread, borrow-rate spikes or recall under SEC Regulation SHO, and exact quarterly ex-dividend dates (holding across two discrete ex-dates owes the full cash dividends regardless of exact holding days).
- **Overlap, pre-mortem and next step:** Check open industrial-distributor and manufacturing shorts before adding risk—any other short keyed to the same North American industrial destocking cycle is the same bet. **Pre-mortem:** Industrial PMI rebounds in Q2, distributors absorb stock without cutting orders, Crestline beats Q2 EPS by 8% and gaps to `$118.00` on earnings day before the `$112.00` stop can execute. **Hand-off:** If borrow is confirmed and overlap is acceptable, pass this plan (`15.46%` net stop loss, `18%` modelled gap-through loss) to `position-sizing`.

## Check the arithmetic

- **Payoff and no-edge baseline:**
  - `reward_pct = 100 * (100 - 76) / 100 = 24.0000%`
  - `risk_pct = 100 * (112 - 100) / 100 = 12.0000%`
  - `reward_to_risk = 24 / 12 = 2.0000`
  - `break_even_win_rate = 1 / (1 + 2) = 1/3 = 0.3333`
  - `baseline_win_probability = (100 - 112) / (76 - 112) = (-12) / (-36) = 1/3 = 0.3333`
- **Horizon cost drag and after-cost break-even:**
  - `round_trip_pct = 25 / 100 = 0.2500%`
  - `borrow_drag_pct = 4.5 * (180 / 365) = 810 / 365 = 2.219178... -> 2.2192%`
  - `dividend_drag_pct = 2.0 * (180 / 365) = 360 / 365 = 0.986301... -> 0.9863%`
  - `total_cost_drag_pct = 0.25 + 2.219178 + 0.986301 = 3.455479... -> 3.4555%`
  - `net_reward_pct = 24 - 3.455479 = 20.544521... -> 20.5445%`
  - `net_risk_pct = 12 + 3.455479 = 15.455479... -> 15.4555%`
  - `net_reward_to_risk = 20.544521 / 15.455479 = 1.329271... -> 1.3293`
  - `break_even_win_rate_after_costs = 15.455479 / (24 + 12) = 15.455479 / 36 = 0.429319... -> 0.4293`
  - `required_edge = 0.429319 - 0.333333 = 3.455479 / 36 = 0.095986... -> 0.0960`
- **Volatility distances and barrier reachability (`sigma = 0.36`, `t = 180/365 = 0.493151`):**
  - `daily_vol = 0.36 / sqrt(252) = 0.022678 -> 0.0227`; `horizon_vol = 0.36 * sqrt(180/365) = 0.252809 -> 0.2528` (`25.2809%`)
  - Target (lower barrier, `a = |ln(76/100)| = 0.274437`): `target_distance_horizon_vol = 0.274437 / 0.252809 = 1.0856`; with `mu = -0.5 * 0.36^2 = -0.0648` and lower-barrier effective drift `mu_eff = +0.0648`, `mu_eff * t = 0.031956`, `z1 = (-0.274437 + 0.031956) / 0.252809 = -0.959146`, `z2 = (-0.274437 - 0.031956) / 0.252809 = -1.211955`, `exp(2 * 0.0648 * 0.274437 / 0.36^2) = exp(+0.274437) = 100 / 76 = 1.315789`, giving `Phi(z1) = 0.168743` (`0.1687`) and `P_touch = 0.168743 + 1.315789 * 0.112764 = 0.317117 -> 0.3171`.
  - Stop (upper barrier, `a = |ln(112/100)| = 0.113329`): `stop_distance_horizon_vol = 0.113329 / 0.252809 = 0.4483`, `stop_distance_daily_vol = 0.113329 / 0.022678 = 4.9973`; with `mu_eff = -0.0648`, `z1 = (-0.113329 - 0.031956) / 0.252809 = -0.574683`, `z2 = (-0.113329 + 0.031956) / 0.252809 = -0.321874`, `exp(-0.113329) = 100 / 112 = 0.892857`, giving `Phi(z1) = 0.282755` (`0.2828`) and `P_touch = 0.282755 + 0.892857 * 0.373774 = 0.616482 -> 0.6165`.
- **Scenario expected return:**
  - `expected_price = 0.40(76) + 0.25(88) + 0.15(100) + 0.20(118) = 30.4 + 22.0 + 15.0 + 23.6 = 91.0`
  - `expected_return_pct = 0.40(24) + 0.25(12) + 0.15(0) + 0.20(-18) = 9.6 + 3.0 + 0 - 3.6 = 9.0%`
  - `expected_return_after_costs_pct = 9.0 - 3.455479 = 5.544521 -> 5.5445%`.
