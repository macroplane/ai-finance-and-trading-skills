"""Validate a redacted get_net_worth_history response and compare its endpoints."""
import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise ValueError("Expected a numeric amount")
    if not Decimal(value).is_finite():
        raise ValueError("Amounts must be finite")
    return Decimal(value)


def summarize(data):
    currency, points = data["currency"], data["points"]
    if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha():
        raise ValueError("Missing reporting currency")
    if not isinstance(points, list) or not points:
        raise ValueError("No history")
    previous, gaps = None, []
    for point in points:
        day = date.fromisoformat(point["date"])
        if previous and day <= previous:
            raise ValueError("Expected distinct ascending dates")
        previous = day
        if point["net_worth"] is None:
            gaps.append(point["date"])
            continue
        assets, debts = amount(point["assets"]), amount(point["liabilities"])
        if min(assets, debts) < 0 or assets - debts != amount(point["net_worth"]):
            raise ValueError("Assets less liabilities must equal net worth")
    start, end = points[0], points[-1]
    result = dict(currency=currency, start=start["date"], end=end["date"],
                  gaps=gaps, change=None, change_pct=None)
    if len(points) > 1 and None not in (start["net_worth"], end["net_worth"]):
        before = amount(start["net_worth"])
        delta = amount(end["net_worth"]) - before
        result["change"] = float(delta)
        if before > 0:
            pct = (100 * delta / before).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            result["change_pct"] = float(pct)
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(summarize(json.load(sys.stdin, parse_float=Decimal)), allow_nan=False))
    except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
        sys.exit(f"Invalid net worth history: {exc}")
