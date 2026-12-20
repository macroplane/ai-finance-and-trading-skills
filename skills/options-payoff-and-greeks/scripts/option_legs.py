"""Expiry payoff and Black-Scholes-Merton greeks for listed equity-option positions.

Input is JSON on a file path argument or stdin; output is JSON on stdout.

Expiry P&L per leg, with S = underlying price at expiry, K = strike, P = premium
per share, Q = quantity (contracts for options, shares for stock), M = contract
multiplier (default 100 for options, 1 for stock) and sign +1 long / -1 short:

    long call  (S > K):  ((S - K) - P) * Q * M
    long put   (S < K):  ((K - S) - P) * Q * M
    short legs are the negative, i.e. sign * (intrinsic value - P) * Q * M
    long stock:          (S - P) * Q, short stock the negative

Expiry P&L is continuous and piecewise linear in S with kinks at the option
strikes and the lower boundary S = 0. Break-even prices are found exactly by
linear interpolation between adjacent kinks (and on the ray beyond the highest
strike). Net premium is the signed initial cash outflow: positive = net debit,
negative = net credit, including stock entry cost for stock legs.

Option pricing uses the Black-Scholes-Merton model for European exercise with a
continuous dividend yield, from Black and Scholes (1973), "The Pricing of Options
and Corporate Liabilities", Journal of Political Economy 81(3), and Merton (1973),
"Theory of Rational Option Pricing", Bell Journal of Economics and Management
Science 4(1); formulas follow Hull, Options, Futures, and Other Derivatives
(10th ed., ch. 15). With S spot, K strike, T years to expiry, r continuously
compounded risk-free rate, q continuous dividend yield, sigma volatility:

    d1 = (ln(S/K) + (r - q + sigma^2 / 2) * T) / (sigma * sqrt(T))
    d2 = d1 - sigma * sqrt(T)

    call = S * exp(-qT) * N(d1) - K * exp(-rT) * N(d2)
    put  = K * exp(-rT) * N(-d2) - S * exp(-qT) * N(-d1)

N(x) is the standard normal CDF computed with math.erf. Per-share greeks:

    delta_call = exp(-qT) * N(d1)
    delta_put  = exp(-qT) * (N(d1) - 1)
    gamma      = exp(-qT) * n(d1) / (S * sigma * sqrt(T))
    vega       = S * exp(-qT) * n(d1) * sqrt(T)             (per 1.00 vol)
    theta_call = -S * exp(-qT) * n(d1) * sigma / (2 sqrt(T))
                 - r * K * exp(-rT) * N(d2) + q * S * exp(-qT) * N(d1)
    theta_put  = -S * exp(-qT) * n(d1) * sigma / (2 sqrt(T))
                 + r * K * exp(-rT) * N(-d2) - q * S * exp(-qT) * N(-d1)
    rho_call   = K * T * exp(-rT) * N(d2)
    rho_put    = -K * T * exp(-rT) * N(-d2)                 (per 1.00 rate)

where n(x) is the standard normal density. Position greeks multiply per-share
values by signed quantity * multiplier, with vega divided by 100 (per 1
volatility point), theta divided by 365 (per calendar day) and rho divided by
100 (per 1 percentage-point rate move). Stock legs have delta = signed shares
and zero gamma, vega, theta and rho. Rates, dividend yields and volatilities are
decimals (0.04 for 4%, 0.30 for 30%). This model values European exercise only;
it does not model early exercise, assignment, dividends as discrete events or
transaction costs. Values are rounded only when formatted for output.
"""

import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP

SQRT_2PI = math.sqrt(2.0 * math.pi)
TOP_FIELDS = {
    "legs", "underlying_prices", "spot", "time_to_expiry",
    "risk_free_rate", "dividend_yield",
}
BSM_FIELDS = ("spot", "time_to_expiry", "risk_free_rate", "dividend_yield")
BASE_LEG_FIELDS = {"type", "side", "quantity", "premium"}
OPTION_LEG_FIELDS = BASE_LEG_FIELDS | {"strike", "multiplier", "implied_volatility"}
TOL = 1e-9


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")
    return number


def _round(value, places):
    quantum = Decimal(1).scaleb(-places)
    rounded = Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
    if rounded == 0:
        return 0.0
    return float(rounded)


