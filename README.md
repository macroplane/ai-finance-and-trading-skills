# Macroplane investment skills

[![skills.sh](https://skills.sh/b/macroplane/skills)](https://skills.sh/macroplane/skills)

Five independent [Agent Skills](https://agentskills.io) for reasoning about investments with [Macroplane](https://macroplane.com). Use them with a connected portfolio, a broker export or a screenshot. Each skill explains which evidence supports a decision and where the analysis can fail.

![Three simulated strategies end down 3%, 9% and 16% over the same year.](skills/macroplane-risk-backtest/assets/example.svg)

[Read the replay and calculate drawdown →](skills/macroplane-risk-backtest/references/example.md)

| Skill | Try asking |
| --- | --- |
| [Accounts and net worth](skills/macroplane-accounts/SKILL.md) · [Example](skills/macroplane-accounts/references/example.md) | “My mortgage payment was $1,000. Why is net worth down only $200, and is my retirement plan counted twice?” |
| [Portfolio review](skills/macroplane-portfolio-review/SKILL.md) · [Example](skills/macroplane-portfolio-review/references/example.md) | “My broker says I made money but my open positions are down. What explains the difference, and which exposures matter?” |
| [Risk and backtests](skills/macroplane-risk-backtest/SKILL.md) · [Example](skills/macroplane-risk-backtest/references/example.md) | “Every strategy finished below zero. Is that a forecast? Check the history and test how sensitive the result is to costs.” |
| [Rebalancing](skills/macroplane-portfolio-rebalance/SKILL.md) · [Example](skills/macroplane-portfolio-rebalance/references/example.md) | “Compare leaving my savings in the bank with a partial fund purchase. Preserve tuition cash and show the interest I give up.” |
| [Investment research](skills/macroplane-investment-research/SKILL.md) · [Example](skills/macroplane-investment-research/references/example.md) | “A supplier qualified with a new buyer. What evidence would turn that into an earnings thesis? What would disprove it?” |

## Install

From the project where you use your agent, choose the clients you want.

```sh
npx skills add macroplane/skills --skill '*' --agent codex claude-code gemini-cli
```

To install just one skill or list the available skills, run either command.

```sh
npx skills add macroplane/skills --skill macroplane-portfolio-review
npx skills add macroplane/skills --list
```

## Connect to Macroplane

Installation adds instructions. For live data, connect your client's remote HTTP MCP integration to `https://macroplane.com/mcp` using [Macroplane settings](https://macroplane.com/settings). Live MCP access requires an eligible subscription. Sign in where supported or configure a bearer token through the client's secret storage. Keep credentials out of prompts, committed configuration and evaluation artifacts.

Ask the agent to confirm that `list_portfolios` is available and identify the portfolio you want to review. For net worth, check for `list_financial_accounts`, `get_financial_account_history` and `get_net_worth_history`. Reviews, simulations and balance-sheet checks use read tools. The accounts skill can also record an explicitly requested change through `change_financial_account`. Omit this tool for read-only access. It updates tracking records only and cannot move money. Use a restricted tool allowlist where your client supports one. Skills guide the model and do not enforce access control.

The [net worth checker](skills/macroplane-accounts/scripts/net_worth.py) validates a redacted history response offline, flags gaps and measures the change between dates. Without MCP, provide a redacted export, the dates, currency and any relevant outside balances. The [cash comparison helper](skills/macroplane-portfolio-rebalance/scripts/cash_mix.py) works offline with Python 3 and the standard library. See the [input example](skills/macroplane-portfolio-rebalance/SKILL.md#outside-cash-and-contributions).

## Worked examples

These examples use fictional USD balances. Each includes a prompt, a sample answer and the arithmetic behind it.

### Which holding drives the most downside risk?

![A supplier holds 24% of capital and contributes 43% of modeled one-day value at risk.](skills/macroplane-portfolio-review/assets/example.svg)

[Compare position sizes with risk contributions →](skills/macroplane-portfolio-review/references/example.md)

### How much can move without sacrificing interest?

![A fund purchase of $10,000 preserves interest. A $40,000 purchase leaves a $10,000 cash shortfall.](skills/macroplane-portfolio-rebalance/assets/example.svg)

[Run the cash and interest comparison →](skills/macroplane-portfolio-rebalance/references/example.md)

### What does a supplier’s share price assume?

![A $100m revenue business at a 12% EBITDA margin and a 9× multiple implies $8.80 per share.](skills/macroplane-investment-research/assets/example.svg)

[Work backward from the price to the operating assumptions →](skills/macroplane-investment-research/references/example.md)

## Check an agent's work

Regenerate the charts with `python3 examples/render.py`. Run `python3 -m unittest discover -s tests` to check both calculators and confirm the committed SVGs match the examples. For a behavioral check, give a fresh agent the [synthetic exercise](evals/case.md) and the installed skills in a clean workspace. Keep [the grading guide](evals/grading.md) outside its context. Check the written reasoning as well as the arithmetic.

These workflows were developed using [skill-distill](https://github.com/sybil-solutions/skill-distill). The exercise uses fictional figures. Do not submit real broker statements or session logs to this repository. Model outputs are conditional estimates. Verify assumptions, liquidity needs and primary sources before acting.
