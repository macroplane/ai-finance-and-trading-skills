"""Size a long or short position from a fixed fractional loss budget.

Formulas
--------
Fixed-fractional risk sizing (Vince, 1990, Portfolio Management Formulas; Van Tharp,
1999, Trade Your Way to Financial Freedom): risk_budget = account_equity * risk_pct / 100;
shares = floor(risk_budget / ((|entry - stop| + fee_per_share + slippage_per_share) * fx_rate)
/ lot_size) * lot_size, all prices in instrument currency, account amounts in account
currency. This is an arithmetic definition, not a fitted model.

Reward-to-risk and break-even win rate: R = |target - entry| / |entry - stop| and
p_break_even = 1 / (1 + R), from the fair-bet condition p * R = (1 - p) (standard
expectancy arithmetic; see e.g. Van Tharp, 1999).

Kelly criterion (Kelly, 1956, "A New Interpretation of Information Rate", Bell System
Technical Journal 35(4), 917-926): f* = p - (1 - p) / b, where p is the win probability
and b is the net payoff ratio (win b per unit staked, lose 1). Half-Kelly is f* / 2
(Thorp, 2006, "The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market",
Handbook of Asset and Liability Management).

All arithmetic uses Decimal; rounding happens only at output. Standard library only.
"""
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_HALF_UP, localcontext

REQUIRED = {"account_equity", "risk_pct", "direction", "entry", "stop"}
OPTIONAL = {
    "target",
    "lot_size",
    "tick_size",
    "fee_per_share",
    "slippage_per_share",
    "fx_rate",
    "max_position_pct",
    "max_heat_pct",
    "existing_positions",
    "win_probability",
    "payoff_ratio",
}
FIELDS = REQUIRED | OPTIONAL
LIMIT = Decimal("1e15")
RESULT_LIMIT = Decimal("1e18")
HUNDRED = Decimal("100")


def _number(value, name, *, allow_zero=False, maximum=LIMIT):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{name} must be a number")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{name} must be a finite number") from None
    if not number.is_finite():
        raise ValueError(f"{name} must be a finite number")
    if allow_zero:
        if number < 0:
            raise ValueError(f"{name} must be nonnegative")
    elif number <= 0:
        raise ValueError(f"{name} must be positive")
    if number > maximum:
        raise ValueError(f"{name} exceeds the supported maximum")
    return number


def _percent(value, name):
    number = _number(value, name)
    if number > HUNDRED:
        raise ValueError(f"{name} must be between 0 and 100")
    return number


def _quantize(value, places):
    if not value.is_finite() or abs(value) > RESULT_LIMIT:
        raise ValueError("Result is not finite or exceeds the supported range")
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _out(value, places):
    rounded = _quantize(value, places)
    if rounded == rounded.to_integral_value():
        return int(rounded)
    return float(rounded)


def _fmt(value, places=2):
    return format(_quantize(value, places), "f")


def _plain(value):
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def kelly_fraction(win_probability, payoff_ratio):
    """Return full Kelly f* = p - (1 - p) / b (Kelly, 1956)."""
    p = _number(win_probability, "win_probability")
    b = _number(payoff_ratio, "payoff_ratio")
    if p >= 1:
        raise ValueError("win_probability must be strictly between 0 and 1")
    return p - (Decimal(1) - p) / b


