# What does the share price assume?

**Try this prompt**

> A supplier just qualified with a large buyer. At $8.80 per share, how much growth am I already paying for?

![A synthetic valuation grid ranges from $2.80 to $14.00 per share. A 12% EBITDA margin and 9× multiple produce $8.80.](../assets/example.svg)

## Sample answer

**The price alone doesn’t tell us how much growth investors expect.** At a 9× enterprise value to EBITDA multiple, $8.80 requires $12 million of EBITDA. The supplier could get there with $100 million of revenue at a 12% margin or $120 million at a 10% margin. The second path requires 20% revenue growth from today’s $100 million.

Qualification gives the supplier a chance to win orders. Until the buyer commits to volume and timing, I’d leave new sales out of the base case. If the margin stays at 10% and revenue stays flat, the same 9× multiple implies $7.00 per share. The next evidence to check is a purchase commitment, followed by shipments and the gross margin on those sales.

## Reproduce the valuation

The fictional company has $20 million in net debt and 10 million diluted shares. Assume no other claims or non-operating assets. Every cell uses $100 million of revenue and the same forward period. The multiples are illustrative assumptions.

1. Equity value at the assumed price is `$8.80 × 10m = $88m`. Add $20m of net debt to get $108m of enterprise value.
2. At 9× EBITDA, required EBITDA is `$108m / 9 = $12m`.
3. For any cell, implied price is `(revenue × EBITDA margin × multiple − net debt) / diluted shares`.
4. At a 12% margin, changing only the multiple from 9× to 8× reduces implied value from $8.80 to $7.60.

Use `get_company_financials` and `get_company_ratios` to verify periods and units. Check `get_relationship_detail` from supplier to buyer for deal evidence and `get_consensus_history` for revisions. Distinguish assumptions in the grid from numbers reported by the issuer.
