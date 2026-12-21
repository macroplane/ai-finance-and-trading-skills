"""Comparable company analysis: dilution, EV, calendarisation, multiples, implied value, and OLS check.

Reads a subject company and peers (JSON from a file path argument or stdin) and writes
structured comps outputs, peer quartiles, subject implied prices, optional OLS growth
regression, and analytical warnings to stdout. Stdlib only; no network I/O; rounds at output.

Published formulas and sources:
1. Diluted Shares (Treasury Stock & If-Converted Methods) — FASB ASC 260-10-45; valuation
   conventions for RSUs and convertible parity per Rosenbaum & Pearl (2020), "Investment
   Banking" (3rd ed., Wiley, Ch. 1):
   - ITM options/warrants (price > strike): net_shares = count - count * strike / price; else 0.
   - RSUs: added in full (valuation convention; omits ASC 260 unrecognized-comp proceeds).
   - Convertibles: when price > conversion_price AND treat_as == "equity", add
     face_value / conversion_price to diluted shares and subtract face_value from debt;
     otherwise leave in debt and add 0 shares (never double-counted).
2. Equity Value & Enterprise Value — Rosenbaum & Pearl (2020, Ch. 1); IFRS 16 vs US GAAP
   ASC 842 lease consistency per Damodaran (2019), "Leases, Debt and Value":
   - equity_value = price * diluted_shares
   - ev_bridge = (total_debt - converted_debt) + preferred_equity + noncontrolling_interest
                 + (lease_liabilities if ebitda_before_lease_expense else 0) - cash_and_investments
   - enterprise_value = equity_value + ev_bridge
3. Calendarisation — Rosenbaum & Pearl (2020, Ch. 1):
   - For fiscal_year_end_month m in 1..12 and target_calendar_month T in 1..12:
       months_fy1 = ((m - T - 1) % 12) + 1; months_fy2 = 12 - months_fy1
       metric_cal = (months_fy1 / 12) * fy1 + (months_fy2 / 12) * fy2
4. Multiples: EV/Sales, EV/EBITDA, EV/EBIT (null with reason if denominator <= 0 or EV <= 0);
   P/E = equity_value / cal_net_income or price / cal_eps (null with reason if earnings <= 0).
   Forward ebitda and ebit are optional: leave them out or pass null when no source supplies
   them and EV/EBITDA and EV/EBIT are withheld for that company. Never pass zero for unknown.
5. Peer Quartiles — Hyndman & Fan (1996), "Sample Quantiles in Statistical Packages",
   The American Statistician, 50(4), 361-365, Definition 7 (linear interpolation, R type=7 /
   NumPy linear / Excel QUARTILE.INC): h = (n - 1) * p; q(p) = x_lo + (h - lo) * (x_hi - x_lo).
6. Bivariate OLS (EV/Sales on revenue_growth) — Wooldridge (2020), "Introductory Econometrics"
   (7th ed., Ch. 2): slope = S_xy / S_xx; intercept = y_bar - slope * x_bar;
   R^2 = S_xy^2 / (S_xx * S_yy). Warns when regression peer count < 6.
"""

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import sys

ALLOWED_TOP = {
    "currency", "unit", "target_calendar_month", "run_growth_regression",
    "as_of_date", "subject", "peers",
}
REQUIRED_CO = {
    "name", "price", "basic_shares", "cash_and_investments", "total_debt",
    "preferred_equity", "noncontrolling_interest", "lease_liabilities",
    "ebitda_before_lease_expense", "fiscal_year_end_month", "fy1", "fy2",
}
ALLOWED_CO = REQUIRED_CO | {"dilutive_securities", "revenue_growth", "ebitda_margin", "estimate_date"}
ALLOWED_DIL = {"options", "warrants", "rsus", "convertibles"}
ALLOWED_FY = {"revenue", "ebitda", "ebit", "net_income", "eps"}
MULTIPLE_KEYS = ("ev_sales", "ev_ebitda", "ev_ebit", "pe")

QUANT_4 = Decimal("0.0001")
MAX_ABS = Decimal("1e18")
TWELVE = Decimal(12)
EXTREME_MULTIPLE = Decimal(100)
STALE_ESTIMATE_DAYS = 90
QUARTILE_METHOD = "linear_interpolation_hyndman_fan_type_7"


