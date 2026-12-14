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
