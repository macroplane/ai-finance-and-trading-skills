"""Lint Markdown investment research reports for verifiability, structure and arithmetic.

Reads a Markdown report file (or stdin via `-`) plus an optional JSON config file, and
writes structured lint findings, severity counts, rules run and warnings as JSON to stdout.
Uses Python 3.9+ standard library only and performs no network I/O.

Standards and conventions implemented:
1. Fair, balanced and non-promissory communications — FINRA Rule 2210 (Communications with
   the Public) prohibits false, exaggerated, unwarranted, promissory or misleading claims;
   FINRA Rule 2241 governs US equity research reports and conflict disclosures.
2. Evidence, provenance and falsifiability — CFA Institute Standards of Professional
   Conduct (Standard V(B), Communication with Clients and Prospective Clients) require
   distinguishing fact from opinion, stating methodology/limitations and disclosing risks.
3. Table arithmetic reconciliation — additive columns in tables ending with a Total row
   must sum to the Total within max(rel_tolerance_pct * |total|, abs_tolerance), defaulting
   to 0.5% relative or 0.01 absolute tolerance using exact Decimal arithmetic.

Exit codes:
  0 — no error-severity findings (warnings/info may be present)
  1 — one or more error-severity findings
  2 — unreadable input, invalid arguments or invalid configuration
"""

from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import sys

ALL_RULES = [
    "as_of_date", "required_sections", "unsourced_figures", "relative_dates",
    "promissory_language", "price_target_horizon", "disclaimer_placement", "table_arithmetic",
]

DEFAULT_REQUIRED_SECTIONS = [
    {"name": "summary_or_view", "pattern": r"^(?!.*(?:change|variant).*view).*\b(summary|conclusion|view|recommendation|takeaways|bottom line)\b"},
    {"name": "evidence_or_thesis", "pattern": r"\b(evidence|thesis|analysis|variant view|drivers?|fundamentals|investment case|findings|diagnosis|attribution|due diligence|event study)\b"},
    {"name": "valuation", "pattern": r"\b(valuation|price target|target price|dcf|multiples?|scenarios?)\b"},
    {"name": "risks", "pattern": r"\b(risks?|downside|bear case)\b"},
    {"name": "what_would_change_the_view", "pattern": r"(what would change|change (?:the|our) view|invalidation|disconfirm|thesis breakers?)"},
    {"name": "sources", "pattern": r"\b(sources?|references?|citations?|bibliography)\b"},
]

DEFAULT_RELATIVE_DATE_PATTERNS = [
    r"\brecently\b", r"\bcurrently\b", r"\bpresently\b", r"\bnowadays\b",
    r"\btoday\b", r"\byesterday\b", r"\btomorrow\b",
    r"\b(?:last|past|this|next)\s+(?:week|month|quarter|year)\b",
    r"\bearlier\s+this\s+(?:week|month|quarter|year)\b",
    r"\b(?:a|one|two|three|four|several|a\s+few)\s+(?:days?|weeks?|months?|quarters?|years?)\s+ago\b",
    r"\bin\s+recent\s+(?:days|weeks|months|quarters|years)\b",
    r"\b(?:at\s+present|as\s+of\s+now|right\s+now|of\s+late|so\s+far\s+this\s+year)\b",
]

DEFAULT_PROMISSORY_PATTERNS = [
    r"(?<!government-)(?<!parent-)(?<!state-)(?<!federally\s)\bguaranteed\b(?!\s+(?:notes?|bonds?|debt|senior|credit|loan|facility|obligations?|margins?|minimums?|minimum\s+\w+|payments?|purchases?|volumes?|capacity|rent|royalt\w+|fees?|by\s+(?:the\s+)?(?:parent|subsidiar\w*|government|sovereign|state)))",
    r"\brisk[- ]free\b(?!\s+(?:rate|yield|benchmark|return\s+benchmark|treasury|proxy|curve))",
    r"\bcan(?:not|'t|\u2019t)\s+(?:lose|miss)\b", r"\bsure\s+thing\b",
    r"\bwill\s+(?:double|triple|quadruple|skyrocket|soar|outperform|beat|surge|rally)\b",
    r"\bcertain\s+to\b", r"\bno[- ]brainer\b", r"\b(?:100%|completely|totally)\s+safe\b",
    r"\b(?:zero|no)\s+downside\b", r"\bbound\s+to\s+(?:rise|rally|outperform|double|triple|beat|gain)\b",
    r"\bslam\s+dunk\b",
]

