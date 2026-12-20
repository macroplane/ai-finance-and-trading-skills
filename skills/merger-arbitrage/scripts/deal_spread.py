"""Evaluate the spread on an announced public takeover and stress the break case.

Reads one JSON object from a file path argument or stdin and writes JSON to stdout.
Python 3.9+ standard library only; no network I/O; rounding happens only at output.

Formulas and sources
--------------------
Deal value per target share D:
  cash:  D = cash_per_share
  stock: D = r * acquirer_price
  mixed: D = cash_per_share + r * acquirer_price
where r is the effective exchange ratio. With no collar r = exchange_ratio.

Collars (standard merger-consideration mechanics; see merger agreement exchange-ratio
provisions as described in Rosenbaum & Pearl, 2013, Investment Banking, 2nd ed., Wiley,
and Kirchner, 2016, Merger Arbitrage, Wiley):
  fixed_ratio: inside [floor, cap], r = exchange_ratio (fixed ratio);
    below floor, r = exchange_ratio * floor / acquirer_price (stock value fixed at
    exchange_ratio * floor); above cap, r = exchange_ratio * cap / acquirer_price
    (stock value fixed at exchange_ratio * cap).
  fixed_value: inside [floor, cap], r = fixed_value / acquirer_price (fixed stock
    value per target share); below floor, r = fixed_value / floor; above cap,
    r = fixed_value / cap (fixed ratio outside the band).
Merger agreements usually apply the collar to an average acquirer price over a
measurement period; this script applies it to the supplied acquirer_price.

Spread and holding-period costs over d calendar days:
  gross_spread = D - target_price
  gross_spread_pct = gross_spread / target_price * 100
  acquirer_dividend_owed = acquirer_dividend_per_share * r
  borrow_cost(d) = acquirer_price * r * borrow_annual_pct / 100 * d / 365
  net_spread(d) = gross_spread + target_dividend_per_share
                  - acquirer_dividend_owed - borrow_cost(d)
  net_spread_pct(d) = net_spread(d) / target_price * 100
Annualised return (actual/365 market convention; Kirchner, 2016):
  simple(d) = net_spread_pct(d) * 365 / d
  compounded(d) = ((1 + net_spread_pct(d) / 100) ** (365 / d) - 1) * 100

Market-implied completion probability, two states (complete vs break), ignoring time
value and costs (Kirchner, 2016; standard merger-arbitrage convention):
  p_implied = (target_price - downside_price) / (D - downside_price)
Discounted version using risk-free rate R (decimal r_f = R/100) over the base close:
  PV(D) = D / (1 + r_f) ** (expected_close_days / 365)
  p_discounted = (target_price - downside_price) / (PV(D) - downside_price)

Loss if the deal breaks:
  loss_if_break = target_price - downside_price
  loss_if_break_pct = loss_if_break / target_price * 100
Break-even completion probability for the trade (fair-bet root of
p * net_spread - (1 - p) * loss_if_break = 0; break-even win-rate identity as in
Van Tharp, 1999, Trade Your Way to Financial Freedom):
  p_break_even = (target_price - downside_price)
                 / (net_spread(expected_close_days) + target_price - downside_price)
Expected return for a user-supplied completion probability p (and optional raised-bid
outcome at upside_price with probability p_up; break probability is 1 - p - p_up):
  E = p * net_spread_base + p_up * (upside_price - target_price)
      + (1 - p - p_up) * (downside_price - target_price)
  expected_return_pct = E / target_price * 100
where the non-completion outcomes are price changes only and ignore interim dividends,
borrow and financing costs.

All arithmetic uses Decimal; rounding only at output. Non-finite, wrong-sign, missing
and zero-denominator inputs are rejected with a one-line error; undefined ratios are
returned as null with a warning.
"""

import json
import math
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from pathlib import Path

