#!/usr/bin/env python3
"""Check a Macroplane report document before saving or refreshing it.

Reads a report document (the JSON object with ``meta``, ``layout`` and
``sections``) from a file path or stdin and writes findings as JSON. Runs
offline; it never calls Macroplane.

Structural limits mirror the server's validation at the time of writing:

- at most 80 top-level sections, at most 4 children in a ``layout_row``
- section ids match ``^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$`` and are unique
- a refresh executes at most 12 recipe-backed sections (a ``query_recipe`` or
  a market ``data_source``), each within 8 seconds and all within 30 seconds;
  portfolio data sources are resolved separately, at most 32 per refresh
- a ``query_recipe`` is at most 32 KiB
- data sources accept at most 25 tickers and 20 metrics, and each source type
  accepts a fixed set of metric keys
- only ``company_financials``, ``valuation_history``, ``consensus`` and
  ``sec_filing_events`` read ``tickers``; the basket sources cover every
  company in ``basket_id`` or in the report's source basket
- a live section may be saved without a ``spec``; the first refresh fills it

The server remains the authority: a document that passes here can still be
rejected, and a real refresh is the only proof that every section runs.

Content checks are editorial, not server rules: figures in prose with no
citation handle or link, relative dates, a missing closing section that states
method and limits, and private portfolio sections in a report meant for
readers other than the owner. The figure check follows ``report_lint.py`` in
``research-report-writing``: a table is sourced by a ``Source:`` line directly
below it, with or without a blank line between, and a section whose title
names sources or references is where the sources are listed, so it is exempt.
"""

from __future__ import annotations

import json
import re
import sys

MAX_TOP_LEVEL_SECTIONS = 80
MAX_LAYOUT_ROW_CHILDREN = 4
MAX_RECIPE_SECTIONS = 12
MAX_PORTFOLIO_SECTIONS = 32
MAX_RECIPE_BYTES = 32 * 1024
MAX_TICKERS = 25
MAX_METRICS = 20

SECTION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
KINDS = {
    "prose", "chart", "table", "cards", "callout", "layout_row", "widget",
    "scenario_matrix", "supply_chain_graph",
}
MARKET_SOURCES = {
    "company_financials", "valuation_history", "consensus", "basket_comps",
    "supply_chain_risk", "leading_indicators", "macro_series",
    "sec_filing_events",
}
STATIC_SOURCES = {"manual_table"}
TICKER_SOURCES = {"company_financials", "valuation_history", "consensus", "sec_filing_events"}
# Sources that read basket_id, or the report's source basket when it is empty.
# leading_indicators does so for every indicator except hyperscaler_capex,
# which is one market-wide series.
BASKET_SOURCES = {"basket_comps", "supply_chain_risk", "sec_filing_events"}
BASKET_INDICATORS = {"taiwan_monthly", "institutional_flows"}
MARKET_WIDE_INDICATOR = "hyperscaler_capex"
RANGE_SOURCES = {"company_financials", "valuation_history", "supply_chain_risk"}
TABLE_ONLY_SOURCES = {"macro_series"}
# Metric keys each source accepted when this script was written. The server is
# the authority, so an unknown key is a warning here, not an error.
SOURCE_METRICS = {
    "company_financials": {
        "total_revenue", "cost_of_revenue", "gross_profit", "operating_income",
        "income_before_tax", "net_income", "eps_diluted", "net_profit_margin",
        "cash_from_operations", "total_assets", "current_assets",
        "current_liabilities", "shares_outstanding",
    },
    "valuation_history": {"pe", "ps", "p/s"},
    "consensus": {
        "forward_pe", "trailing_pe", "ev_to_ebitda", "ev_to_revenue",
        "eps_rev_30d_pct", "eps_rev_90d_pct", "target_mean_price",
        "rev_growth_next_y", "eps_growth_next_y", "short_pct_float",
        "analyst_count",
    },
    "basket_comps": {
        "ttm_pe", "ann_q_pe", "ev_to_ebitda", "ev_to_ebit", "ev_to_sales",
        "fcf_yield_pct", "gross_margin_pct", "operating_margin_pct",
        "revenue_yoy_pct", "roic_pct", "net_debt_to_ebitda", "drawdown_1y_pct",
    },
    "macro_series": {
        "dgs3mo", "dgs2", "dgs10", "t10y2y", "sofr", "fedfunds", "unrate",
        "cpiaucsl", "dtwexbgs", "dcoilwtico", "gacdfsa066msfrbphi",
    },
}
PORTFOLIO_SOURCES = {
    "portfolio_holdings", "portfolio_risk", "portfolio_factors",
    "portfolio_simulation", "portfolio_scenarios", "portfolio_forecasts",
    "portfolio_performance", "portfolio_attribution",
    "portfolio_supply_chain_lookthrough",
}
RANGES = {"1Y", "3Y", "5Y", "ALL"}
PERIODICITIES = {"annual", "quarterly", "monthly"}
THEMES = {"editorial", "terminal", "brief", "light", "dark"}
WIDTHS = {"narrow", "standard", "wide"}

