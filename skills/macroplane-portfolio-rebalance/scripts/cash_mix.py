"""Compare transfers of outside cash into a broad equity fund. All amounts share a currency."""
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

FIELDS = {"broker_nav", "broker_cash", "funds", "outside_cash", "yield_balance",
          "annual_pct", "reserve", "purchases"}


def compare(inputs):
    if not isinstance(inputs, dict) or set(inputs) != FIELDS:
        raise ValueError("Expected exactly these fields: " + ", ".join(sorted(FIELDS)))

    def amount(value):
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise ValueError("Use numbers for amounts and percentages")
        number = Decimal(str(value))
        if not number.is_finite() or number < 0 or number > 10**15:
            raise ValueError("Use finite nonnegative inputs up to 10^15")
        return number

    def display(value):
        return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    if not isinstance(inputs["purchases"], list):
        raise ValueError("purchases must be a list")
    values = {key: amount(inputs[key]) for key in FIELDS - {"purchases"}}
    nav, cash, funds = (values[k] for k in ("broker_nav", "broker_cash", "funds"))
    outside, eligible = values["outside_cash"], values["yield_balance"]
    rate = values["annual_pct"] / 100
    total = nav + outside
    other = nav - cash - funds
    if total <= 0 or other < 0 or eligible > outside or rate > 1:
        raise ValueError("Check NAV, cash, fund amounts, yield balance and rate (0–100%)")

    cases = []
    for buy in sorted({Decimal(0), *map(amount, inputs["purchases"])}):
        if buy > outside:
            raise ValueError("Purchase exceeds outside cash")
        remaining = outside - buy
        earning = min(remaining, eligible)
        combined_cash = cash + remaining
        cases.append({
            "purchase": display(buy),
            "broker_nav": display(nav + buy),
            "combined_assets": display(total),
            "combined_cash": display(combined_cash),
            "reserve_shortfall": display(max(Decimal(0), values["reserve"] - combined_cash)),
            "combined_funds_pct": display(100 * (funds + buy) / total),
            "combined_cash_pct": display(100 * combined_cash / total),
            "combined_other_pct": display(100 * other / total),
            "annual_gross_interest": display(earning * rate),
            "annual_interest_forgone": display((eligible - earning) * rate),
        })
    return cases


if __name__ == "__main__":
    try:
        print(json.dumps(compare(json.load(sys.stdin, parse_float=Decimal)), indent=2))
    except (ValueError, InvalidOperation) as exc:
        sys.exit(f"Invalid scenario: {exc}")
