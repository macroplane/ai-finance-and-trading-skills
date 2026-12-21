#!/usr/bin/env python3
"""Measure customer concentration and size a customer shock for a supplier.

Input JSON (any consistent currency unit):

    {
      "revenue": 400,
      "operating_income": 60,                  optional
      "decremental_margin_pct": 45,            optional, share of lost revenue that falls through to operating income
      "customers": [
        {"name": "Harbor Cloud", "share_pct": 35, "basis": "disclosed"},
        {"name": "Elm Mobile", "share_pct": 8, "basis": "estimated"}
      ],
      "shock": {"customer": "Harbor Cloud", "change_pct": -30}   optional
    }

`share_pct` is the customer's share of the supplier's revenue for one fiscal
period. `basis` is "disclosed" (stated in an issuer filing) or "estimated".

Calculations:

    concentration index = sum of squared named shares (Herfindahl-Hirschman
        index on a 0 to 10,000 scale; Hirschman 1945, Herfindahl 1950). The
        unnamed remainder is treated as fragmented, so this is a lower bound.
    revenue change      = revenue * share * change
    operating income change = revenue change * decremental margin
    break-even change   = -operating income / (revenue * share * decremental margin),
        the customer change that takes operating income to zero.

The shock is first-order: it assumes no offset from other customers, no price
change and a constant decremental margin. It is a sensitivity, not a forecast.
"""

import json
import math
import sys


class InputError(ValueError):
    pass


def _number(source, field, label, required=True):
    value = source.get(field)
    if value is None:
        if required:
            raise InputError(f"{label}: {field} is required")
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{label}: {field} must be a finite number")
    return float(value)


def analyse(data):
    if not isinstance(data, dict):
        raise InputError("expected a JSON object")
    revenue = _number(data, "revenue", "input")
    if revenue <= 0:
        raise InputError("input: revenue must be positive")
    operating_income = _number(data, "operating_income", "input", required=False)
    margin = _number(data, "decremental_margin_pct", "input", required=False)
    if margin is not None and not 0 < margin <= 100:
        raise InputError("input: decremental_margin_pct must be above 0 and at most 100")
    customers = data.get("customers")
    if not isinstance(customers, list) or not customers:
        raise InputError("input: customers must be a non-empty list")

    shares, seen = [], set()
    for index, customer in enumerate(customers):
        if not isinstance(customer, dict) or not customer.get("name"):
            raise InputError(f"customer {index + 1}: name is required")
        name = str(customer["name"])
        if name in seen:
            raise InputError(f"{name}: listed twice, keep one figure per customer and period")
        seen.add(name)
        share = _number(customer, "share_pct", name)
        if not 0 < share <= 100:
            raise InputError(f"{name}: share_pct must be above 0 and at most 100")
        basis = customer.get("basis")
        if basis not in ("disclosed", "estimated"):
            raise InputError(f"{name}: basis must be disclosed or estimated")
        shares.append({"name": name, "share_pct": share, "basis": basis})
    named = sum(c["share_pct"] for c in shares)
    if named > 100 + 1e-9:
        raise InputError(f"customer shares sum to {named:g}%, above 100%: check for double counting or mixed periods")

    ordered = sorted(shares, key=lambda c: c["share_pct"], reverse=True)
    disclosed = sum(c["share_pct"] for c in shares if c["basis"] == "disclosed")
    index_value = sum(c["share_pct"] ** 2 for c in shares)
    result = {
        "concentration": {
            "named_share_pct": round(named, 2),
            "disclosed_share_pct": round(disclosed, 2),
            "estimated_share_pct": round(named - disclosed, 2),
            "unnamed_share_pct": round(100 - named, 2),
            "largest_customer": ordered[0]["name"],
            "largest_share_pct": round(ordered[0]["share_pct"], 2),
            "top_3_share_pct": round(sum(c["share_pct"] for c in ordered[:3]), 2),
            "hhi_lower_bound": round(index_value, 0),
            "equivalent_equal_customers": round(10000 / index_value, 2),
        },
        "shock": None,
        "warnings": [],
    }
    if named - disclosed > 0:
        result["warnings"].append("estimated shares are assumptions: label every figure that depends on them")

    shock = data.get("shock")
    if shock is not None:
        if not isinstance(shock, dict):
            raise InputError("shock: must be an object")
        target = next((c for c in shares if c["name"] == shock.get("customer")), None)
        if target is None:
            raise InputError("shock: customer must match a listed customer name")
        change = _number(shock, "change_pct", "shock")
        if change < -100:
            raise InputError("shock: change_pct cannot be below -100")
        customer_revenue = revenue * target["share_pct"] / 100
        revenue_change = customer_revenue * change / 100
        out = {
            "customer": target["name"],
            "basis": target["basis"],
            "change_pct": change,
            "customer_revenue": round(customer_revenue, 2),
            "revenue_change": round(revenue_change, 2),
            "revenue_change_pct": round(revenue_change / revenue * 100, 2),
        }
        if margin is not None:
            income_change = revenue_change * margin / 100
            out["operating_income_change"] = round(income_change, 2)
            if operating_income is not None:
                new_income = operating_income + income_change
                new_revenue = revenue + revenue_change
                out["operating_income_after"] = round(new_income, 2)
                out["operating_margin_before_pct"] = round(operating_income / revenue * 100, 2)
                out["operating_margin_after_pct"] = round(new_income / new_revenue * 100, 2) if new_revenue > 0 else None
                if operating_income > 0:
                    out["operating_income_change_pct"] = round(income_change / operating_income * 100, 2)
                    breakeven = -operating_income / (customer_revenue * margin / 100) * 100
                    out["break_even_change_pct"] = round(breakeven, 2) if breakeven >= -100 else None
                    if breakeven < -100:
                        result["warnings"].append("losing this customer entirely would not take operating income to zero at this decremental margin")
        else:
            result["warnings"].append("no decremental margin supplied: only the revenue effect is shown")
        if target["basis"] == "estimated":
            result["warnings"].append("the shocked customer's share is estimated, so the result is a sensitivity to an assumption")
        result["shock"] = out
    return result


def main(argv):
    try:
        raw = open(argv[1], encoding="utf-8").read() if len(argv) > 1 else sys.stdin.read()
        print(json.dumps(analyse(json.loads(raw)), indent=2))
    except (InputError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
