"""Evaluate a dated equity trade idea: payoff geometry, cost drag, no-edge baseline,
barrier reachability, and scenario expected return.

Reads a JSON object from a file path argument or stdin and writes structured trade-plan
analytics to stdout. Uses Python 3.9+ standard library only, performs no network I/O,
and rounds only at output.

Published formulas and derivations:

1. Payoff geometry and after-cost break-even win rate
   For entry E > 0, target U > 0, stop D > 0 with D < E < U (long) or U < E < D (short):
     reward_frac = (U - E) / E  [long]  or  (E - U) / E  [short]
     risk_frac   = (E - D) / E  [long]  or  (D - E) / E  [short]
     R           = reward_frac / risk_frac
     p_BE        = 1 / (1 + R) = risk_frac / (reward_frac + risk_frac)
   Horizon cost drag c (in percent of entry) over calendar horizon H = horizon_days:
     round_trip_pct    = round_trip_bps / 100
     borrow_drag_pct   = borrow_annual_pct * (H / 365)   [short only; 0 for long]
     dividend_drag_pct = dividend_yield_pct * (H / 365)  [short only; 0 for long]
     c                 = round_trip_pct + borrow_drag_pct + dividend_drag_pct
   If hitting the target nets (reward_pct - c) and hitting the stop loses (risk_pct + c),
   zero expected net return requires p*(reward_pct - c) - (1 - p)*(risk_pct + c) = 0:
     R_net    = (reward_pct - c) / (risk_pct + c)          [defined when reward_pct > c]
     p_BE_net = 1 / (1 + R_net) = (risk_pct + c) / (reward_pct + risk_pct)

2. No-edge baseline via the Optional Stopping Theorem
   Source: Doob, J. L. (1953), Stochastic Processes; Shreve, S. E. (2004), Stochastic
   Calculus for Finance II: Continuous-Time Models, Springer, Ch. 3 & Ch. 7; Karatzas, I.
   & Shreve, S. E. (1991), Brownian Motion and Stochastic Calculus (2nd ed.), Springer.
   Let S_t be a continuous martingale (zero expected return, E[S_t] = E) with absorbing
   barriers at U and D, and stopping time tau = inf{t >= 0 : S_t in {U, D}}. Since S_{t^tau}
   is bounded between min(U, D) and max(U, D), the Optional Stopping Theorem gives:
     E[S_tau] = p_0 * U + (1 - p_0) * D = E
     => baseline_win_probability = p_0 = (E - D) / (U - D)
   For a long (D < E < U): p_0 = (E - D) / (U - D) = 1 / (1 + R).
   For a short (U < E < D): p_0 = (D - E) / (D - U) = (E - D) / (U - D) = 1 / (1 + R).
   At p_0, expected gross P&L is identically zero and expected net P&L is -c. Therefore:
     required_edge = p_BE_net - p_0 = c / (reward_pct + risk_pct)
   represents the minimum win-probability edge above the zero-edge baseline required just
   to break even after costs; positive net expected value requires strictly more than
   p_0 + required_edge.

3. Historical volatility from daily closes
   For N daily closes C_0, ..., C_{N-1} (> 0), daily log returns are r_i = ln(C_i / C_{i-1})
   for i = 1..n (n = N - 1 >= 2). Unbiased sample standard deviation with 252 trading days:
     s_daily  = sqrt( sum((r_i - r_bar)^2) / (n - 1) )
     sigma    = s_daily * sqrt(252)

4. Barrier reachability via the Reflection Principle for drifted Brownian motion
   Source: Shreve, S. E. (2004), Stochastic Calculus for Finance II, Section 7.2.1
   (Theorem 7.2.1 / Corollary 7.2.2, running maximum of Brownian motion with drift);
   Karatzas, I. & Shreve, S. E. (1991), Chapter 3, Section 5.C (eq. 5.12).
   Under a driftless lognormal price martingale dS_t / S_t = sigma dW_t (E[S_t] = E),
   Ito's lemma on X_t = ln(S_t / E) gives Brownian motion with log-drift mu = -sigma^2 / 2:
     X_t = mu * t + sigma * W_t,   t = horizon_days / 365.
   For an upper barrier B > E with log-distance a = ln(B / E) > 0:
     P(max_{0<=s<=t} X_s >= a) = Phi((-a + mu*t)/(sigma*sqrt(t)))
                               + exp(2*mu*a / sigma^2) * Phi((-a - mu*t)/(sigma*sqrt(t)))
   For a lower barrier B < E with log-distance a = |ln(B / E)| = ln(E / B) > 0, note that
   min_{0<=s<=t} X_s <= -a iff max_{0<=s<=t} (-X_s) >= a. Because -X_s = (-mu)*s + sigma*(-W_s)
   has effective drift mu_eff = -mu = +sigma^2 / 2 and standard Brownian motion -W_s:
     P(min_{0<=s<=t} X_s <= -a) = Phi((-a - mu*t)/(sigma*sqrt(t)))
                                + exp(-2*mu*a / sigma^2) * Phi((-a + mu*t)/(sigma*sqrt(t)))
   Here the first term equals the terminal probability P(S_t >= B) [upper] or P(S_t <= B)
   [lower]. Under mu = -sigma^2 / 2, exp(2*mu*a / sigma^2) = e^{-a} = E / B for an upper
   barrier and exp(-2*mu*a / sigma^2) = e^{+a} = E / B for a lower barrier, yielding the
   exact numeraire-change symmetry P_lower(a) = e^a * P_upper(a) for equal log-distance a.
   For numerical stability when 2*mu_eff*a / sigma^2 is large, the algebraic identity
   2*mu_eff*a / sigma^2 - z_2^2 / 2 = -z_1^2 / 2 lets the reflected term be evaluated as
   exp(-z_1^2 / 2) * M(-z_2) via the asymptotic Mills ratio M(u) = exp(u^2/2) * Phi(-u).

5. Scenario expected return
   For scenarios {(name_i, price_i, p_i)} with sum(p_i) = 1 (tolerance 1e-6):
     r_i = 100 * (price_i - E) / E  [long]  or  100 * (E - price_i) / E  [short]
     E[r]_gross = sum(p_i * r_i),   E[r]_net = E[r]_gross - c.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import math
from pathlib import Path
import sys

TRADING_DAYS_PER_YEAR = 252
CALENDAR_DAYS_PER_YEAR = Decimal("365")
PROB_SUM_TOLERANCE = Decimal("1e-6")
MAX_ABS = Decimal("1e15")
QUANT_4 = Decimal("0.0001")

ALLOWED_DIRECTIONS = {"long", "short"}
ALLOWED_TOP_KEYS = {
    "direction", "entry", "target", "stop", "horizon_days",
    "annual_volatility", "closes", "scenarios", "costs",
}
REQUIRED_TOP_KEYS = {"direction", "entry", "target", "stop", "horizon_days"}
ALLOWED_COST_KEYS = {"round_trip_bps", "borrow_annual_pct", "dividend_yield_pct"}
ALLOWED_SCENARIO_KEYS = {"name", "price", "probability"}

MIN_CLOSES_FOR_VOL = 3
RECOMMENDED_MIN_CLOSES = 60
MAX_RECOMMENDED_TARGET_SIGMA = 2.0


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


def _out(value):
    if value is None:
        return None
    if isinstance(value, Decimal):
        dec = value
    else:
        if not math.isfinite(value):
            raise ValueError("Computed non-finite output value")
        dec = Decimal(f"{value:.12f}")
    return float(dec.quantize(QUANT_4, rounding=ROUND_HALF_UP))


def norm_cdf(z):
    """Standard normal cumulative distribution function Phi(z)."""
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def _reflected_term(exp_arg, z1, z2):
    """Compute exp(exp_arg) * Phi(z2) without overflow/underflow cancellation."""
    if exp_arg <= 500.0 and z2 >= -25.0:
        return math.exp(exp_arg) * norm_cdf(z2)
    if z2 < -25.0:
        u = -z2
        inv_u2 = 1.0 / (u * u)
        mills = (
            1.0 / (math.sqrt(2.0 * math.pi) * u)
            * (1.0 - inv_u2 * (1.0 - inv_u2 * (3.0 - inv_u2 * (15.0 - 105.0 * inv_u2))))
        )
        return math.exp(-0.5 * z1 * z1) * mills
    # Reachable only if exp_arg > 500 and z2 >= -25 (not possible under drifted BM);
    # clamp defensively to 1.0 as caller clamps total probability to [0, 1].
    return 1.0


def estimate_annual_volatility(closes, trading_days=TRADING_DAYS_PER_YEAR):
    """Estimate annualised and daily volatility from daily close log returns."""
    if not isinstance(closes, list) or len(closes) < MIN_CLOSES_FOR_VOL:
        raise ValueError(
            f"closes must be a list of at least {MIN_CLOSES_FOR_VOL} positive numbers"
        )
    prices = []
    for idx, raw in enumerate(closes):
        dec = _to_decimal(raw, f"closes[{idx}]")
        if dec <= 0:
            raise ValueError(f"closes[{idx}] must be positive")
        prices.append(float(dec))

    log_returns = [math.log(prices[i] / prices[i - 1]) for i in range(1, len(prices))]
    n = len(log_returns)
    mean_r = sum(log_returns) / n
    variance = sum((r - mean_r) ** 2 for r in log_returns) / (n - 1)
    daily_vol = math.sqrt(variance)
    annual_vol = daily_vol * math.sqrt(trading_days)
    return annual_vol, daily_vol


def barrier_touch_probability(entry, barrier, annual_vol, horizon_years, drift=None):
    """Compute (touch_probability, terminal_probability) for a single barrier.

    Uses the reflection principle for Brownian motion with drift on X_t = ln(S_t / entry).
    Defaults to drift = -0.5 * annual_vol**2 (driftless lognormal price martingale).
    Works symmetrically for upper barriers (barrier > entry) and lower barriers
    (barrier < entry).
    """
    if entry <= 0 or barrier <= 0:
        raise ValueError("entry and barrier must be positive")
    if barrier == entry:
        raise ValueError("barrier must differ from entry")
    if annual_vol <= 0 or horizon_years <= 0:
        raise ValueError("annual_vol and horizon_years must be positive")

    mu = -0.5 * annual_vol * annual_vol if drift is None else float(drift)
    is_upper = barrier > entry
    a = abs(math.log(barrier / entry))
    mu_eff = mu if is_upper else -mu

    sigma_h = annual_vol * math.sqrt(horizon_years)
    z1 = (-a + mu_eff * horizon_years) / sigma_h
    z2 = (-a - mu_eff * horizon_years) / sigma_h
    exp_arg = 2.0 * mu_eff * a / (annual_vol * annual_vol)

    terminal_prob = norm_cdf(z1)
    reflected = _reflected_term(exp_arg, z1, z2)
    touch_prob = min(1.0, max(0.0, terminal_prob + reflected))
    return touch_prob, terminal_prob


def _parse_costs(raw_costs, direction, horizon_days, warnings):
    if raw_costs is None:
        raw_costs = {}
    if not isinstance(raw_costs, dict):
        raise ValueError("costs must be an object")
    unknown = sorted(set(raw_costs) - ALLOWED_COST_KEYS)
    if unknown:
        raise ValueError(f"Unknown field(s) in costs: {', '.join(unknown)}")

    parsed = {}
    for key in ALLOWED_COST_KEYS:
        val = raw_costs.get(key, 0)
        dec = _to_decimal(val, f"costs.{key}")
        if dec < 0:
            raise ValueError(f"costs.{key} must be nonnegative")
        parsed[key] = dec

    round_trip_pct = parsed["round_trip_bps"] / Decimal("100")
    year_fraction = horizon_days / CALENDAR_DAYS_PER_YEAR

    if direction == "short":
        borrow_drag_pct = parsed["borrow_annual_pct"] * year_fraction
        dividend_drag_pct = parsed["dividend_yield_pct"] * year_fraction
    else:
        borrow_drag_pct = Decimal("0")
        dividend_drag_pct = Decimal("0")
        if parsed["borrow_annual_pct"] > 0:
            warnings.append(
                "costs.borrow_annual_pct > 0 supplied for a long trade; borrow fees apply to "
                "shorts and are excluded from long cost drag."
            )
        if parsed["dividend_yield_pct"] > 0:
            warnings.append(
                "costs.dividend_yield_pct > 0 supplied for a long trade; dividends on longs are "
                "not a cost drag and are omitted from price-return calculations."
            )

    total_drag_pct = round_trip_pct + borrow_drag_pct + dividend_drag_pct
    return {
        "round_trip_pct": round_trip_pct,
        "borrow_drag_pct": borrow_drag_pct,
        "dividend_drag_pct": dividend_drag_pct,
        "total_cost_drag_pct": total_drag_pct,
    }


def _parse_scenarios(raw_scenarios, direction, entry, stop, total_cost_drag_pct, warnings):
    if raw_scenarios is None:
        return None
    if not isinstance(raw_scenarios, list) or len(raw_scenarios) == 0:
        raise ValueError("scenarios must be a non-empty list when provided")

    items = []
    prob_sum = Decimal("0")
    expected_price = Decimal("0")
    expected_return_pct = Decimal("0")
    prob_at_or_beyond_stop = Decimal("0")
    has_beyond_stop = False
    has_at_or_beyond_stop = False
    worst_price = None

    for idx, raw in enumerate(raw_scenarios):
        if not isinstance(raw, dict):
            raise ValueError(f"scenarios[{idx}] must be an object")
        unknown = sorted(set(raw) - ALLOWED_SCENARIO_KEYS)
        if unknown:
            raise ValueError(f"Unknown field(s) in scenarios[{idx}]: {', '.join(unknown)}")
        missing = sorted(ALLOWED_SCENARIO_KEYS - set(raw))
        if missing:
            raise ValueError(f"Missing required field(s) in scenarios[{idx}]: {', '.join(missing)}")

        name = raw["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"scenarios[{idx}].name must be a non-empty string")
        price = _to_decimal(raw["price"], f"scenarios[{idx}].price")
        if price < 0:
            raise ValueError(f"scenarios[{idx}].price must be nonnegative")
        prob = _to_decimal(raw["probability"], f"scenarios[{idx}].probability")
        if prob < 0 or prob > 1:
            raise ValueError(f"scenarios[{idx}].probability must be between 0 and 1")

        if direction == "long":
            ret_pct = Decimal("100") * (price - entry) / entry
            is_beyond = price < stop
            is_at_or_beyond = price <= stop
            if worst_price is None or price < worst_price:
                worst_price = price
        else:
            ret_pct = Decimal("100") * (entry - price) / entry
            is_beyond = price > stop
            is_at_or_beyond = price >= stop
            if worst_price is None or price > worst_price:
                worst_price = price

        if is_beyond:
            has_beyond_stop = True
        if is_at_or_beyond:
            has_at_or_beyond_stop = True
            prob_at_or_beyond_stop += prob

        weighted_ret = prob * ret_pct
        prob_sum += prob
        expected_price += prob * price
        expected_return_pct += weighted_ret
        items.append(
            {
                "name": name.strip(),
                "price": _out(price),
                "probability": _out(prob),
                "return_pct": _out(ret_pct),
                "weighted_return_pct": _out(weighted_ret),
            }
        )

    if abs(prob_sum - Decimal("1")) > PROB_SUM_TOLERANCE:
        raise ValueError(
            f"Scenario probabilities must sum to 1 (got {float(prob_sum):.6f}, tolerance 1e-6)"
        )

    if not has_at_or_beyond_stop:
        warnings.append(
            f"Scenario set has no outcome reaching or beyond the stop (worst scenario price "
            f"{_out(worst_price)} vs stop {_out(stop)}); thesis-failure downside may be understated."
        )
    elif not has_beyond_stop:
        warnings.append(
            f"Scenario set has no outcome strictly beyond the stop (worst scenario price equals "
            f"stop {_out(stop)}); gap risk past the stop is not modelled."
        )

    return {
        "expected_price": _out(expected_price),
        "expected_return_pct": _out(expected_return_pct),
        "expected_return_after_costs_pct": _out(expected_return_pct - total_cost_drag_pct),
        "has_outcome_beyond_stop": has_beyond_stop,
        "probability_at_or_beyond_stop": _out(prob_at_or_beyond_stop),
        "items": items,
    }


def analyze(payload):
    """Validate and evaluate a trade idea plan, returning structured metrics and warnings."""
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    unknown_top = sorted(set(payload) - ALLOWED_TOP_KEYS)
    if unknown_top:
        raise ValueError(f"Unknown top-level field(s): {', '.join(unknown_top)}")
    missing_top = sorted(REQUIRED_TOP_KEYS - set(payload))
    if missing_top:
        raise ValueError(f"Missing required top-level field(s): {', '.join(missing_top)}")

    direction = payload["direction"]
    if not isinstance(direction, str) or direction not in ALLOWED_DIRECTIONS:
        raise ValueError("direction must be 'long' or 'short'")

    entry = _to_decimal(payload["entry"], "entry")
    target = _to_decimal(payload["target"], "target")
    stop = _to_decimal(payload["stop"], "stop")
    horizon_days = _to_decimal(payload["horizon_days"], "horizon_days")

    for label, val in (("entry", entry), ("target", target), ("stop", stop), ("horizon_days", horizon_days)):
        if val <= 0:
            raise ValueError(f"{label} must be positive")

    if direction == "long" and not (stop < entry < target):
        raise ValueError("For a long trade, levels must satisfy stop < entry < target")
    if direction == "short" and not (target < entry < stop):
        raise ValueError("For a short trade, levels must satisfy target < entry < stop")

    has_vol = payload.get("annual_volatility") is not None
    has_closes = payload.get("closes") is not None
    if has_vol and has_closes:
        raise ValueError("Provide either annual_volatility or closes, not both")

    warnings = []
    if horizon_days < Decimal("1"):
        warnings.append(
            "horizon_days is less than 1 calendar day; continuous annualised volatility and "
            "pro-rata carry approximations are unreliable intraday."
        )

    # 1. Payoff geometry
    if direction == "long":
        reward_frac = (target - entry) / entry
        risk_frac = (entry - stop) / entry
    else:
        reward_frac = (entry - target) / entry
        risk_frac = (stop - entry) / entry

    reward_pct = Decimal("100") * reward_frac
    risk_pct = Decimal("100") * risk_frac
    reward_to_risk = reward_frac / risk_frac
    break_even_win_rate = Decimal("1") / (Decimal("1") + reward_to_risk)

    # 2. Costs and after-cost break-even win rate
    cost_raw = _parse_costs(payload.get("costs"), direction, horizon_days, warnings)
    total_drag_pct = cost_raw["total_cost_drag_pct"]
    net_reward_pct = reward_pct - total_drag_pct
    net_risk_pct = risk_pct + total_drag_pct

    if net_reward_pct <= 0:
        net_reward_to_risk = None
        break_even_after_costs = None
        warnings.append(
            f"Total cost drag ({_out(total_drag_pct)}%) equals or exceeds gross reward "
            f"({_out(reward_pct)}%); trade cannot break even even if the target is reached."
        )
    else:
        net_reward_to_risk = net_reward_pct / net_risk_pct
        break_even_after_costs = Decimal("1") / (Decimal("1") + net_reward_to_risk)

    # 3. No-edge baseline (Optional Stopping Theorem)
    baseline_win_prob = (entry - stop) / (target - stop)
    if break_even_after_costs is None:
        required_edge = None
        baseline_explanation = (
            f"Under a zero-drift martingale, P(target before stop) = {_out(baseline_win_prob)} "
            f"yields 0% gross EV; costs exceed gross reward so no win rate can break even."
        )
    else:
        required_edge = break_even_after_costs - baseline_win_prob
        if total_drag_pct > 0:
            baseline_explanation = (
                f"Under a zero-drift martingale, P(target before stop) = {_out(baseline_win_prob)} "
                f"yields 0% gross EV; positive net EV requires defending a win probability strictly "
                f"above {_out(break_even_after_costs)} (at least +{_out(required_edge)} above the "
                f"no-edge baseline just to clear {_out(total_drag_pct)}% cost drag)."
            )
        else:
            baseline_explanation = (
                f"Under a zero-drift martingale, P(target before stop) = {_out(baseline_win_prob)} "
                f"yields 0% EV; positive EV requires defending a win probability strictly above "
                f"this baseline."
            )

    # 4. Volatility and barrier reachability
    vol_out = None
    reachability_out = None
    annual_vol_f = None
    daily_vol_f = None

    if has_vol:
        ann_vol_dec = _to_decimal(payload["annual_volatility"], "annual_volatility")
        if ann_vol_dec <= 0:
            raise ValueError("annual_volatility must be positive")
        annual_vol_f = float(ann_vol_dec)
        daily_vol_f = annual_vol_f / math.sqrt(TRADING_DAYS_PER_YEAR)
        if annual_vol_f > 5.0:
            warnings.append(
                f"annual_volatility is {annual_vol_f:.2f} (> 500% annualised); confirm decimal "
                f"convention (for example 0.30 for 30%)."
            )
        vol_out = {
            "source": "annual_volatility",
            "annual_volatility": _out(annual_vol_f),
            "daily_volatility": _out(daily_vol_f),
            "closes_count": None,
        }
    elif has_closes:
        annual_vol_f, daily_vol_f = estimate_annual_volatility(payload["closes"])
        closes_count = len(payload["closes"])
        if closes_count < RECOMMENDED_MIN_CLOSES:
            warnings.append(
                f"Only {closes_count} daily closes supplied (< {RECOMMENDED_MIN_CLOSES}); "
                f"historical volatility estimate has wide sampling error."
            )
        vol_out = {
            "source": "closes",
            "annual_volatility": _out(annual_vol_f),
            "daily_volatility": _out(daily_vol_f),
            "closes_count": closes_count,
        }
        if annual_vol_f == 0.0:
            warnings.append(
                "Supplied closes have zero price variation (estimated volatility is 0); "
                "reachability and volatility-distance metrics omitted."
            )
    else:
        warnings.append(
            "Neither annual_volatility nor closes provided; reachability and volatility-distance "
            "metrics omitted."
        )

    if annual_vol_f is not None and annual_vol_f > 0.0:
        entry_f, target_f, stop_f = float(entry), float(target), float(stop)
        horizon_years = float(horizon_days / CALENDAR_DAYS_PER_YEAR)
        horizon_vol = annual_vol_f * math.sqrt(horizon_years)

        target_log_dist = abs(math.log(target_f / entry_f))
        stop_log_dist = abs(math.log(stop_f / entry_f))
        target_dist_hvol = target_log_dist / horizon_vol
        stop_dist_hvol = stop_log_dist / horizon_vol
        stop_dist_dvol = stop_log_dist / daily_vol_f

        target_touch, target_term = barrier_touch_probability(
            entry_f, target_f, annual_vol_f, horizon_years
        )
        stop_touch, stop_term = barrier_touch_probability(
            entry_f, stop_f, annual_vol_f, horizon_years
        )

        if stop_dist_dvol < 1.0:
            warnings.append(
                f"Stop distance ({stop_dist_dvol:.2f} daily sigma) is inside one day's volatility "
                f"({daily_vol_f * 100:.2f}%); normal daily noise is likely to trigger the stop."
            )
        if target_dist_hvol > MAX_RECOMMENDED_TARGET_SIGMA:
            warnings.append(
                f"Target requires {target_dist_hvol:.2f} horizon standard deviations "
                f"(> {MAX_RECOMMENDED_TARGET_SIGMA:.1f} sigma); low reachability within "
                f"{_out(horizon_days)} calendar days."
            )

        reachability_out = {
            "horizon_years": _out(horizon_years),
            "horizon_volatility": _out(horizon_vol),
            "horizon_volatility_pct": _out(horizon_vol * 100.0),
            "target_distance_horizon_vol": _out(target_dist_hvol),
            "stop_distance_horizon_vol": _out(stop_dist_hvol),
            "stop_distance_daily_vol": _out(stop_dist_dvol),
            "target_touch_probability": _out(target_touch),
            "target_terminal_probability": _out(target_term),
            "stop_touch_probability": _out(stop_touch),
            "stop_terminal_probability": _out(stop_term),
        }

    # 5. Scenarios
    scenarios_out = _parse_scenarios(
        payload.get("scenarios"), direction, entry, stop, total_drag_pct, warnings
    )

    return {
        "inputs": {
            "direction": direction, "entry": _out(entry), "target": _out(target),
            "stop": _out(stop), "horizon_days": _out(horizon_days),
        },
        "payoff": {
            "reward_pct": _out(reward_pct), "risk_pct": _out(risk_pct),
            "reward_to_risk": _out(reward_to_risk),
            "break_even_win_rate": _out(break_even_win_rate),
        },
        "costs": {
            "round_trip_pct": _out(cost_raw["round_trip_pct"]),
            "borrow_drag_pct": _out(cost_raw["borrow_drag_pct"]),
            "dividend_drag_pct": _out(cost_raw["dividend_drag_pct"]),
            "total_cost_drag_pct": _out(total_drag_pct),
            "net_reward_pct": _out(net_reward_pct), "net_risk_pct": _out(net_risk_pct),
            "net_reward_to_risk": _out(net_reward_to_risk),
            "break_even_win_rate_after_costs": _out(break_even_after_costs),
        },
        "no_edge_baseline": {
            "baseline_win_probability": _out(baseline_win_prob),
            "required_edge": _out(required_edge),
            "explanation": baseline_explanation,
        },
        "volatility": vol_out,
        "reachability": reachability_out,
        "scenarios": scenarios_out,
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