DEFAULT_NON_ADDITIVE_COLUMN_PATTERNS = [
    r"\b(margin|margins|yoy|qoq|growth|multiple|multiples|p/e|pe|ev/\w+|price|eps|yield"
    r"|ratio|ratios|avg|average|rate|roic|roe|roa|beta|cagr|irr|wacc|change"
    r"|coverage|probability|likelihood|confidence|percentile|rank|utili[sz]ation)\b",
]

# Matches "not investment advice" and the usual longer wordings ("does not constitute
# investment advice", "should not be construed as financial advice").
DEFAULT_DISCLAIMER_PATTERN = (
    r"not\s+(?:constitute\s+|(?:to\s+)?be\s+(?:construed|taken|considered|relied\s+up?on)\s+as\s+"
    r"|intended\s+(?:as|to\s+be)\s+)?(?:investment|financial)\s+advice"
)

DEFAULT_CONFIG = {
    "required_sections": DEFAULT_REQUIRED_SECTIONS, "relative_date_patterns": DEFAULT_RELATIVE_DATE_PATTERNS,
    "promissory_patterns": DEFAULT_PROMISSORY_PATTERNS, "extra_promissory_patterns": [],
    "disclaimer_pattern": DEFAULT_DISCLAIMER_PATTERN, "table_tolerance_pct": 0.5,
    "table_tolerance_abs": 0.01, "non_additive_column_patterns": DEFAULT_NON_ADDITIVE_COLUMN_PATTERNS,
    "as_of_date_max_lines": 15, "disabled_rules": [],
}

ALLOWED_CONFIG_KEYS = set(DEFAULT_CONFIG)

