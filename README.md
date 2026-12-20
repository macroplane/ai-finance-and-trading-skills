# Awesome AI Finance and Trading Skills [![Awesome](https://awesome.re/badge.svg)](https://awesome.re)

[<img src="media/header.svg" align="right" width="360" alt="Supply chain graph feeding a price chart with entry, target and stop levels">](https://macroplane.com)

> Instructions, tools and data connections that let AI agents research companies, perform due diligence, review portfolios and analyse trades.

An agent skill is a folder of instructions and scripts that an AI coding agent loads when a task calls for it. In finance the hard part is not prose. It is getting periods, units, share counts and sample sizes right, and saying what the evidence does not support. Entries here were chosen because they ship tested calculations, cite primary sources or measure where agents fail.

## Contents

- [Skills in This Repository](#skills-in-this-repository)
- [Agent Skill Packs](#agent-skill-packs)
- [Research and Trading Agents](#research-and-trading-agents)
- [Market Data Servers](#market-data-servers)
- [Brokerage Servers](#brokerage-servers)
- [Public Data Sources](#public-data-sources)
- [Filings and Fundamental Analysis](#filings-and-fundamental-analysis)
- [Counterparty and Supply Chain Data](#counterparty-and-supply-chain-data)
- [Backtesting and Portfolio Analytics](#backtesting-and-portfolio-analytics)
- [Derivatives and Econometrics](#derivatives-and-econometrics)
- [Benchmarks and Evaluations](#benchmarks-and-evaluations)
- [Research Papers](#research-papers)
- [Safety and Regulation](#safety-and-regulation)

## Skills in This Repository

Fourteen skills in the [Agent Skills](https://agentskills.io) format for Claude Code, Codex, Gemini CLI and other agents. Each has a worked example with synthetic figures, and each calculator is standard-library Python with unit tests. See [using the skills](docs/using-the-skills.md) for setup, examples and evaluation.

```sh
npx skills add macroplane/ai-finance-and-trading-skills --skill '*' --agent codex claude-code gemini-cli
```

### With a Macroplane Connection

These use live data from the Macroplane MCP server at `https://macroplane.com/mcp`. See [connecting an agent](docs/using-the-skills.md#connect-to-macroplane).

- [Supply chain mapping](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-supply-chain/SKILL.md) - Verifies supplier and buyer links against dated filing sources, measures customer concentration and sizes a customer shock.
- [Trade ideas](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-trade-ideas/SKILL.md) - Reviews dated long, short and pair ideas and audits a track record with hit-rate intervals and payoff ratios.
- [Thematic baskets](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-baskets/SKILL.md) - Attributes a basket's return to its positions and tests whether a theme is a single factor bet.
- [Investment research](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-investment-research/SKILL.md) - Turns an equity idea into a falsifiable thesis using financials, consensus revisions and supplier evidence.
- [Portfolio review](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-portfolio-review/SKILL.md) - Explains account performance, exposures and risk contributions from connected or exported holdings.
- [Risk and backtests](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-risk-backtest/SKILL.md) - Interprets backtests, value at risk, stress tests and simulations without reading them as forecasts.
- [Rebalancing](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-portfolio-rebalance/SKILL.md) - Compares funding and rebalancing choices while preserving cash reserves and interest income.
- [Accounts and net worth](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/macroplane-accounts/SKILL.md) - Reconciles balances, debts and net worth history across accounts and currencies.

### With Public Data Only

These need no account. Inputs come from the user, issuer filings or any data tool the agent already has.

- [SEC filing due diligence](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/sec-filing-due-diligence/SKILL.md) - Aligns XBRL facts to fiscal periods, derives fourth quarters and trailing totals, and guides reading of annual, current, proxy, insider and 13F filings.
- [Earnings quality forensics](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/earnings-quality-forensics/SKILL.md) - Computes Beneish M-score, Altman Z-score, Piotroski F-score and the accruals ratio, with the industries where each screen fails.
- [Reverse DCF valuation](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/reverse-dcf-valuation/SKILL.md) - Solves for the revenue growth a share price already implies instead of producing a price target.
- [Backtest overfitting audit](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/backtest-overfitting-audit/SKILL.md) - Computes probabilistic and deflated Sharpe ratios and checks a backtest for look-ahead, survivorship and cost errors.
- [Position sizing](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/position-sizing/SKILL.md) - Derives share count from a loss budget, stop distance, costs and total open risk.
- [Options payoff and Greeks](https://github.com/macroplane/ai-finance-and-trading-skills/blob/main/skills/options-payoff-and-greeks/SKILL.md) - Computes maximum loss, break-even prices and Black-Scholes-Merton sensitivities for multi-leg positions.

## Agent Skill Packs

- [Claude for Financial Services](https://github.com/anthropics/financial-services) - Workflow agents and skills for valuation models, comparable-company analysis, earnings reviews, private-equity diligence checklists and know-your-customer screening.
- [Knowledge Work Plugins](https://github.com/anthropics/knowledge-work-plugins) - Includes a finance plugin for journal entries, reconciliations, variance analysis, month-end close and controls testing.
- [Claude Trading Skills](https://github.com/tradermonty/claude-trading-skills) - Screening, market-breadth, position-sizing and backtest-audit skills with tests for every skill and contracts that stop on missing data.
- [Finance Skills](https://github.com/himself65/finance-skills) - Valuation, earnings preview, estimate revision and options payoff skills packaged for Codex, Claude Code and Cursor.
- [Equity Research Skill](https://github.com/rollingSirius/equity-research-skill) - Single-stock research workflow that runs scripted valuation methods and vetoes reports on accrual and manipulation screens.
- [Trading Skills](https://github.com/staskh/trading_skills) - Options and portfolio skills with a companion MCP server for implied volatility, Greeks, roll and collar workflows.
- [Financial Services Skills](https://github.com/JoelLewis/finance_skills) - Skills for financial-statement analysis, fixed income, wealth management and United States securities compliance.
- [LLMQuant Skills](https://github.com/LLMQuant/skills) - Router-based catalog that loads workflows by asset class and requires stated evidence for each conclusion.
- [Digital Oracle](https://github.com/komako-workshop/digital-oracle) - Macro and prediction-market research skill with an MCP server over keyless public feeds and staleness flags on every signal.
- [CPA Skills](https://github.com/adoptai/cpa-skills) - Accounting, tax-review and audit skills whose scripts refuse to produce workpapers that do not tie out.
- [India Trading Skills](https://github.com/Shubhamkumartrichy/claude-trading-skills-india) - Skills and calculators for Indian exchanges covering transaction taxes, expiry calendars and derivatives lot sizes.

## Research and Trading Agents

- [TradingAgents](https://github.com/TauricResearch/TradingAgents) - Multi-agent framework in which analyst, researcher, trader and risk roles debate before reaching a decision.
- [AI Hedge Fund](https://github.com/virattt/ai-hedge-fund) - Educational portfolio simulator combining investor-persona analysts with a paper-trading ledger and an approval step.
- [FinRobot](https://github.com/AI4Finance-Foundation/FinRobot) - Financial analysis platform that computes valuation models in code and leaves narrative synthesis to the language model.
- [RD-Agent](https://github.com/microsoft/RD-Agent) - Research automation framework that proposes, implements and tests quantitative factors and models.
- [QuantaAlpha](https://github.com/QuantaAlpha/QuantaAlpha) - Evolutionary factor-mining framework that mutates and validates hypotheses on market data.
- [FinSight](https://github.com/RUC-NLPIR/FinSight) - Deep-research framework that pairs a sandboxed code agent with citation-traced analysis and chart critique.
- [FinanceHarness](https://github.com/Yijia-Xiao/FinanceHarness) - Research command-line agent with reference-chained tool outputs and deterministic valuation and risk tools.
- [LangAlpha](https://github.com/ginlix-ai/LangAlpha) - Investment workbench that keeps thesis workspaces on disk and gates brokerage orders behind explicit permissions.
- [OpenAlice](https://github.com/TraderAlice/OpenAlice) - Local orchestrator that records research in version control and requires human approval before a trade is committed.
- [Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) - Trading workspace whose backtests fill at the next open with volume caps and slippage stress tests.
- [LumiBot](https://github.com/Lumiwealth/lumibot) - Trading runtime that runs the same strategy code in backtesting, paper and live modes, with approval gates for agent decisions.
- [Blave Agent](https://github.com/Blave-TW/blave-agent) - Desktop workspace in which agents write strategies and must pass look-ahead, permutation and walk-forward checks.
- [Due Diligence Agents](https://github.com/zoharbabin/due-diligence-agents) - Data-room review system for acquisitions whose specialist agents verify every quote against its source page.
- [Daily Stock Analysis](https://github.com/ZhuLinsen/daily_stock_analysis) - Scheduled screening and daily decision dashboard for Chinese, Hong Kong and United States equities.

## Market Data Servers

Model Context Protocol servers that read data. None of these place orders.

- [FRED MCP Connector](https://fred.stlouisfed.org/help/data/connecting-fred-to-ai-services/FRED-MCP-Connector) - Hosted server from the Federal Reserve Bank of St. Louis for searching and retrieving macroeconomic series.
- [World Bank Data360 MCP](https://github.com/worldbank/data360-mcp) - Server from the World Bank for development, inflation, trade and poverty indicators with methodology metadata.
- [Massive MCP Server](https://github.com/massive-com/mcp_massive) - Market-data server from the vendor formerly named Polygon, exposing search, call and query tools over its API.
- [Alpha Vantage MCP](https://github.com/alphavantage/alpha_vantage_mcp) - Vendor server for equities, options, fundamentals, earnings transcripts and economic indicators.
- [Financial Datasets MCP](https://docs.financialdatasets.ai/mcp-server) - Hosted server for financial statements, segment data, ownership filings and prices, including delisted companies.
- [Twelve Data MCP](https://github.com/twelvedata/mcp) - Vendor server for prices, technical indicators, fundamentals and earnings across global markets.
- [EODHD MCP Server](https://github.com/EodHistoricalData/EODHD-MCP-Server) - Vendor server for end-of-day and intraday prices, fundamentals and macro indicators on more than sixty exchanges.
- [OpenBB](https://github.com/openbq-org/OpenBB) - Data platform that normalizes equity, macro and fixed-income providers behind Python, REST and MCP interfaces.
- [Daloopa MCP](https://docs.daloopa.com/docs/daloopa-mcp) - Hosted server for auditable company fundamentals and operating metrics linked to their source documents.
- [SEC EDGAR MCP](https://github.com/stefanoamorelli/sec-edgar-mcp) - Server for company lookups, filing sections, XBRL statements and insider transactions with source links.
- [Equibles](https://github.com/daniel3303/Equibles) - Self-hosted data hub exposing filings, institutional holdings, insider and congressional trades, short data and macro series.
- [Financial Modeling Prep MCP](https://github.com/imbenrabi/Financial-Modeling-Prep-MCP-Server) - Community server over a commercial fundamentals API with tool sets loaded on demand.
- [Yahoo Finance MCP](https://github.com/narumiruna/yfinance-mcp) - Community server over unofficial Yahoo Finance data for statements, estimates and option chains.

## Brokerage Servers

These can read accounts, and most can place orders. Run them against paper accounts and require human approval for every order.

- [Alpaca MCP Server](https://github.com/alpacahq/alpaca-mcp-server) - Broker server for market data, positions and paper or live orders in equities and options.
- [tastytrade MCP](https://github.com/tastytrade/tastytrade-mcp) - Broker server for quotes, option chains and positions with order entry gated by a dry run.
- [QuantConnect MCP](https://github.com/QuantConnect/mcp-server) - Hosted server for compiling algorithms, running backtests and deploying paper or live strategies.
- [Schwab MCP](https://github.com/jkoelker/schwab-mcp) - Community server for quotes, option chains, balances and orders through the broker's developer API.
- [IB MCP](https://github.com/Hellek1/ib-mcp) - Read-only community server for Interactive Brokers contracts, historical bars, option chains and positions.
- [Trading 212 Agent Skills](https://github.com/trading212-labs/agent-skills) - Broker skill for portfolio queries, order history and demo or live order placement.

## Public Data Sources

- [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) - Regulator endpoints for filing histories, per-company XBRL facts and cross-company frames, with fair-access rules.
- [SEC Financial Statement and Notes Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-notes-data-sets) - Bulk files of numeric facts and footnote disclosures extracted from XBRL filings.
- [SEC Form 13F Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets) - Quarterly bulk tables of institutional equity holdings.
- [FRED API](https://fred.stlouisfed.org/docs/api/fred/) - Macroeconomic series with point-in-time vintages that show what was known on a given date.
- [BLS Public Data API](https://www.bls.gov/developers/) - Primary source for United States inflation, employment and wage series.
- [ECB Data Portal API](https://data.ecb.europa.eu/help/api/overview) - Euro-area policy rates, inflation, reference exchange rates and yield curves.
- [OpenFIGI API](https://www.openfigi.com/api/overview) - Maps tickers and security identifiers to permanent instrument identifiers.
- [Damodaran Online](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html) - Annual tables of industry betas, costs of capital, margins and risk premiums for checking valuation inputs.
- [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) - Factor returns and sorted portfolios used as benchmarks in asset-pricing research.

## Filings and Fundamental Analysis

- [EdgarTools](https://github.com/dgunning/edgartools) - Library and MCP server that parses filings, standardized XBRL statements, insider trades and fund holdings into typed objects.
- [Arelle](https://github.com/Arelle/Arelle) - Certified XBRL processor for validating and inspecting filings against regulator rules.
- [XBRL US DQC Rules](https://github.com/DataQualityCommittee/dqc_us_rules) - Validation rules that detect sign errors, wrong axes and period errors in filings.
- [datamule](https://github.com/john-friedman/datamule-python) - Toolkit for downloading and organizing large sets of filings.
- [FinanceToolkit](https://github.com/JerBouma/FinanceToolkit) - Library of financial ratios and forensic, distress and valuation models with every formula visible.
- [DefeatBeta API](https://github.com/defeat-beta/defeatbeta-api) - Library and MCP server for prices, filings, earnings-call transcripts and segment revenue from open datasets.
- [FASB Taxonomy Viewer](https://xbrlview.fasb.org/) - Browser for accounting taxonomy elements, their definitions, balance types and calculation links.
- [IFRS Accounting Taxonomy](https://www.ifrs.org/issued-standards/ifrs-taxonomy/) - Taxonomy for international filers, needed when reading foreign private issuers.
- [Accounting and Auditing Enforcement Releases](https://www.sec.gov/enforcement-litigation/accounting-auditing-enforcement-releases) - Regulator index of actions over financial-reporting misstatements and auditor misconduct.

## Counterparty and Supply Chain Data

- [OpenSanctions](https://github.com/opensanctions/opensanctions) - Database of sanctions lists, politically exposed persons and company ownership records.
- [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api) - Legal-entity reference records and parent-subsidiary relationships.
- [Open Supply Hub](https://opensupplyhub.org/) - Collaborative database mapping production facilities to the brands they supply.
- [Companies House MCP](https://github.com/aicayzer/companies-house-mcp) - Server over the United Kingdom company register for officers, owners, charges and insolvency records.
- [ILPA Due Diligence Questionnaire](https://ilpa.org/resources-tools/resource-library/due-diligence-questionnaire/) - Standard questionnaire for reviewing private-fund managers on governance, fees, valuation and compliance.

## Backtesting and Portfolio Analytics

- [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) - Event-driven engine that runs the same strategy code in backtests and live trading.
- [LEAN](https://github.com/QuantConnect/Lean) - Algorithmic trading engine that models corporate actions, fees, slippage and fills across asset classes.
- [Zipline Reloaded](https://github.com/stefan-jansen/zipline-reloaded) - Maintained fork of an event-driven equity backtester with adjusted data bundles and factor pipelines.
- [bt](https://github.com/pmorissette/bt) - Backtesting framework that composes selection, weighting and rebalancing blocks for allocation strategies.
- [vectorbt](https://github.com/polakowo/vectorbt) - Vectorized toolkit for sweeping strategy parameters, published under a license that restricts commercial resale.
- [Qlib](https://github.com/microsoft/qlib) - Research platform covering point-in-time data, factor expressions, model pipelines and backtest evaluation.
- [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) - Maintained fork of a factor-analysis library for quantile returns, information coefficients and turnover.
- [skfolio](https://github.com/skfolio/skfolio) - Portfolio optimization library with cross-validation and stress testing in the scikit-learn interface.
- [Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) - Portfolio optimization library covering many convex downside and tail-risk measures.
- [PyPortfolioOpt](https://github.com/PyPortfolio/PyPortfolioOpt) - Library for efficient frontiers, Black-Litterman views, covariance shrinkage and hierarchical risk parity.
- [Empyrical Reloaded](https://github.com/stefan-jansen/empyrical-reloaded) - Maintained fork of a library of return, drawdown and tail-risk statistics.
- [QuantStats](https://github.com/ranaroussi/quantstats) - Performance metrics and tear sheets from a return series.
- [exchange_calendars](https://github.com/gerrymanoim/exchange_calendars) - Sessions, holidays and early closes for more than fifty exchanges.
- [pandas_market_calendars](https://github.com/rsheftel/pandas_market_calendars) - Exchange and futures calendars with intraday breaks.

## Derivatives and Econometrics

- [QuantLib](https://github.com/lballabio/QuantLib) - Library for derivatives pricing, yield-curve construction and fixed-income analytics.
- [FinancePy](https://github.com/FinancePy-Org/FinancePy) - Readable library for valuing fixed-income, equity, currency and credit derivatives.
- [py_vollib](https://github.com/vollib/py_vollib) - Option pricing, implied volatility and analytical Greeks for the Black and Black-Scholes-Merton models.
- [statsmodels](https://github.com/statsmodels/statsmodels) - Regression, time-series and state-space models, including cointegration and regime switching.
- [arch](https://github.com/bashtage/arch) - Volatility models, unit-root tests, bootstraps and tests that correct for data snooping.
- [linearmodels](https://github.com/bashtage/linearmodels) - Panel regressions, Fama-MacBeth estimators and factor asset-pricing models.

## Benchmarks and Evaluations

- [Finance Agent Benchmark](https://github.com/vals-ai/finance-agent) - Evaluation of agents on multi-step research questions over filings and web sources.
- [FinanceBench](https://arxiv.org/abs/2311.11944) - Open-book question answering over company filings with human-verified answers and page-level evidence.
- [PIXIU](https://github.com/The-FinAI/PIXIU) - Evaluation suite and instruction data spanning extraction, question answering, forecasting and risk tasks.
- [FinQA](https://arxiv.org/abs/2109.00122) - Numerical reasoning questions over earnings reports with the calculation program for each answer.
- [TAT-QA](https://github.com/NExTplusplus/TAT-QA) - Questions over mixed tables and text from annual reports that stress units, signs and footnotes.
- [FINSABER](https://github.com/waylonli/FINSABER) - Multi-decade backtesting framework that audits traditional and model-driven strategies under realistic fills and costs.
- [DeepFund](https://github.com/HKUSTDial/DeepFund) - Fund-investment arena that evaluates analyst agents in live sessions to remove look-ahead.
- [AI-Trader](https://github.com/HKUDS/AI-Trader) - Live arena comparing trading agents across several markets.
- [Agentic Trading Lab](https://github.com/Open-Finance-Lab/AgenticTrading) - Platform and leaderboard that advances agent portfolios forward after each market close.
- [LLM Trading Lab](https://github.com/LuckyOne7777/LLM-Trading-Lab) - Six-month real-money experiment with complete trade logs and a written audit.

## Research Papers

- [The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) - Adjusts a Sharpe ratio for the number of strategies tried, non-normal returns and track-record length.
- [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) - Estimates how often the best in-sample strategy underperforms out of sample.
- [… and the Cross-Section of Expected Returns](https://www.nber.org/papers/w20592) - Shows that most published factors fail a significance hurdle corrected for multiple testing.
- [The Memorization Problem](https://arxiv.org/abs/2504.14765) - Shows that language models recall market history from training, so backtests before the cutoff cannot measure skill.
- [Assessing Look-Ahead Bias in Stock Return Predictions](https://arxiv.org/abs/2309.17322) - Separates look-ahead bias from prior company knowledge when models score historical headlines.
- [Time Travel Is Cheating](https://arxiv.org/abs/2505.11065) - Argues for live evaluation of fund-investment agents because historical tests leak the future.
- [Can Large Language Models Beat Wall Street?](https://arxiv.org/abs/2505.07078) - Finds that reported advantages of model-driven strategies fade over longer periods and wider universes.

## Safety and Regulation

- [Market Access Rule](https://www.sec.gov/files/rules/final/2010/34-63241.pdf) - Requires pre-trade risk limits and erroneous-order checks, a template for controls around automated orders.
- [FINRA Regulatory Notice 24-09](https://www.finra.org/rules-guidance/notices/24-09) - States that existing supervision and communications rules apply to generative AI.
- [FINRA Regulatory Notice 15-09](https://www.finra.org/rules-guidance/notices/15-09) - Supervision and control practices for algorithmic trading strategies.
- [Artificial Intelligence and Investment Fraud](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-alerts/artificial-intelligence-fraud) - Investor alert on schemes that use AI claims to sell investments.
- [Financial Promotions on Social Media](https://www.fca.org.uk/publications/finalised-guidance/fg24-1-finalised-guidance-financial-promotions-social-media) - United Kingdom guidance under which a disclaimer does not exempt a published trade idea from promotion rules.
- [AI and Investment Services](https://www.esma.europa.eu/document/public-statement-ai-and-investment-services) - European Union statement on governance, client interest and oversight duties for firms using AI.
- [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/) - Failure modes of tool-using agents, including goal hijack, tool misuse and memory poisoning.
- [Generative AI Profile](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence) - Risk management profile that maps confabulation and data-poisoning hazards to mitigations.
- [MCP Security Best Practices](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices) - Protocol guidance on consent and on treating tool descriptions as untrusted.
- [Fake News, Real Crashes](https://arxiv.org/abs/2610.26438) - Shows that fabricated headlines manipulate trading agents more reliably than direct prompt injection.

## Related Lists

- [Awesome Quant](https://github.com/wilsonfreitas/awesome-quant#readme) - Quantitative finance libraries and data sources by programming language.
- [Awesome AI in Finance](https://github.com/georgezouq/awesome-ai-in-finance#readme) - Machine-learning research, strategies and tools for financial markets.
- [Awesome Trading Agents](https://github.com/LLMQuant/awesome-trading-agents#readme) - Trading agents, MCP servers and skills organized by research, strategy and execution.
- [Awesome MCP Servers](https://github.com/punkpeye/awesome-mcp-servers#readme) - Model Context Protocol servers across domains, with a finance section.
- [Awesome Stock Trading](https://github.com/shi-rudo/awesome-stock-trading#readme) - Screeners, books, news sources and brokers for equity traders.
- [skills.sh](https://skills.sh) - Directory and installer for agent skills across coding agents.

## Contributing

Contributions are welcome. Read the [contribution guidelines](contributing.md) first.

## Footnotes

Macroplane maintains this list and the skills in this repository. Listings are not endorsements and nothing here is investment advice. Entries for commercial data vendors and brokers were selected on documentation and maintenance, and no vendor paid for inclusion. Skill outputs are conditional estimates: verify assumptions and primary sources before acting.
