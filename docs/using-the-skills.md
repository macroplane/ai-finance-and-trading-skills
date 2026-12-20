# Using the skills

## Install

From the project where you use your agent, choose the clients you want.

```sh
npx skills add macroplane/ai-finance-and-trading-skills --skill '*' --agent codex claude-code gemini-cli
```

To install one skill or list the available skills, run either command.

```sh
npx skills add macroplane/ai-finance-and-trading-skills --skill sec-filing-due-diligence
npx skills add macroplane/ai-finance-and-trading-skills --list
```

## What to ask

| Skill | Try asking |
| --- | --- |
| [Supply chain mapping](../skills/macroplane-supply-chain/SKILL.md) · [Example](../skills/macroplane-supply-chain/references/example.md) | “Their largest customer is cutting capital spending. How exposed is this supplier, and which part of the answer is disclosed?” |
| [Trade ideas](../skills/macroplane-trade-ideas/SKILL.md) · [Example](../skills/macroplane-trade-ideas/references/example.md) | “The tracker shows a 50% hit rate. Is that good, and how are the open ideas doing?” |
| [Thematic baskets](../skills/macroplane-baskets/SKILL.md) · [Example](../skills/macroplane-baskets/references/example.md) | “My basket beat the sector fund. Is the theme working, or is it one stock?” |
| [Investment research](../skills/macroplane-investment-research/SKILL.md) · [Example](../skills/macroplane-investment-research/references/example.md) | “A supplier qualified with a new buyer. What evidence would turn that into an earnings thesis? What would disprove it?” |
| [Portfolio review](../skills/macroplane-portfolio-review/SKILL.md) · [Example](../skills/macroplane-portfolio-review/references/example.md) | “My broker says I made money but my open positions are down. What explains the difference, and which exposures matter?” |
| [Risk and backtests](../skills/macroplane-risk-backtest/SKILL.md) · [Example](../skills/macroplane-risk-backtest/references/example.md) | “Every strategy finished below zero. Is that a forecast? Check the history and test how sensitive the result is to costs.” |
| [Rebalancing](../skills/macroplane-portfolio-rebalance/SKILL.md) · [Example](../skills/macroplane-portfolio-rebalance/references/example.md) | “Compare leaving my savings in the bank with a partial fund purchase. Preserve tuition cash and show the interest I give up.” |
| [Accounts and net worth](../skills/macroplane-accounts/SKILL.md) · [Example](../skills/macroplane-accounts/references/example.md) | “My mortgage payment was $1,000. Why is net worth down only $200, and is my retirement plan counted twice?” |
| [SEC filing due diligence](../skills/sec-filing-due-diligence/SKILL.md) · [Example](../skills/sec-filing-due-diligence/references/example.md) | “Pull trailing twelve-month revenue from the filings. The fourth quarter is not reported on its own.” |
| [Earnings quality forensics](../skills/earnings-quality-forensics/SKILL.md) · [Example](../skills/earnings-quality-forensics/references/example.md) | “Profit rose 20% but cash flow turned negative. Screen the statements and tell me which footnotes to read.” |
| [Reverse DCF valuation](../skills/reverse-dcf-valuation/SKILL.md) · [Example](../skills/reverse-dcf-valuation/references/example.md) | “What growth does today's price already assume, and how does that compare with the company's history?” |
| [Backtest overfitting audit](../skills/backtest-overfitting-audit/SKILL.md) · [Example](../skills/backtest-overfitting-audit/references/example.md) | “This backtest has a Sharpe ratio of 2 after I tried 100 variants. How much of that survives?” |
| [Position sizing](../skills/position-sizing/SKILL.md) · [Example](../skills/position-sizing/references/example.md) | “I will risk 0.75% of the account with a stop 10% below entry. How many shares, and does that breach my open-risk limit?” |
| [Options payoff and Greeks](../skills/options-payoff-and-greeks/SKILL.md) · [Example](../skills/options-payoff-and-greeks/references/example.md) | “What is the most this call spread can lose, where does it break even and what must happen by expiry?” |

## Connect to Macroplane

Installation adds instructions. Eight skills use live data. Connect your client's remote HTTP MCP integration to `https://macroplane.com/mcp` using [Macroplane settings](https://macroplane.com/settings). Live MCP access requires an eligible subscription. Sign in where supported or configure a bearer token through the client's secret storage. Keep credentials out of prompts, committed configuration and evaluation artifacts.

