#!/usr/bin/env python3
"""Rank the companies in a set of themes and shortlist trade-idea candidates.

Reads JSON from a file path or stdin, writes JSON to stdout. Offline.

Method
------
Every score is a percentile rank inside the supplied universe, so a score
describes a company against these peers and nothing else.

    percentile(x) = (below + 0.5 * (equal - 1)) / (n - 1) * 100

where ``below`` and ``equal`` count the universe values below and equal to x
(``equal`` includes x itself). The lowest value scores 0, the highest 100 and
ties share a rank. A universe of one scores 50.

    revisions score = mean of the available percentiles of
                      eps_rev_30d_pct, eps_rev_prior_60d_pct, net_analysts_pct
    growth score    = mean of the available percentiles of
                      revenue_growth_next_y_pct, eps_growth_next_y_pct
    positioning     = (w_rev * revisions + w_growth * growth) / (w_rev + w_growth)

``net_analysts_pct`` = (analysts raising - analysts cutting) / analysts * 100.
EPS growth is ignored when the current-year EPS base is zero or negative,
because growth off such a base has no meaning.

    forward P/E     = price / eps_next_y, only when eps_next_y > 0 and the
                      price and the estimate are in the same currency
    valuation score = percentile of earnings yield (1 / forward P/E), so the
                      lowest multiple scores 100

A theme's stance is a rule on its median positioning score and its breadth
(share of scored members with rising 30-day estimates less the share with
falling ones). The thresholds are inputs, echoed in the output, so the rule
is stated next to the result.

With a single theme every score is relative to that theme's own members, so
its median sits near 50 by construction and says nothing about the theme. The
stance then rests on revision breadth alone: Overweight when raises lead cuts
by the breadth gap, Underweight when cuts match or outnumber raises.

Field names
-----------
A company row may use this script's names or the names Macroplane's
``get_consensus`` tool returns, so a row from that tool needs only ``themes``
added: ``analyst_count`` (analysts), ``eps_revisions_up_30d`` and
``eps_revisions_down_30d`` (analysts_up, analysts_down),
``rev_growth_next_y_pct`` (revenue_growth_next_y_pct), ``eps_est_current_y``
and ``eps_est_next_y`` (eps_this_y, eps_next_y), ``currency`` (price_currency)
and ``financial_currency`` (eps_currency). When ``eps_rev_prior_60d_pct`` is
absent and ``eps_rev_90d_pct`` is given, the earlier 60 days are derived:

    prior 60d = ((1 + rev_90d / 100) / (1 + rev_30d / 100) - 1) * 100

The weights and thresholds are the analyst's choices. Nothing here predicts
returns: rising estimates and low multiples are descriptions of consensus.
"""

from __future__ import annotations

import json
import math
import statistics
import sys

# This script's field name -> the name Macroplane's get_consensus tool uses.
ALIASES = {
    "analysts": "analyst_count",
    "analysts_up": "eps_revisions_up_30d",
    "analysts_down": "eps_revisions_down_30d",
    "revenue_growth_next_y_pct": "rev_growth_next_y_pct",
    "eps_this_y": "eps_est_current_y",
    "eps_next_y": "eps_est_next_y",
    "price_currency": "currency",
    "eps_currency": "financial_currency",
}

DEFAULTS = {
    "min_analysts": 5,
    "weights": {"revisions": 0.6, "growth": 0.4},
    "stance": {
        "overweight_min_score": 55.0,
        "underweight_max_score": 45.0,
        "min_breadth_gap_pct": 20.0,
        "min_scored": 5,
    },
    "shortlist_size": 5,
}
REVISION_FIELDS = ("eps_rev_30d_pct", "eps_rev_prior_60d_pct", "net_analysts_pct")
GROWTH_FIELDS = ("revenue_growth_next_y_pct", "eps_growth_next_y_pct")


class InputError(ValueError):
    """The input cannot be scored."""


def _number(value, name, required=False):
    if value is None:
        if required:
            raise InputError(f"{name} is required")
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{name} must be a finite number")
    return float(value)


