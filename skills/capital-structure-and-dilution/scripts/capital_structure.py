"""Analyze capital structure, leverage, maturity wall, cash runway, and equity dilution.

Reads a JSON object (file path argument or stdin) describing share count, dilutive
securities, debt instruments, liquidity, trailing earnings/interest, quarterly cash
flows, and optional share-count/SBC/buyback history. Writes structured JSON (including
`warnings`) to stdout. Python 3.9+ standard library only, no network I/O, rounds only
at output.

Conventions and primary-source formulas:
1. Treasury Stock Method (FASB ASC 260-10-45; Street fully diluted equity convention):
   For each option/warrant tranche (count N, strike K) at price P > 0:
     net_shares = N * (1 - K / P)  if P > K  else 0
   Unvested RSUs/PSUs have zero exercise price and add 1:1 (GAAP diluted EPS under
   ASC 260-10-45 also includes average unrecognized compensation cost in assumed
   repurchase proceeds; market-value diluted share counts omit that offset).

2. Convertible Securities (if-converted parity test; FASB ASC 260-10-45 & ASU 2020-06):
   For each convertible (face F, conversion price C, coupon r) at price P > 0:
     conversion_shares = F / C  if P > C  else 0
     interest_saved_pretax = F * (r / 100)  if P > C  else 0
   Assumes full share settlement when strictly in the money (P > C). Net-share
   settlement and capped-call overlays are evaluated separately from indenture terms.

3. Leverage, Seniority, Interest Profile, and Coverage (corporate credit; post-ASC 842 /
   IFRS 16 lease inclusion):
     funded_debt = sum(debt.amount); total_debt = funded_debt + lease_liabilities
     net_debt = total_debt - cash  (unrestricted cash only; restricted cash excluded)
     total_debt_to_ebitda = total_debt / ebitda  (null if ebitda <= 0)
     net_debt_to_ebitda   = net_debt / ebitda    (null if ebitda <= 0)
     ebit_to_interest     = ebit / interest_expense      (null if interest_expense == 0)
     ebitda_to_interest   = ebitda / interest_expense    (null if interest_expense == 0)
     weighted_avg_rate_pct = sum(amount * rate_pct) / funded_debt  (null if funded_debt == 0)
     floating_share_pct    = (floating_debt / funded_debt) * 100   (null if funded_debt == 0)

4. Maturity Wall Liquidity (annual buckets):
   For each maturity year Y:
     revolver_available = undrawn_revolver  if revolver_maturity_year > Y  else 0
     cumulative_fcf     = max(0, annualized_fcf) * max(0, Y - as_of_year)
     liquidity_available = cash + revolver_available + cumulative_fcf
     headroom_or_shortfall = liquidity_available - cumulative_maturing_through_Y

5. Cash Burn, Runway, and Equity Raise Sizing:
   FCF_q = operating_cash_flow_q - capex_q (capex as nonnegative outflow).
   avg_monthly_burn = max(0, -avg_quarterly_fcf / 3); runway_months = cash / avg_monthly_burn.
   High burn dispersion flags n >= 2 with mixed-sign quarters or sample_std / |mean| > 0.50.
   funding_needed = max(0, avg_monthly_burn * target_runway_months - cash).

6. Annualized Net Dilution & SBC / Buybacks:
   years = (end_date - start_date).days / 365.25
   annualized_net_dilution_pct = ((end_shares / start_shares) ** (1 / years) - 1) * 100
   sbc_pct_of_revenue = (sbc / revenue) * 100  (null if revenue == 0).
"""

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import sys

ALLOWED_TOP_KEYS = {
    "price", "basic_shares", "as_of_year", "options", "warrants", "rsus",
    "convertibles", "price_ladder_multipliers", "debt", "cash", "restricted_cash",
    "undrawn_revolver", "revolver_maturity_year", "ebitda", "ebit", "interest_expense",
    "lease_liabilities", "quarterly_cash_flows", "target_runway_months",
    "raise_discount_pct", "share_count_history", "buybacks", "sbc", "revenue",
}
REQUIRED_TOP_KEYS = {
    "price", "basic_shares", "cash", "ebitda", "ebit", "interest_expense",
    "quarterly_cash_flows",
}
DEFAULT_LADDER = [Decimal("0.5"), Decimal("0.75"), Decimal("1.0"), Decimal("1.5"), Decimal("2.0")]
QUANT_2, QUANT_4 = Decimal("0.01"), Decimal("0.0001")
MAX_ABS, DAYS_PER_YEAR, DISPERSION_CV_THRESHOLD = Decimal("1e18"), Decimal("365.25"), Decimal("0.50")