FIGURE = re.compile(
    r"(?<![\w.])(?:[$€£¥]\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?\s?(?:%|x\b|bps\b|bn\b|billion\b|million\b|mn\b|trillion\b))",
    re.IGNORECASE,
)
CITATION = re.compile(
    r"\[\[[fc]\d+\]\]|\]\(https?://|\[\^\w+\]|\bSources?(?:[*_]{1,2})?\s*:", re.IGNORECASE,
)
SOURCE_LINE = re.compile(r"^\s*(?:[*_]{1,2})?sources?(?:[*_]{1,2})?\s*:", re.IGNORECASE)
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$", re.MULTILINE)
SOURCES_TITLE = re.compile(r"\b(sources?|references?|citations?|bibliography)\b", re.IGNORECASE)
RELATIVE_DATE = re.compile(
    r"\b(recently|currently|today|yesterday|last (?:week|month|quarter|year)|this (?:week|month|quarter|year)|next (?:week|month|quarter|year))\b",
    re.IGNORECASE,
)
LIMITS_TITLE = re.compile(r"method|limit|disclaimer|caveat", re.IGNORECASE)
CHANGE_TITLE = re.compile(r"change (?:the|our|my) view|invalidat|what would change|risks?", re.IGNORECASE)


class InputError(ValueError):
    """The document cannot be checked."""


def _walk(sections, parent=None):
    for section in sections:
        yield section, parent
        children = section.get("children") or []
        if isinstance(children, list):
            for child in children:
                if isinstance(child, dict):
                    yield child, section


def _markdown(section):
    spec = section.get("spec") or {}
    for key in ("markdown", "body", "text", "content"):
        value = spec.get(key)
        if isinstance(value, str):
            return value
    return ""


def _finding(findings, severity, rule, section_id, message):
    findings.append({"severity": severity, "rule": rule, "section": section_id, "message": message})


