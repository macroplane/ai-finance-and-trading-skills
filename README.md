# AI Finance and Trading Skills

[<img src="media/header.svg" align="right" width="360" alt="Supply chain graph feeding a price chart with entry, target and stop levels">](https://macroplane.com)

Twenty-six agent skills for researching companies, running due diligence, valuing a business, building trade ideas and writing the report. They work in Claude Code, Codex, Gemini CLI and any agent that reads the [Agent Skills](https://agentskills.io) format.

Language models write fluent research and get the arithmetic wrong: a non-GAAP actual against a GAAP estimate, basic shares in a valuation, a spread annualised over a date that will slip, a 50% hit rate on four trades. Each skill here puts the calculation in a tested script, names the errors that are common for that task, and tells the agent what the evidence does not support.

```sh
npx skills add macroplane/ai-finance-and-trading-skills --skill '*' --agent codex claude-code gemini-cli
```

Sixteen skills need no account. Ten use live data from [Macroplane](https://macroplane.com): supply chain links with dated sources, consensus revisions, thematic baskets, tracked trade ideas, portfolios and living reports. See [using the skills](docs/using-the-skills.md) for setup, prompts to try and how to check an agent's work.

## Start here

| You want to | Follow |
| --- | --- |
| Turn a theme into trade ideas with entry, target, stop and review date | [Theme to trade ideas](docs/playbooks.md#theme-to-trade-ideas) |
| Decide whether a company survives scrutiny before you size it | [Full due diligence](docs/playbooks.md#full-due-diligence) |
| Work out what a quarter changed | [Earnings week](docs/playbooks.md#earnings-week) |
| Write research someone can check in six months | [Write the report](docs/playbooks.md#write-the-report) |
| Find out whether a track record or a portfolio is as good as it looks | [Review the record](docs/playbooks.md#review-the-record) |

## Skills

"Macroplane" in the data column means the skill reads live Macroplane data. Its calculator still runs offline on figures you supply. "Any" means the inputs come from you, from issuer filings or from whatever data tool the agent already has.

### Research

| Skill | What it does | Data |
| --- | --- | --- |
| [Investment research](skills/macroplane-investment-research/SKILL.md) | Turns an equity idea into a falsifiable thesis using financials, consensus revisions and supplier evidence. | Macroplane |
| [Supply chain mapping](skills/macroplane-supply-chain/SKILL.md) | Verifies supplier and buyer links against dated filing sources, measures customer concentration and sizes a customer shock. | Macroplane |
| [Earnings review](skills/earnings-review/SKILL.md) | Scores a quarter against consensus on a matched basis, shows what full-year guidance implies for the remaining quarters and bridges organic growth and incremental margin. | Any |
| [Event study](skills/event-study/SKILL.md) | Measures the abnormal return around a dated event against a market model and tests whether it exceeds the stock's ordinary noise. | Any |
| [Insider and institutional ownership](skills/insider-and-institutional-ownership/SKILL.md) | Separates open-market insider buying from grants, exercises and plan sales, finds cluster purchases and states what 13D, 13G and 13F filings can show. | Any |

### Due diligence

| Skill | What it does | Data |
| --- | --- | --- |
| [Due diligence checklist](skills/due-diligence-checklist/SKILL.md) | Tracks 52 checks across 10 areas as a ledger of coverage, evidence age, source type and decision blockers. | Any |
| [SEC filing due diligence](skills/sec-filing-due-diligence/SKILL.md) | Aligns XBRL facts to fiscal periods, derives fourth quarters and trailing totals, and guides reading of annual, current, proxy, insider and 13F filings. | Any |
| [Earnings quality forensics](skills/earnings-quality-forensics/SKILL.md) | Computes Beneish M-score, Altman Z-score, Piotroski F-score and the accruals ratio, with the industries where each screen fails. | Any |
| [Capital structure and dilution](skills/capital-structure-and-dilution/SKILL.md) | Sets debt maturities against liquidity, measures cash runway, sizes an equity raise and counts fully diluted shares across a price ladder. | Any |

### Valuation

| Skill | What it does | Data |
| --- | --- | --- |
| [Comparable company analysis](skills/comparable-company-analysis/SKILL.md) | Builds diluted shares and lease-consistent enterprise value, calendarises estimates and compares peers with quartiles and a growth-adjusted regression. | Any |
| [Reverse DCF valuation](skills/reverse-dcf-valuation/SKILL.md) | Solves for the revenue growth a share price already implies instead of producing a price target. | Any |

### Trade ideas

| Skill | What it does | Data |
| --- | --- | --- |
| [Theme to trade](skills/macroplane-theme-to-trade/SKILL.md) | Screens the companies inside thematic baskets on estimate revisions, growth and valuation, sets a stance per theme and shortlists long and pair candidates. | Macroplane |
| [Trade ideas](skills/macroplane-trade-ideas/SKILL.md) | Reviews dated long, short and pair ideas and audits a track record with hit-rate intervals and payoff ratios. | Macroplane |
| [Thematic baskets](skills/macroplane-baskets/SKILL.md) | Attributes a basket's return to its positions and tests whether a theme is a single factor bet. | Macroplane |
| [Trade idea construction](skills/trade-idea-construction/SKILL.md) | Turns a view into entry, target, stop and review date, with the odds of reaching the target first if you have no edge and the chance that noise alone touches the stop. | Any |
| [Pair trade construction](skills/pair-trade-construction/SKILL.md) | Sizes a long-short pair three ways and tests the spread with beta, z-score, half-life and a cointegration test. | Any |
| [Merger arbitrage](skills/merger-arbitrage/SKILL.md) | Computes deal spread, annualised return, implied completion probability and break loss for cash, stock and collared deals. | Any |
| [Options payoff and Greeks](skills/options-payoff-and-greeks/SKILL.md) | Computes maximum loss, break-even prices and Black-Scholes-Merton sensitivities for multi-leg positions. | Any |
| [Position sizing](skills/position-sizing/SKILL.md) | Derives share count from a loss budget, stop distance, costs and total open risk. | Any |
| [Backtest overfitting audit](skills/backtest-overfitting-audit/SKILL.md) | Computes probabilistic and deflated Sharpe ratios and checks a backtest for look-ahead, survivorship and cost errors. | Any |

### Reporting

| Skill | What it does | Data |
| --- | --- | --- |
| [Living reports](skills/macroplane-reports/SKILL.md) | Reads, designs and checks Macroplane reports that refresh from live data, with a preflight for refresh limits, recipe faults and unsourced figures. | Macroplane |
| [Research report writing](skills/research-report-writing/SKILL.md) | Structures a note conclusion-first and lints a draft for unsourced figures, relative dates, promissory language and tables that do not add up. | Any |

### Portfolio

| Skill | What it does | Data |
| --- | --- | --- |
| [Portfolio review](skills/macroplane-portfolio-review/SKILL.md) | Explains account performance, exposures and risk contributions from connected or exported holdings. | Macroplane |
| [Risk and backtests](skills/macroplane-risk-backtest/SKILL.md) | Interprets backtests, value at risk, stress tests and simulations without reading them as forecasts. | Macroplane |
| [Rebalancing](skills/macroplane-portfolio-rebalance/SKILL.md) | Compares funding and rebalancing choices while preserving cash reserves and interest income. | Macroplane |
| [Accounts and net worth](skills/macroplane-accounts/SKILL.md) | Reconciles balances, debts and net worth history across accounts and currencies. | Macroplane |

## How each skill is built

- **The calculation is a script.** Standard-library Python, no network access, JSON in and JSON out. The agent runs it and reports the result, so the arithmetic is the same every time.
- **A misleading number is withheld.** A percent surprise on a near-zero base, leverage on negative EBITDA or a cointegration result on a spread that is not a pair comes back empty, with a warning that says why.
- **The common errors are named.** Each skill lists the mistakes that are typical for its task and how to detect each one from the inputs.
- **The limits are stated.** Four closed trades cannot establish skill. A Form 13F is not a current portfolio. An implied probability is not a forecast. The skill tells the agent to say so.
- **Every example can be reproduced.** Each skill has a worked example on fictional figures whose numbers equal the script's output, and the tests check that they still do.
- **Nothing moves money.** The Macroplane skills can update account records, trade ideas and reports when the owner asks. None places an order.

Run the tests with `python3 -m unittest discover -s tests`.

## Connect to Macroplane

The Macroplane skills read from the MCP server at `https://macroplane.com/mcp`. Live access needs an eligible subscription. See [connecting an agent](docs/using-the-skills.md#connect-to-macroplane).

## Other skills and resources

These skills sit well beside other people's work. [Other skills, agents, data and reading](docs/resources.md) lists 120 projects and sources we would point an agent to. A few to start with:

- [Claude for Financial Services](https://github.com/anthropics/financial-services) for valuation models, private-equity diligence and know-your-customer screening.
- [Claude Trading Skills](https://github.com/tradermonty/claude-trading-skills) for screening, market breadth and backtest audits.
- [Awesome Trading Agents](https://github.com/LLMQuant/awesome-trading-agents#readme) for trading agents and MCP servers organised by research, strategy and execution.
- [EdgarTools](https://github.com/dgunning/edgartools) for parsing filings and XBRL statements into typed objects.
- [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and the [FRED API](https://fred.stlouisfed.org/docs/api/fred/) as primary sources.

## Contributing

Contributions are welcome. Read the [contribution guidelines](contributing.md) first.

## Licence

[MIT](LICENSE). Macroplane maintains these skills. Their outputs are conditional estimates, so verify assumptions and primary sources before acting. Not investment advice.