def _dec(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{name} must be a finite number")
    try:
        d = value if isinstance(value, Decimal) else Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not d.is_finite():
        raise ValueError(f"{name} must be finite (not NaN or Inf)")
    if abs(d) > MAX_ABS:
        raise ValueError(f"{name} exceeds supported magnitude (1e18)")
    return d


def _month(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= 12):
        raise ValueError(f"{name} must be an integer between 1 and 12")
    return value


def _iso_date(value, name):
    if not isinstance(value, str):
        raise ValueError(f"{name} must be an ISO date string (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a valid ISO date (YYYY-MM-DD)") from exc


def _out(value):
    return None if value is None else float(value.quantize(QUANT_4, rounding=ROUND_HALF_UP))


def _check_obj(raw, label, allowed, required=()):
    if not isinstance(raw, dict):
        raise ValueError(f"{label} must be an object")
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise ValueError(f"Unknown field(s) in {label}: {', '.join(unknown)}")
    missing = sorted(set(required) - set(raw))
    if missing:
        raise ValueError(f"Missing required field(s) in {label}: {', '.join(missing)}")


def _parse_fy(raw, label):
    _check_obj(raw, label, ALLOWED_FY, ("revenue",))
    has_ni, has_eps = raw.get("net_income") is not None, raw.get("eps") is not None
    if has_ni == has_eps:
        raise ValueError(f"{label} must specify exactly one of net_income or eps")
    basis = "net_income" if has_ni else "eps"
    parsed = {
        "revenue": _dec(raw["revenue"], f"{label}.revenue"),
        # A forward EBITDA or EBIT that no source supplies is left out or null, never zero:
        # the multiples that need it are then withheld for this company.
        "ebitda": None if raw.get("ebitda") is None else _dec(raw["ebitda"], f"{label}.ebitda"),
        "ebit": None if raw.get("ebit") is None else _dec(raw["ebit"], f"{label}.ebit"),
        "earnings_basis": basis,
        basis: _dec(raw[basis], f"{label}.{basis}"),
    }
    if parsed["revenue"] < 0:
        raise ValueError(f"{label}.revenue must be nonnegative")
    return parsed


def _parse_dilutive(raw, label, total_debt):
    if raw is None:
        return {"options": [], "warrants": [], "rsus": Decimal(0), "convertibles": []}
    _check_obj(raw, f"{label}.dilutive_securities", ALLOWED_DIL)

    def parse_tranches(key):
        items = raw.get(key, [])
        if not isinstance(items, list):
            raise ValueError(f"{label}.dilutive_securities.{key} must be a list")
        out = []
        for idx, item in enumerate(items):
            il = f"{label}.dilutive_securities.{key}[{idx}]"
            if not isinstance(item, dict) or set(item) != {"count", "strike"}:
                raise ValueError(f"{il} must have exactly 'count' and 'strike'")
            cnt, stk = _dec(item["count"], f"{il}.count"), _dec(item["strike"], f"{il}.strike")
            if cnt < 0 or stk < 0:
                raise ValueError(f"{il} count and strike must be nonnegative")
            out.append({"count": cnt, "strike": stk})
        return out

    rsus = _dec(raw.get("rsus", 0), f"{label}.dilutive_securities.rsus")
    if rsus < 0:
        raise ValueError(f"{label}.dilutive_securities.rsus must be nonnegative")
    convs_raw = raw.get("convertibles", [])
    if not isinstance(convs_raw, list):
        raise ValueError(f"{label}.dilutive_securities.convertibles must be a list")
    convs, face_sum = [], Decimal(0)
    for idx, item in enumerate(convs_raw):
        il = f"{label}.dilutive_securities.convertibles[{idx}]"
        if not isinstance(item, dict) or set(item) != {"face_value", "conversion_price", "treat_as"}:
            raise ValueError(f"{il} must have exactly 'face_value', 'conversion_price', and 'treat_as'")
        face, cpx = _dec(item["face_value"], f"{il}.face_value"), _dec(item["conversion_price"], f"{il}.conversion_price")
        if face <= 0 or cpx <= 0:
            raise ValueError(f"{il} face_value and conversion_price must be positive")
        if item["treat_as"] not in ("equity", "debt"):
            raise ValueError(f"{il}.treat_as must be 'equity' or 'debt'")
        face_sum += face
        convs.append({"face_value": face, "conversion_price": cpx, "treat_as": item["treat_as"]})
    if face_sum > total_debt:
        raise ValueError(f"{label} convertible face_value sum exceeds total_debt (include convertibles in total_debt)")
    return {"options": parse_tranches("options"), "warrants": parse_tranches("warrants"),
            "rsus": rsus, "convertibles": convs}


def _parse_company(raw, label):
    _check_obj(raw, label, ALLOWED_CO, REQUIRED_CO)
    if not isinstance(raw["name"], str) or not raw["name"].strip():
        raise ValueError(f"{label}.name must be a non-empty string")
    if not isinstance(raw["ebitda_before_lease_expense"], bool):
        raise ValueError(f"{label}.ebitda_before_lease_expense must be a boolean")
    price, basic = _dec(raw["price"], f"{label}.price"), _dec(raw["basic_shares"], f"{label}.basic_shares")
    if price <= 0 or basic <= 0:
        raise ValueError(f"{label}.price and {label}.basic_shares must be positive")
    nonneg = {}
    for k in ("cash_and_investments", "total_debt", "preferred_equity",
              "noncontrolling_interest", "lease_liabilities"):
        v = _dec(raw[k], f"{label}.{k}")
        if v < 0:
            raise ValueError(f"{label}.{k} must be nonnegative")
        nonneg[k] = v
    fy1, fy2 = _parse_fy(raw["fy1"], f"{label}.fy1"), _parse_fy(raw["fy2"], f"{label}.fy2")
    if fy1["earnings_basis"] != fy2["earnings_basis"]:
        raise ValueError(f"{label} must use the same earnings field (net_income or eps) in fy1 and fy2")
    return {
        "name": raw["name"].strip(), "price": price, "basic_shares": basic, **nonneg,
        "ebitda_before_lease_expense": raw["ebitda_before_lease_expense"],
        "fiscal_year_end_month": _month(raw["fiscal_year_end_month"], f"{label}.fiscal_year_end_month"),
        "dilutive_securities": _parse_dilutive(raw.get("dilutive_securities"), label, nonneg["total_debt"]),
        "fy1": fy1, "fy2": fy2,
        "revenue_growth_input": None if raw.get("revenue_growth") is None else _dec(raw["revenue_growth"], f"{label}.revenue_growth"),
        "ebitda_margin_input": None if raw.get("ebitda_margin") is None else _dec(raw["ebitda_margin"], f"{label}.ebitda_margin"),
        "estimate_date": None if raw.get("estimate_date") is None else _iso_date(raw["estimate_date"], f"{label}.estimate_date"),
    }


def compute_dilution_and_ev(company, warnings):
    name, price, dil = company["name"], company["price"], company["dilutive_securities"]
    tsm = lambda trs: sum((t["count"] - t["count"] * t["strike"] / price for t in trs if price > t["strike"]), Decimal(0))
    opt_sh, war_sh, rsu_sh = tsm(dil["options"]), tsm(dil["warrants"]), dil["rsus"]

    conv_sh, conv_removed = Decimal(0), Decimal(0)
    for idx, c in enumerate(dil["convertibles"]):
        itm = price > c["conversion_price"]
        if itm and c["treat_as"] == "equity":
            conv_sh += c["face_value"] / c["conversion_price"]
            conv_removed += c["face_value"]
        elif not itm and c["treat_as"] == "equity":
            warnings.append(f"{name}: convertible[{idx}] flagged equity is out-of-the-money "
                            f"(price {_out(price)} <= conversion_price {_out(c['conversion_price'])}); left in debt.")
        elif itm and c["treat_as"] == "debt":
            warnings.append(f"{name}: convertible[{idx}] is in-the-money "
                            f"(price {_out(price)} > conversion_price {_out(c['conversion_price'])}) "
                            "but flagged debt; left in debt at face value.")
    if conv_sh > 0:
        warnings.append(f"{name}: convertible(s) treated as equity under if-converted method; "
                        "verify P/E earnings include after-tax convertible interest add-back (ASC 260-10-45).")

    diluted = company["basic_shares"] + opt_sh + war_sh + rsu_sh + conv_sh
    eq = price * diluted
    adj_debt = company["total_debt"] - conv_removed
    lease_ev = company["lease_liabilities"] if company["ebitda_before_lease_expense"] else Decimal(0)
    bridge = adj_debt + company["preferred_equity"] + company["noncontrolling_interest"] + lease_ev - company["cash_and_investments"]
    return {
        "option_net_shares": opt_sh, "warrant_net_shares": war_sh, "rsu_shares": rsu_sh,
        "convertible_shares": conv_sh, "diluted_shares": diluted, "equity_value": eq,
        "adjusted_debt": adj_debt, "converted_debt_removed": conv_removed, "lease_in_ev": lease_ev,
        "ev_bridge": bridge, "enterprise_value": eq + bridge,
    }


def calendarise(company, target_month):
    m = company["fiscal_year_end_month"]
    m1 = ((m - target_month - 1) % 12) + 1
    m2 = 12 - m1
    w1, w2 = Decimal(m1) / TWELVE, Decimal(m2) / TWELVE
    fy1, fy2 = company["fy1"], company["fy2"]
    basis = fy1["earnings_basis"]
    blend = lambda k: None if fy1[k] is None or fy2[k] is None else w1 * fy1[k] + w2 * fy2[k]
    return {
        "fiscal_year_end_month": m, "target_calendar_month": target_month,
        "months_fy1": m1, "months_fy2": m2, "weight_fy1": w1, "weight_fy2": w2,
        "revenue": blend("revenue"), "ebitda": blend("ebitda"), "ebit": blend("ebit"),
        "earnings_basis": basis,
        "net_income": blend("net_income") if basis == "net_income" else None,
        "eps": blend("eps") if basis == "eps" else None,
    }


def compute_company_metrics(company, target_month, as_of_date, warnings):
    name = company["name"]
    if as_of_date is not None and company["estimate_date"] is not None:
        age = (as_of_date - company["estimate_date"]).days
        if age > STALE_ESTIMATE_DAYS:
            warnings.append(f"{name}: estimate_date ({company['estimate_date'].isoformat()}) is {age} days "
                            f"older than as_of_date ({as_of_date.isoformat()}); estimates may be stale.")
        elif age < 0:
            warnings.append(f"{name}: estimate_date ({company['estimate_date'].isoformat()}) is after "
                            f"as_of_date ({as_of_date.isoformat()}).")

    val, cal = compute_dilution_and_ev(company, warnings), calendarise(company, target_month)
    ev, eq = val["enterprise_value"], val["equity_value"]

    rev_g = company["revenue_growth_input"]
    if rev_g is None and company["fy1"]["revenue"] > 0:
        rev_g = (company["fy2"]["revenue"] - company["fy1"]["revenue"]) / company["fy1"]["revenue"]
    derived_m = cal["ebitda"] / cal["revenue"] if cal["ebitda"] is not None and cal["revenue"] > 0 else None
    margin = company["ebitda_margin_input"] if company["ebitda_margin_input"] is not None else derived_m
    if company["ebitda_margin_input"] is not None and derived_m is not None and abs(margin - derived_m) > Decimal("0.05"):
        warnings.append(f"{name}: supplied ebitda_margin ({_out(margin)}) differs by >500 bps from "
                        f"calendarised EBITDA/Revenue ({_out(derived_m)}); verify GAAP vs adjusted consistency.")
    if rev_g is not None and rev_g > Decimal("2.0"):
        warnings.append(f"{name}: revenue_growth ({_out(rev_g)}) exceeds 200%; verify decimal input (e.g. 0.15 for 15%).")
    if margin is not None and margin > Decimal("1.0"):
        warnings.append(f"{name}: ebitda_margin ({_out(margin)}) exceeds 100%; verify decimal input (e.g. 0.25 for 25%).")

    def ev_mult(denom, lbl):
        if denom is None:
            reason = f"Forward {lbl} not supplied for both fiscal years"
            warnings.append(f"{name}: EV/{lbl} is null ({reason}).")
            return None, reason
        if denom <= 0:
            reason = f"Calendarised {lbl} is zero or negative"
            warnings.append(f"{name}: EV/{lbl} is null ({reason}).")
            return None, reason
        if ev <= 0:
            reason = "Enterprise value is zero or negative"
            warnings.append(f"{name}: EV/{lbl} is null ({reason}).")
            return None, reason
        ratio = ev / denom
        if ratio > EXTREME_MULTIPLE:
            warnings.append(f"{name}: EV/{lbl} is extreme ({_out(ratio)}x) due to a small denominator.")
        return ratio, None

    if cal["earnings_basis"] == "net_income":
        if cal["net_income"] <= 0:
            pe, pe_reason = None, "Calendarised net income is zero or negative"
            warnings.append(f"{name}: P/E is null ({pe_reason}).")
        else:
            pe, pe_reason = eq / cal["net_income"], None
    else:
        if cal["eps"] <= 0:
            pe, pe_reason = None, "Calendarised EPS is zero or negative"
            warnings.append(f"{name}: P/E is null ({pe_reason}).")
        else:
            pe, pe_reason = company["price"] / cal["eps"], None
    if pe is not None and pe > EXTREME_MULTIPLE:
        warnings.append(f"{name}: P/E is extreme ({_out(pe)}x) due to near-zero earnings.")

    return {
        "raw": company, "val": val, "cal": cal, "revenue_growth": rev_g, "ebitda_margin": margin,
        "multiples_raw": {
            "ev_sales": ev_mult(cal["revenue"], "Sales"),
            "ev_ebitda": ev_mult(cal["ebitda"], "EBITDA"),
            "ev_ebit": ev_mult(cal["ebit"], "EBIT"),
            "pe": (pe, pe_reason),
        },
    }


def linear_quantile(sorted_vals, p):
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return sorted_vals[0]
    h = Decimal(n - 1) * Decimal(str(p))
    lo = int(h)
    hi = lo if h == lo else lo + 1
    return sorted_vals[lo] + (h - Decimal(lo)) * (sorted_vals[hi] - sorted_vals[lo])


def summarize_values(values):
    valid = sorted(v for v in values if v is not None)
    cnt, excl = len(valid), len(values) - len(valid)
    if cnt == 0:
        return {"count_used": 0, "excluded_count": excl, "min": None, "q1": None, "median": None, "q3": None, "max": None}
    return {
        "count_used": cnt, "excluded_count": excl, "min": valid[0],
        "q1": linear_quantile(valid, "0.25"), "median": linear_quantile(valid, "0.50"),
        "q3": linear_quantile(valid, "0.75"), "max": valid[-1],
    }


def compute_implied_subject_values(subject, peer_stats, warnings):
    val, cal, price = subject["val"], subject["cal"], subject["raw"]["price"]
    diluted, bridge = val["diluted_shares"], val["ev_bridge"]
    convs = subject["raw"]["dilutive_securities"]["convertibles"]
    out = {}

    def check_bridge_warnings(metric_key, stat_name, imp_eq, imp_px):
        if imp_eq <= 0:
            warnings.append(f"Subject implied equity value at {metric_key} {stat_name} is non-positive "
                            f"({_out(imp_eq)}); equity has a zero floor under limited liability.")
        for idx, c in enumerate(convs):
            if (price > c["conversion_price"]) != (imp_px > c["conversion_price"]):
                warnings.append(f"Subject implied price at {metric_key} {stat_name} ({_out(imp_px)}) crosses "
                                f"convertible[{idx}] conversion_price ({_out(c['conversion_price'])}); static dilution may shift.")

    for mkey, denom, dlbl in (("ev_sales", cal["revenue"], "revenue"),
                              ("ev_ebitda", cal["ebitda"], "EBITDA"),
                              ("ev_ebit", cal["ebit"], "EBIT")):
        stats = peer_stats[mkey]
        if stats["count_used"] == 0:
            out[mkey] = {"available": False, "reason": f"No peers have a valid {mkey} multiple"}
        elif denom is None:
            out[mkey] = {"available": False, "reason": f"Subject forward {dlbl} not supplied for both fiscal years"}
        elif denom <= 0:
            reason = f"Subject calendarised {dlbl} is zero or negative"
            warnings.append(f"Implied valuation via {mkey} unavailable ({reason}).")
            out[mkey] = {"available": False, "reason": reason}
        else:
            levels = {}
            for sname in ("q1", "median", "q3"):
                mult = stats[sname]
                imp_ev = mult * denom
                imp_eq = imp_ev - bridge
                imp_px = imp_eq / diluted
                check_bridge_warnings(mkey, sname, imp_eq, imp_px)
                levels[sname] = {
                    "peer_multiple": _out(mult), "implied_enterprise_value": _out(imp_ev),
                    "implied_equity_value": _out(imp_eq), "implied_price_per_share": _out(imp_px),
                    "vs_current_price": _out((imp_px / price) - Decimal(1)),
                }
            out[mkey] = {"available": True, **levels}

    pe_stats = peer_stats["pe"]
    basis = cal["earnings_basis"]
    earn = cal["net_income"] if basis == "net_income" else cal["eps"]
    if pe_stats["count_used"] == 0:
        out["pe"] = {"available": False, "reason": "No peers have a valid pe multiple"}
    elif earn <= 0:
        reason = f"Subject calendarised {basis} is zero or negative"
        warnings.append(f"Implied valuation via pe unavailable ({reason}).")
        out["pe"] = {"available": False, "reason": reason}
    else:
        levels = {}
        for sname in ("q1", "median", "q3"):
            mult = pe_stats[sname]
            imp_eq, imp_px = (mult * earn, (mult * earn) / diluted) if basis == "net_income" else (mult * earn * diluted, mult * earn)
            check_bridge_warnings("pe", sname, imp_eq, imp_px)
            levels[sname] = {
                "peer_multiple": _out(mult), "implied_equity_value": _out(imp_eq),
                "implied_price_per_share": _out(imp_px), "vs_current_price": _out((imp_px / price) - Decimal(1)),
            }
        out["pe"] = {"available": True, **levels}
    return out


def compute_growth_regression(subject, peers, warnings):
    pairs = [(p["revenue_growth"], p["multiples_raw"]["ev_sales"][0])
             for p in peers if p["multiples_raw"]["ev_sales"][0] is not None and p["revenue_growth"] is not None]
    n = len(pairs)
    if n < 6:
        warnings.append(f"Growth-adjusted OLS regression uses {n} peer(s) (< 6); "
                        "slope, intercept and R^2 have low statistical reliability.")
    if n < 2:
        return {"available": False, "peer_count": n,
                "reason": "At least 2 peers with valid EV/Sales and revenue_growth are required for OLS"}

    xs, ys = [p[0] for p in pairs], [p[1] for p in pairs]
    x_bar, y_bar = sum(xs) / Decimal(n), sum(ys) / Decimal(n)
    s_xx = sum((x - x_bar) ** 2 for x in xs)
    s_xy = sum((x - x_bar) * (y - y_bar) for x, y in pairs)
    s_yy = sum((y - y_bar) ** 2 for y in ys)
    if s_xx == 0:
        warnings.append("Growth-adjusted OLS unavailable: all peers have identical revenue_growth.")
        return {"available": False, "peer_count": n, "reason": "Zero variance in peer revenue_growth; OLS slope is undefined"}

    slope = s_xy / s_xx
    intercept = y_bar - slope * x_bar
    if s_yy == 0:
        r_sq = None
        warnings.append("Growth-adjusted OLS: zero variance in peer EV/Sales; R^2 is undefined.")
    else:
        r_sq = (s_xy * s_xy) / (s_xx * s_yy)
        if r_sq < Decimal("0.30"):
            warnings.append(f"Growth-adjusted OLS R^2 is low ({_out(r_sq)}); "
                            "revenue growth alone explains little of peer EV/Sales dispersion.")
    if slope < 0:
        warnings.append(f"Growth-adjusted OLS slope is negative ({_out(slope)}); "
                        "check for profitability differences or outliers in peers.")

    subj_g = subject["revenue_growth"]
    subj_actual = subject["multiples_raw"]["ev_sales"][0]
    fitted = residual = imp_ev = imp_eq = imp_px = vs_curr = None
    if subj_g is not None:
        if subj_g < min(xs) or subj_g > max(xs):
            warnings.append(f"Subject revenue_growth ({_out(subj_g)}) is outside the peer range "
                            f"[{_out(min(xs))}, {_out(max(xs))}]; OLS fitted multiple is an extrapolation.")
        fitted = intercept + slope * subj_g
        residual = None if subj_actual is None else subj_actual - fitted
        if fitted <= 0:
            warnings.append(f"Growth-adjusted OLS fitted EV/Sales for subject is non-positive ({_out(fitted)}); implied price omitted.")
        elif subject["cal"]["revenue"] > 0:
            imp_ev = fitted * subject["cal"]["revenue"]
            imp_eq = imp_ev - subject["val"]["ev_bridge"]
            imp_px = imp_eq / subject["val"]["diluted_shares"]
            vs_curr = (imp_px / subject["raw"]["price"]) - Decimal(1)
            if imp_eq <= 0:
                warnings.append(f"Subject implied equity value from growth regression is non-positive ({_out(imp_eq)}); "
                                "equity has a zero floor under limited liability.")

    return {
        "available": True, "peer_count": n, "slope": _out(slope), "intercept": _out(intercept),
        "r_squared": _out(r_sq), "subject_revenue_growth": _out(subj_g),
        "subject_actual_ev_sales": _out(subj_actual), "subject_fitted_ev_sales": _out(fitted),
        "subject_residual_ev_sales": _out(residual), "subject_implied_enterprise_value": _out(imp_ev),
        "subject_implied_equity_value": _out(imp_eq), "subject_implied_price_per_share": _out(imp_px),
        "subject_vs_current_price": _out(vs_curr),
    }


def _format_company(entry):
    raw, val, cal = entry["raw"], entry["val"], entry["cal"]
    return {
        "name": raw["name"], "price": _out(raw["price"]),
        "ebitda_before_lease_expense": raw["ebitda_before_lease_expense"],
        "shares": {
            "basic_shares": _out(raw["basic_shares"]), "option_net_shares": _out(val["option_net_shares"]),
            "warrant_net_shares": _out(val["warrant_net_shares"]), "rsu_shares": _out(val["rsu_shares"]),
            "convertible_shares": _out(val["convertible_shares"]), "diluted_shares": _out(val["diluted_shares"]),
        },
        "valuation": {
            "equity_value": _out(val["equity_value"]), "adjusted_debt": _out(val["adjusted_debt"]),
            "converted_debt_removed": _out(val["converted_debt_removed"]),
            "preferred_equity": _out(raw["preferred_equity"]),
            "noncontrolling_interest": _out(raw["noncontrolling_interest"]),
            "lease_in_ev": _out(val["lease_in_ev"]), "cash_and_investments": _out(raw["cash_and_investments"]),
            "ev_bridge": _out(val["ev_bridge"]), "enterprise_value": _out(val["enterprise_value"]),
        },
        "calendarised": {
            "fiscal_year_end_month": cal["fiscal_year_end_month"],
            "target_calendar_month": cal["target_calendar_month"],
            "months_fy1": cal["months_fy1"], "months_fy2": cal["months_fy2"],
            "weight_fy1": _out(cal["weight_fy1"]), "weight_fy2": _out(cal["weight_fy2"]),
            "revenue": _out(cal["revenue"]), "ebitda": _out(cal["ebitda"]), "ebit": _out(cal["ebit"]),
            "earnings_basis": cal["earnings_basis"],
            "net_income": _out(cal["net_income"]), "eps": _out(cal["eps"]),
        },
        "operating_metrics": {
            "revenue_growth": _out(entry["revenue_growth"]), "ebitda_margin": _out(entry["ebitda_margin"]),
        },
        "multiples": {k: {"value": _out(v), "reason": r} for k, (v, r) in entry["multiples_raw"].items()},
    }


def _format_stats(stats):
    return {
        "count_used": stats["count_used"], "excluded_count": stats["excluded_count"],
        "min": _out(stats["min"]), "q1": _out(stats["q1"]), "median": _out(stats["median"]),
        "q3": _out(stats["q3"]), "max": _out(stats["max"]),
    }


def analyze(payload):
    _check_obj(payload, "Input", ALLOWED_TOP, ("currency", "unit", "subject", "peers"))
    if not isinstance(payload["currency"], str) or not payload["currency"].strip():
        raise ValueError("currency must be a non-empty string")
    if not isinstance(payload["unit"], str) or not payload["unit"].strip():
        raise ValueError("unit must be a non-empty string")

    target_month = _month(payload.get("target_calendar_month", 12), "target_calendar_month")
    run_reg = payload.get("run_growth_regression", True)
    if not isinstance(run_reg, bool):
        raise ValueError("run_growth_regression must be a boolean")
    as_of_date = None if payload.get("as_of_date") is None else _iso_date(payload["as_of_date"], "as_of_date")
    if not isinstance(payload["peers"], list) or len(payload["peers"]) == 0:
        raise ValueError("peers must be a non-empty list of peer company objects")

    subj_p = _parse_company(payload["subject"], "subject")
    peers_p = [_parse_company(p, f"peers[{i}]") for i, p in enumerate(payload["peers"])]

    warnings = []
    subject = compute_company_metrics(subj_p, target_month, as_of_date, warnings)
    peers = [compute_company_metrics(p, target_month, as_of_date, warnings) for p in peers_p]

    if len({subj_p["ebitda_before_lease_expense"]} | {p["ebitda_before_lease_expense"] for p in peers_p}) > 1:
        warnings.append("Mixed lease accounting across peer group (ebitda_before_lease_expense varies); "
                        "IFRS 16 and US GAAP ASC 842 EV/EBITDA multiples are not strictly comparable.")

    peer_stats = {}
    for k in MULTIPLE_KEYS:
        st = summarize_values([p["multiples_raw"][k][0] for p in peers])
        peer_stats[k] = st
        if st["count_used"] == 0:
            warnings.append(f"Peer statistics for {k}: 0 valid peers.")
        elif st["count_used"] < 4:
            warnings.append(f"Peer statistics for {k}: only {st['count_used']} valid peer(s); "
                            "quartiles and medians are sensitive to single-peer moves.")

    growth_st = summarize_values([p["revenue_growth"] for p in peers])
    margin_st = summarize_values([p["ebitda_margin"] for p in peers])
    for metric_name, val_s, st in (("revenue_growth", subject["revenue_growth"], growth_st),
                                   ("ebitda_margin", subject["ebitda_margin"], margin_st)):
        if st["count_used"] >= 2 and val_s is not None and (
            val_s < st["min"] or val_s > st["max"] or abs(val_s - st["median"]) > Decimal("0.10")
        ):
            warnings.append(f"Subject {metric_name} ({_out(val_s)}) diverges materially from "
                            f"peer median ({_out(st['median'])}); headline multiples may not be comparable.")

    return {
        "currency": payload["currency"].strip(),
        "unit": payload["unit"].strip(),
        "target_calendar_month": target_month,
        "quartile_method": QUARTILE_METHOD,
        "subject": _format_company(subject),
        "peers": [_format_company(p) for p in peers],
        "peer_statistics": {
            "multiples": {k: _format_stats(peer_stats[k]) for k in MULTIPLE_KEYS},
            "operating_metrics": {
                "revenue_growth": _format_stats(growth_st),
                "ebitda_margin": _format_stats(margin_st),
            },
        },
        "implied_subject_valuation": compute_implied_subject_values(subject, peer_stats, warnings),
        "growth_regression": compute_growth_regression(subject, peers, warnings) if run_reg else None,
        "warnings": warnings,
    }


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        sys.exit("Invalid input: pass at most one JSON file path or pipe JSON on stdin")
    try:
        raw_text = Path(args[0]).read_text(encoding="utf-8") if len(args) == 1 else sys.stdin.read()
        if not raw_text.strip():
            raise ValueError("Empty input; provide a JSON object via file argument or stdin")
        result = analyze(json.loads(raw_text, parse_float=Decimal))
    except (OSError, json.JSONDecodeError, ValueError, InvalidOperation) as exc:
        sys.exit(f"Invalid input: {exc}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