def percentile_ranks(values):
    """Map {key: value} to {key: percentile 0-100} with ties sharing a rank."""
    if not values:
        return {}
    n = len(values)
    if n == 1:
        return {key: 50.0 for key in values}
    ordered = sorted(values.values())
    ranks = {}
    for key, value in values.items():
        below = sum(1 for other in ordered if other < value)
        equal = sum(1 for other in ordered if other == value)
        ranks[key] = (below + 0.5 * (equal - 1)) / (n - 1) * 100
    return ranks


def _settings(data):
    weights = dict(DEFAULTS["weights"], **(data.get("weights") or {}))
    stance = dict(DEFAULTS["stance"], **(data.get("stance") or {}))
    w_rev = _number(weights.get("revisions"), "weights.revisions", True)
    w_growth = _number(weights.get("growth"), "weights.growth", True)
    if w_rev < 0 or w_growth < 0 or w_rev + w_growth == 0:
        raise InputError("weights must be non-negative and not both zero")
    for key in stance:
        stance[key] = _number(stance[key], f"stance.{key}", True)
    if stance["underweight_max_score"] > stance["overweight_min_score"]:
        raise InputError("stance.underweight_max_score must not exceed stance.overweight_min_score")
    min_analysts = _number(data.get("min_analysts", DEFAULTS["min_analysts"]), "min_analysts", True)
    size = int(_number(data.get("shortlist_size", DEFAULTS["shortlist_size"]), "shortlist_size", True))
    if size < 1:
        raise InputError("shortlist_size must be at least 1")
    return {"revisions": w_rev, "growth": w_growth}, stance, min_analysts, size


def _prepare(raw, index, min_analysts):
    if not isinstance(raw, dict):
        raise InputError(f"companies[{index}] must be an object")
    ticker = raw.get("ticker")
    if not isinstance(ticker, str) or not ticker.strip():
        raise InputError(f"companies[{index}].ticker is required")
    themes = raw.get("themes")
    if not isinstance(themes, list) or not themes or any(not isinstance(t, str) or not t for t in themes):
        raise InputError(f"{ticker}: themes must be a non-empty list of names")
    company = {"ticker": ticker.strip(), "name": raw.get("name"), "themes": themes, "flags": []}

    def value(field):
        # The script's own name wins; the get_consensus name is the fallback.
        found = raw.get(field)
        return raw.get(ALIASES[field]) if found is None and field in ALIASES else found

    for field in ("analysts", "analysts_up", "analysts_down", "eps_rev_30d_pct", "eps_rev_prior_60d_pct",
                  "revenue_growth_next_y_pct", "eps_growth_next_y_pct", "eps_this_y", "eps_next_y", "price"):
        company[field] = _number(value(field), f"{ticker}.{field}")
    rev_90d = _number(raw.get("eps_rev_90d_pct"), f"{ticker}.eps_rev_90d_pct")
    rev_30d = company["eps_rev_30d_pct"]
    if company["eps_rev_prior_60d_pct"] is None and rev_90d is not None and rev_30d is not None and rev_30d > -100:
        company["eps_rev_prior_60d_pct"] = ((1 + rev_90d / 100) / (1 + rev_30d / 100) - 1) * 100
    for field in ("analysts", "analysts_up", "analysts_down"):
        if company[field] is not None and company[field] < 0:
            raise InputError(f"{ticker}.{field} must not be negative")
    if company["price"] is not None and company["price"] <= 0:
        raise InputError(f"{ticker}.price must be positive")

    company["excluded"] = None
    if company["analysts"] is None or company["analysts"] < min_analysts:
        company["excluded"] = f"fewer than {min_analysts:g} analysts"
    elif company["eps_rev_30d_pct"] is None:
        company["excluded"] = "no 30-day estimate revision"

    up, down, analysts = company["analysts_up"], company["analysts_down"], company["analysts"]
    company["net_analysts_pct"] = None
    if up is not None and down is not None and analysts:
        if up + down > analysts:
            raise InputError(f"{ticker}: analysts_up plus analysts_down exceeds analysts")
        company["net_analysts_pct"] = (up - down) / analysts * 100

    if company["eps_growth_next_y_pct"] is not None and company["eps_this_y"] is not None and company["eps_this_y"] <= 0:
        company["eps_growth_next_y_pct"] = None
        company["flags"].append("EPS growth ignored: current-year EPS is not positive")

    company["forward_pe"] = None
    price_currency, eps_currency = value("price_currency"), value("eps_currency")
    if company["price"] is not None and company["eps_next_y"] is not None:
        if company["eps_next_y"] <= 0:
            company["flags"].append("no forward P/E: next-year EPS is not positive")
        elif price_currency and eps_currency and price_currency != eps_currency:
            company["flags"].append(f"no forward P/E: price in {price_currency}, estimate in {eps_currency}")
        elif not price_currency or not eps_currency:
            company["flags"].append("no forward P/E: currency of price or estimate not stated")
        else:
            company["forward_pe"] = company["price"] / company["eps_next_y"]
    return company