MONTH_RE = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
CALENDAR_DATE_RE = re.compile(
    r"\b(?:19|20)\d{2}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b"
    r"|\b" + MONTH_RE + r"\.?\s+(?:[1-9]|[12]\d|3[01]),?\s+(?:19|20)\d{2}\b"
    r"|\b(?:[1-9]|[12]\d|3[01])\s+" + MONTH_RE + r"\.?\s+(?:19|20)\d{2}\b"
    r"|\b(?:0?[1-9]|1[0-2])/(?:0?[1-9]|[12]\d|3[01])/(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
HORIZON_OR_DATE_RE = re.compile(
    CALENDAR_DATE_RE.pattern
    + r"|\b\d+\s*[-\u2013]?\s*(?:day|week|month|quarter|year|yr|mo)s?\b"
    r"|\b(?:one|two|three|four|five|six|twelve|eighteen|twenty-four)\s*[-\u2013]?\s*(?:month|quarter|year)s?\b"
    r"|\b(?:FY|CY|Q[1-4]|H[12]|YE)\s*[-']?(?:(?:19|20)\d{2}|\d{2})\b"
    r"|\b(?:19|20)\d{2}E\b"
    r"|\b(?:by|through|ending|in|as\s+of|for|to)\s+(?:year[- ]end\s+)?(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
QUANTITATIVE_RE = re.compile(
    r"(?<![\w$\u20ac\u00a3\u00a5])[-+]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:%|bps\b|bp\b|percentage\s+points?\b|pct\b)"
    r"|(?<![\w])[$\u20ac\u00a3\u00a5]\s*\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:[KMBTkmbt]|bn|mn|mm|thousand|million|billion|trillion)\b)?"
    r"|\b(?:USD|EUR|GBP|JPY|CHF|CAD|AUD|CNY|HKD)\s*\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:[KMBTkmbt]|bn|mn|mm|thousand|million|billion|trillion)\b)?"
    r"|\b\d+(?:,\d{3})*(?:\.\d+)?\s*(?:[KMBTkmbt]|bn|mn|mm|thousand|million|billion|trillion)?\s*(?:USD|EUR|GBP|JPY|CHF|CAD|AUD|CNY|HKD)\b"
    r"|(?<![\w.])\d+(?:\.\d+)?[x\u00d7](?![\w])"
    r"|(?<![\w$\u20ac\u00a3\u00a5-])\d+(?:,\d{3})*(?:\.\d+)?\s*(?:thousand|million|billion|trillion|bn|mn|mm)\b"
    r"|(?<!Item\s)(?<!Rule\s)(?<!Part\s)(?<!Note\s)(?<!Form\s)(?<!Section\s)(?<!Schedule\s)"
    r"(?<![\w$\u20ac\u00a3\u00a5-])(?:\d{2,}|\d+\.\d+)(?:,\d{3})*(?-i:[MBT])(?![\w-])",
    re.IGNORECASE,
)
CITATION_RE = re.compile(
    r"\[[^\]]+\]\([^)]+\)|\[[^\]]+\]\[[^\]]+\]|\[\^[^\]]+\]|\bsources?(?:[*_]{1,2})?\s*:",
    re.IGNORECASE,
)
PRICE_TARGET_OR_RETURN_RE = re.compile(
    r"\b(?:price\s+target|target\s+price|valuation\s+target)\b"
    r"|\bPT\s*(?:of|:|at|=)?\s*[$\u20ac\u00a3\u00a5]\d"
    r"|[$\u20ac\u00a3\u00a5]\d+(?:,\d{3})*(?:\.\d+)?\s*(?:price\s+target|target\s+price)\b"
    r"|\b(?:upside|downside)\s+(?:of\s+)?(?:~|approx\.?\s*)?\d+(?:\.\d+)?%"
    r"|\b\d+(?:\.\d+)?%\s+(?:upside|downside)\b"
    r"|\b(?:expected|projected|implied|forecast(?:ed)?|target|potential|estimated)"
    r"\s+(?:total\s+|annual(?:ized)?\s+|equity\s+)?(?:return|gain|upside|downside|IRR)\b"
    r"|\b(?:fair|intrinsic)\s+value\s+(?:of|estimate\s+of|is|:)\s*[$\u20ac\u00a3\u00a5]\d",
    re.IGNORECASE,
)
NEGATION_WINDOW_RE = re.compile(
    r"\b(?:not|no|never|neither|nor|cannot|can't|can\u2019t|isn't|aren't|won't|hardly|scarcely|far\s+from|without)"
    r"(?:\s+\w+){0,2}\s*$",
    re.IGNORECASE,
)
CLAUSE_SPLIT_RE = re.compile(r"[.;!?:,]|\b(?:but|yet|however|although|though)\b", re.IGNORECASE)
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
FOOTNOTE_DEF_RE = re.compile(r"^\[\^[^\]]+\]:")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$")
# A one-line table caption: wholly bold or italic, or opening with "Table 3", "Figure 2", "Exhibit 1".
TABLE_CAPTION_RE = re.compile(
    r"^\s*(?:(\*\*|__|\*|_)(?=\S).*(?<=\S)\1[.:]?|(?:[*_]{1,2})?(?:table|figure|exhibit|chart)\s+\d+\b.*)\s*$",
    re.IGNORECASE,
)
TABLE_SOURCE_LINE_RE = re.compile(r"^\s*(?:[*_]{1,2})?sources?(?:[*_]{1,2})?\s*:", re.IGNORECASE)

SCALE_FACTORS = {
    "k": Decimal("1e3"), "thousand": Decimal("1e3"),
    "m": Decimal("1e6"), "mn": Decimal("1e6"), "mm": Decimal("1e6"), "million": Decimal("1e6"),
    "b": Decimal("1e9"), "bn": Decimal("1e9"), "billion": Decimal("1e9"),
    "t": Decimal("1e12"), "trillion": Decimal("1e12"),
}


def _excerpt(text, max_len=140):
    clean = " ".join(text.strip().split())
    return clean if len(clean) <= max_len else clean[: max_len - 3].rstrip() + "..."


def _finding(rule_id, severity, line, excerpt, message):
    return {"rule_id": rule_id, "severity": severity, "line": line, "excerpt": excerpt, "message": message}


def _drop_code(text):
    """Remove inline code spans: used where a span is an identifier, not report wording."""
    return INLINE_CODE_RE.sub("", text)


def _unwrap_code(text):
    """Keep the contents of inline code spans: a figure or date in backticks is still stated."""
    return INLINE_CODE_RE.sub(r"\1", text)


def _strip_md(text):
    return re.sub(r"[*_`]+", "", text).strip()


def _split_table_row(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [cell.strip() for cell in s.split("|")]


def _parse_numeric_cell(cell):
    """Parse a table cell into (Decimal, unit_kind) or (None, None)."""
    text = _strip_md(cell)
    if not text:
        return None, None
    if text in {"-", "\u2014", "\u2013"}:
        return Decimal(0), "dash"
    if text.lower() in {"n/a", "na", "nm", "n.m.", "n.a.", "tbd"} or re.search(r"\d\s*[x\u00d7]$", text, re.I):
        return None, None

    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative, text = True, text[1:-1].strip()
    text = text.replace("\u2212", "-")
    text = re.sub(r"^(?:USD|EUR|GBP|JPY|CHF|CAD|AUD|CNY|HKD)\s*", "", text, flags=re.I)
    text = re.sub(r"\s*(?:USD|EUR|GBP|JPY|CHF|CAD|AUD|CNY|HKD)$", "", text, flags=re.I)
    if text.startswith(("$", "\u20ac", "\u00a3", "\u00a5")):
        text = text[1:].strip()
        if text.startswith("(") and text.endswith(")"):
            negative, text = True, text[1:-1].strip()
    if text.startswith("-"):
        negative, text = not negative, text[1:].strip()
    elif text.startswith("+"):
        text = text[1:].strip()
    if text.startswith(("$", "\u20ac", "\u00a3", "\u00a5")):
        text = text[1:].strip()

    unit, scale = "num", Decimal(1)
    if text.endswith("%"):
        unit, text = "pct", text[:-1].strip()
        m = re.match(r"^(\d+(?:,\d{3})*(?:\.\d+)?)$", text)
        if not m:
            return None, None
        num_str = m.group(1)
    else:
        m = re.match(r"^(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k|m|mn|mm|b|bn|t|thousand|million|billion|trillion)?$", text, re.I)
        if not m:
            return None, None
        num_str = m.group(1)
        if m.group(2):
            scale = SCALE_FACTORS[m.group(2).lower()]
    try:
        val = Decimal(num_str.replace(",", "")) * scale
    except InvalidOperation:
        return None, None
    return (-val if negative else val), unit


def merge_config(raw_config=None):
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULT_CONFIG.items()}
    if raw_config is None:
        return cfg
    if not isinstance(raw_config, dict):
        raise ValueError("Config must be a JSON object")
    unknown = sorted(set(raw_config) - ALLOWED_CONFIG_KEYS)
    if unknown:
        raise ValueError(f"Unknown config key(s): {', '.join(unknown)}")

    for key, val in raw_config.items():
        if key == "required_sections":
            if not isinstance(val, list):
                raise ValueError("required_sections must be a list of {name, pattern} objects")
            parsed = []
            for idx, item in enumerate(val):
                if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not isinstance(item.get("pattern"), str):
                    raise ValueError(f"required_sections[{idx}] must have string 'name' and 'pattern'")
                re.compile(item["pattern"], re.I)
                parsed.append({"name": item["name"], "pattern": item["pattern"]})
            cfg[key] = parsed
        elif key in {"relative_date_patterns", "promissory_patterns", "extra_promissory_patterns", "non_additive_column_patterns"}:
            if not isinstance(val, list) or not all(isinstance(p, str) for p in val):
                raise ValueError(f"{key} must be a list of regex strings")
            for p in val:
                re.compile(p, re.I)
            cfg[key] = list(val)
        elif key == "disclaimer_pattern":
            if not isinstance(val, str) or not val.strip():
                raise ValueError("disclaimer_pattern must be a non-empty regex string")
            re.compile(val, re.I)
            cfg[key] = val
        elif key in {"table_tolerance_pct", "table_tolerance_abs"}:
            if isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0 or not Decimal(str(val)).is_finite():
                raise ValueError(f"{key} must be a finite nonnegative number")
            cfg[key] = float(val)
        elif key == "as_of_date_max_lines":
            if isinstance(val, bool) or not isinstance(val, int) or val < 1:
                raise ValueError("as_of_date_max_lines must be a positive integer")
            cfg[key] = val
        elif key == "disabled_rules":
            if not isinstance(val, list) or not all(isinstance(r, str) for r in val):
                raise ValueError("disabled_rules must be a list of rule ids")
            bad = sorted(set(val) - set(ALL_RULES))
            if bad:
                raise ValueError(f"Unknown rule id(s) in disabled_rules: {', '.join(bad)}")
            cfg[key] = list(val)
    return cfg


def parse_markdown(text):
    """Parse Markdown into headings, tables, prose blocks and structural warnings."""
    lines = text.splitlines()
    warnings, headings, tables, blocks = [], [], [], []
    in_fence, fence_char, fence_len, fence_start = False, "", 0, 0
    i, n = 0, len(lines)

    while i < n:
        line_no, line = i + 1, lines[i]
        fm = FENCE_RE.match(line)
        if fm:
            token = fm.group(1)
            if not in_fence:
                in_fence, fence_char, fence_len, fence_start = True, token[0], len(token), line_no
            elif token[0] == fence_char and len(token) >= fence_len:
                in_fence = False
            i += 1
            continue
        if in_fence or not line.strip() or HR_RE.match(line):
            i += 1
            continue

        hm = HEADING_RE.match(line)
        if hm:
            headings.append({"line": line_no, "level": len(hm.group(1)), "title": hm.group(2).strip()})
            i += 1
            continue

        if "|" in line and i + 1 < n and TABLE_SEP_RE.match(lines[i + 1]):
            header = _split_table_row(line)
            rows, j = [], i + 2
            while j < n and lines[j].strip() and "|" in lines[j] and not FENCE_RE.match(lines[j]) and not HEADING_RE.match(lines[j]):
                rows.append({"line": j + 1, "raw": lines[j], "cells": _split_table_row(lines[j])})
                j += 1
            look = j + (1 if j < n and not lines[j].strip() else 0)
            has_source = look < n and bool(TABLE_SOURCE_LINE_RE.match(lines[look]))
            tables.append({"start_line": line_no, "end_line": j, "header": header, "rows": rows, "has_source_below": has_source})
            i = j
            continue

        if FOOTNOTE_DEF_RE.match(line):
            kind, j, block_lines = "footnote", i + 1, [(line_no, line)]
            while j < n and lines[j].strip() and (lines[j].startswith("  ") or lines[j].startswith("\t")):
                block_lines.append((j + 1, lines[j]))
                j += 1
        else:
            kind = "list_item" if LIST_ITEM_RE.match(line) else "paragraph"
            j, block_lines = i + 1, [(line_no, line)]
            while j < n:
                nxt = lines[j]
                if not nxt.strip() or FENCE_RE.match(nxt) or HEADING_RE.match(nxt) or HR_RE.match(nxt):
                    break
                if LIST_ITEM_RE.match(nxt) or FOOTNOTE_DEF_RE.match(nxt):
                    break
                if "|" in nxt and j + 1 < n and TABLE_SEP_RE.match(lines[j + 1]):
                    break
                block_lines.append((j + 1, nxt))
                j += 1

        blocks.append({"kind": kind, "start_line": line_no, "lines": block_lines, "text": "\n".join(t for _, t in block_lines)})
        i = j

    # Assign section indices (H2+ define sections when present; otherwise H1 headings do).
    has_sub = any(h["level"] >= 2 for h in headings)
    sec_headings = []
    for h in headings:
        h["is_section"] = (h["level"] >= 2) if has_sub else True
        if h["is_section"]:
            sec_headings.append(h)

    def _section_at(line_no):
        idx, title = 0, ""
        for k, sh in enumerate(sec_headings, start=1):
            if sh["line"] > line_no:
                break
            idx, title = k, sh["title"]
        return idx, title

    for item in blocks + tables:
        item["section_idx"], item["section_title"] = _section_at(item["start_line"])

    if in_fence:
        warnings.append(f"Unclosed fenced code block starting at line {fence_start}; trailing text was ignored.")
    nonempty = sum(1 for ln in lines if ln.strip())
    if nonempty < 5:
        warnings.append(f"Short document ({nonempty} non-empty lines); structural checks may be noisy.")

    return {"lines": lines, "headings": headings, "tables": tables, "blocks": blocks, "last_section_idx": len(sec_headings), "warnings": warnings}


def _find_line_for_pattern(block, regex):
    for line_no, text in block["lines"]:
        if regex.search(_unwrap_code(text)):
            return line_no, text
    return block["start_line"], block["lines"][0][1]


def _check_as_of_date(doc, cfg):
    max_lines = cfg["as_of_date_max_lines"]
    top = doc["lines"][:max_lines]
    if any(CALENDAR_DATE_RE.search(line) for line in top):
        return []
    first = next((ln for ln in top if ln.strip()), "")
    return [_finding(
        "as_of_date", "error", 1, _excerpt(first),
        f"No publication or as-of calendar date found in the first {max_lines} lines (for example, 'As of 2026-03-15' or 'March 15, 2026').",
    )]


def _check_required_sections(doc, cfg):
    titles = [h["title"] for h in doc["headings"] if h["is_section"]]
    findings = []
    for req in cfg["required_sections"]:
        rx = re.compile(req["pattern"], re.I)
        if not any(rx.search(t) for t in titles):
            findings.append(_finding("required_sections", "error", 1, f"Missing section: {req['name']}", f"Required section '{req['name']}' is missing (no heading matched /{req['pattern']}/i)."))
    return findings


def _check_unsourced_figures(doc, cfg):
    src_pats = [re.compile(r["pattern"], re.I) for r in cfg["required_sections"] if r["name"] == "sources"]
    sources_re = src_pats[0] if src_pats else re.compile(r"\b(sources?|references?|citations?|bibliography)\b", re.I)
    findings = []
    # A caption sits on the line above a table, or one blank line above it, and takes the table's Source line.
    sourced_table_starts = {t["start_line"] for t in doc["tables"] if t["has_source_below"]}

    for block in doc["blocks"]:
        if block["kind"] == "footnote" or (block["section_title"] and sources_re.search(block["section_title"])):
            continue
        last_line = block["lines"][-1][0]
        if (block["kind"] == "paragraph" and len(block["lines"]) == 1 and TABLE_CAPTION_RE.match(block["text"])
                and (last_line + 1 in sourced_table_starts or last_line + 2 in sourced_table_starts)):
            continue
        cleaned = _unwrap_code(block["text"])
        if not CITATION_RE.search(cleaned) and QUANTITATIVE_RE.search(cleaned):
            line_no, line_text = _find_line_for_pattern(block, QUANTITATIVE_RE)
            findings.append(_finding("unsourced_figures", "error", line_no, _excerpt(line_text), "Quantitative claim without a citation marker in the same block (add a Markdown link, footnote [^1], or 'Source:' citation)."))

    for table in doc["tables"]:
        if table["has_source_below"] or (table["section_title"] and sources_re.search(table["section_title"])):
            continue
        if any(QUANTITATIVE_RE.search(_unwrap_code(row["raw"])) for row in table["rows"]):
            findings.append(_finding("unsourced_figures", "error", table["start_line"], _excerpt(" | ".join(table["header"])), "Table contains quantitative figures without a 'Source:' line directly below it."))
    return findings


def _check_relative_dates(doc, cfg):
    compiled = [re.compile(p, re.I) for p in cfg["relative_date_patterns"]]
    findings = []
    for block in doc["blocks"]:
        if block["kind"] == "footnote":
            continue
        for line_no, line_text in block["lines"]:
            cleaned = _drop_code(line_text)
            for rx in compiled:
                m = rx.search(cleaned)
                if m:
                    findings.append(_finding(
                        "relative_dates", "warning", line_no, _excerpt(line_text),
                        f"Relative date '{m.group(0)}' will go stale; replace with an absolute calendar date or fiscal period (for example, 'Q4 2025' or '2026-03-15').",
                    ))
                    break
    return findings


def _is_negated(text, start, phrase):
    if phrase.lower().startswith(("can't", "can\u2019t", "cannot", "no ", "no-", "zero ")):
        return False
    clause = CLAUSE_SPLIT_RE.split(text[max(0, start - 40) : start])[-1]
    return bool(NEGATION_WINDOW_RE.search(clause))


def _check_promissory_language(doc, cfg):
    compiled = [re.compile(p, re.I) for p in list(cfg["promissory_patterns"]) + list(cfg["extra_promissory_patterns"])]
    findings = []
    for block in doc["blocks"]:
        if block["kind"] == "footnote":
            continue
        for line_no, line_text in block["lines"]:
            cleaned = _drop_code(line_text)
            for rx in compiled:
                for m in rx.finditer(cleaned):
                    if _is_negated(cleaned, m.start(), m.group(0)):
                        continue
                    findings.append(_finding(
                        "promissory_language", "error", line_no, _excerpt(line_text),
                        f"Promissory or absolute phrase '{m.group(0)}' violates fair and balanced presentation; state conditional assumptions and downside scenarios instead.",
                    ))
                    break
    return findings


def _check_price_target_horizon(doc, cfg):
    findings = []
    for block in doc["blocks"]:
        if block["kind"] == "footnote":
            continue
        cleaned = _unwrap_code(block["text"])
        if PRICE_TARGET_OR_RETURN_RE.search(cleaned) and not HORIZON_OR_DATE_RE.search(cleaned):
            line_no, line_text = _find_line_for_pattern(block, PRICE_TARGET_OR_RETURN_RE)
            findings.append(_finding(
                "price_target_horizon", "error", line_no, _excerpt(line_text),
                "Price target or return claim without a time horizon or target date in the same block (for example, '12-month' or 'by 2027-03-15').",
            ))
    return findings


def _check_disclaimer_placement(doc, cfg):
    rx = re.compile(cfg["disclaimer_pattern"], re.I)
    matches = [b for b in doc["blocks"] if b["kind"] != "footnote" and rx.search(b["text"])]
    if not matches:
        return [_finding("disclaimer_placement", "error", 1, "", "No disclaimer matching configured pattern found; include a single disclaimer once in the final section.")]
    if len(matches) > 1:
        lines_str = ", ".join(str(b["start_line"]) for b in matches)
        target = next((b for b in matches if b["section_idx"] != doc["last_section_idx"]), matches[1])
        return [_finding("disclaimer_placement", "error", target["start_line"], _excerpt(target["lines"][0][1]), f"Found {len(matches)} disclaimer blocks (lines {lines_str}); include the disclaimer exactly once in the final section.")]
    single = matches[0]
    in_last = (single["section_idx"] == doc["last_section_idx"]) if doc["last_section_idx"] > 0 else (single is [b for b in doc["blocks"] if b["kind"] != "footnote"][-1])
    return [] if in_last else [_finding("disclaimer_placement", "warning", single["start_line"], _excerpt(single["lines"][0][1]), "Single disclaimer is not in the last section; move it to the end of the document.")]


def _check_table_arithmetic(doc, cfg, warnings):
    rel_pct, abs_tol = Decimal(str(cfg["table_tolerance_pct"])), Decimal(str(cfg["table_tolerance_abs"]))
    non_add = [re.compile(p, re.I) for p in cfg["non_additive_column_patterns"]]
    findings = []

    for table in doc["tables"]:
        rows = table["rows"]
        if len(rows) < 2 or not rows[-1]["cells"] or not re.match(r"^total\b", _strip_md(rows[-1]["cells"][0]), re.I):
            continue
        last_row = rows[-1]
        comp_rows = [r for r in rows[:-1] if r["cells"] and not re.match(r"^sub-?total\b", _strip_md(r["cells"][0]), re.I)]
        if not comp_rows:
            continue

        for col in range(1, max(len(table["header"]), len(last_row["cells"]))):
            header_name = _strip_md(table["header"][col]) if col < len(table["header"]) else f"column {col + 1}"
            if col >= len(last_row["cells"]) or any(rx.search(header_name) for rx in non_add):
                continue
            total_val, total_unit = _parse_numeric_cell(last_row["cells"][col])
            if total_val is None or total_unit == "dash":
                continue

            vals, valid, has_num = [], True, False
            for row in comp_rows:
                val, unit = _parse_numeric_cell(row["cells"][col]) if col < len(row["cells"]) else (None, None)
                if val is None or (unit != "dash" and unit != total_unit):
                    valid = False
                    break
                has_num = has_num or (unit != "dash")
                vals.append(val)
            if not valid or not has_num:
                continue

            computed = sum(vals, Decimal(0))
            diff = abs(computed - total_val)
            if total_val == 0:
                warnings.append(f"Table total at line {last_row['line']} column '{header_name}' is 0; applied absolute tolerance ({abs_tol}).")
            tol = max(abs(total_val) * rel_pct / Decimal("100"), abs_tol)
            if diff > tol:
                sfx = "%" if total_unit == "pct" else ""
                findings.append(_finding(
                    "table_arithmetic", "error", last_row["line"], _excerpt(last_row["raw"]),
                    f"Column '{header_name}' sums to {computed:f}{sfx} but Total row reports {total_val:f}{sfx} (difference {diff:f}{sfx} exceeds tolerance {tol:f}{sfx}).",
                ))
    return findings


RULE_CHECKERS = {
    "as_of_date": _check_as_of_date, "required_sections": _check_required_sections,
    "unsourced_figures": _check_unsourced_figures, "relative_dates": _check_relative_dates,
    "promissory_language": _check_promissory_language, "price_target_horizon": _check_price_target_horizon,
    "disclaimer_placement": _check_disclaimer_placement,
}


def lint_report(text, config=None):
    """Run all enabled research-report lint rules on Markdown text."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Report input is empty")
    cfg = merge_config(config)
    disabled = set(cfg["disabled_rules"])
    rules_run = [rule for rule in ALL_RULES if rule not in disabled]
    doc = parse_markdown(text)
    warnings, findings = list(doc["warnings"]), []

    for rule in rules_run:
        if rule == "table_arithmetic":
            findings.extend(_check_table_arithmetic(doc, cfg, warnings))
        else:
            findings.extend(RULE_CHECKERS[rule](doc, cfg))

    findings.sort(key=lambda f: (f["line"], ALL_RULES.index(f["rule_id"])))
    counts = {"error": 0, "warning": 0, "info": 0}
    for f in findings:
        counts[f["severity"]] += 1
    return {"findings": findings, "counts": counts, "rules_run": rules_run, "warnings": warnings}


def _parse_cli_args(argv):
    report_path, config_path, i = None, None, 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--config" or arg.startswith("--config="):
            val = argv[i + 1] if (arg == "--config" and i + 1 < len(argv)) else arg.split("=", 1)[1] if "=" in arg else ""
            if not val or config_path is not None:
                raise ValueError("--config requires a single file path argument")
            config_path, i = val, i + (2 if arg == "--config" else 1)
        elif arg.startswith("-") and arg != "-":
            raise ValueError(f"Unknown option: {arg}")
        else:
            if report_path is not None:
                raise ValueError("Pass exactly one report Markdown path (or '-' for stdin)")
            report_path, i = arg, i + 1
    if report_path is None:
        raise ValueError("Usage: python3 scripts/report_lint.py report.md [--config config.json]")
    return report_path, config_path


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    try:
        report_path, config_path = _parse_cli_args(args)
        text = sys.stdin.read() if report_path == "-" else Path(report_path).read_text(encoding="utf-8")
        raw_config = json.loads(Path(config_path).read_text(encoding="utf-8")) if config_path is not None else None
        result = lint_report(text, raw_config)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, re.error) as exc:
        sys.stderr.write(f"Invalid input: {exc}\n")
        sys.exit(2)
    print(json.dumps(result, indent=2))
    sys.exit(1 if result["counts"]["error"] > 0 else 0)


if __name__ == "__main__":
    main()
