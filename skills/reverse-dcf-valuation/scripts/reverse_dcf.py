"""Reverse and forward discounted cash flow (DCF) valuation calculator.

Implements the "expectations investing" framework of Rappaport and Mauboussin
(2001, *Expectations Investing*, Harvard Business School Press; rev. ed. 2021)
using a Gordon Growth continuing value (Gordon and Shapiro, 1956, *Management
Science*, 3(1), 102-110) and standard enterprise-to-equity valuation bridging
(Koller, Goedhart, and Wessels, 2020, *Valuation*, 7th ed., Wiley).

Formulas (constant explicit revenue growth rate g over t = 1..N):
    Rev_t = Rev_0 * (1 + g)^t
    FCF_t = Rev_t * m_t
    PV(FCF_t) = FCF_t / (1 + r)^(t - delta)
    FCF_{N+1} = Rev_N * (1 + g_term) * m_term
    TV_N = FCF_{N+1} / (r - g_term)              (requires r > g_term)
    PV(TV) = TV_N / (1 + r)^(N - delta)
    EV = sum_{t=1..N} PV(FCF_t) + PV(TV)
    Equity Value = EV - Net Debt - Other Claims + Non-Operating Assets
    Equity Value per Share = Equity Value / Diluted Shares

Discounting convention:
    - year_end: delta = 0.0 (cash flows discounted at t = 1..N; TV at N)
    - mid_year: delta = 0.5 (explicit cash flows at t - 0.5; perpetuity cash
      flows at N + 0.5, N + 1.5, ..., whose present value equals
      TV_N / (1 + r)^(N - 0.5), i.e., (1 + r)^0.5 times year-end EV)

Reverse mode solves Equity_Value_per_Share(g) = Share_Price for g by bisection
over [min_growth, max_growth] (default [-0.50, 1.50]). All internal arithmetic
uses full float64 precision; values are rounded only when formatting output.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

ALLOWED_TOP_KEYS = {
    "mode",
    "share_price",
    "revenue_growth",
    "diluted_shares",
    "net_debt",
    "other_claims",
    "non_operating_assets",
    "base_revenue",
    "fcf_margins",
    "terminal_fcf_margin",
    "discount_rate",
    "forecast_years",
    "terminal_growth",
    "discounting",
    "growth_bounds",
    "sensitivity",
}

ALLOWED_SENSITIVITY_KEYS = {"discount_rate_deltas", "terminal_margin_deltas"}
DEFAULT_GROWTH_BOUNDS = (-0.50, 1.50)
DEFAULT_DISCOUNT_RATE_DELTAS = (-0.01, 0.0, 0.01)
DEFAULT_TERMINAL_MARGIN_DELTAS = (-0.02, 0.0, 0.02)
BISECTION_TOL_G = 1e-11
BISECTION_TOL_PRICE = 1e-10
BISECTION_MAX_ITER = 120
NON_MONOTONIC_GRID_STEPS = 400


def _as_finite_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def _as_positive_int(value: Any, name: str, max_val: int = 50) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer between 1 and {max_val}")
    if value < 1 or value > max_val:
        raise ValueError(f"{name} must be an integer between 1 and {max_val}")
    return value


def _discount_shift(discounting: str) -> float:
    if discounting == "year_end":
        return 0.0
    if discounting == "mid_year":
        return 0.5
    raise ValueError("discounting must be 'year_end' or 'mid_year'")


def evaluate_dcf(
    *,
    base_revenue: float,
    revenue_growth: float,
    fcf_margins: list[float],
    terminal_fcf_margin: float,
    discount_rate: float,
    terminal_growth: float,
    diluted_shares: float,
    net_debt: float,
    other_claims: float = 0.0,
    non_operating_assets: float = 0.0,
    discounting: str = "year_end",
) -> dict[str, Any]:
    """Evaluate a forward DCF at full floating-point precision."""
    if diluted_shares <= 0:
        raise ValueError("diluted_shares must be positive")
    if base_revenue <= 0:
        raise ValueError("base_revenue must be positive")
    if not fcf_margins:
        raise ValueError("fcf_margins must contain at least one period")
    if revenue_growth <= -1.0:
        raise ValueError("revenue_growth must be greater than -1.0")
    if discount_rate <= 0.0 or discount_rate >= 1.0:
        raise ValueError(
            "discount_rate must be a decimal in (0, 1), e.g. 0.095 for 9.5%"
        )
    if terminal_growth <= -1.0:
        raise ValueError("terminal_growth must be greater than -1.0")
    if terminal_growth >= discount_rate:
        raise ValueError("terminal_growth must be strictly less than discount_rate")
    if terminal_fcf_margin <= 0.0 or terminal_fcf_margin > 1.0:
        raise ValueError(
            "terminal_fcf_margin must be a decimal in (0, 1], e.g. 0.18 for 18%"
        )

    shift = _discount_shift(discounting)
    n_years = len(fcf_margins)
    one_plus_g = 1.0 + revenue_growth
    one_plus_r = 1.0 + discount_rate

    schedule = []
    pv_explicit_fcf = 0.0
    revenue = base_revenue
    for year, margin in enumerate(fcf_margins, start=1):
        revenue = revenue * one_plus_g
        fcf = revenue * margin
        period = year - shift
        discount_factor = 1.0 / (one_plus_r ** period)
        pv_fcf = fcf * discount_factor
        pv_explicit_fcf += pv_fcf
        schedule.append(
            {
                "year": year,
                "discount_period": period,
                "revenue": revenue,
                "fcf_margin": margin,
                "fcf": fcf,
                "discount_factor": discount_factor,
                "pv_fcf": pv_fcf,
            }
        )

    terminal_fcf = revenue * (1.0 + terminal_growth) * terminal_fcf_margin
    terminal_value_undiscounted = terminal_fcf / (discount_rate - terminal_growth)
    pv_terminal_value = terminal_value_undiscounted / (one_plus_r ** (n_years - shift))
    enterprise_value = pv_explicit_fcf + pv_terminal_value
    equity_value = enterprise_value - net_debt - other_claims + non_operating_assets
    equity_value_per_share = equity_value / diluted_shares
    tv_share = (pv_terminal_value / enterprise_value) if enterprise_value > 0.0 else None

    return {
        "pv_explicit_fcf": pv_explicit_fcf,
        "terminal_fcf": terminal_fcf,
        "terminal_value_undiscounted": terminal_value_undiscounted,
        "pv_terminal_value": pv_terminal_value,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "equity_value_per_share": equity_value_per_share,
        "terminal_value_share_of_ev": tv_share,
        "explicit_schedule": schedule,
    }


def _bisect_bracket(fn, low: float, high: float, f_low: float, f_high: float) -> float:
    if abs(f_low) <= BISECTION_TOL_PRICE:
        return low
    if abs(f_high) <= BISECTION_TOL_PRICE:
        return high
    lo, hi = low, high
    flo = f_low
    for _ in range(BISECTION_MAX_ITER):
        mid = 0.5 * (lo + hi)
        fmid = fn(mid)
        if abs(fmid) <= BISECTION_TOL_PRICE or (hi - lo) <= BISECTION_TOL_G:
            return mid
        if (flo < 0.0 and fmid < 0.0) or (flo > 0.0 and fmid > 0.0):
            lo = mid
            flo = fmid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def solve_implied_growth(
    *,
    share_price: float,
    base_revenue: float,
    fcf_margins: list[float],
    terminal_fcf_margin: float,
    discount_rate: float,
    terminal_growth: float,
    diluted_shares: float,
    net_debt: float,
    other_claims: float = 0.0,
    non_operating_assets: float = 0.0,
    discounting: str = "year_end",
    growth_bounds: tuple[float, float] = DEFAULT_GROWTH_BOUNDS,
) -> tuple[float, dict[str, Any]]:
    """Solve by bisection for constant explicit revenue CAGR matching share_price."""
    if share_price <= 0:
        raise ValueError("share_price must be positive")
    low, high = growth_bounds
    if low <= -1.0 or low >= high:
        raise ValueError("growth_bounds must satisfy -1.0 < min_growth < max_growth")

    def gap(growth: float) -> float:
        res = evaluate_dcf(
            base_revenue=base_revenue,
            revenue_growth=growth,
            fcf_margins=fcf_margins,
            terminal_fcf_margin=terminal_fcf_margin,
            discount_rate=discount_rate,
            terminal_growth=terminal_growth,
            diluted_shares=diluted_shares,
            net_debt=net_debt,
            other_claims=other_claims,
            non_operating_assets=non_operating_assets,
            discounting=discounting,
        )
        return res["equity_value_per_share"] - share_price

    if all(m >= 0.0 for m in fcf_margins):
        f_low = gap(low)
        f_high = gap(high)
        if f_low > BISECTION_TOL_PRICE:
            low_val = f_low + share_price
            raise ValueError(
                f"share_price {share_price:.4g} is below the minimum model value "
                f"{low_val:.4g} at min_growth {low * 100:.1f}%; no growth rate in "
                f"[{low * 100:.1f}%, {high * 100:.1f}%] justifies this price"
            )
        if f_high < -BISECTION_TOL_PRICE:
            high_val = f_high + share_price
            raise ValueError(
                f"share_price {share_price:.4g} exceeds the maximum model value "
                f"{high_val:.4g} at max_growth {high * 100:.1f}%; no growth rate in "
                f"[{low * 100:.1f}%, {high * 100:.1f}%] justifies this price"
            )
        solved_g = _bisect_bracket(gap, low, high, f_low, f_high)
    else:
        # Negative early margins can make EV(g) non-monotonic; scan brackets.
        step = (high - low) / NON_MONOTONIC_GRID_STEPS
        xs = [low + i * step for i in range(NON_MONOTONIC_GRID_STEPS)] + [high]
        fs = [gap(x) for x in xs]
        brackets: list[tuple[float, float, float, float]] = []
        for i in range(len(xs) - 1):
            a, b = xs[i], xs[i + 1]
            fa, fb = fs[i], fs[i + 1]
            if abs(fa) <= BISECTION_TOL_PRICE:
                brackets.append((a, a, fa, fa))
            elif abs(fb) <= BISECTION_TOL_PRICE:
                continue
            elif (fa < 0.0 and fb > 0.0) or (fa > 0.0 and fb < 0.0):
                brackets.append((a, b, fa, fb))
        if abs(fs[-1]) <= BISECTION_TOL_PRICE:
            brackets.append((xs[-1], xs[-1], fs[-1], fs[-1]))

        if not brackets:
            min_val = min(fs) + share_price
            max_val = max(fs) + share_price
            raise ValueError(
                f"no growth rate in [{low * 100:.1f}%, {high * 100:.1f}%] justifies "
                f"share_price {share_price:.4g} (model value ranges from "
                f"{min_val:.4g} to {max_val:.4g})"
            )
        roots: list[float] = []
        for a, b, fa, fb in brackets:
            root = _bisect_bracket(gap, a, b, fa, fb)
            if not roots or abs(root - roots[-1]) > 1e-6:
                roots.append(root)
        if len(roots) > 1:
            roots_str = ", ".join(f"{r * 100:.2f}%" for r in roots)
            raise ValueError(
                f"multiple growth rates ({roots_str}) match share_price "
                f"{share_price:.4g} due to negative early margins; narrow "
                "growth_bounds to isolate one branch"
            )
        solved_g = roots[0]

    result = evaluate_dcf(
        base_revenue=base_revenue,
        revenue_growth=solved_g,
        fcf_margins=fcf_margins,
        terminal_fcf_margin=terminal_fcf_margin,
        discount_rate=discount_rate,
        terminal_growth=terminal_growth,
        diluted_shares=diluted_shares,
        net_debt=net_debt,
        other_claims=other_claims,
        non_operating_assets=non_operating_assets,
        discounting=discounting,
    )
    return solved_g, result


def _parse_inputs(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    unknown = sorted(set(payload) - ALLOWED_TOP_KEYS)
    if unknown:
        raise ValueError(f"unknown input field(s): {', '.join(unknown)}")

    mode = payload.get("mode", "reverse")
    if mode not in ("reverse", "forward"):
        raise ValueError("mode must be 'reverse' or 'forward'")

    missing = [
        k
        for k in (
            "diluted_shares",
            "net_debt",
            "base_revenue",
            "fcf_margins",
            "discount_rate",
            "forecast_years",
            "terminal_growth",
        )
        if k not in payload
    ]
    if mode == "reverse" and "share_price" not in payload:
        missing.append("share_price")
    if mode == "forward" and "revenue_growth" not in payload:
        missing.append("revenue_growth")
    if missing:
        raise ValueError(f"missing required field(s): {', '.join(sorted(missing))}")

    diluted_shares = _as_finite_float(payload["diluted_shares"], "diluted_shares")
    if diluted_shares <= 0.0:
        raise ValueError("diluted_shares must be positive")

    base_revenue = _as_finite_float(payload["base_revenue"], "base_revenue")
    if base_revenue <= 0.0:
        raise ValueError("base_revenue must be positive")

    net_debt = _as_finite_float(payload["net_debt"], "net_debt")
    other_claims = _as_finite_float(payload.get("other_claims", 0.0), "other_claims")
    if other_claims < 0.0:
        raise ValueError(
            "other_claims must be non-negative (use non_operating_assets for assets)"
        )
    non_operating_assets = _as_finite_float(
        payload.get("non_operating_assets", 0.0), "non_operating_assets"
    )
    if non_operating_assets < 0.0:
        raise ValueError("non_operating_assets must be non-negative")

    forecast_years = _as_positive_int(payload["forecast_years"], "forecast_years")

    raw_margins = payload["fcf_margins"]
    if isinstance(raw_margins, list):
        if len(raw_margins) != forecast_years:
            raise ValueError(
                f"fcf_margins length ({len(raw_margins)}) must equal "
                f"forecast_years ({forecast_years})"
            )
        fcf_margins = [
            _as_finite_float(m, f"fcf_margins[{idx}]")
            for idx, m in enumerate(raw_margins)
        ]
    else:
        single_margin = _as_finite_float(raw_margins, "fcf_margins")
        fcf_margins = [single_margin] * forecast_years

    for idx, margin in enumerate(fcf_margins):
        if margin > 1.0:
            raise ValueError(
                f"fcf_margins[{idx}] must be <= 1.0 (use decimals, e.g. 0.18 for 18%)"
            )

    raw_term_margin = payload.get("terminal_fcf_margin", fcf_margins[-1])
    terminal_fcf_margin = _as_finite_float(raw_term_margin, "terminal_fcf_margin")
    if terminal_fcf_margin <= 0.0 or terminal_fcf_margin > 1.0:
        raise ValueError(
            "terminal_fcf_margin must be a decimal in (0, 1], e.g. 0.18 for 18%"
        )

    discount_rate = _as_finite_float(payload["discount_rate"], "discount_rate")
    if discount_rate <= 0.0 or discount_rate >= 1.0:
        raise ValueError(
            "discount_rate must be a decimal in (0, 1), e.g. 0.095 for 9.5%"
        )

    terminal_growth = _as_finite_float(payload["terminal_growth"], "terminal_growth")
    if terminal_growth <= -1.0:
        raise ValueError("terminal_growth must be greater than -1.0")
    if terminal_growth >= discount_rate:
        raise ValueError("terminal_growth must be strictly less than discount_rate")

    discounting = payload.get("discounting", "year_end")
    _discount_shift(discounting)

    share_price = None
    if "share_price" in payload and payload["share_price"] is not None:
        share_price = _as_finite_float(payload["share_price"], "share_price")
        if share_price <= 0.0:
            raise ValueError("share_price must be positive")
    elif mode == "reverse":
        raise ValueError("share_price must be positive")

    revenue_growth = None
    if "revenue_growth" in payload and payload["revenue_growth"] is not None:
        if mode == "reverse":
            raise ValueError("revenue_growth is only used when mode is 'forward'")
        revenue_growth = _as_finite_float(payload["revenue_growth"], "revenue_growth")
        if revenue_growth <= -1.0:
            raise ValueError("revenue_growth must be greater than -1.0")
    elif mode == "forward":
        raise ValueError("revenue_growth is required in forward mode")

    raw_bounds = payload.get("growth_bounds", list(DEFAULT_GROWTH_BOUNDS))
    if not isinstance(raw_bounds, list) or len(raw_bounds) != 2:
        raise ValueError("growth_bounds must be a [min_growth, max_growth] pair")
    low = _as_finite_float(raw_bounds[0], "growth_bounds[0]")
    high = _as_finite_float(raw_bounds[1], "growth_bounds[1]")
    if low <= -1.0 or low >= high or high > 10.0:
        raise ValueError("growth_bounds must satisfy -1.0 < min_growth < max_growth <= 10.0")

    raw_sens = payload.get("sensitivity")
    if raw_sens is None:
        dr_deltas = list(DEFAULT_DISCOUNT_RATE_DELTAS)
        tm_deltas = list(DEFAULT_TERMINAL_MARGIN_DELTAS)
    else:
        if not isinstance(raw_sens, dict):
            raise ValueError("sensitivity must be a JSON object")
        bad_sens = sorted(set(raw_sens) - ALLOWED_SENSITIVITY_KEYS)
        if bad_sens:
            raise ValueError(f"unknown sensitivity field(s): {', '.join(bad_sens)}")
        raw_dr = raw_sens.get("discount_rate_deltas", list(DEFAULT_DISCOUNT_RATE_DELTAS))
        raw_tm = raw_sens.get("terminal_margin_deltas", list(DEFAULT_TERMINAL_MARGIN_DELTAS))
        if not isinstance(raw_dr, list) or not raw_dr:
            raise ValueError("discount_rate_deltas must be a non-empty list")
        if not isinstance(raw_tm, list) or not raw_tm:
            raise ValueError("terminal_margin_deltas must be a non-empty list")
        dr_deltas = [_as_finite_float(d, "discount_rate_deltas") for d in raw_dr]
        tm_deltas = [_as_finite_float(d, "terminal_margin_deltas") for d in raw_tm]

    return {
        "mode": mode,
        "share_price": share_price,
        "revenue_growth": revenue_growth,
        "diluted_shares": diluted_shares,
        "net_debt": net_debt,
        "other_claims": other_claims,
        "non_operating_assets": non_operating_assets,
        "base_revenue": base_revenue,
        "fcf_margins": fcf_margins,
        "terminal_fcf_margin": terminal_fcf_margin,
        "discount_rate": discount_rate,
        "forecast_years": forecast_years,
        "terminal_growth": terminal_growth,
        "discounting": discounting,
        "growth_bounds": (low, high),
        "discount_rate_deltas": dr_deltas,
        "terminal_margin_deltas": tm_deltas,
    }


def _round_opt(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def _build_sensitivity(cfg: dict[str, Any]) -> dict[str, Any]:
    discount_rates = [cfg["discount_rate"] + d for d in cfg["discount_rate_deltas"]]
    terminal_margins = [
        cfg["terminal_fcf_margin"] + d for d in cfg["terminal_margin_deltas"]
    ]
    rows = []
    for r in discount_rates:
        cells = []
        for m_term in terminal_margins:
            cell: dict[str, Any] = {
                "terminal_margin_pct": round(m_term * 100.0, 2),
            }
            if r <= cfg["terminal_growth"] or r <= 0.0 or r >= 1.0:
                if cfg["mode"] == "reverse":
                    cell["implied_revenue_cagr_pct"] = None
                else:
                    cell["equity_value_per_share"] = None
                cell["terminal_value_share_of_ev_pct"] = None
                cell["note"] = "discount_rate must exceed terminal_growth and lie in (0, 1)"
            elif m_term <= 0.0 or m_term > 1.0:
                if cfg["mode"] == "reverse":
                    cell["implied_revenue_cagr_pct"] = None
                else:
                    cell["equity_value_per_share"] = None
                cell["terminal_value_share_of_ev_pct"] = None
                cell["note"] = "terminal_fcf_margin must lie in (0, 1]"
            elif cfg["mode"] == "reverse":
                try:
                    g, res = solve_implied_growth(
                        share_price=cfg["share_price"],
                        base_revenue=cfg["base_revenue"],
                        fcf_margins=cfg["fcf_margins"],
                        terminal_fcf_margin=m_term,
                        discount_rate=r,
                        terminal_growth=cfg["terminal_growth"],
                        diluted_shares=cfg["diluted_shares"],
                        net_debt=cfg["net_debt"],
                        other_claims=cfg["other_claims"],
                        non_operating_assets=cfg["non_operating_assets"],
                        discounting=cfg["discounting"],
                        growth_bounds=cfg["growth_bounds"],
                    )
                    cell["implied_revenue_cagr_pct"] = round(g * 100.0, 2)
                    tv_s = res["terminal_value_share_of_ev"]
                    cell["terminal_value_share_of_ev_pct"] = (
                        None if tv_s is None else round(tv_s * 100.0, 2)
                    )
                except ValueError as exc:
                    cell["implied_revenue_cagr_pct"] = None
                    cell["terminal_value_share_of_ev_pct"] = None
                    cell["note"] = str(exc)
            else:
                res = evaluate_dcf(
                    base_revenue=cfg["base_revenue"],
                    revenue_growth=cfg["revenue_growth"],
                    fcf_margins=cfg["fcf_margins"],
                    terminal_fcf_margin=m_term,
                    discount_rate=r,
                    terminal_growth=cfg["terminal_growth"],
                    diluted_shares=cfg["diluted_shares"],
                    net_debt=cfg["net_debt"],
                    other_claims=cfg["other_claims"],
                    non_operating_assets=cfg["non_operating_assets"],
                    discounting=cfg["discounting"],
                )
                cell["equity_value_per_share"] = round(res["equity_value_per_share"], 2)
                tv_s = res["terminal_value_share_of_ev"]
                cell["terminal_value_share_of_ev_pct"] = (
                    None if tv_s is None else round(tv_s * 100.0, 2)
                )
            cells.append(cell)
        rows.append(
            {
                "discount_rate_pct": round(r * 100.0, 2),
                "cells": cells,
            }
        )

    return {
        "metric": (
            "implied_revenue_cagr_pct"
            if cfg["mode"] == "reverse"
            else "equity_value_per_share"
        ),
        "varies": "discount_rate and terminal_fcf_margin (explicit fcf_margins held fixed)",
        "discount_rates_pct": [round(r * 100.0, 2) for r in discount_rates],
        "terminal_margins_pct": [round(m * 100.0, 2) for m in terminal_margins],
        "rows": rows,
    }


def run_analysis(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate inputs, run reverse or forward DCF plus sensitivity, and format output."""
    cfg = _parse_inputs(payload)

    if cfg["mode"] == "reverse":
        solved_g, res = solve_implied_growth(
            share_price=cfg["share_price"],
            base_revenue=cfg["base_revenue"],
            fcf_margins=cfg["fcf_margins"],
            terminal_fcf_margin=cfg["terminal_fcf_margin"],
            discount_rate=cfg["discount_rate"],
            terminal_growth=cfg["terminal_growth"],
            diluted_shares=cfg["diluted_shares"],
            net_debt=cfg["net_debt"],
            other_claims=cfg["other_claims"],
            non_operating_assets=cfg["non_operating_assets"],
            discounting=cfg["discounting"],
            growth_bounds=cfg["growth_bounds"],
        )
        market_cap = cfg["share_price"] * cfg["diluted_shares"]
        bridge = {
            "market_cap": round(market_cap, 2),
            "net_debt": round(cfg["net_debt"], 2),
            "other_claims": round(cfg["other_claims"], 2),
            "non_operating_assets": round(cfg["non_operating_assets"], 2),
            "enterprise_value": round(res["enterprise_value"], 2),
            "equity_value": round(res["equity_value"], 2),
            "equity_value_per_share": round(res["equity_value_per_share"], 2),
        }
        headline = {
            "implied_revenue_cagr": round(solved_g, 6),
            "implied_revenue_cagr_pct": round(solved_g * 100.0, 2),
        }
    else:
        res = evaluate_dcf(
            base_revenue=cfg["base_revenue"],
            revenue_growth=cfg["revenue_growth"],
            fcf_margins=cfg["fcf_margins"],
            terminal_fcf_margin=cfg["terminal_fcf_margin"],
            discount_rate=cfg["discount_rate"],
            terminal_growth=cfg["terminal_growth"],
            diluted_shares=cfg["diluted_shares"],
            net_debt=cfg["net_debt"],
            other_claims=cfg["other_claims"],
            non_operating_assets=cfg["non_operating_assets"],
            discounting=cfg["discounting"],
        )
        bridge = {
            "enterprise_value": round(res["enterprise_value"], 2),
            "net_debt": round(cfg["net_debt"], 2),
            "other_claims": round(cfg["other_claims"], 2),
            "non_operating_assets": round(cfg["non_operating_assets"], 2),
            "equity_value": round(res["equity_value"], 2),
            "equity_value_per_share": round(res["equity_value_per_share"], 2),
        }
        if cfg["share_price"] is not None:
            diff = res["equity_value_per_share"] - cfg["share_price"]
            bridge["share_price"] = round(cfg["share_price"], 2)
            bridge["value_minus_price"] = round(diff, 2)
            bridge["value_vs_price_pct"] = round(diff / cfg["share_price"] * 100.0, 2)
        headline = {
            "revenue_growth": round(cfg["revenue_growth"], 6),
            "revenue_growth_pct": round(cfg["revenue_growth"] * 100.0, 2),
        }

    tv_share = res["terminal_value_share_of_ev"]
    schedule_out = [
        {
            "year": row["year"],
            "discount_period": round(row["discount_period"], 2),
            "revenue": round(row["revenue"], 2),
            "fcf_margin_pct": round(row["fcf_margin"] * 100.0, 2),
            "fcf": round(row["fcf"], 2),
            "discount_factor": round(row["discount_factor"], 6),
            "pv_fcf": round(row["pv_fcf"], 2),
        }
        for row in res["explicit_schedule"]
    ]

    output: dict[str, Any] = {
        "mode": cfg["mode"],
        "discounting": cfg["discounting"],
        **headline,
        "valuation_bridge": bridge,
        "pv_explicit_fcf": round(res["pv_explicit_fcf"], 2),
        "terminal_fcf": round(res["terminal_fcf"], 2),
        "terminal_value_undiscounted": round(res["terminal_value_undiscounted"], 2),
        "pv_terminal_value": round(res["pv_terminal_value"], 2),
        "terminal_value_share_of_ev": _round_opt(tv_share, 6),
        "terminal_value_share_of_ev_pct": (
            None if tv_share is None else round(tv_share * 100.0, 2)
        ),
        "explicit_schedule": schedule_out,
        "sensitivity": _build_sensitivity(cfg),
    }
    return output


def main(argv: list[str] | None = None) -> int:
    args = sys.argv if argv is None else argv
    if len(args) > 2:
        sys.exit("Error: usage: reverse_dcf.py [input.json]")
    try:
        if len(args) == 2:
            raw = Path(args[1]).read_text(encoding="utf-8")
        else:
            raw = sys.stdin.read()
        payload = json.loads(raw)
        result = run_analysis(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        sys.exit(f"Error: {exc}")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