def normal_cdf(x):
    """Standard normal cumulative distribution function."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def normal_pdf(x):
    """Standard normal probability density function."""
    return math.exp(-0.5 * x * x) / SQRT_2PI


def bsm_price(option_type, spot, strike, time_to_expiry, risk_free_rate,
              dividend_yield, volatility):
    """Black-Scholes-Merton European option price per share."""
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be call or put")
    if spot <= 0 or strike <= 0:
        raise ValueError("spot and strike must be positive")
    if time_to_expiry <= 0 or volatility <= 0:
        raise ValueError("time_to_expiry and volatility must be positive")
    root_t = math.sqrt(time_to_expiry)
    vol_root_t = volatility * root_t
    d1 = (math.log(spot / strike)
          + (risk_free_rate - dividend_yield + 0.5 * volatility * volatility)
          * time_to_expiry) / vol_root_t
    d2 = d1 - vol_root_t
    discount_q = math.exp(-dividend_yield * time_to_expiry)
    discount_r = math.exp(-risk_free_rate * time_to_expiry)
    if option_type == "call":
        return spot * discount_q * normal_cdf(d1) - strike * discount_r * normal_cdf(d2)
    return strike * discount_r * normal_cdf(-d2) - spot * discount_q * normal_cdf(-d1)


def bsm_greeks(option_type, spot, strike, time_to_expiry, risk_free_rate,
               dividend_yield, volatility):
    """Black-Scholes-Merton price and raw per-share greeks for one option.

    vega is per 1.00 change in volatility and rho per 1.00 change in the rate;
    theta is per year. Use vega/100, rho/100 and theta/365 for position units.
    """
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be call or put")
    if spot <= 0 or strike <= 0:
        raise ValueError("spot and strike must be positive")
    if time_to_expiry <= 0 or volatility <= 0:
        raise ValueError("time_to_expiry and volatility must be positive")
    root_t = math.sqrt(time_to_expiry)
    vol_root_t = volatility * root_t
    d1 = (math.log(spot / strike)
          + (risk_free_rate - dividend_yield + 0.5 * volatility * volatility)
          * time_to_expiry) / vol_root_t
    d2 = d1 - vol_root_t
    discount_q = math.exp(-dividend_yield * time_to_expiry)
    discount_r = math.exp(-risk_free_rate * time_to_expiry)
    nd1 = normal_cdf(d1)
    nd2 = normal_cdf(d2)
    pdf_d1 = normal_pdf(d1)
    if option_type == "call":
        price = spot * discount_q * nd1 - strike * discount_r * nd2
        delta = discount_q * nd1
        theta = (-spot * discount_q * pdf_d1 * volatility / (2.0 * root_t)
                 - risk_free_rate * strike * discount_r * nd2
                 + dividend_yield * spot * discount_q * nd1)
        rho = strike * time_to_expiry * discount_r * nd2
    else:
        price = strike * discount_r * normal_cdf(-d2) - spot * discount_q * normal_cdf(-d1)
        delta = discount_q * (nd1 - 1.0)
        theta = (-spot * discount_q * pdf_d1 * volatility / (2.0 * root_t)
                 + risk_free_rate * strike * discount_r * normal_cdf(-d2)
                 - dividend_yield * spot * discount_q * normal_cdf(-d1))
        rho = -strike * time_to_expiry * discount_r * normal_cdf(-d2)
    gamma = discount_q * pdf_d1 / (spot * vol_root_t)
    vega = spot * discount_q * pdf_d1 * root_t
    return {
        "price": price,
        "delta": delta,
        "gamma": gamma,
        "vega": vega,
        "theta": theta,
        "rho": rho,
    }


def _parse_leg(raw, index):
    if not isinstance(raw, dict):
        raise ValueError(f"Leg {index} must be an object")
    leg_type = raw.get("type")
    if leg_type not in ("call", "put", "stock"):
        raise ValueError(f"Leg {index} type must be call, put or stock")
    allowed = BASE_LEG_FIELDS if leg_type == "stock" else OPTION_LEG_FIELDS
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"Leg {index} has unknown field(s): {', '.join(sorted(unknown))}")
    for field in ("type", "side", "quantity", "premium"):
        if field not in raw:
            raise ValueError(f"Leg {index} missing field: {field}")
    side = raw["side"]
    if side not in ("long", "short"):
        raise ValueError(f"Leg {index} side must be long or short")
    quantity = _number(raw["quantity"], f"leg {index} quantity")
    if quantity <= 0:
        raise ValueError(f"Leg {index} quantity must be positive")
    premium = _number(raw["premium"], f"leg {index} premium")
    if premium < 0:
        raise ValueError(f"Leg {index} premium must be nonnegative")
    leg = {
        "index": index,
        "type": leg_type,
        "side": side,
        "sign": 1.0 if side == "long" else -1.0,
        "quantity": quantity,
        "premium": premium,
        "multiplier": 1.0,
    }
    if leg_type != "stock":
        if "strike" not in raw:
            raise ValueError(f"Leg {index} missing field: strike")
        strike = _number(raw["strike"], f"leg {index} strike")
        if strike <= 0:
            raise ValueError(f"Leg {index} strike must be positive")
        if "multiplier" in raw:
            multiplier = _number(raw["multiplier"], f"leg {index} multiplier")
            if multiplier <= 0:
                raise ValueError(f"Leg {index} multiplier must be positive")
        else:
            multiplier = 100.0
        leg["strike"] = strike
        leg["multiplier"] = multiplier
        if "implied_volatility" in raw:
            volatility = _number(raw["implied_volatility"],
                                 f"leg {index} implied_volatility")
            if not (0.0 < volatility <= 5.0):
                raise ValueError(
                    f"Leg {index} implied_volatility must be in (0, 5] as a decimal (0.30 for 30%)")
            leg["implied_volatility"] = volatility
    return leg


def _expiry_pnl(legs, underlying):
    total = 0.0
    for leg in legs:
        sign = leg["sign"]
        quantity = leg["quantity"]
        premium = leg["premium"]
        if leg["type"] == "call":
            intrinsic = max(underlying - leg["strike"], 0.0)
            total += sign * (intrinsic - premium) * quantity * leg["multiplier"]
        elif leg["type"] == "put":
            intrinsic = max(leg["strike"] - underlying, 0.0)
            total += sign * (intrinsic - premium) * quantity * leg["multiplier"]
        else:
            total += sign * (underlying - premium) * quantity
    return total


def _right_slope(legs):
    slope = 0.0
    for leg in legs:
        if leg["type"] == "call":
            slope += leg["sign"] * leg["quantity"] * leg["multiplier"]
        elif leg["type"] == "stock":
            slope += leg["sign"] * leg["quantity"]
    return slope


def _auto_grid(legs, spot):
    strikes = [leg["strike"] for leg in legs if leg["type"] != "stock"]
    anchors = list(strikes)
    anchors.extend(leg["premium"] for leg in legs if leg["type"] == "stock")
    if spot is not None:
        anchors.append(spot)
    high = max(anchors) if anchors else 1.0
    upper = 1.5 * high if high > 0 else 1.0
    points = {0.0, upper}
    for step in range(11):
        points.add(upper * step / 10.0)
    points.update(strikes)
    points.update(leg["premium"] for leg in legs if leg["type"] == "stock")
    if spot is not None:
        points.add(spot)
    return sorted({round(point, 6) for point in points if point >= 0})


def _break_even_points(legs, kinks):
    values = {point: _expiry_pnl(legs, point) for point in kinks}
    roots = []
    for left, right in zip(kinks, kinks[1:]):
        p_left = values[left]
        p_right = values[right]
        if abs(p_left) <= TOL and abs(p_right) <= TOL:
            continue
        if abs(p_left) <= TOL:
            roots.append(left)
            continue
        if abs(p_right) <= TOL:
            roots.append(right)
            continue
        if (p_left < 0) != (p_right < 0):
            root = left + (-p_left) * (right - left) / (p_right - p_left)
            if left - 1e-7 <= root <= right + 1e-7:
                roots.append(min(max(root, left), right))
    last = kinks[-1]
    p_last = values[last]
    slope = _right_slope(legs)
    if abs(slope) > 1e-12:
        root = last - p_last / slope
        if root >= last - 1e-7 and last - 1e-7 <= root:
            roots.append(max(root, last))
    elif abs(p_last) <= TOL:
        pass
    unique = []
    for root in sorted(roots):
        if not unique or abs(root - unique[-1]) > 1e-6:
            unique.append(root)
    return unique


def evaluate(inputs):
    if not isinstance(inputs, dict):
        raise ValueError("Input must be a JSON object")
    unknown = set(inputs) - TOP_FIELDS
    if unknown:
        raise ValueError(f"Unknown top-level field(s): {', '.join(sorted(unknown))}")
    if "legs" not in inputs:
        raise ValueError("Missing field: legs")
    raw_legs = inputs["legs"]
    if not isinstance(raw_legs, list) or not raw_legs:
        raise ValueError("legs must be a non-empty list")
    legs = [_parse_leg(raw, index) for index, raw in enumerate(raw_legs)]

    has_bsm = (any(field in inputs for field in BSM_FIELDS)
               or any("implied_volatility" in leg for leg in legs))
    market = None
    if has_bsm:
        missing = [field for field in BSM_FIELDS if field not in inputs]
        if missing:
            raise ValueError(
                "Pricing requires spot, time_to_expiry, risk_free_rate and "
                "dividend_yield; missing: " + ", ".join(missing))
        spot = _number(inputs["spot"], "spot")
        time_to_expiry = _number(inputs["time_to_expiry"], "time_to_expiry")
        risk_free_rate = _number(inputs["risk_free_rate"], "risk_free_rate")
        dividend_yield = _number(inputs["dividend_yield"], "dividend_yield")
        if spot <= 0:
            raise ValueError("spot must be positive")
        if not (0 < time_to_expiry <= 30):
            raise ValueError("time_to_expiry must be in years, greater than 0 and at most 30")
        if not (-1 < risk_free_rate <= 1):
            raise ValueError("risk_free_rate must be a decimal in (-1, 1] (0.04 for 4%)")
        if not (-1 < dividend_yield <= 1):
            raise ValueError("dividend_yield must be a decimal in (-1, 1] (0.01 for 1%)")
        for leg in legs:
            if leg["type"] != "stock" and "implied_volatility" not in leg:
                raise ValueError(
                    f"Leg {leg['index']} missing field: implied_volatility")
        market = {
            "spot": spot,
            "time_to_expiry": time_to_expiry,
            "risk_free_rate": risk_free_rate,
            "dividend_yield": dividend_yield,
        }

    if "underlying_prices" in inputs:
        raw_prices = inputs["underlying_prices"]
        if not isinstance(raw_prices, list) or not raw_prices:
            raise ValueError("underlying_prices must be a non-empty list")
        prices = []
        for index, raw in enumerate(raw_prices):
            price = _number(raw, f"underlying_prices[{index}]")
            if price < 0:
                raise ValueError(f"underlying_prices[{index}] must be nonnegative")
            prices.append(price)
        prices = sorted(set(prices))
    else:
        prices = _auto_grid(legs, market["spot"] if market else None)

    net_premium = 0.0
    for leg in legs:
        if leg["type"] == "stock":
            net_premium += leg["sign"] * leg["premium"] * leg["quantity"]
        else:
            net_premium += (leg["sign"] * leg["premium"] * leg["quantity"]
                            * leg["multiplier"])
    if abs(net_premium) <= TOL:
        net_premium_type = "flat"
    elif net_premium > 0:
        net_premium_type = "debit"
    else:
        net_premium_type = "credit"

    kinks = sorted({0.0} | {leg["strike"] for leg in legs if leg["type"] != "stock"})
    values = [_expiry_pnl(legs, point) for point in kinks]
    p_zero = values[0]
    finite_max = max(values)
    finite_min = min(values)
    slope = _right_slope(legs)
    max_profit_unbounded = slope > 1e-12
    max_loss_unbounded = slope < -1e-12
    max_profit = None if max_profit_unbounded else finite_max
    max_loss = None if max_loss_unbounded else finite_min
    if max_loss_unbounded:
        max_loss_note = "Unbounded: losses grow as the underlying price rises."
    elif abs(finite_min - p_zero) <= TOL:
        max_loss_note = "Bounded: the underlying cannot fall below zero."
    else:
        max_loss_note = None
    if max_profit_unbounded:
        max_profit_note = "Unbounded: gains grow as the underlying price rises."
    else:
        max_profit_note = None

    break_evens = _break_even_points(legs, kinks)
    grid = []
    for price in prices:
        grid.append({
            "underlying": _round(price, 6),
            "pnl": _round(_expiry_pnl(legs, price), 2),
        })

    result = {
        "net_premium": _round(net_premium, 2),
        "net_premium_type": net_premium_type,
        "break_even_points": [_round(point, 4) for point in break_evens],
        "max_profit": None if max_profit is None else _round(max_profit, 2),
        "max_profit_unbounded": max_profit_unbounded,
        "max_profit_note": max_profit_note,
        "max_loss": None if max_loss is None else _round(max_loss, 2),
        "max_loss_unbounded": max_loss_unbounded,
        "max_loss_note": max_loss_note,
        "payoff_grid": grid,
        "pricing": None,
    }

    if market is not None:
        per_leg = []
        total_value = 0.0
        total_delta = 0.0
        total_gamma = 0.0
        total_vega = 0.0
        total_theta = 0.0
        total_rho = 0.0
        for leg in legs:
            units = leg["sign"] * leg["quantity"] * leg["multiplier"]
            entry = {
                "index": leg["index"],
                "type": leg["type"],
                "side": leg["side"],
                "quantity": leg["quantity"],
            }
            if leg["type"] == "stock":
                entry["theoretical_price"] = _round(market["spot"], 4)
                value = leg["sign"] * leg["quantity"] * market["spot"]
                delta = leg["sign"] * leg["quantity"]
                gamma = vega = theta = rho = 0.0
                entry["position_value"] = _round(value, 2)
            else:
                greeks = bsm_greeks(
                    leg["type"], market["spot"], leg["strike"],
                    market["time_to_expiry"], market["risk_free_rate"],
                    market["dividend_yield"], leg["implied_volatility"])
                entry["strike"] = leg["strike"]
                entry["multiplier"] = leg["multiplier"]
                entry["implied_volatility"] = leg["implied_volatility"]
                entry["theoretical_price"] = _round(greeks["price"], 4)
                value = units * greeks["price"]
                delta = units * greeks["delta"]
                gamma = units * greeks["gamma"]
                vega = units * greeks["vega"] / 100.0
                theta = units * greeks["theta"] / 365.0
                rho = units * greeks["rho"] / 100.0
                entry["position_value"] = _round(value, 2)
            entry["delta"] = _round(delta, 4)
            entry["gamma"] = _round(gamma, 4)
            entry["vega"] = _round(vega, 4)
            entry["theta"] = _round(theta, 4)
            entry["rho"] = _round(rho, 4)
            per_leg.append(entry)
            total_value += value
            total_delta += delta
            total_gamma += gamma
            total_vega += vega
            total_theta += theta
            total_rho += rho
        result["pricing"] = {
            "market": {
                "spot": market["spot"],
                "time_to_expiry": market["time_to_expiry"],
                "risk_free_rate": market["risk_free_rate"],
                "dividend_yield": market["dividend_yield"],
            },
            "units": {
                "delta": "per $1 move in the underlying",
                "gamma": "change in delta per $1 move in the underlying",
                "vega": "per 1 percentage-point change in implied volatility",
                "theta": "per calendar day",
                "rho": "per 1 percentage-point change in risk-free rate",
            },
            "per_leg": per_leg,
            "position": {
                "theoretical_value": _round(total_value, 2),
                "mark_to_market_pnl": _round(total_value - net_premium, 2),
                "delta": _round(total_delta, 4),
                "gamma": _round(total_gamma, 4),
                "vega": _round(total_vega, 4),
                "theta": _round(total_theta, 4),
                "rho": _round(total_rho, 4),
            },
        }
    return result


def main():
    try:
        if len(sys.argv) > 1:
            with open(sys.argv[1], "r", encoding="utf-8") as handle:
                inputs = json.load(handle)
        else:
            inputs = json.load(sys.stdin)
        output = evaluate(inputs)
        print(json.dumps(output, indent=2, allow_nan=False))
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Invalid position: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
