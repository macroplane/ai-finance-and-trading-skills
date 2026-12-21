# Playbooks

A skill answers one question. Real work chains several. Each playbook below gives the order, what to carry from one step to the next, and the point at which to stop. Paste the prompt into an agent that has the skills installed, or run the steps yourself.

Every step is optional except the ones marked as stops. A stop means the earlier result has made the later work pointless, and the honest answer is to say so.

## Theme to trade ideas

Use this when you have a theme, a basket or a report and want a small number of dated ideas you can track.

1. **Screen the theme.** [Theme to trade](../skills/macroplane-theme-to-trade/SKILL.md) ranks the companies inside each basket on estimate revisions, growth and valuation, then sets a stance per theme. Carry forward the shortlist and the reason for each stance.
2. **Check what the names share.** [Supply chain mapping](../skills/macroplane-supply-chain/SKILL.md) shows which shortlisted companies depend on the same customers. [Thematic baskets](../skills/macroplane-baskets/SKILL.md) shows whether the theme is one factor. If three longs depend on the same buyers' capital spending, record them as one bet.
3. **Choose the expression.** A view on one company is a long or a short. A view that one company beats another is a pair. Use [pair trade construction](../skills/pair-trade-construction/SKILL.md) for a pair and [options payoff and Greeks](../skills/options-payoff-and-greeks/SKILL.md) when the loss must be capped. An announced takeover is its own case: [merger arbitrage](../skills/merger-arbitrage/SKILL.md) prices the spread against the loss if the deal breaks.
   **Stop** if the pair's hedge ratio is not positive, its return correlation is low or its spread is already stretched. Pick another short leg or drop the pair.
4. **Set the levels.** [Trade idea construction](../skills/trade-idea-construction/SKILL.md) turns the view into entry, target, stop and review date. Read two of its outputs before accepting the levels: the odds of reaching the target first with no edge, and the chance that ordinary volatility touches the stop before the review date.
   **Stop** and widen the stop or shorten the horizon if noise alone would probably trigger it.
5. **Size it.** [Position sizing](../skills/position-sizing/SKILL.md) derives shares from the loss you accept at the stop. Size correlated ideas against one shared budget.
6. **Record it.** [Trade ideas](../skills/macroplane-trade-ideas/SKILL.md) logs the idea with its entry date, levels and review date when the owner asks. An idea that is not dated and recorded cannot be audited later.

```text
Screen the baskets behind my AI infrastructure report. Shortlist three longs and two pairs, check which
of them share customers, and give each idea an entry, target, stop and review date. Show the no-edge odds
and the chance the stop is hit by noise. Do not record anything until I confirm.
```

## Full due diligence

Use this before sizing a position or writing up a company. The order puts the checks that can end the work first.

1. **State the claim, then open the ledger.** [Investment research](../skills/macroplane-investment-research/SKILL.md) turns the idea into a thesis with the evidence that would disprove it. [Due diligence checklist](../skills/due-diligence-checklist/SKILL.md) holds 52 checks in 10 areas. Record every finding in it as you go, including the ones you could not check. The ledger is the deliverable, and the steps below fill it.
2. **Get the periods right.** [SEC filing due diligence](../skills/sec-filing-due-diligence/SKILL.md) aligns reported facts to fiscal periods, derives the fourth quarter and flags restatements.
   **Stop** on a non-reliance notice, a late filing or an auditor resignation until you have read it.
3. **Test the accounting.** [Earnings quality forensics](../skills/earnings-quality-forensics/SKILL.md) screens for manipulation, distress and accruals. A flag is a reason to read a footnote. It is not proof.
4. **Count the claims ahead of you.** [Capital structure and dilution](../skills/capital-structure-and-dilution/SKILL.md) gives the maturity schedule against liquidity, the cash runway and the diluted share count at several prices.
   **Stop** if the runway is shorter than the time your thesis needs and no financing is in place. The idea is then a bet on a raise.
5. **See who is buying and selling.** [Insider and institutional ownership](../skills/insider-and-institutional-ownership/SKILL.md) separates open-market purchases from grants, exercises and plan sales.
6. **Check the counterparties.** [Supply chain mapping](../skills/macroplane-supply-chain/SKILL.md) verifies the largest customers and suppliers against dated sources and sizes the loss of one.
7. **Value it last.** [Comparable company analysis](../skills/comparable-company-analysis/SKILL.md) and [reverse DCF valuation](../skills/reverse-dcf-valuation/SKILL.md) use the diluted shares and net debt from step 4. Valuing before the claims are counted produces a price for a company that does not exist.
8. **Write it up.** [Research report writing](../skills/research-report-writing/SKILL.md) turns the ledger into a memo. State the conclusion as conditions: what must be true, what is still open, and which filing would settle each blocker.

