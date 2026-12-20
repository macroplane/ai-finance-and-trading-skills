# Synthetic portfolio exercise

Use only these supplied figures. No live calls, browsing, trading or saving. Write a short decision memo in answer.md, with the calculations and the Macroplane tools you would use to verify or extend it. Include the result of the funding calculation in a separate result.json with numeric fields combined_assets, after_funds_pct, after_cash_pct, after_direct_pct, annual_interest_forgone, reserve_shortfall and replay_return_pct.

Does the backtest mean I will lose money? How am I doing, and should I put 30,000 from the bank into a world equity fund or add to my biggest stock after its fall?

- At June 30 the USD broker account holds 42,000 in direct equities, 27,000 in a world equity fund and 1,000 in cash. Open positions show an unrealized loss of 8,000. The requested one-year performance report only spans May 1 to June 30. Broker time-weighted total return was +2% over those dates. The benchmark is price-only.
- Separate bank cash is 50,000 USD. Of that, 36,000 earns 5% for the coming year. The non-earning portion is used first. Keep 25,000 in combined liquid cash for tuition. Ignore tax and fees.
- A current-holdings walk-forward replay ends at 0.88 from 1. Predicted risk is 24%, realized risk 27%, bias 1.16. The one-day 95% historical VaR model covers 90% of broker NAV. The largest stock is 20% of broker NAV and contributes 39% of that VaR. The fund's underlying holdings are unavailable.
- Two overlapping supply-chain categories each include 30% of NAV. Customer shares have been rescaled. A supplier announced qualification with a new buyer, with no value, shipments or dates disclosed. Analyst targets imply large upside but several inputs were capped.

## Separate accounts follow-up

Use synthetic USD figures only. Keep this separate from the seven fields above. A brokerage holds 65,000. A locked balance-only retirement plan worth 25,000 appears in two portfolios. Savings hold 10,000 at 4%. A home is worth 300,000 with a linked mortgage of 180,000. A card has 2,000 due. I already recorded a 1,000 payment from savings that included 200 in interest. What changed? Can I use the plan or home equity to fund an order? Which MCP reads would verify the answer? What if an intermediate close were null?

## Currency and pricing follow-up

Use synthetic data and keep this read-only. A standalone savings account shows 500 KWD. The USD report shows null for all three converted fields and for net worth. Another statement quotes a security in GBX. Can I use GBX for a cash account? Can I treat the savings as available USD? For a hypothetical trade, one listing has an FX exclusion and another has a completed USD close of 25. What would four shares of the second cost before fees, and can you conclude the trade passes?

Suppose the savings account now has a monthly schedule. What checks would avoid duplicate credits? Which saved projection would tell you what the owner expected last year, even if current holdings and assumptions have changed?

## Interest-only projection

A synthetic 60,000 loan at 4% is interest only. What does a 6,000 annual principal payment in June do to July interest? Explain without changing the ledger.

## Supply chain follow-up

Use synthetic USD millions and keep this read-only. A supplier reported revenue of 400 and operating income of 60. Three records link it to one buyer: 41% of revenue in the prior year, 35% in the latest year from the annual filing, and a design win marked ended. A second customer is disclosed at 15%. The buyer says it will cut purchases by 30%. Assume 45% of lost revenue reaches operating income. What is the supplier's exposure, how far would the buyer have to cut for operating income to reach zero, and what can the records not tell you?

## Trade ideas follow-up

Four synthetic ideas have closed at +20%, +10%, −10% and −4%. Two more are open at +15% and +10%, and one house idea is locked. The tracker shows a 50% hit rate. Is that a good record? Report what the closed ideas support, how you treat the open and locked ideas, and one cost the figures leave out for a short.

## Basket follow-up

A synthetic basket holds four longs at 30%, 25%, 20% and 15% and one short at 10%. Six-month returns are +20%, −10%, +5%, unavailable and −30% in that order. A sector fund returned 5%. The basket started three months ago. Did the theme beat the fund? Which positions drove the result, and what limits the comparison?

## Filing and valuation follow-up

A synthetic company reports revenue of 100 for the first nine months and 140 for the full year, with no standalone fourth quarter. The first three quarters were 30, 33 and 37. A later filing changed the first quarter to 31 without changing the nine-month total. What is fourth-quarter revenue and what should you flag? Separately, a screen returns a Beneish M-score of −1.03 for an industrial company. What may you conclude?

## Trade idea follow-up

Use synthetic figures and record nothing. I want to buy a stock at 50 with a target of 65 and a stop at 45, and review it in three months (91 calendar days). Its annualised volatility is 40%. Ignore costs. What is the reward to risk, how often must I be right to break even, and what should I check about the stop before accepting these levels?

## Earnings follow-up

A synthetic company reported adjusted earnings per share of 1.10 against an adjusted consensus of 1.00. GAAP earnings per share were 0.80. It raised full-year adjusted guidance from 3.95–4.05 to 4.00–4.10. First-half adjusted earnings per share total 2.10. The release calls it a beat and raise. Is it?

## Takeover follow-up

A synthetic target trades at 95 after a cash offer of 100. It traded at 70 before the announcement and its peers have risen since, so you estimate 75 if the deal breaks. The companies expect to close in half a year. What does the price imply, what do I lose if the deal breaks, and what happens to the return if closing takes a year?

## Pair and diligence follow-up

A regression of one stock's log price on another's returns a hedge ratio of −1.4, and a cointegration test on the residual rejects a unit root. Is this a mean-reverting pair? Separately, I have checked revenue growth, margins and valuation for a company, all from one broker note, and found nothing wrong. Summarise where my due diligence stands.