def check(document, audience="owner"):
    """Return findings for a report document.

    ``audience`` is ``owner`` for a private draft or ``readers`` when the
    report will be published, shared or delivered to anyone else.
    """
    if not isinstance(document, dict):
        raise InputError("document must be a JSON object")
    sections = document.get("sections")
    if not isinstance(sections, list):
        raise InputError("document.sections must be a list")
    if any(not isinstance(section, dict) for section in sections):
        raise InputError("every section must be a JSON object")
    if audience not in ("owner", "readers"):
        raise InputError("audience must be owner or readers")

    findings = []
    meta = document.get("meta") or {}
    layout = document.get("layout") or {}
    if not str(meta.get("title") or "").strip():
        _finding(findings, "error", "meta-title", None, "meta.title is empty")
    if layout.get("theme") and layout["theme"] not in THEMES:
        _finding(findings, "error", "layout-theme", None, f"unknown theme {layout['theme']!r}")
    if layout.get("max_width") and layout["max_width"] not in WIDTHS:
        _finding(findings, "error", "layout-width", None, f"unknown max_width {layout['max_width']!r}")
    if len(sections) > MAX_TOP_LEVEL_SECTIONS:
        _finding(findings, "error", "section-count", None,
                 f"{len(sections)} top-level sections exceed the limit of {MAX_TOP_LEVEL_SECTIONS}")

    seen = set()
    recipe_sections, portfolio_sections, static_sections = [], [], []
    for section, parent in _walk(sections):
        section_id = section.get("id")
        if not isinstance(section_id, str) or not SECTION_ID.match(section_id):
            _finding(findings, "error", "section-id", section_id, "id must match ^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
        elif section_id in seen:
            _finding(findings, "error", "section-id-duplicate", section_id, "id is used more than once")
        seen.add(section_id)

        kind = section.get("kind")
        if kind not in KINDS:
            _finding(findings, "error", "section-kind", section_id, f"unknown kind {kind!r}")
        children = section.get("children") or []
        if kind == "layout_row" and len(children) > MAX_LAYOUT_ROW_CHILDREN:
            _finding(findings, "error", "layout-row", section_id,
                     f"{len(children)} children exceed the limit of {MAX_LAYOUT_ROW_CHILDREN}")
        if kind != "layout_row" and children:
            _finding(findings, "warning", "children", section_id, "only layout_row sections render children")

        recipe = section.get("query_recipe") or ""
        source = section.get("data_source")
        if recipe and source:
            _finding(findings, "warning", "two-sources", section_id,
                     "section has both query_recipe and data_source; keep one")
        if recipe:
            size = len(recipe.encode("utf-8"))
            if size > MAX_RECIPE_BYTES:
                _finding(findings, "error", "recipe-size", section_id,
                         f"query_recipe is {size} bytes; the limit is {MAX_RECIPE_BYTES}")
            if re.search(r"\b(await|async|fetch|require|import)\b", recipe):
                _finding(findings, "warning", "recipe-syntax", section_id,
                         "recipes run synchronously in a read-only sandbox; await, fetch, require and import are unavailable")
            recipe_sections.append(section_id)
        elif isinstance(source, dict):
            source_type = source.get("type")
            if source_type in PORTFOLIO_SOURCES:
                portfolio_sections.append(section_id)
                if audience == "readers":
                    _finding(findings, "warning", "portfolio-private", section_id,
                             "portfolio sections are withheld from published and shared-link readers")
            elif source_type in MARKET_SOURCES:
                recipe_sections.append(section_id)
            elif source_type in STATIC_SOURCES:
                static_sections.append(section_id)
            else:
                _finding(findings, "error", "data-source-type", section_id, f"unknown data_source type {source_type!r}")
            tickers = source.get("tickers") or []
            metrics = source.get("metrics") or []
            if len(tickers) > MAX_TICKERS:
                _finding(findings, "error", "data-source-tickers", section_id, f"more than {MAX_TICKERS} tickers")
            indicator = str(source.get("indicator") or "").strip().lower()
            market_wide = source_type == "leading_indicators" and indicator in ("", MARKET_WIDE_INDICATOR)
            reads_basket = source_type in BASKET_SOURCES or (
                source_type == "leading_indicators" and indicator in BASKET_INDICATORS)
            if tickers and source_type in MARKET_SOURCES and source_type not in TICKER_SOURCES:
                if market_wide:
                    _finding(findings, "warning", "tickers-ignored", section_id,
                             f"leading_indicators with indicator {MARKET_WIDE_INDICATOR} ignores tickers; "
                             "it is one market-wide series")
                elif reads_basket:
                    _finding(findings, "warning", "tickers-ignored", section_id,
                             f"{source_type} ignores tickers; it covers every company in basket_id "
                             "or in the report's source basket")
                else:
                    _finding(findings, "warning", "tickers-ignored", section_id, f"{source_type} ignores tickers")
            if source.get("basket_id") and source_type in MARKET_SOURCES and not reads_basket:
                detail = (f"leading_indicators with indicator {MARKET_WIDE_INDICATOR} ignores basket_id; "
                          "it is one market-wide series, the same for every basket"
                          if market_wide else f"{source_type} ignores basket_id")
                _finding(findings, "warning", "basket-ignored", section_id, detail)
            if source.get("range") and source_type in MARKET_SOURCES and source_type not in RANGE_SOURCES:
                detail = ("macro_series ignores range; each row is the latest observation of a series and its change"
                          if source_type == "macro_series" else f"{source_type} ignores range")
                _finding(findings, "warning", "range-ignored", section_id, detail)
            if source_type in TABLE_ONLY_SOURCES and kind != "table":
                _finding(findings, "error", "data-source-kind", section_id,
                         f"{source_type} renders only as a table, not {kind}")
            if source_type == "valuation_history" and len(tickers) > 1:
                _finding(findings, "warning", "tickers-ignored", section_id,
                         f"valuation_history charts one company; only the first ticker ({tickers[0]}) is used")
            if len(metrics) > MAX_METRICS:
                _finding(findings, "error", "data-source-metrics", section_id, f"more than {MAX_METRICS} metrics")
            known = SOURCE_METRICS.get(source_type)
            if known:
                unknown = [m for m in metrics if not isinstance(m, str) or m.strip().lower() not in known]
                if unknown:
                    _finding(findings, "warning", "data-source-metric-unknown", section_id,
                             f"{source_type} did not accept {', '.join(map(str, unknown))} when this check was written; "
                             f"known metrics: {', '.join(sorted(known))}")
            if source.get("range") and source["range"] not in RANGES:
                _finding(findings, "error", "data-source-range", section_id, f"range must be one of {sorted(RANGES)}")
            if source.get("periodicity") and source["periodicity"] not in PERIODICITIES:
                _finding(findings, "error", "data-source-periodicity", section_id,
                         f"periodicity must be one of {sorted(PERIODICITIES)}")
        elif source is not None:
            _finding(findings, "error", "data-source", section_id, "data_source must be an object")
        else:
            static_sections.append(section_id)

        if kind in ("prose", "callout") and not recipe:
            blocks = re.split(r"\n\s*\n", _markdown(section))
            lists_sources = bool(SOURCES_TITLE.search(str(section.get("title") or "")))
            for number, block in enumerate(blocks, start=1):
                following = blocks[number] if number < len(blocks) else ""
                sourced = bool(CITATION.search(block)) or (
                    bool(TABLE_SEPARATOR.search(block)) and bool(SOURCE_LINE.match(following)))
                if FIGURE.search(block) and not sourced and not lists_sources:
                    _finding(findings, "warning", "unsourced-figure", section_id,
                             f"paragraph {number} states a figure with no citation handle, link or source line")
                match = RELATIVE_DATE.search(block)
                if match:
                    _finding(findings, "info", "relative-date", section_id,
                             f"paragraph {number} uses {match.group(0)!r}; give a date")

    if len(recipe_sections) > MAX_RECIPE_SECTIONS:
        over = recipe_sections[MAX_RECIPE_SECTIONS:]
        _finding(findings, "error", "refresh-recipes", None,
                 f"{len(recipe_sections)} recipe-backed sections; a refresh runs {MAX_RECIPE_SECTIONS}, so these will fail: {', '.join(map(str, over))}")
    if len(portfolio_sections) > MAX_PORTFOLIO_SECTIONS:
        _finding(findings, "error", "refresh-portfolio", None,
                 f"{len(portfolio_sections)} portfolio sections; a refresh runs {MAX_PORTFOLIO_SECTIONS}")

    titles = [str(section.get("title") or "") for section in sections]
    if titles and not LIMITS_TITLE.search(titles[-1]):
        _finding(findings, "warning", "closing-section", None,
                 "the last section should state method, limits and the disclaimer once")
    if not any(CHANGE_TITLE.search(title) for title in titles):
        _finding(findings, "warning", "change-view", None,
                 "no section says what would change the view")

    counts = {level: sum(1 for item in findings if item["severity"] == level) for level in ("error", "warning", "info")}
    return {
        "sections": {
            "top_level": len(sections),
            "total": len(seen),
            "recipe_backed": recipe_sections,
            "portfolio": portfolio_sections,
            "static": static_sections,
        },
        "refresh_budget": {
            "recipe_backed_used": len(recipe_sections),
            "recipe_backed_limit": MAX_RECIPE_SECTIONS,
            "portfolio_used": len(portfolio_sections),
            "portfolio_limit": MAX_PORTFOLIO_SECTIONS,
        },
        "counts": counts,
        "findings": findings,
    }


def main(argv):
    args = [arg for arg in argv[1:] if not arg.startswith("--")]
    audience = "readers" if "--readers" in argv[1:] else "owner"
    try:
        raw = open(args[0], encoding="utf-8").read() if args else sys.stdin.read()
        payload = json.loads(raw)
        document = payload.get("document", payload) if isinstance(payload, dict) else payload
        result = check(document, audience)
    except (OSError, json.JSONDecodeError, InputError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result["counts"]["error"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
