# Moving savings into an equity fund

**Try this prompt**

> Can I invest $40,000 from the bank, keep $32,000 liquid across both accounts and avoid giving up interest?

![An illustrative $10,000 purchase preserves interest. A $30,000 purchase uses all cash above the reserve. A $40,000 purchase leaves a $10,000 shortfall.](../assets/example.svg)

## Sample answer

**You can move $10,000 while meeting both goals.** That uses the portion of the bank balance earning no interest. Moving $30,000 leaves exactly $32,000 liquid and costs $800 a year in interest. A $40,000 purchase leaves only $22,000 liquid, so it misses your reserve by $10,000.

Buying the fund brings more of your money into the equity market. The existing $58,000 in individual stocks stays at 36.25% of your combined assets even as its weight in the broker account falls.

## Reproduce the comparison

The fictional broker account has $40,000 in a world equity fund, $58,000 in stocks and $2,000 in available cash. A separate bank account holds $60,000. Only $50,000 earns 4% for one year. Spend idle cash first, with no fees, taxes or change in eligibility.

| Purchase | Combined fund weight | Liquid cash | Annual bank interest | Reserve shortfall |
| ---: | ---: | ---: | ---: | ---: |
| $0 | 25.00% | $62,000 | $2,000 | $0 |
| $10,000 | 31.25% | $52,000 | $2,000 | $0 |
| $30,000 | 43.75% | $32,000 | $1,200 | $0 |
| $40,000 | 50.00% | $22,000 | $800 | $10,000 |

Run the [fixture](cash.json) from this skill’s directory.

```sh
python3 scripts/cash_mix.py < references/cash.json
```

Every case totals $160,000. For the $30,000 purchase, only $20,000 comes from the interest-bearing balance. At 4% that costs $800 over one year. If the bank requires a minimum balance to retain the rate, calculate interest under its actual terms before using this comparison.