def _dec(value, name, *, positive=False, nonnegative=False, max_val=None):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{name} must be a finite number")
    try:
        num = value if isinstance(value, Decimal) else Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not num.is_finite():
        raise ValueError(f"{name} must be finite (not NaN or Inf)")
    if abs(num) > MAX_ABS:
        raise ValueError(f"{name} exceeds supported magnitude (1e18)")
    if positive and num <= 0:
        raise ValueError(f"{name} must be positive")
    if nonnegative and num < 0:
        raise ValueError(f"{name} must be nonnegative")
    if max_val is not None and num > max_val:
        raise ValueError(f"{name} cannot exceed {max_val}")
    return num


def _int(value, name, *, min_val=1900, max_val=2200):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < min_val or value > max_val:
        raise ValueError(f"{name} must be between {min_val} and {max_val}")
    return value


def _check_obj(item, label, allowed, required):
    if not isinstance(item, dict):
        raise ValueError(f"{label} must be an object")
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise ValueError(f"Unknown field(s) in {label}: {', '.join(unknown)}")
    missing = sorted(required - set(item))
    if missing:
        raise ValueError(f"Missing required field(s) in {label}: {', '.join(missing)}")


def _str(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _r2(val):
    return None if val is None else float(val.quantize(QUANT_2, rounding=ROUND_HALF_UP))


def _r4(val):
    return None if val is None else float(val.quantize(QUANT_4, rounding=ROUND_HALF_UP))


def _parse_tranches(raw, label):
    if not isinstance(raw, list):
        raise ValueError(f"{label} must be a list")
    out = []
    for i, item in enumerate(raw):
        tag = f"{label}[{i}]"
        _check_obj(item, tag, {"name", "count", "strike"}, {"count", "strike"})
        out.append({
            "name": _str(item.get("name", f"{label}_{i + 1}"), f"{tag}.name"),
            "count": _dec(item["count"], f"{tag}.count", nonnegative=True),
            "strike": _dec(item["strike"], f"{tag}.strike", nonnegative=True),
        })
    return out


def _parse_convertibles(raw):
    if not isinstance(raw, list):
        raise ValueError("convertibles must be a list")
    out = []
    for i, item in enumerate(raw):
        tag = f"convertibles[{i}]"
        _check_obj(item, tag, {"name", "face", "conversion_price", "coupon_pct"}, {"face", "conversion_price"})
        out.append({
            "name": _str(item.get("name", f"convertible_{i + 1}"), f"{tag}.name"),
            "face": _dec(item["face"], f"{tag}.face", nonnegative=True),
            "conversion_price": _dec(item["conversion_price"], f"{tag}.conversion_price", positive=True),
            "coupon_pct": _dec(item.get("coupon_pct", 0), f"{tag}.coupon_pct", nonnegative=True, max_val=Decimal("100")),
        })
    return out


def _parse_debt(raw):
    if not isinstance(raw, list):
        raise ValueError("debt must be a list")
    fields = {"name", "amount", "maturity_year", "rate_pct", "rate_type", "secured"}
    out = []
    for i, item in enumerate(raw):
        tag = f"debt[{i}]"
        _check_obj(item, tag, fields, fields)
        if item["rate_type"] not in ("fixed", "floating"):
            raise ValueError(f"{tag}.rate_type must be 'fixed' or 'floating'")
        if not isinstance(item["secured"], bool):
            raise ValueError(f"{tag}.secured must be a boolean")
        out.append({
            "name": _str(item["name"], f"{tag}.name"),
            "amount": _dec(item["amount"], f"{tag}.amount", nonnegative=True),
            "maturity_year": _int(item["maturity_year"], f"{tag}.maturity_year"),
            "rate_pct": _dec(item["rate_pct"], f"{tag}.rate_pct", nonnegative=True, max_val=Decimal("100")),
            "rate_type": item["rate_type"],
            "secured": item["secured"],
        })
    return out


def _parse_quarters(raw):
    if not isinstance(raw, list) or not raw:
        raise ValueError("quarterly_cash_flows must be a non-empty list")
    out = []
    for i, item in enumerate(raw):
        tag = f"quarterly_cash_flows[{i}]"
        _check_obj(item, tag, {"period", "operating_cash_flow", "capex"}, {"operating_cash_flow", "capex"})
        out.append({
            "period": _str(item.get("period", f"Q{i + 1}"), f"{tag}.period"),
            "operating_cash_flow": _dec(item["operating_cash_flow"], f"{tag}.operating_cash_flow"),
            "capex": _dec(item["capex"], f"{tag}.capex", nonnegative=True),
        })
    return out


def _parse_share_history(raw):
    if raw is None:
        return None
    fields = {"start_date", "start_shares", "end_date", "end_shares"}
    _check_obj(raw, "share_count_history", fields, fields)
    for key in ("start_date", "end_date"):
        if not isinstance(raw[key], str):
            raise ValueError(f"share_count_history.{key} must be an ISO date string (YYYY-MM-DD)")
    try:
        start_dt, end_dt = date.fromisoformat(raw["start_date"]), date.fromisoformat(raw["end_date"])
    except ValueError as exc:
        raise ValueError("share_count_history dates must use YYYY-MM-DD format") from exc
    if end_dt <= start_dt:
        raise ValueError("share_count_history.end_date must be after start_date")
    return {
        "start_date": start_dt,
        "end_date": end_dt,
        "start_shares": _dec(raw["start_shares"], "share_count_history.start_shares", positive=True),
        "end_shares": _dec(raw["end_shares"], "share_count_history.end_shares", positive=True),
    }


def _dilution_at_price(price, basic_shares, options, warrants, rsus, convertibles):
    opt = sum((t["count"] * (Decimal(1) - t["strike"] / price) for t in options if price > t["strike"]), Decimal(0))
    war = sum((t["count"] * (Decimal(1) - t["strike"] / price) for t in warrants if price > t["strike"]), Decimal(0))
    conv, interest_saved, face_conv = Decimal(0), Decimal(0), Decimal(0)
    for c in convertibles:
        if price > c["conversion_price"] and c["face"] > 0:
            conv += c["face"] / c["conversion_price"]
            interest_saved += c["face"] * c["coupon_pct"] / Decimal(100)
            face_conv += c["face"]
    diluted = basic_shares + rsus + opt + war + conv
    inc = diluted - basic_shares
    return {
        "price": price, "basic_shares": basic_shares, "rsu_shares": rsus,
        "option_net_shares": opt, "warrant_net_shares": war, "convertible_shares": conv,
        "fully_diluted_shares": diluted, "incremental_shares": inc,
        "dilution_pct": (inc / basic_shares) * Decimal(100),
        "ownership_dilution_pct": (inc / diluted) * Decimal(100),
        "basic_market_cap": basic_shares * price, "diluted_market_cap": diluted * price,
        "converted_face": face_conv, "converted_interest_saved": interest_saved,
    }


def _fmt_dilution(row, *, mult=None):
    out = {"price_multiplier": _r4(mult)} if mult is not None else {}
    out["price"] = _r2(row["price"])
    if mult is None:
        out["basic_shares"] = _r4(row["basic_shares"])
    out.update({
        "rsu_shares": _r4(row["rsu_shares"]), "option_net_shares": _r4(row["option_net_shares"]),
        "warrant_net_shares": _r4(row["warrant_net_shares"]), "convertible_shares": _r4(row["convertible_shares"]),
        "fully_diluted_shares": _r4(row["fully_diluted_shares"]), "incremental_shares": _r4(row["incremental_shares"]),
        "dilution_pct": _r2(row["dilution_pct"]), "ownership_dilution_pct": _r2(row["ownership_dilution_pct"]),
    })
    if mult is None:
        out["basic_market_cap"] = _r2(row["basic_market_cap"])
    out["diluted_market_cap"] = _r2(row["diluted_market_cap"])
    if mult is None:
        out["converted_face"] = _r2(row["converted_face"])
    out["converted_interest_saved"] = _r2(row["converted_interest_saved"])
    return out


def compute_dilution(price, basic_shares, options, warrants, rsus, convertibles, ladder_mults, warnings):
    curr = _dilution_at_price(price, basic_shares, options, warrants, rsus, convertibles)
    if curr["convertible_shares"] > 0:
        warnings.append(
            "In-the-money convertible(s) are included in fully diluted shares at current price; "
            "exclude converted principal from net debt when building an enterprise value bridge."
        )
    ladder = [
        _fmt_dilution(_dilution_at_price(price * m, basic_shares, options, warrants, rsus, convertibles), mult=m)
        for m in ladder_mults
    ]
    return {"current": _fmt_dilution(curr), "ladder": ladder}, curr


def compute_leverage_and_debt(
    debt, cash, restricted_cash, lease_liabilities, ebitda, ebit, interest_expense, warnings
):
    funded_debt = sum((d["amount"] for d in debt), Decimal(0))
    total_debt = funded_debt + lease_liabilities
    net_debt = total_debt - cash
    secured_debt = sum((d["amount"] for d in debt if d["secured"]), Decimal(0))
    floating_debt = sum((d["amount"] for d in debt if d["rate_type"] == "floating"), Decimal(0))

    if funded_debt > 0:
        wavg_rate = sum((d["amount"] * d["rate_pct"] for d in debt), Decimal(0)) / funded_debt
        floating_share = (floating_debt / funded_debt) * Decimal(100)
        secured_share = (secured_debt / funded_debt) * Decimal(100)
        run_rate_int = sum((d["amount"] * d["rate_pct"] / Decimal(100) for d in debt), Decimal(0))
        shock_100bps = floating_debt * Decimal("0.01")
    else:
        wavg_rate = floating_share = secured_share = None
        run_rate_int = shock_100bps = Decimal(0)

    if ebitda > 0:
        td_ebitda, nd_ebitda = total_debt / ebitda, net_debt / ebitda
    else:
        td_ebitda = nd_ebitda = None
        warnings.append(
            f"Trailing EBITDA is non-positive ({_r2(ebitda)}); total_debt_to_ebitda and "
            "net_debt_to_ebitda are not meaningful and set to null."
        )

    if interest_expense > 0:
        ebit_int, ebitda_int = ebit / interest_expense, ebitda / interest_expense
        if ebit_int < Decimal(1):
            warnings.append(f"Trailing EBIT does not cover interest expense (EBIT/interest = {_r2(ebit_int)}x).")
    else:
        ebit_int = ebitda_int = None
        warnings.append(
            "interest_expense is 0 despite funded debt; coverage ratios are null "
            "(check capitalized interest or zero-coupon debt)." if funded_debt > 0
            else "interest_expense is 0; interest coverage ratios are undefined and set to null."
        )

    if lease_liabilities > 0 and ebitda > 0:
        warnings.append(
            "total_debt includes lease_liabilities; verify whether trailing EBITDA deducts "
            "operating lease rent (US GAAP ASC 842) or excludes it (IFRS 16)."
        )
    if funded_debt > 0 and interest_expense > 0 and abs(run_rate_int - interest_expense) / interest_expense > Decimal("0.35"):
        warnings.append(
            f"Run-rate debt schedule interest ({_r2(run_rate_int)}) differs by more than 35% from "
            f"trailing interest_expense ({_r2(interest_expense)}); check recent issuances, "
            "repayments, floating-rate resets, or PIK/capitalized interest."
        )

    leverage = {
        "funded_debt": _r2(funded_debt), "lease_liabilities": _r2(lease_liabilities),
        "total_debt": _r2(total_debt), "unrestricted_cash": _r2(cash),
        "restricted_cash": _r2(restricted_cash), "net_debt": _r2(net_debt),
        "funded_net_debt": _r2(funded_debt - cash),
        "total_debt_to_ebitda": _r2(td_ebitda), "net_debt_to_ebitda": _r2(nd_ebitda),
        "ebit_to_interest": _r2(ebit_int), "ebitda_to_interest": _r2(ebitda_int),
    }
    debt_profile = {
        "weighted_avg_rate_pct": _r2(wavg_rate), "floating_debt": _r2(floating_debt),
        "fixed_debt": _r2(funded_debt - floating_debt), "floating_share_pct": _r2(floating_share),
        "secured_debt": _r2(secured_debt), "unsecured_debt": _r2(funded_debt - secured_debt),
        "secured_share_pct": _r2(secured_share),
        "annual_run_rate_interest": _r2(run_rate_int), "floating_rate_shock_100bps": _r2(shock_100bps),
    }
    return leverage, debt_profile


def compute_cash_flow_and_runway(
    quarters, cash, price, basic_mcap, diluted_mcap, current_diluted, target_months, discount_pct, warnings
):
    n = len(quarters)
    if n < 4:
        warnings.append(
            f"Only {n} quarter(s) of cash flow provided; annualized FCF and burn runway are "
            "extrapolated from a partial year and may be distorted by seasonality."
        )
    fcfs = [q["operating_cash_flow"] - q["capex"] for q in quarters]
    q_rows = [
        {"period": q["period"], "operating_cash_flow": _r2(q["operating_cash_flow"]), "capex": _r2(q["capex"]), "fcf": _r2(f)}
        for q, f in zip(quarters, fcfs)
    ]
    trailing_fcf = sum(fcfs, Decimal(0))
    avg_q_fcf = trailing_fcf / Decimal(n)
    annualized_fcf = avg_q_fcf * Decimal(4)
    is_burning = avg_q_fcf < 0
    avg_monthly_burn = (-avg_q_fcf / Decimal(3)) if is_burning else Decimal(0)
    runway = (cash / avg_monthly_burn) if is_burning else None
    min_fcf, max_fcf = min(fcfs), max(fcfs)
    fcf_range = max_fcf - min_fcf
    worst_q_runway = (cash / (-min_fcf / Decimal(3))) if min_fcf < 0 else None

    if n >= 2:
        std_dev = (sum(((x - avg_q_fcf) ** 2 for x in fcfs), Decimal(0)) / Decimal(n - 1)).sqrt()
        cv = (std_dev / abs(avg_q_fcf)) if avg_q_fcf != 0 else None
        high_disp = (min_fcf < 0 < max_fcf) or (cv is not None and cv > DISPERSION_CV_THRESHOLD) or (avg_q_fcf == 0 and fcf_range > 0)
    else:
        cv, high_disp = None, False

    # Dispersion is a burn warning only when a quarter actually burned cash.
    burn_disp = high_disp and min_fcf < 0
    if burn_disp:
        warnings.append(
            "Quarterly free cash flow varies widely across reported quarters; average burn and "
            "runway may mask working-capital swings, seasonality, or accelerating cash burn."
        )
    elif high_disp:
        warnings.append(
            "Quarterly free cash flow varies widely across reported quarters, all of them positive: "
            "no cash burn is implied, but trailing and annualised free cash flow may rest on "
            "working-capital swings, seasonality, or one-off receipts."
        )
    if is_burning and runway is not None and runway < Decimal(12):
        warnings.append(
            f"Unrestricted cash runway is under 12 months ({_r2(runway)} months); "
            "check going-concern disclosures and near-term financing needs."
        )

    funding_needed = max(Decimal(0), avg_monthly_burn * target_months - cash) if is_burning else Decimal(0)
    issue_price = price * (Decimal(1) - discount_pct / Decimal(100))
    new_shares = funding_needed / issue_price
    post_raise_dil = (new_shares / (current_diluted + new_shares)) * Decimal(100) if funding_needed > 0 else Decimal(0)

    cf_out = {
        "quarters_count": n, "quarterly_fcf": q_rows,
        "trailing_fcf": _r2(trailing_fcf), "annualized_fcf": _r2(annualized_fcf),
        "avg_quarterly_fcf": _r2(avg_q_fcf), "is_burning": is_burning,
        "avg_monthly_burn": _r2(avg_monthly_burn), "runway_months": _r2(runway),
        "worst_quarter_runway_months": _r2(worst_q_runway),
        "quarterly_fcf_range": _r2(fcf_range), "quarterly_fcf_cv": _r4(cv),
        "high_burn_dispersion": burn_disp,
    }
    raise_out = {
        "target_runway_months": _r2(target_months), "raise_discount_pct": _r2(discount_pct),
        "issue_price": _r2(issue_price), "funding_needed": _r2(funding_needed),
        "raise_pct_of_basic_market_cap": _r2((funding_needed / basic_mcap) * Decimal(100)),
        "raise_pct_of_diluted_market_cap": _r2((funding_needed / diluted_mcap) * Decimal(100)),
        "new_shares_issued": _r4(new_shares), "post_raise_dilution_pct": _r2(post_raise_dil),
    }
    return cf_out, raise_out, annualized_fcf


def compute_maturity_wall(
    debt, as_of_year, cash, undrawn_revolver, revolver_maturity_year, annualized_fcf, warnings
):
    by_year = {}
    for d in debt:
        if d["amount"] > 0:
            entry = by_year.setdefault(d["maturity_year"], [Decimal(0), Decimal(0)])
            entry[0] += d["amount"]
            if d["secured"]:
                entry[1] += d["amount"]

    pos_fcf, cumulative = max(Decimal(0), annualized_fcf), Decimal(0)
    wall, shortfalls, past_due, same_year_rev = [], [], [], False

    for year in sorted(by_year):
        maturing, secured_mat = by_year[year]
        cumulative += maturing
        if year < as_of_year:
            past_due.append(year)
        years_ahead = max(0, year - as_of_year)
        if undrawn_revolver > 0 and revolver_maturity_year == year:
            same_year_rev = True
        rev_avail = (
            undrawn_revolver
            if (undrawn_revolver > 0 and revolver_maturity_year is not None and revolver_maturity_year > year)
            else Decimal(0)
        )
        cum_fcf = pos_fcf * Decimal(years_ahead)
        liquidity = cash + rev_avail + cum_fcf
        headroom = liquidity - cumulative
        if headroom < 0:
            shortfalls.append(year)
        wall.append({
            "year": year, "years_ahead": years_ahead,
            "maturing_amount": _r2(maturing), "secured_maturing": _r2(secured_mat),
            "cumulative_maturing": _r2(cumulative), "revolver_available": _r2(rev_avail),
            "cumulative_fcf_contribution": _r2(cum_fcf), "liquidity_available": _r2(liquidity),
            "headroom_or_shortfall": _r2(headroom), "has_shortfall": headroom < 0,
        })

    if past_due:
        warnings.append(
            f"Debt schedule includes past-due maturity year(s) before as_of_year ({as_of_year}): "
            + ", ".join(str(y) for y in past_due) + "."
        )
    if same_year_rev:
        warnings.append(
            f"Undrawn revolver matures in {revolver_maturity_year}, the same year as scheduled debt "
            "maturities; excluded from year-end liquidity (check exact maturity dates and springing maturities)."
        )
    if shortfalls:
        warnings.append(
            "Maturity wall liquidity shortfall before refinancing in year(s): "
            + ", ".join(str(y) for y in shortfalls) + "."
        )
    return wall


def compute_history_and_sbc(share_history, sbc, revenue, buybacks, basic_mcap, annualized_fcf, warnings):
    hist_out = None
    if share_history is not None:
        days = (share_history["end_date"] - share_history["start_date"]).days
        years = Decimal(days) / DAYS_PER_YEAR
        ratio = share_history["end_shares"] / share_history["start_shares"]
        if days < 180:
            warnings.append(
                f"share_count_history spans only {days} days; annualized net dilution rate is sensitive to timing."
            )
        hist_out = {
            "start_date": share_history["start_date"].isoformat(),
            "end_date": share_history["end_date"].isoformat(),
            "days": days, "years": _r4(years),
            "total_share_change_pct": _r2((ratio - Decimal(1)) * Decimal(100)),
            "annualized_net_dilution_pct": _r2(((ratio.ln() / years).exp() - Decimal(1)) * Decimal(100)),
        }

    sbc_rev_pct = None
    if sbc is not None and revenue is not None:
        if revenue > 0:
            sbc_rev_pct = (sbc / revenue) * Decimal(100)
        else:
            warnings.append("revenue is 0; sbc_pct_of_revenue is undefined and set to null.")

    return {
        "share_count_history": hist_out,
        "sbc": _r2(sbc), "revenue": _r2(revenue), "sbc_pct_of_revenue": _r2(sbc_rev_pct),
        "sbc_pct_of_basic_market_cap": _r2((sbc / basic_mcap) * Decimal(100)) if sbc is not None else None,
        "fcf_less_sbc": _r2(annualized_fcf - sbc) if sbc is not None else None,
        "buybacks": _r2(buybacks),
        "buyback_yield_pct": _r2((buybacks / basic_mcap) * Decimal(100)) if buybacks is not None else None,
        "net_buybacks_after_sbc": _r2(buybacks - sbc) if (buybacks is not None and sbc is not None) else None,
        "sbc_offset_by_buybacks_pct": _r2((buybacks / sbc) * Decimal(100)) if (buybacks is not None and sbc is not None and sbc > 0) else None,
    }


def analyze(payload):
    _check_obj(payload, "input", ALLOWED_TOP_KEYS, REQUIRED_TOP_KEYS)
    price = _dec(payload["price"], "price", positive=True)
    basic_shares = _dec(payload["basic_shares"], "basic_shares", positive=True)
    cash = _dec(payload["cash"], "cash", nonnegative=True)
    restricted_cash = _dec(payload.get("restricted_cash", 0), "restricted_cash", nonnegative=True)
    undrawn_revolver = _dec(payload.get("undrawn_revolver", 0), "undrawn_revolver", nonnegative=True)

    rev_mat_raw = payload.get("revolver_maturity_year")
    if undrawn_revolver > 0 and rev_mat_raw is None:
        raise ValueError("revolver_maturity_year is required when undrawn_revolver > 0")
    rev_mat_year = _int(rev_mat_raw, "revolver_maturity_year") if rev_mat_raw is not None else None

    ebitda = _dec(payload["ebitda"], "ebitda")
    ebit = _dec(payload["ebit"], "ebit")
    interest_expense = _dec(payload["interest_expense"], "interest_expense", nonnegative=True)
    lease_liabilities = _dec(payload.get("lease_liabilities", 0), "lease_liabilities", nonnegative=True)
    rsus = _dec(payload.get("rsus", 0), "rsus", nonnegative=True)
    target_months = _dec(payload.get("target_runway_months", 24), "target_runway_months", positive=True)
    discount_pct = _dec(payload.get("raise_discount_pct", 0), "raise_discount_pct", nonnegative=True, max_val=Decimal("99"))

    options = _parse_tranches(payload.get("options", []), "options")
    warrants = _parse_tranches(payload.get("warrants", []), "warrants")
    convertibles = _parse_convertibles(payload.get("convertibles", []))
    debt = _parse_debt(payload.get("debt", []))
    quarters = _parse_quarters(payload["quarterly_cash_flows"])
    share_history = _parse_share_history(payload.get("share_count_history"))

    as_of_raw = payload.get("as_of_year")
    if debt and as_of_raw is None:
        raise ValueError("as_of_year is required when debt instruments are provided")
    as_of_year = _int(as_of_raw, "as_of_year") if as_of_raw is not None else date.today().year

    ladder_raw = payload.get("price_ladder_multipliers")
    if ladder_raw is None:
        ladder_mults = DEFAULT_LADDER
    else:
        if not isinstance(ladder_raw, list) or not ladder_raw:
            raise ValueError("price_ladder_multipliers must be a non-empty list of positive numbers")
        ladder_mults = [_dec(v, f"price_ladder_multipliers[{i}]", positive=True) for i, v in enumerate(ladder_raw)]

    sbc = _dec(payload["sbc"], "sbc", nonnegative=True) if payload.get("sbc") is not None else None
    revenue = _dec(payload["revenue"], "revenue", nonnegative=True) if payload.get("revenue") is not None else None
    buybacks = _dec(payload["buybacks"], "buybacks", nonnegative=True) if payload.get("buybacks") is not None else None

    warnings = []
    dilution_out, curr_dil = compute_dilution(price, basic_shares, options, warrants, rsus, convertibles, ladder_mults, warnings)
    leverage_out, debt_profile_out = compute_leverage_and_debt(
        debt, cash, restricted_cash, lease_liabilities, ebitda, ebit, interest_expense, warnings
    )
    cf_out, raise_out, annualized_fcf = compute_cash_flow_and_runway(
        quarters, cash, price, curr_dil["basic_market_cap"], curr_dil["diluted_market_cap"],
        curr_dil["fully_diluted_shares"], target_months, discount_pct, warnings,
    )
    maturity_wall = compute_maturity_wall(debt, as_of_year, cash, undrawn_revolver, rev_mat_year, annualized_fcf, warnings)
    hist_sbc_out = compute_history_and_sbc(share_history, sbc, revenue, buybacks, curr_dil["basic_market_cap"], annualized_fcf, warnings)

    return {
        "as_of_year": as_of_year, "dilution": dilution_out, "leverage": leverage_out,
        "debt_profile": debt_profile_out, "maturity_wall": maturity_wall,
        "cash_flow_and_runway": cf_out, "equity_raise": raise_out,
        "historical_dilution_and_sbc": hist_sbc_out, "warnings": warnings,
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