def size_position(inputs):
    if not isinstance(inputs, dict):
        raise ValueError("Input must be a JSON object")
    unknown = sorted(set(inputs) - FIELDS)
    missing = sorted(REQUIRED - set(inputs))
    if unknown:
        raise ValueError("Unknown fields: " + ", ".join(unknown))
    if missing:
        raise ValueError("Missing fields: " + ", ".join(missing))

    with localcontext() as ctx:
        ctx.prec = 60

        def has(key):
            return key in inputs and inputs[key] is not None

        equity = _number(inputs["account_equity"], "account_equity")
        risk_pct = _percent(inputs["risk_pct"], "risk_pct")
        raw_direction = inputs["direction"]
        if not isinstance(raw_direction, str):
            raise ValueError("direction must be 'long' or 'short'")
        direction = raw_direction.strip().lower()
        if direction not in ("long", "short"):
            raise ValueError("direction must be 'long' or 'short'")

        entry = _number(inputs["entry"], "entry")
        stop = _number(inputs["stop"], "stop")
        if direction == "long" and stop >= entry:
            raise ValueError("For a long position stop must be below entry")
        if direction == "short" and stop <= entry:
            raise ValueError("For a short position stop must be above entry")
        risk_per_share = abs(entry - stop)
        if risk_per_share <= 0:
            raise ValueError("Risk per share must be positive")

        target = _number(inputs["target"], "target") if has("target") else None
        if target is not None:
            if direction == "long" and target <= entry:
                raise ValueError("For a long position target must be above entry")
            if direction == "short" and target >= entry:
                raise ValueError("For a short position target must be below entry")

        lot_size = _number(inputs["lot_size"], "lot_size") if has("lot_size") else Decimal(1)
        tick_size = _number(inputs["tick_size"], "tick_size") if has("tick_size") else None
        if tick_size is not None:
            for label, price in (("entry", entry), ("stop", stop), ("target", target)):
                if price is None:
                    continue
                ratio = price / tick_size
                if abs(ratio - ratio.to_integral_value(rounding=ROUND_HALF_UP)) > Decimal("1e-9"):
                    raise ValueError(f"{label} is not a multiple of tick_size {_plain(tick_size)}")

        fee = (_number(inputs["fee_per_share"], "fee_per_share", allow_zero=True)
               if has("fee_per_share") else Decimal(0))
        slippage = (_number(inputs["slippage_per_share"], "slippage_per_share", allow_zero=True)
                    if has("slippage_per_share") else Decimal(0))
        fx_rate = _number(inputs["fx_rate"], "fx_rate") if has("fx_rate") else Decimal(1)
        max_position_pct = (_percent(inputs["max_position_pct"], "max_position_pct")
                            if has("max_position_pct") else None)
        max_heat_pct = (_percent(inputs["max_heat_pct"], "max_heat_pct")
                        if has("max_heat_pct") else None)

        existing_positions = inputs.get("existing_positions", [])
        if existing_positions is None:
            existing_positions = []
        if not isinstance(existing_positions, list):
            raise ValueError("existing_positions must be a list")
        existing_risk = Decimal(0)
        for index, position in enumerate(existing_positions):
            if not isinstance(position, dict) or set(position) != {"symbol", "risk_amount"}:
                raise ValueError(
                    f"existing_positions[{index}] must have exactly symbol and risk_amount")
            symbol = position["symbol"]
            if not isinstance(symbol, str) or not symbol.strip():
                raise ValueError(f"existing_positions[{index}].symbol must be a non-empty string")
            existing_risk += _number(position["risk_amount"],
                                     f"existing_positions[{index}].risk_amount",
                                     allow_zero=True)

        win_probability = payoff_ratio = None
        if has("win_probability") != has("payoff_ratio"):
            raise ValueError("Provide both win_probability and payoff_ratio, or neither")
        if has("win_probability"):
            win_probability = _number(inputs["win_probability"], "win_probability")
            if win_probability >= 1:
                raise ValueError("win_probability must be strictly between 0 and 1")
            payoff_ratio = _number(inputs["payoff_ratio"], "payoff_ratio")

        risk_budget = equity * risk_pct / HUNDRED
        costs = fee + slippage
        total_risk_per_share = risk_per_share + costs
        risk_per_share_account = total_risk_per_share * fx_rate
        if risk_per_share_account <= 0:
            raise ValueError("Risk per share in account currency must be positive")

        risk_units = (risk_budget / risk_per_share_account / lot_size).to_integral_value(
            rounding=ROUND_FLOOR)
        risk_based_shares = risk_units * lot_size
        shares = risk_based_shares
        notional_cap_applied = False
        if max_position_pct is not None:
            cap_budget = equity * max_position_pct / HUNDRED
            share_notional_account = entry * fx_rate
            cap_units = (cap_budget / share_notional_account / lot_size).to_integral_value(
                rounding=ROUND_FLOOR)
            cap_shares = cap_units * lot_size
            if cap_shares < shares:
                shares = cap_shares
                notional_cap_applied = True
        if shares > LIMIT:
            raise ValueError("Computed share count exceeds the supported range")

        notional_local = shares * entry
        notional_account = shares * entry * fx_rate
        position_pct = HUNDRED * notional_account / equity
        planned_loss = shares * risk_per_share * fx_rate
        actual_risk = shares * total_risk_per_share * fx_rate
        actual_risk_pct = HUNDRED * actual_risk / equity

        reward_to_risk = None
        breakeven = None
        if target is not None:
            reward_per_share = abs(target - entry)
            reward_to_risk = reward_per_share / risk_per_share
            breakeven = Decimal(1) / (Decimal(1) + reward_to_risk)

        heat = existing_risk + actual_risk
        heat_pct = HUNDRED * heat / equity
        heat_limit = None
        heat_breached = False
        heat_exceeded = Decimal(0)
        if max_heat_pct is not None:
            heat_limit = equity * max_heat_pct / HUNDRED
            heat_breached = heat > heat_limit
            if heat_breached:
                heat_exceeded = heat - heat_limit

        warnings = []
        if shares == 0:
            warnings.append("Risk budget is too small for one lot after costs; shares rounded down to zero.")
        if costs >= risk_per_share:
            warnings.append("Round-trip costs and slippage are at least the distance to the stop; verify the stop is not too tight.")
        if notional_cap_applied:
            warnings.append(
                f"Notional concentration cap reduced shares from "
                f"{_plain(_quantize(risk_based_shares, 6))} to "
                f"{_plain(_quantize(shares, 6))} (max_position_pct of equity).")
        if heat_breached:
            warnings.append(
                f"Portfolio heat {_fmt(heat)} ({_fmt(heat_pct)}% of equity) exceeds the "
                f"{_plain(max_heat_pct)}% limit ({_fmt(heat_limit)}) by {_fmt(heat_exceeded)}.")

        kelly_result = None
        if win_probability is not None:
            full_kelly = win_probability - (Decimal(1) - win_probability) / payoff_ratio
            half_kelly = full_kelly / 2
            kelly_warning = None
            if full_kelly <= 0:
                kelly_warning = (
                    f"Estimated edge is zero or negative: full Kelly fraction "
                    f"{_fmt(full_kelly * HUNDRED)}% gives no positive position.")
            elif full_kelly > risk_pct / HUNDRED:
                kelly_warning = (
                    f"Full Kelly fraction {_fmt(full_kelly * HUNDRED)}% exceeds the stated risk "
                    f"budget of {_plain(risk_pct)}% per trade (half-Kelly is "
                    f"{_fmt(half_kelly * HUNDRED)}%). Cap the position at the stated budget, never full Kelly.")
            if kelly_warning:
                warnings.append(kelly_warning)
            kelly_result = {
                "win_probability": _out(win_probability, 4),
                "payoff_ratio": _out(payoff_ratio, 4),
                "full_kelly_fraction": _out(full_kelly, 6),
                "full_kelly_pct": _out(full_kelly * HUNDRED, 2),
                "half_kelly_fraction": _out(half_kelly, 6),
                "half_kelly_pct": _out(half_kelly * HUNDRED, 2),
                "warning": kelly_warning,
            }

        return {
            "direction": direction,
            "account_equity": _out(equity, 2),
            "risk_pct": _out(risk_pct, 4),
            "risk_budget": _out(risk_budget, 2),
            # Echoed at full precision: a small-unit currency rate has few leading digits at 6 places.
            "fx_rate": _out(fx_rate, 12),
            "entry": _out(entry, 4),
            "stop": _out(stop, 4),
            "target": _out(target, 4) if target is not None else None,
            "risk_per_share": _out(risk_per_share, 4),
            "fee_per_share": _out(fee, 4),
            "slippage_per_share": _out(slippage, 4),
            "risk_per_share_with_costs": _out(total_risk_per_share, 4),
            "lot_size": _out(lot_size, 6),
            "risk_based_shares": _out(risk_based_shares, 6),
            "shares": _out(shares, 6),
            "notional_cap_applied": notional_cap_applied,
            "notional_local": _out(notional_local, 2),
            "notional_account": _out(notional_account, 2),
            "position_pct_of_equity": _out(position_pct, 2),
            "planned_loss_at_stop": _out(planned_loss, 2),
            "actual_amount_at_risk": _out(actual_risk, 2),
            "actual_risk_pct_of_equity": _out(actual_risk_pct, 2),
            "reward_to_risk": _out(reward_to_risk, 4) if reward_to_risk is not None else None,
            "breakeven_win_rate": _out(breakeven, 6) if breakeven is not None else None,
            "breakeven_win_rate_pct": _out(breakeven * HUNDRED, 2) if breakeven is not None else None,
            "portfolio": {
                "existing_risk": _out(existing_risk, 2),
                "new_position_risk": _out(actual_risk, 2),
                "portfolio_heat": _out(heat, 2),
                "portfolio_heat_pct_of_equity": _out(heat_pct, 2),
                "max_heat_pct": _out(max_heat_pct, 4) if max_heat_pct is not None else None,
                "heat_limit": _out(heat_limit, 2) if heat_limit is not None else None,
                "heat_limit_breached": heat_breached,
                "heat_exceeded_by": _out(heat_exceeded, 2),
            },
            "kelly": kelly_result,
            "warnings": warnings,
        }


def main():
    try:
        if len(sys.argv) > 2:
            raise ValueError("Usage: position_size.py [input.json]")
        if len(sys.argv) == 2:
            with open(sys.argv[1], encoding="utf-8") as handle:
                payload = json.load(handle, parse_float=Decimal)
        else:
            payload = json.load(sys.stdin, parse_float=Decimal)
        result = size_position(payload)
        print(json.dumps(result, indent=2))
    except (ValueError, InvalidOperation, OSError, json.JSONDecodeError) as exc:
        sys.exit(f"Invalid input: {exc}")


if __name__ == "__main__":
    main()