REQUIRED = {
    "deal_type",
    "target_price",
    "expected_close_days",
    "later_close_days",
    "downside_price",
}
OPTIONAL = {
    "cash_per_share",
    "exchange_ratio",
    "acquirer_price",
    "collar",
    "target_dividend_per_share",
    "acquirer_dividend_per_share",
    "borrow_annual_pct",
    "risk_free_rate_pct",
    "completion_probability",
    "upside_price",
    "upside_probability",
}
FIELDS = REQUIRED | OPTIONAL
DEAL_TYPES = {"cash", "stock", "mixed"}
COLLAR_TYPES = {"fixed_ratio", "fixed_value"}
COLLAR_FIELDS = {"type", "floor", "cap", "fixed_value"}
MAX_ABS = Decimal("1e15")
HUNDRED = Decimal("100")
DAYS_PER_YEAR = Decimal("365")


def _to_decimal(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{name} must be a finite number")
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not dec.is_finite():
        raise ValueError(f"{name} must be finite (not NaN or Inf)")
    if abs(dec) > MAX_ABS:
        raise ValueError(f"{name} exceeds supported magnitude (1e15)")
    return dec


def _positive(value, name):
    dec = _to_decimal(value, name)
    if dec <= 0:
        raise ValueError(f"{name} must be positive")
    return dec


def _nonnegative(value, name):
    dec = _to_decimal(value, name)
    if dec < 0:
        raise ValueError(f"{name} must be nonnegative")
    return dec


def _probability(value, name):
    dec = _to_decimal(value, name)
    if dec < 0 or dec > 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return dec


def _out(value, places=4):
    if value is None:
        return None
    if not value.is_finite():
        raise ValueError("Result is not finite")
    quantum = Decimal(1).scaleb(-places)
    return float(value.quantize(quantum, rounding=ROUND_HALF_UP))


def _safe_pow(base, exponent):
    """Return base**exponent as Decimal, or None if undefined/overflow."""
    if base < 0:
        return None
    try:
        result = math.pow(float(base), float(exponent))
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(result):
        return None
    return Decimal(str(result))


def _parse_collar(raw):
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError("collar must be a JSON object")
    unknown = sorted(set(raw) - COLLAR_FIELDS)
    if unknown:
        raise ValueError(f"Unknown collar field(s): {', '.join(unknown)}")
    for req in ("type", "floor", "cap"):
        if req not in raw or raw[req] is None:
            raise ValueError(f"Missing required collar field: {req}")
    collar_type = raw["type"]
    if not isinstance(collar_type, str) or collar_type not in COLLAR_TYPES:
        raise ValueError("collar.type must be one of: fixed_ratio, fixed_value")
    floor = _positive(raw["floor"], "collar.floor")
    cap = _positive(raw["cap"], "collar.cap")
    if cap <= floor:
        raise ValueError("collar.cap must be greater than collar.floor")
    parsed = {"type": collar_type, "floor": floor, "cap": cap}
    if collar_type == "fixed_value":
        if "fixed_value" not in raw or raw["fixed_value"] is None:
            raise ValueError("collar.fixed_value is required for a fixed_value collar")
        parsed["fixed_value"] = _positive(raw["fixed_value"], "collar.fixed_value")
    elif "fixed_value" in raw and raw["fixed_value"] is not None:
        raise ValueError("collar.fixed_value is only valid for a fixed_value collar")
    return parsed


def effective_exchange_ratio(deal_type, exchange_ratio, acquirer_price, collar):
    """Return shares of acquirer received per target share under a collar."""
    if deal_type == "cash":
        return Decimal(0)
    if collar is None:
        return exchange_ratio
    price = acquirer_price
    floor = collar["floor"]
    cap = collar["cap"]
    if collar["type"] == "fixed_ratio":
        if price < floor:
            return exchange_ratio * floor / price
        if price > cap:
            return exchange_ratio * cap / price
        return exchange_ratio
    fixed_value = collar["fixed_value"]
    if price < floor:
        return fixed_value / floor
    if price > cap:
        return fixed_value / cap
    return fixed_value / price


def _annualised(net_spread_pct, days, label, warnings):
    simple = net_spread_pct * DAYS_PER_YEAR / days
    base = Decimal(1) + net_spread_pct / HUNDRED
    if base < 0:
        warnings.append(
            f"Compounded {label} return is undefined because the net return is below -100%."
        )
        compounded = None
    else:
        factor = _safe_pow(base, DAYS_PER_YEAR / days)
        if factor is None:
            warnings.append(
                f"Compounded {label} return overflowed; the horizon or return is too large."
            )
            compounded = None
        else:
            compounded = (factor - Decimal(1)) * HUNDRED
    return simple, compounded


def analyze(payload):
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    unknown = sorted(set(payload) - FIELDS)
    if unknown:
        raise ValueError(f"Unknown field(s): {', '.join(unknown)}")
    missing = sorted(REQUIRED - set(payload))
    if missing:
        raise ValueError(f"Missing required field(s): {', '.join(missing)}")

    raw_type = payload["deal_type"]
    if not isinstance(raw_type, str):
        raise ValueError("deal_type must be one of: cash, stock, mixed")
    deal_type = raw_type.strip().lower()
    if deal_type not in DEAL_TYPES:
        raise ValueError("deal_type must be one of: cash, stock, mixed")

    target_price = _positive(payload["target_price"], "target_price")
    expected_close_days = _positive(payload["expected_close_days"], "expected_close_days")
    later_close_days = _positive(payload["later_close_days"], "later_close_days")
    if later_close_days < expected_close_days:
        raise ValueError("later_close_days must be greater than or equal to expected_close_days")
    downside_price = _positive(payload["downside_price"], "downside_price")

    def optional_number(key):
        if key not in payload or payload[key] is None:
            return None
        return payload[key]

    cash_raw = optional_number("cash_per_share")
    ratio_raw = optional_number("exchange_ratio")
    acquirer_raw = optional_number("acquirer_price")
    cash_per_share = _to_decimal(cash_raw, "cash_per_share") if cash_raw is not None else None
    exchange_ratio = _to_decimal(ratio_raw, "exchange_ratio") if ratio_raw is not None else None
    acquirer_price = _to_decimal(acquirer_raw, "acquirer_price") if acquirer_raw is not None else None

    collar = _parse_collar(payload.get("collar"))

    if deal_type == "cash":
        if cash_per_share is None or cash_per_share <= 0:
            raise ValueError("cash_per_share must be positive for a cash deal")
        if exchange_ratio is not None and exchange_ratio != 0:
            raise ValueError("exchange_ratio is not used for a cash deal")
        if acquirer_price is not None and acquirer_price != 0:
            raise ValueError("acquirer_price is not used for a cash deal")
        if collar is not None:
            raise ValueError("collar is only valid for stock or mixed deals")
        effective_ratio = Decimal(0)
        hedge_ratio = None
        deal_value = cash_per_share
    else:
        if exchange_ratio is None or exchange_ratio <= 0:
            raise ValueError("exchange_ratio must be positive for a stock or mixed deal")
        if acquirer_price is None or acquirer_price <= 0:
            raise ValueError("acquirer_price must be positive for a stock or mixed deal")
        if deal_type == "stock":
            if cash_per_share is not None and cash_per_share != 0:
                raise ValueError("cash_per_share must be absent or 0 for a stock deal")
            cash_component = Decimal(0)
        else:
            if cash_per_share is None or cash_per_share <= 0:
                raise ValueError("cash_per_share must be positive for a mixed deal")
            cash_component = cash_per_share
        effective_ratio = effective_exchange_ratio(
            deal_type, exchange_ratio, acquirer_price, collar
        )
        hedge_ratio = effective_ratio
        deal_value = cash_component + effective_ratio * acquirer_price

    target_dividend = Decimal(0)
    if optional_number("target_dividend_per_share") is not None:
        target_dividend = _nonnegative(
            payload["target_dividend_per_share"], "target_dividend_per_share"
        )
    acquirer_dividend = Decimal(0)
    if optional_number("acquirer_dividend_per_share") is not None:
        acquirer_dividend = _nonnegative(
            payload["acquirer_dividend_per_share"], "acquirer_dividend_per_share"
        )
    borrow_annual_pct = Decimal(0)
    if optional_number("borrow_annual_pct") is not None:
        borrow_annual_pct = _nonnegative(payload["borrow_annual_pct"], "borrow_annual_pct")

    risk_free_rate_pct = None
    if optional_number("risk_free_rate_pct") is not None:
        risk_free_rate_pct = _to_decimal(payload["risk_free_rate_pct"], "risk_free_rate_pct")
        if risk_free_rate_pct <= -HUNDRED:
            raise ValueError("risk_free_rate_pct must be greater than -100")

    completion_probability = None
    if optional_number("completion_probability") is not None:
        completion_probability = _probability(
            payload["completion_probability"], "completion_probability"
        )
    upside_price = None
    if optional_number("upside_price") is not None:
        upside_price = _positive(payload["upside_price"], "upside_price")
    upside_probability = None
    if optional_number("upside_probability") is not None:
        upside_probability = _probability(payload["upside_probability"], "upside_probability")

    if upside_price is not None and upside_probability is None:
        raise ValueError("upside_probability is required when upside_price is supplied")
    if upside_probability is not None and upside_price is None:
        raise ValueError("upside_price is required when upside_probability is supplied")
    if (upside_price is not None) and completion_probability is None:
        raise ValueError("completion_probability is required when an upside scenario is supplied")
    if upside_probability is not None and completion_probability is not None:
        if completion_probability + upside_probability > 1:
            raise ValueError("completion_probability + upside_probability must not exceed 1")

    warnings = []
    gross_spread = deal_value - target_price
    gross_spread_pct = gross_spread / target_price * HUNDRED
    acquirer_dividend_owed = acquirer_dividend * effective_ratio
    short_notional = acquirer_price * effective_ratio if deal_type != "cash" else Decimal(0)

    def borrow_cost(days):
        return short_notional * borrow_annual_pct / HUNDRED * days / DAYS_PER_YEAR

    def spread_for_days(days):
        cost = borrow_cost(days)
        net_spread = gross_spread + target_dividend - acquirer_dividend_owed - cost
        net_pct = net_spread / target_price * HUNDRED
        return cost, net_spread, net_pct

    base_cost, base_net_spread, base_net_pct = spread_for_days(expected_close_days)
    later_cost, later_net_spread, later_net_pct = spread_for_days(later_close_days)
    base_simple, base_compounded = _annualised(
        base_net_pct, expected_close_days, "base", warnings
    )
    later_simple, later_compounded = _annualised(
        later_net_pct, later_close_days, "later", warnings
    )

    loss_if_break = target_price - downside_price
    loss_if_break_pct = loss_if_break / target_price * HUNDRED

    implied_probability = None
    implied_denom = deal_value - downside_price
    if implied_denom == 0:
        warnings.append(
            "Deal value equals downside price; market-implied completion probability is undefined."
        )
    else:
        implied_probability = (target_price - downside_price) / implied_denom
        if implied_probability < 0 or implied_probability > 1:
            warnings.append(
                f"Market-implied completion probability {float(implied_probability):.4f} is outside 0 to 1; "
                "check the target price, downside estimate and deal terms."
            )

    discounted_deal_value = None
    discounted_implied = None
    if risk_free_rate_pct is not None:
        factor = _safe_pow(
            Decimal(1) + risk_free_rate_pct / HUNDRED,
            expected_close_days / DAYS_PER_YEAR,
        )
        if factor is None or factor == 0:
            warnings.append("Discount factor is undefined; discounted implied probability is null.")
        else:
            discounted_deal_value = deal_value / factor
            discounted_denom = discounted_deal_value - downside_price
            if discounted_denom == 0:
                warnings.append(
                    "Discounted deal value equals downside price; discounted implied probability is undefined."
                )
            else:
                discounted_implied = (target_price - downside_price) / discounted_denom
                if discounted_implied < 0 or discounted_implied > 1:
                    warnings.append(
                        f"Discounted implied completion probability {float(discounted_implied):.4f} is outside 0 to 1."
                    )

    net_completion_value = deal_value + target_dividend - acquirer_dividend_owed - base_cost
    break_even_denom = net_completion_value - downside_price
    break_even_probability = None
    if break_even_denom == 0:
        warnings.append(
            "Net completion value equals downside price; break-even completion probability is undefined."
        )
    else:
        break_even_probability = (target_price - downside_price) / break_even_denom
        if break_even_probability < 0 or break_even_probability > 1:
            warnings.append(
                f"Break-even completion probability {float(break_even_probability):.4f} is outside 0 to 1."
            )

    expected_return = None
    expected_return_pct = None
    if completion_probability is not None:
        if upside_price is not None:
            break_probability = Decimal(1) - completion_probability - upside_probability
            expected_return = (
                completion_probability * base_net_spread
                + upside_probability * (upside_price - target_price)
                + break_probability * (downside_price - target_price)
            )
        else:
            expected_return = (
                completion_probability * base_net_spread
                + (Decimal(1) - completion_probability) * (downside_price - target_price)
            )
        expected_return_pct = expected_return / target_price * HUNDRED

    if target_price > deal_value:
        warnings.append(
            f"Target price {float(target_price):.4f} is above deal value {float(deal_value):.4f}; "
            "the market may expect a higher bid or the stated terms are stale."
        )
    if downside_price > target_price:
        warnings.append(
            f"Downside price {float(downside_price):.4f} is above the current target price "
            f"{float(target_price):.4f}; the break case is not a loss at this price."
        )
    if expected_close_days < 10:
        warnings.append(
            f"Base closing horizon is {float(expected_close_days):g} days, under 10 days; "
            "annualised returns are highly sensitive to small timing changes."
        )
    if later_close_days < 10:
        warnings.append(
            f"Later closing horizon is {float(later_close_days):g} days, under 10 days; "
            "annualised returns are highly sensitive to small timing changes."
        )
    if base_net_spread <= 0:
        warnings.append("Base net spread is zero or negative after dividends and borrow cost.")
    if later_net_spread <= 0:
        warnings.append("Later-case net spread is zero or negative after dividends and borrow cost.")
    if upside_price is not None and upside_price <= deal_value:
        warnings.append(
            "upside_price is not above deal value; check that the raised-bid scenario is distinct."
        )

    return {
        "deal_type": deal_type,
        "deal_value_per_share": _out(deal_value, 4),
        "effective_exchange_ratio": _out(effective_ratio, 6) if deal_type != "cash" else None,
        "hedge_ratio": _out(hedge_ratio, 6) if hedge_ratio is not None else None,
        "spread": {
            "gross_spread": _out(gross_spread, 4),
            "gross_spread_pct": _out(gross_spread_pct, 4),
            "target_dividend_per_share": _out(target_dividend, 4),
            "acquirer_dividend_owed": _out(acquirer_dividend_owed, 4),
            "borrow_cost": _out(base_cost, 4),
            "net_spread": _out(base_net_spread, 4),
            "net_spread_pct": _out(base_net_pct, 4),
            "base_close": {
                "close_days": _out(expected_close_days, 4),
                "borrow_cost": _out(base_cost, 4),
                "net_spread": _out(base_net_spread, 4),
                "net_spread_pct": _out(base_net_pct, 4),
                "annualised_simple_pct": _out(base_simple, 4),
                "annualised_compounded_pct": _out(base_compounded, 4),
            },
            "later_close": {
                "close_days": _out(later_close_days, 4),
                "borrow_cost": _out(later_cost, 4),
                "net_spread": _out(later_net_spread, 4),
                "net_spread_pct": _out(later_net_pct, 4),
                "annualised_simple_pct": _out(later_simple, 4),
                "annualised_compounded_pct": _out(later_compounded, 4),
            },
        },
        "probability": {
            "implied_completion_probability": _out(implied_probability, 6),
            "discounted_deal_value": _out(discounted_deal_value, 4),
            "discounted_implied_completion_probability": _out(discounted_implied, 6),
            "loss_if_break": _out(loss_if_break, 4),
            "loss_if_break_pct": _out(loss_if_break_pct, 4),
            "break_even_completion_probability": _out(break_even_probability, 6),
            "expected_return": _out(expected_return, 4),
            "expected_return_pct": _out(expected_return_pct, 4),
        },
        "warnings": warnings,
    }


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        sys.exit("Invalid input: pass at most one JSON file path or pipe JSON on stdin")
    try:
        if len(args) == 1:
            raw_text = Path(args[0]).read_text(encoding="utf-8")
        else:
            raw_text = sys.stdin.read()
        if not raw_text.strip():
            raise ValueError("Empty input; provide a JSON object via file argument or stdin")
        data = json.loads(raw_text, parse_float=Decimal)
        result = analyze(data)
    except (OSError, json.JSONDecodeError, ValueError, InvalidOperation) as exc:
        sys.exit(f"Invalid input: {exc}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
