# Screen three themes and shortlist ideas

All companies and figures here are synthetic.

## Request

> We run three baskets: optical links, rack power and legacy connectors. Where would you put new trade ideas?

The universe is in [universe.json](universe.json): 16 companies, each with its analyst count, estimate revisions, expected growth, price and the currencies of the price and the estimate. Two baskets depend on cloud capital spending and one on industrial production.

## Run the screen

```sh
python3 scripts/candidate_screen.py references/universe.json
```

The rule it applied, as printed in the output: at least 5 analysts to be scored, 60% revisions and 40% growth, Overweight at a median score of 55 or more with raises ahead of cuts by 20 points or more, Underweight at a median of 45 or less or when cuts match or outnumber raises, and at least 5 scored members to rate a theme.

| Theme | Driver | Scored | Median score | Raised | Cut | Stance |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Optical links | cloud capital spending | 5/6 | 91.3 | 80.0% | 0.0% | Overweight |
| Rack power | cloud capital spending | 6/6 | 54.7 | 50.0% | 33.3% | Neutral |
| Legacy connectors | industrial production | 5/5 | 16.0 | 0.0% | 80.0% | Underweight |

Long candidates, from Overweight themes:

| Ticker | Themes | Positioning | Revisions | Growth | Valuation | Fwd P/E | Flags |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| HLX | Optical links | 97.1 | 95.2 | 100.0 | 23.1 | 25.0 | none |
| QTZ | Optical links | 91.4 | 90.5 | 92.9 | 0.0 | 50.0 | EPS growth ignored: current-year EPS is not positive |
| NWC | Optical links | 91.3 | 92.9 | 89.0 | 73.1 | 15.0 | none |

Weak candidates, from Underweight themes:

| Ticker | Themes | Positioning | Revisions | Growth | Valuation | Fwd P/E | Flags |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| PIN | Legacy connectors | 4.4 | 2.4 | 7.4 | 73.1 | 15.0 | none |
| TRM | Legacy connectors | 8.8 | 9.5 | 7.7 | 100.0 | 11.0 | none |
| CNX | Legacy connectors | 16.0 | 14.3 | 18.7 | 61.5 | 18.0 | none |

Excluded: TNY (fewer than 5 analysts).

Warnings:

- only 15 companies scored: percentile ranks are coarse in a small universe
- 3 of 3 long candidates depend on cloud capital spending: treat them as one bet
- 1 scored company has no forward P/E and no valuation score

## Model answer

**Stance.** Optical links is Overweight: four of its five scored members had estimates raised in the last 30 days and none was cut. Rack power is Neutral: its median score of 54.7 is just under the threshold and raises lead cuts by only 17 points. Legacy connectors is Underweight: four of five members were cut. These scores rank 15 companies against each other. They say nothing about the wider market.

**What I would propose.** Two ideas, not three.

1. A long in Northwind Components (NWC). It ranks third on positioning but is the only long candidate that also scores well on valuation, at 15 times next year's consensus EPS. Helix Photonics (HLX) ranks first and trades at 25 times, so more of its revisions are already in the price. Quartz Lasers (QTZ) is moving from a loss to a profit, so its growth figure was ignored and its 50 times multiple sits on a small base. It needs the absolute numbers before it is an idea.
2. A pair, long optical links against short legacy connectors, for example HLX against Pinwheel Interconnect (PIN). It expresses the stance and removes some of the market. It must first pass a beta check: equal capital in two legs with different betas is still a market bet.

All three long candidates depend on cloud capital spending. A long in each would be one bet made three times. The pair matters for that reason: its short leg answers to industrial production.

**Before either is recorded.** Check each long candidate's largest customers and whether their own estimates and spending plans are rising. Then set entry, target, stop and a review date, with the next report as the date.

**What the screen cannot see.** Tiny Optronics (TNY) was excluded with 3 analysts, although its revisions are the largest in the file. Kabel AG trades in euros and its estimate is in dollars, so it has no multiple. The estimates are consensus and lag orders.

## Check the arithmetic

Northwind Components, against the 15 scored companies. Percentile is `(below + 0.5 × (equal − 1)) / (n − 1) × 100`.

- 30-day revision of 6.0%: 13 of the other 14 are lower. 13 / 14 × 100 = 92.9.
- Prior 60-day revision of 4.0%: 13 lower. 92.9.
- Net analysts: (12 − 1) / 18 = 61.1%. 13 lower. 92.9.
- Revisions score: (92.9 + 92.9 + 92.9) / 3 = 92.9.
- Revenue growth of 40%: 12 lower, behind HLX at 55% and QTZ at 45%. 12 / 14 × 100 = 85.7.
- EPS growth of 60%: QTZ is left out because its current-year EPS is negative, so 14 companies have a figure. 12 are lower. 12 / 13 × 100 = 92.3.
- Growth score: (85.7 + 92.3) / 2 = 89.0.
- Positioning: 0.6 × 92.9 + 0.4 × 89.0 = 55.7 + 35.6 = 91.3.
- Forward P/E: 60.00 / 4.00 = 15.0. Kabel AG has no multiple, so 14 companies are ranked. Nine trade on a higher multiple and PIN ties at 15.0: (9 + 0.5 × 1) / 13 × 100 = 73.1.

Rack power breadth: three of six scored members raised (50.0%), two cut (33.3%), a gap of 16.7 points against a threshold of 20.