def _mean_rank(company, fields, ranks):
    found = [ranks[field][company["ticker"]] for field in fields if company["ticker"] in ranks[field]]
    return sum(found) / len(found) if found else None


def _stance(scored, rule, breadth_only=False):
    if len(scored) < rule["min_scored"]:
        return "Not rated", f"fewer than {rule['min_scored']:g} scored members"
    median = statistics.median(c["positioning"] for c in scored)
    raised = sum(1 for c in scored if c["eps_rev_30d_pct"] > 0) / len(scored) * 100
    cut = sum(1 for c in scored if c["eps_rev_30d_pct"] < 0) / len(scored) * 100
    gap = raised - cut
    if breadth_only:
        # One theme is the whole universe: its median score is relative to itself.
        if gap >= rule["min_breadth_gap_pct"]:
            return "Overweight", "breadth clears the overweight threshold; the median score is not used with one theme"
        if cut >= raised and cut > 0:
            return "Underweight", "cuts match or outnumber raises"
        return "Neutral", "breadth does not clear the overweight threshold; the median score is not used with one theme"
    if median >= rule["overweight_min_score"] and gap >= rule["min_breadth_gap_pct"]:
        return "Overweight", "median score and breadth both clear the overweight thresholds"
    if median <= rule["underweight_max_score"]:
        return "Underweight", "median score is at or below the underweight threshold"
    if cut >= raised and cut > 0:
        return "Underweight", "cuts match or outnumber raises"
    return "Neutral", "neither rule is met"


