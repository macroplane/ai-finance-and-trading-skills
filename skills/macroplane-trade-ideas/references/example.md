# Audit a six-idea record

Synthetic figures. Every company is fictional.

## Prompt

“The tracker shows a 50% hit rate. Is that good, and how are the open ideas doing?”

## Input

[ideas.json](ideas.json) has the shape `list_trade_ideas` returns: four closed ideas, two open ideas and one House idea locked for this plan. The rows are compact. Each has its levels, prices, dates, `metrics` and the ticker of each leg, and none has a `rationale` or a timeline. That is enough for the record. The reasoning behind any one idea comes from `get_trade_idea`.

| Idea | Side | Entry → exit or last | Result | Closed by | Levels |
| --- | --- | --- | --- | --- | --- |
| Northwind Components | Long | 50 → 60 | +20% | Target, 10 days | Target 60, stop 45 |
| Harbor Freightways | Long | 80 → 88 | +10% | Manual, 20 days | None |
| Lakeside Retail | Short | 40 → 44 | −10% | Stop, 5 days | Target 34, stop 44 |
| Alder Networks / Birch Cloud | Long / short pair | 100 → 101 and 50 → 52.5 | −4% | Expired, 25 days | No spread levels |
| Cedar Power | Long, open | 20 → 23 | +15% mark | | Target 26, stop 18 |
| Dune Semis / Elm Foundry | Short / long pair, open | 200 → 190 and 30 → 31.5 | +10% mark | | Spread target +25, spread stop −10 |

## Run

```sh
python3 scripts/track_record.py references/ideas.json
```

The checker is [track_record.py](../scripts/track_record.py). The closed record it prints:

```json
"closed": {
  "count": 4,
  "wins": 2,
  "hit_rate_pct": 50.0,
  "hit_rate_95_low_pct": 15.0,
  "hit_rate_95_high_pct": 85.0,
  "avg_pnl_pct": 4.0,
  "median_pnl_pct": 3.0,
  "avg_win_pct": 15.0,
  "avg_loss_pct": -7.0,
  "payoff_ratio": 2.14,
  "profit_factor": 2.14,
  "best_pnl_pct": 20.0,
  "worst_pnl_pct": -10.0,
  "avg_days_held": 15.0
}
```

It also reports `"open": {"count": 2, "avg_mark_pnl_pct": 12.5, "median_mark_pnl_pct": 12.5}`, no P&L mismatches and one locked idea excluded. `planned_reward_to_risk` has four rows: three single-leg ideas on price levels and the open pair on its spread levels.

```json
{"idea": "tri_example_6", "levels": "spread", "reward_to_risk": 2.5, "break_even_hit_rate_pct": 28.57}
```

The closed pair has no spread levels, so it has no plan row.

## Sample answer

Four ideas have closed. Two made money, so the hit rate is 50%, but four results cannot separate a 15% hit rate from an 85% one. The record is too short to call good or bad.

What the four closes do show is the payoff shape. Wins averaged +15% and losses −7%, a payoff ratio of 2.14. At that ratio the record breaks even at a hit rate near 32%, so it made money at 50%: +4% per idea on average, +3% at the median, held 15 days on average. Only two of the four ended at a planned level. One was closed by hand and one expired, so the levels explain half the record.

The two open ideas are marked at +15% and +10% on the last stored closes. Those are unrealised and belong beside the record, not inside it. The open pair has a spread target of +25 points and a spread stop of −10, so its +10 mark is 15 points short of the target and 20 above the stop. The pair that expired had no spread levels, so nothing in the record says what would have ended it. One House idea is locked on this plan. Its levels and P&L are withheld and it is in none of these figures.

All figures are price returns on daily closes. The closed short and the open short leg exclude borrow cost and any dividend owed. Ten or more further closed ideas with the same payoff shape would be the first evidence that the hit rate is not luck.

## Check the arithmetic

- Northwind: (60 − 50) ÷ 50 = +20%. Harbor: (88 − 80) ÷ 80 = +10%. Lakeside short: (40 − 44) ÷ 40 = −10%.
- Alder / Birch pair: long leg (101 − 100) ÷ 100 = +1%. Short leg (52.5 − 50) ÷ 50 = +5%. Pair = 1 − 5 = −4%.
- Hit rate: 2 ÷ 4 = 50%. Average: (20 + 10 − 10 − 4) ÷ 4 = +4%. Median of −10, −4, 10, 20: (−4 + 10) ÷ 2 = +3%.
- Average win (20 + 10) ÷ 2 = 15. Average loss (−10 − 4) ÷ 2 = −7. Payoff ratio 15 ÷ 7 = 2.14. Profit factor 30 ÷ 14 = 2.14. Break-even hit rate 1 ÷ (1 + 2.14) = 31.8%.
- Wilson interval with z = 1.96, p = 0.5, n = 4: centre (0.5 + 3.8416 ÷ 8) ÷ (1 + 3.8416 ÷ 4) = 0.5. Half-width 1.96 × √(0.0625 + 0.060025) ÷ 1.9604 = 0.35. Interval 15% to 85%.
- Days held: (10 + 20 + 5 + 25) ÷ 4 = 15.
- Cedar: (23 − 20) ÷ 20 = +15%. Dune / Elm with a short primary: long leg Elm (31.5 − 30) ÷ 30 = +5%. Short leg Dune (190 − 200) ÷ 200 = −5%. Pair = 5 − (−5) = +10%. Open average (15 + 10) ÷ 2 = 12.5%.
- Planned reward-to-risk. Northwind (60 − 50) ÷ (50 − 45) = 2.0, break-even 33.33%. Lakeside (40 − 34) ÷ (44 − 40) = 1.5, break-even 40%. Cedar (26 − 20) ÷ (20 − 18) = 3.0, break-even 25%.
- Dune / Elm spread levels: 25 ÷ 10 = 2.5, break-even 1 ÷ 3.5 = 28.57%. Distance to the spread target 25 − 10 = 15 points. Distance to the spread stop 10 − (−10) = 20 points.
