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

For work that chains several skills, see the [playbooks](playbooks.md).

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
| [Theme to trade](../skills/macroplane-theme-to-trade/SKILL.md) · [Example](../skills/macroplane-theme-to-trade/references/example.md) | “Screen the baskets behind this theme. Which sub-themes deserve an overweight, and which five names would you shortlist?” |
| [Living reports](../skills/macroplane-reports/SKILL.md) · [Example](../skills/macroplane-reports/references/example.md) | “Check this draft report before I publish it. Will every live section refresh, and is any figure unsourced?” |
| [Trade idea construction](../skills/trade-idea-construction/SKILL.md) · [Example](../skills/trade-idea-construction/references/example.md) | “I want to buy at 50 with a target of 65 and a stop at 45 over three months. What are the odds with no edge, and will noise hit the stop first?” |
| [Pair trade construction](../skills/pair-trade-construction/SKILL.md) · [Example](../skills/pair-trade-construction/references/example.md) | “I am long one supplier and short another and call it market neutral. Is it, and does the spread revert?” |
| [Merger arbitrage](../skills/merger-arbitrage/SKILL.md) · [Example](../skills/merger-arbitrage/references/example.md) | “The target trades 5% below the offer. What does that imply about completion, and what do I lose if the deal breaks?” |
| [Event study](../skills/event-study/SKILL.md) · [Example](../skills/event-study/references/example.md) | “The stock rose 8% on the contract news. How much of that was the market, and is the rest more than noise?” |
| [Earnings review](../skills/earnings-review/SKILL.md) · [Example](../skills/earnings-review/references/example.md) | “They beat and raised. Was the raise bigger than the beat, and what does guidance imply for the second half?” |
| [Comparable company analysis](../skills/comparable-company-analysis/SKILL.md) · [Example](../skills/comparable-company-analysis/references/example.md) | “It trades at half the peer multiple. Is that a discount, or does slower growth explain it?” |
| [Capital structure and dilution](../skills/capital-structure-and-dilution/SKILL.md) · [Example](../skills/capital-structure-and-dilution/references/example.md) | “How many shares will exist if the stock doubles, and can the company reach its next maturity without raising equity?” |
| [Insider and institutional ownership](../skills/insider-and-institutional-ownership/SKILL.md) · [Example](../skills/insider-and-institutional-ownership/references/example.md) | “Insiders sold 2 million shares last month. How much of that was discretionary, and did anyone buy?” |
| [Due diligence checklist](../skills/due-diligence-checklist/SKILL.md) · [Example](../skills/due-diligence-checklist/references/example.md) | “I have read the annual report and two broker notes. What have I not checked, and what blocks a decision?” |
| [Research report writing](../skills/research-report-writing/SKILL.md) · [Example](../skills/research-report-writing/references/example.md) | “Review this draft note. Which figures lack a source, and would it still make sense in six months?” |

## Connect to Macroplane

Installation adds instructions. Ten skills use live data. Connect your client's remote HTTP MCP integration to `https://macroplane.com/mcp` using [Macroplane settings](https://macroplane.com/settings). Live MCP access requires an eligible subscription. Sign in where supported or configure a bearer token through the client's secret storage. Keep credentials out of prompts, committed configuration and evaluation artifacts.

Ask the agent to confirm that `list_portfolios` is available and identify the portfolio you want to review. For net worth, check for `list_financial_accounts`, `get_financial_account_history` and `get_net_worth_history`. For supply chains check for `get_supply_chain` and `get_relationship_detail`, for baskets `get_basket` and `get_basket_holdings`, for trade ideas `list_trade_ideas`, `get_trade_idea`, `create_trade_idea`, `update_trade_idea`, `add_trade_idea_update`, `close_trade_idea`, `share_trade_idea`, `list_trade_idea_shares` and `unshare_trade_idea`, and for reports `list_reports` and `get_report`.

Reviews, simulations and balance-sheet checks use read tools. Four skills can record a change the user explicitly asks for. The accounts skill uses `change_financial_account`. The trade ideas and theme to trade skills use `create_trade_idea`, `update_trade_idea`, `add_trade_idea_update` and `close_trade_idea`. The trade ideas skill can also pin a thesis milestone or risk to an idea as a condition with `add_trade_idea_condition`, unpin it with `remove_trade_idea_condition`, give another member read-only access to an idea with `share_trade_idea` and remove it with `unshare_trade_idea`. The reports skill uses `create_report`, `update_report`, `upsert_report_section`, `delete_report_section` and `refresh_report`. Publishing and sharing a report stay with the owner in the app. All of them update records in Macroplane and cannot move money or place an order. Omit write access for read-only use. Use a restricted tool allowlist where your client supports one. Skills guide the model and do not enforce access control.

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
| [candidate_screen.py](../skills/macroplane-theme-to-trade/scripts/candidate_screen.py) | Percentile scores, theme stances and a shortlist from a basket universe |
| [report_preflight.py](../skills/macroplane-reports/scripts/report_preflight.py) | Section limits, refresh budget, recipe faults and unsourced figures in a report document |
| [trade_plan.py](../skills/trade-idea-construction/scripts/trade_plan.py) | Reward to risk, no-edge odds and the chance volatility touches the stop or target |
| [pair_stats.py](../skills/pair-trade-construction/scripts/pair_stats.py) | Pair sizing, residual market beta, spread z-score, half-life and cointegration |
| [deal_spread.py](../skills/merger-arbitrage/scripts/deal_spread.py) | Deal value, net spread, annualised return, implied probability and break loss |
| [event_study.py](../skills/event-study/scripts/event_study.py) | Abnormal returns, cumulative abnormal return and its significance |
| [earnings_scorecard.py](../skills/earnings-review/scripts/earnings_scorecard.py) | Surprises on a matched basis, guidance changes and the implied remainder of the year |
| [comps.py](../skills/comparable-company-analysis/scripts/comps.py) | Diluted shares, enterprise value, calendarised multiples and peer quartiles |
| [capital_structure.py](../skills/capital-structure-and-dilution/scripts/capital_structure.py) | Leverage, maturities against liquidity, runway and diluted shares by price |
| [form4_summary.py](../skills/insider-and-institutional-ownership/scripts/form4_summary.py) | Open-market insider flow, plan sales, purchase clusters and late filings |
| [diligence_ledger.py](../skills/due-diligence-checklist/scripts/diligence_ledger.py) | Coverage by area, stale or secondary evidence and decision blockers |
| [report_lint.py](../skills/research-report-writing/scripts/report_lint.py) | Unsourced figures, relative dates, missing sections and table arithmetic in a draft |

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