def screen(data):
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    weights, rule, min_analysts, size = _settings(data)
    raw_companies = data.get("companies")
    if not isinstance(raw_companies, list) or not raw_companies:
        raise InputError("companies must be a non-empty list")
    companies = [_prepare(raw, index, min_analysts) for index, raw in enumerate(raw_companies)]
    tickers = [c["ticker"] for c in companies]
    if len(set(tickers)) != len(tickers):
        raise InputError("each ticker must appear once; list every theme it belongs to in themes")
    drivers = data.get("drivers") or {}
    if not isinstance(drivers, dict):
        raise InputError("drivers must map theme name to driver name")

    eligible = [c for c in companies if not c["excluded"]]
    ranks = {
        field: percentile_ranks({c["ticker"]: c[field] for c in eligible if c[field] is not None})
        for field in REVISION_FIELDS + GROWTH_FIELDS
    }
    # Rank on the rounded multiple so equal multiples tie instead of splitting on float noise.
    yields = {c["ticker"]: -round(c["forward_pe"], 6) for c in eligible if c["forward_pe"]}
    valuation = percentile_ranks(yields)
    for company in eligible:
        revisions = _mean_rank(company, REVISION_FIELDS, ranks)
        growth = _mean_rank(company, GROWTH_FIELDS, ranks)
        if growth is None:
            company["flags"].append("positioning uses revisions only: no usable growth estimate")
            positioning = revisions
        else:
            positioning = (weights["revisions"] * revisions + weights["growth"] * growth) / sum(weights.values())
        company.update(revisions_score=revisions, growth_score=growth, positioning=positioning,
                       valuation_score=valuation.get(company["ticker"]))
        if len(company["themes"]) > 1:
            company["flags"].append(f"in {len(company['themes'])} themes: count it once")

    theme_names = sorted({theme for c in companies for theme in c["themes"]})
    single_theme = len(theme_names) == 1
    themes, stance_of = [], {}
    for name in theme_names:
        members = [c for c in companies if name in c["themes"]]
        scored = [c for c in members if not c["excluded"]]
        stance, reason = _stance(scored, rule, single_theme)
        stance_of[name] = stance
        themes.append({
            "theme": name,
            "driver": drivers.get(name),
            "members": len(members),
            "scored": len(scored),
            "median_positioning": round(statistics.median(c["positioning"] for c in scored), 1) if scored else None,
            "raised_pct": round(sum(1 for c in scored if c["eps_rev_30d_pct"] > 0) / len(scored) * 100, 1) if scored else None,
            "cut_pct": round(sum(1 for c in scored if c["eps_rev_30d_pct"] < 0) / len(scored) * 100, 1) if scored else None,
            "stance": stance,
            "reason": reason,
        })
    themes.sort(key=lambda t: (t["median_positioning"] is None, -(t["median_positioning"] or 0), t["theme"]))

    def row(company):
        return {
            "ticker": company["ticker"],
            "name": company["name"],
            "themes": company["themes"],
            "positioning": round(company["positioning"], 1),
            "revisions_score": round(company["revisions_score"], 1),
            "growth_score": None if company["growth_score"] is None else round(company["growth_score"], 1),
            "valuation_score": None if company["valuation_score"] is None else round(company["valuation_score"], 1),
            "forward_pe": None if company["forward_pe"] is None else round(company["forward_pe"], 1),
            "eps_rev_30d_pct": company["eps_rev_30d_pct"],
            "flags": company["flags"],
        }

    leaders = sorted(
        (c for c in eligible if c["eps_rev_30d_pct"] >= 0 and any(stance_of[t] == "Overweight" for t in c["themes"])),
        key=lambda c: (-c["positioning"], c["ticker"]),
    )[:size]
    laggards = sorted(
        (c for c in eligible if c["eps_rev_30d_pct"] < 0 and any(stance_of[t] == "Underweight" for t in c["themes"])
         and not any(stance_of[t] == "Overweight" for t in c["themes"])),
        key=lambda c: (c["positioning"], c["ticker"]),
    )[:size]

    warnings = []
    if single_theme:
        warnings.append("one theme covers the whole universe: scores rank its members against each other, so the "
                        "stance rests on revision breadth alone. Add a comparison theme to rate it on score as well")
    if not leaders:
        warnings.append("no long candidates: no theme is Overweight under the stated rule")
    if len(eligible) < 20:
        warnings.append(f"only {len(eligible)} companies scored: percentile ranks are coarse in a small universe")
    if leaders and drivers:
        counts = {}
        for company in leaders:
            for driver in {drivers.get(t) for t in company["themes"] if drivers.get(t)}:
                counts[driver] = counts.get(driver, 0) + 1
        for driver, count in sorted(counts.items()):
            if count >= 2 and count / len(leaders) > 0.5:
                warnings.append(f"{count} of {len(leaders)} long candidates depend on {driver}: treat them as one bet")
    not_valued = sum(1 for c in eligible if c["forward_pe"] is None)
    if not_valued:
        noun = "company has" if not_valued == 1 else "companies have"
        warnings.append(f"{not_valued} scored {noun} no forward P/E and no valuation score")

    return {
        "rule": {"min_analysts": min_analysts, "weights": weights, "stance": rule},
        "universe": {"companies": len(companies), "scored": len(eligible), "themes": len(theme_names)},
        "themes": themes,
        "ranked": [row(c) for c in sorted(eligible, key=lambda c: (-c["positioning"], c["ticker"]))],
        "long_candidates": [row(c) for c in leaders],
        "weak_candidates": [row(c) for c in laggards],
        "excluded": [{"ticker": c["ticker"], "reason": c["excluded"]} for c in companies if c["excluded"]],
        "warnings": warnings,
    }


def main(argv):
    try:
        raw = open(argv[1], encoding="utf-8").read() if len(argv) > 1 else sys.stdin.read()
        result = screen(json.loads(raw))
    except (OSError, json.JSONDecodeError, InputError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