```text
Run due diligence on this company before I size a position. Keep a ledger of what you checked, what you
found and what you could not check. Start with filing integrity and accounting quality, then debt, runway
and dilution, then ownership and customers. Value it last. Tell me what blocks a decision.
```

## Earnings week

Use this when a company you follow reports.

1. **Before the release**, note what consensus expects, on which accounting basis and as of which date. [Earnings review](../skills/earnings-review/SKILL.md) warns when an adjusted actual is set against a GAAP estimate, so settle the basis first.
2. **Score the quarter.** The same skill gives the surprise on a matched basis, the change in guidance and what full-year guidance implies for the quarters that remain. A raise smaller than the beat is a cut to the rest of the year.
3. **Check the quality of the beat.** Tax rate, share count and one-off gains can supply a beat on their own. Hand off to [earnings quality forensics](../skills/earnings-quality-forensics/SKILL.md) when cash conversion lags profit.
4. **Measure the reaction.** [Event study](../skills/event-study/SKILL.md) removes the market's move and tests the remainder against the stock's ordinary noise. Assign after-close news to the next trading day.
5. **Update the value.** [Reverse DCF valuation](../skills/reverse-dcf-valuation/SKILL.md) shows what the new price assumes.
6. **Review open ideas.** [Trade ideas](../skills/macroplane-trade-ideas/SKILL.md) shows the open ideas on the company and their review dates. Close, extend or restate each one. Do not move a stop after the fact.
7. **Write the update.** [Research report writing](../skills/research-report-writing/SKILL.md) has an earnings-update structure with a change log of the prior view against the new one.

```text
The company reported last night after the close. Score the quarter against consensus on the same basis,
tell me what the new full-year guidance implies for the remaining quarters, and whether the beat came from
operations. Then measure the stock's reaction net of the market and review my open ideas on it.
```

## Write the report

Use this when the analysis is done and someone else will read it.

1. **Pick the structure.** [Research report writing](../skills/research-report-writing/SKILL.md) has section outlines for an initiation, an earnings update, a due diligence memo, a thematic report and a trade note. Each opens with the view, the horizon and what would change it.
2. **Draft, then lint.** The skill's script reads the Markdown draft and flags unsourced figures, relative dates, price targets without a horizon, promissory language and tables whose rows do not add to the total. Passing the lint is necessary. It does not check that a cited source is the right one.
3. **Make it live.** [Living reports](../skills/macroplane-reports/SKILL.md) builds the report in Macroplane so its tables and charts refresh from current data. Run its preflight on the document before saving: it catches too many live sections, recipe faults and figures without a source.
4. **Keep it private** until the owner asks to publish. Put the disclaimer once, at the end.

```text
Turn this analysis into a thematic report. Lead with the view, the horizon and what would change it. Source
and date every figure, tie each risk to something I can observe, and lint the draft before you show me.
Then build it as a private Macroplane report and run the preflight.
```

## Review the record

Use this to judge past decisions, yours or someone else's.

1. **Audit the trade ideas.** [Trade ideas](../skills/macroplane-trade-ideas/SKILL.md) recomputes each result from prices and reports the hit rate with its interval and the payoff ratio. Open ideas stay apart from the closed record.
   **Stop** short of a verdict when there are few closed ideas. Report the interval and say the sample cannot establish skill.
2. **Audit a backtest.** [Backtest overfitting audit](../skills/backtest-overfitting-audit/SKILL.md) deflates a Sharpe ratio for the number of variants tried and checks for look-ahead and survivorship.
3. **Explain the portfolio.** [Portfolio review](../skills/macroplane-portfolio-review/SKILL.md) reconciles performance with open positions and shows which holdings carry the risk. [Thematic baskets](../skills/macroplane-baskets/SKILL.md) does the same for a basket against its benchmark.
4. **Read the risk models as conditions.** [Risk and backtests](../skills/macroplane-risk-backtest/SKILL.md) interprets value at risk, stress tests and simulations. None is a forecast.
5. **Decide what to change.** [Rebalancing](../skills/macroplane-portfolio-rebalance/SKILL.md) compares funding choices while protecting cash you need. [Accounts and net worth](../skills/macroplane-accounts/SKILL.md) keeps the whole balance sheet in view.

```text
Audit my trade ideas from the last year. Recompute each result, give the hit rate with its interval and
the payoff ratio, and keep open ideas separate. Then tell me which current holdings carry the most risk
and whether the record supports adding to them.
```
