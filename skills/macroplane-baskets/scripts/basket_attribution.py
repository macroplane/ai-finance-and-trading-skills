#!/usr/bin/env python3
"""Attribute a basket's return to its positions and measure its concentration.

Reads the JSON returned by Macroplane `get_basket_holdings` (an object with
`holdings`) or any list of positions with the same fields:

    side         "long" or "short" (default long)
    weight_pct   position weight in percent of basket capital, always positive
    <period>     return in percent over the period, default field change_6m_pct

Method (single period, start weights, no rebalancing):

    signed weight       = +weight for a long, -weight for a short
    contribution (pp)   = signed weight * return / 100
    return on covered   = sum of contributions of positions that have a return
    effective positions = (sum |w|)^2 / sum w^2   (inverse Herfindahl-Hirschman
                          index of gross weights; Hirschman 1945, Herfindahl 1950)

A position without a return is excluded and reported, never treated as zero.
Weights are not rescaled, so the result is the return earned on the covered
part of the basket. It approximates a rebalanced index and will not match one
exactly. Returns are price returns in each listing's own currency.
"""

import argparse
import json
import math
import sys


class InputError(ValueError):
    pass


def _finite(value, field, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{label}: {field} must be a finite number")
    return float(value)


def attribute(payload, period="change_6m_pct", benchmark_return_pct=None, top=3):
    rows = payload.get("holdings") if isinstance(payload, dict) else payload
    if not isinstance(rows, list) or not rows:
        raise InputError("expected a non-empty list of positions or an object with holdings")
    if benchmark_return_pct is not None:
        benchmark_return_pct = _finite(benchmark_return_pct, "benchmark return", "input")

    positions, excluded, stale = [], [], []
    long_pct = short_pct = squares = 0.0
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise InputError(f"position {index + 1}: must be an object")
        label = str(row.get("ticker") or row.get("name") or f"position {index + 1}")
        side = row.get("side", "long")
        if side not in ("long", "short"):
            raise InputError(f"{label}: side must be long or short")
        weight = _finite(row.get("weight_pct"), "weight_pct", label)
        if weight <= 0:
            raise InputError(f"{label}: weight_pct must be positive, use side for shorts")
        if side == "long":
            long_pct += weight
        else:
            short_pct += weight
        squares += weight * weight
        value = row.get(period)
        if value is None:
            excluded.append({"ticker": label, "weight_pct": weight})
            continue
        ret = _finite(value, period, label)
        if ret <= -100 and side == "long":
            raise InputError(f"{label}: a long cannot lose 100% or more")
        if ret == 0 and row.get("volatility_90d_pct") is None and "volatility_90d_pct" in row:
            stale.append(label)
        signed = weight if side == "long" else -weight
        positions.append({"ticker": label, "side": side, "weight_pct": weight, "return_pct": ret,
                          "contribution_pp": signed * ret / 100.0})

    gross = long_pct + short_pct
    covered = sum(p["weight_pct"] for p in positions)
    total = sum(p["contribution_pp"] for p in positions)
    ordered = sorted(positions, key=lambda p: p["contribution_pp"], reverse=True)
    weights = sorted((_finite(r.get("weight_pct"), "weight_pct", "position") for r in rows), reverse=True)

    def show(p):
        return {"ticker": p["ticker"], "side": p["side"], "weight_pct": round(p["weight_pct"], 2),
                "return_pct": round(p["return_pct"], 2), "contribution_pp": round(p["contribution_pp"], 2)}

    result = {
        "period_field": period,
        "exposures": {"long_pct": round(long_pct, 2), "short_pct": round(short_pct, 2),
                      "net_pct": round(long_pct - short_pct, 2), "gross_pct": round(gross, 2)},
        "concentration": {"positions": len(rows), "effective_positions": round(gross * gross / squares, 2),
                          "largest_weight_pct": round(weights[0], 2),
                          "top_5_share_of_gross_pct": round(sum(weights[:5]) / gross * 100, 2)},
        "coverage_pct": round(covered / gross * 100, 2),
        "return_on_covered_pp": round(total, 2) if positions else None,
        "positions_helping": sum(1 for p in positions if p["contribution_pp"] > 0),
        "positions_hurting": sum(1 for p in positions if p["contribution_pp"] < 0),
        "top_contributors": [show(p) for p in ordered[:top] if p["contribution_pp"] > 0],
        "top_detractors": [show(p) for p in reversed(ordered[-top:]) if p["contribution_pp"] < 0],
        "excluded_no_return": excluded,
        "possibly_stale": stale,
        "warnings": [],
    }
    if positions and benchmark_return_pct is not None:
        result["benchmark_return_pct"] = round(benchmark_return_pct, 2)
        result["excess_pp"] = round(total - benchmark_return_pct, 2)
    if excluded:
        result["warnings"].append("positions without a return are excluded, so the return covers only part of the basket")
    if stale:
        result["warnings"].append("a zero return with no volatility usually means a stale or missing price series")
    if short_pct and long_pct:
        result["warnings"].append("long and short legs: read net and gross exposure before comparing with a long-only benchmark")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", nargs="?", help="JSON file, default stdin")
    parser.add_argument("--period", default="change_6m_pct", help="return field, e.g. change_6m_pct, change_5d_pct, change_1d_pct")
    parser.add_argument("--benchmark", type=float, help="benchmark return in percent over the same period")
    parser.add_argument("--top", type=int, default=3)
    args = parser.parse_args(argv)
    try:
        raw = open(args.path, encoding="utf-8").read() if args.path else sys.stdin.read()
        print(json.dumps(attribute(json.loads(raw), args.period, args.benchmark, args.top), indent=2))
    except (InputError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