Ask the agent to confirm that `list_portfolios` is available and identify the portfolio you want to review. For net worth, check for `list_financial_accounts`, `get_financial_account_history` and `get_net_worth_history`. For supply chains check for `get_supply_chain` and `get_relationship_detail`, for baskets `get_basket` and `get_basket_holdings`, and for trade ideas `list_trade_ideas` and `get_trade_idea`.

Reviews, simulations and balance-sheet checks use read tools. Two skills can record a change the user explicitly asks for. The accounts skill uses `change_financial_account`. The trade ideas skill uses the owner's REST access to log, update or close an idea. Both update tracking records only and cannot move money or place an order. Omit write access for read-only use. Use a restricted tool allowlist where your client supports one. Skills guide the model and do not enforce access control.

## Work offline

Every calculator runs with Python 3 and the standard library, with no network access. Give the agent a redacted export or your own figures.

| Calculator | What it checks |
| --- | --- |
| [customer_exposure.py](../skills/macroplane-supply-chain/scripts/customer_exposure.py) | Customer concentration and the first-order effect of a customer shock |
| [track_record.py](../skills/macroplane-trade-ideas/scripts/track_record.py) | Hit rate with its interval, payoff ratio and P&L recomputed from prices |
| [basket_attribution.py](../skills/macroplane-baskets/scripts/basket_attribution.py) | Position contributions, exposure and effective number of positions |
| [net_worth.py](../skills/macroplane-accounts/scripts/net_worth.py) | Gaps and changes in a net worth history |
| [cash_mix.py](../skills/macroplane-portfolio-rebalance/scripts/cash_mix.py) | Cash reserve and interest given up by a purchase |
| [xbrl_periods.py](../skills/sec-filing-due-diligence/scripts/xbrl_periods.py) | Fiscal-period alignment, derived fourth quarters and trailing totals |
| [forensic_scores.py](../skills/earnings-quality-forensics/scripts/forensic_scores.py) | Manipulation, distress, fundamental-strength and accrual screens |
| [reverse_dcf.py](../skills/reverse-dcf-valuation/scripts/reverse_dcf.py) | Growth implied by a share price |
| [sharpe_audit.py](../skills/backtest-overfitting-audit/scripts/sharpe_audit.py) | Probabilistic and deflated Sharpe ratios and track-record length |
| [position_size.py](../skills/position-sizing/scripts/position_size.py) | Shares from a loss budget, costs and open risk |
| [option_legs.py](../skills/options-payoff-and-greeks/scripts/option_legs.py) | Expiry payoff, break-evens and sensitivities |

## Worked examples

These examples use fictional figures. Each includes a prompt, a sample answer and the arithmetic behind it.

### Does a losing replay forecast a loss?

![Three simulated strategies end down 3%, 9% and 16% over the same year.](../skills/macroplane-risk-backtest/assets/example.svg)

[Read the replay and calculate drawdown →](../skills/macroplane-risk-backtest/references/example.md)

### Which holding drives the most downside risk?

![A supplier holds 24% of capital and contributes 43% of modeled one-day value at risk.](../skills/macroplane-portfolio-review/assets/example.svg)

[Compare position sizes with risk contributions →](../skills/macroplane-portfolio-review/references/example.md)

### How much can move without sacrificing interest?

![A fund purchase of $10,000 preserves interest. A $40,000 purchase leaves a $10,000 cash shortfall.](../skills/macroplane-portfolio-rebalance/assets/example.svg)

[Run the cash and interest comparison →](../skills/macroplane-portfolio-rebalance/references/example.md)

### What does a supplier’s share price assume?

![A $100m revenue business at a 12% EBITDA margin and a 9× multiple implies $8.80 per share.](../skills/macroplane-investment-research/assets/example.svg)

[Work backward from the price to the operating assumptions →](../skills/macroplane-investment-research/references/example.md)

## Check an agent's work

Regenerate the charts with `python3 examples/render.py`. Run `python3 -m unittest discover -s tests` to check every calculator and confirm the committed charts match the examples. For a behavioral check, give a fresh agent the [synthetic exercise](../evals/case.md) and the installed skills in a clean workspace. Keep [the grading guide](../evals/grading.md) outside its context. Check the written reasoning as well as the arithmetic.

The Macroplane workflows were developed using [skill-distill](https://github.com/sybil-solutions/skill-distill). The exercise uses fictional figures. Do not submit real broker statements or session logs to this repository. Model outputs are conditional estimates. Verify assumptions, liquidity needs and primary sources before acting.
