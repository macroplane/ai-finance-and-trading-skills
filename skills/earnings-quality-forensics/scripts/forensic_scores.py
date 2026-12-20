"""Compute Beneish M-score, Altman Z/Z''-score, Piotroski F-score, and Sloan accruals ratio.

Reads two consecutive fiscal years of financial statement line items (JSON from a file
path argument or stdin) and writes structured forensic screening metrics to stdout.
Uses Python standard library only and performs no network I/O. Rounds only at output.

Published formulas and sources:
1. Beneish M-score (8-variable probit model) — Beneish, M. D. (1999), "The Detection of
   Earnings Manipulation", Financial Analysts Journal, 55(5), 24-36; modern cash-flow
   TATA and long-term securities exclusion follow Beneish, Lee & Nichols (2013):
     M = -4.84 + 0.920*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI
         + 0.115*DEPI - 0.172*SGAI + 4.679*TATA - 0.327*LVGI
     DSRI = (Rec_t / Rev_t) / (Rec_{t-1} / Rev_{t-1})
     GMI  = ((Rev_{t-1} - COGS_{t-1}) / Rev_{t-1}) / ((Rev_t - COGS_t) / Rev_t)
     AQI  = (1 - (CA_t + PPE_t + Sec_t) / TA_t) / (1 - (CA_{t-1} + PPE_{t-1} + Sec_{t-1}) / TA_{t-1})
     SGI  = Rev_t / Rev_{t-1}
     DEPI = (Dep_{t-1} / (PPE_{t-1} + Dep_{t-1})) / (Dep_t / (PPE_t + Dep_t))
     SGAI = (SGA_t / Rev_t) / (SGA_{t-1} / Rev_{t-1})
     LVGI = ((CL_t + LTD_t) / TA_t) / ((CL_{t-1} + LTD_{t-1}) / TA_{t-1})
     TATA = (NetIncome_t - CFO_t) / TA_t
   Threshold: M > -1.78 flags elevated manipulation risk (in-sample 76% detection,
   17.5% false-positive rate in Beneish 1999).

2. Altman Z-score and Z''-score — Altman, E. I. (1968), "Financial Ratios, Discriminant
   Analysis and the Prediction of Corporate Bankruptcy", Journal of Finance, 23(4),
   589-609; Altman, Hartzell & Peck (1995), "Emerging Market Corporate Bonds—A Scoring
   System", Salomon Brothers; Altman, E. I. (2000), "Predicting Financial Distress of
   Companies: Revisiting the Z-Score and ZETA Models":
   - model="z_1968" (public manufacturers; X5 uses 1.0 per Altman 2000 vs 0.999 in 1968):
     Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
     X1 = (CA_t - CL_t)/TA_t, X2 = RE_t/TA_t, X3 = EBIT_t/TA_t,
     X4 = MarketValueEquity_t/TotalLiabilities_t, X5 = Rev_t/TA_t
     Zones: > 2.99 safe, 1.81..2.99 grey, < 1.81 distress.
   - model="z_double_prime_1995" (non-manufacturers / general / private):
     Z'' = 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4  (X4 uses BookValueEquity_t)
     Zones: > 2.60 safe, 1.10..2.60 grey, < 1.10 distress.
   - model="z_double_prime_em" (emerging markets; adds +3.25 so ~0 maps to D-rated bond):
     Z''_EM = 3.25 + 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4
     Zones: > 5.85 safe (BBB+ equivalent), 4.35..5.85 grey, < 4.35 distress.

3. Piotroski F-score (9 binary signals, 0-9) — Piotroski, J. D. (2000), "Value
   Investing: The Use of Historical Financial Statement Information to Separate Winners
   from Losers", Journal of Accounting Research, 38(Suppl.), 1-41:
   Profitability: roa (>0), cfo (>0), delta_roa (ROA_t > ROA_{t-1}), accrual (CFO_t > NI_t)
   Leverage/Liquidity/Funding: delta_lever (LEVER_t < LEVER_{t-1}, or 0 debt both years),
     delta_liquid (CR_t > CR_{t-1}), eq_offer (no equity issuance; uses explicit
     equity_issued flag if provided, else shares_t <= shares_{t-1})
   Operating efficiency: delta_margin (GM_t > GM_{t-1}), delta_turn (TURN_t > TURN_{t-1})
   Asset scaling: with two fiscal years only, uses ending total assets consistently for
   both years. Supply optional prior_beginning_total_assets (TA_{t-2}) to use Piotroski
   (2000) beginning-of-year assets for ROA/TURN and two-point average assets for LEVER.

4. Sloan Accruals Ratio — Sloan, R. G. (1996), "Do Stock Prices Fully Reflect
   Information in Accruals and Cash Flows About Future Earnings?", The Accounting
   Review, 71(3), 289-315; cash-flow formulation per Hribar & Collins (2002), "Errors
   in Estimating Accruals: Implications for Empirical Research", Journal of Accounting
   Research, 40(1), 105-134:
   - accruals_method="cash_flow" (default, avoids M&A/FX non-articulation):
     (NetIncome_t - CFO_t) / ((TA_{t-1} + TA_t) / 2)
   - accruals_method="balance_sheet" (Sloan 1996 eq. 1):
     ((dCA - dCash) - (dCL - dSTD - dTP) - Dep_t) / ((TA_{t-1} + TA_t) / 2)
   Screen bands (practitioner convention): > 0.10 high_accruals_flag, -0.10..0.10 normal,
   < -0.10 low_accruals_cash_backed.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import sys

ALLOWED_MODELS = {"z_1968", "z_double_prime_1995", "z_double_prime_em"}
ALLOWED_ACCRUALS_METHODS = {"cash_flow", "balance_sheet"}
ALLOWED_TOP_KEYS = {
    "model",
    "accruals_method",
    "prior",
    "current",
    "prior_beginning_total_assets",
}

REQUIRED_BOTH_YEARS = {
    "revenue",
    "cogs",
    "sga",
    "depreciation",
    "net_income",
    "receivables",
    "current_assets",
    "ppe",
    "total_assets",
    "current_liabilities",
    "long_term_debt",
    "shares_outstanding",
}
REQUIRED_CURRENT_EXTRA = {
    "ebit",
    "operating_cash_flow",
    "retained_earnings",
    "total_liabilities",
}
OPTIONAL_YEAR_NUMERIC = {
    "ebit",
    "operating_cash_flow",
    "retained_earnings",
    "total_liabilities",
    "long_term_securities",
    "market_value_of_equity",
    "book_value_of_equity",
    "cash",
    "short_term_debt",
    "taxes_payable",
}
ALLOWED_PRIOR_KEYS = REQUIRED_BOTH_YEARS | OPTIONAL_YEAR_NUMERIC
ALLOWED_CURRENT_KEYS = ALLOWED_PRIOR_KEYS | {"equity_issued"}

NONNEGATIVE_FIELDS = {
    "cogs",
    "sga",
    "depreciation",
    "receivables",
    "current_assets",
    "ppe",
    "long_term_debt",
    "long_term_securities",
    "cash",
    "short_term_debt",
    "taxes_payable",
}
STRICTLY_POSITIVE_FIELDS = {
    "revenue",
    "total_assets",
    "current_liabilities",
    "shares_outstanding",
    "market_value_of_equity",
}

QUANT_4 = Decimal("0.0001")
MAX_ABS = Decimal("1e18")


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
        raise ValueError(f"{name} exceeds supported magnitude (1e18)")
    return dec


def _out(value):
    return float(value.quantize(QUANT_4, rounding=ROUND_HALF_UP))


def _parse_year(raw, label, allowed_keys, required_keys):
    if not isinstance(raw, dict):
        raise ValueError(f"{label} must be an object containing fiscal-year line items")
    unknown = sorted(set(raw) - allowed_keys)
    if unknown:
        raise ValueError(f"Unknown field(s) in {label}: {', '.join(unknown)}")
    missing = sorted(required_keys - set(raw))
    if missing:
        raise ValueError(f"Missing required field(s) in {label}: {', '.join(missing)}")

    parsed = {}
    for key, val in raw.items():
        if key == "equity_issued":
            if not isinstance(val, bool):
                raise ValueError(f"{label}.equity_issued must be a boolean")
            parsed[key] = val
            continue
        dec = _to_decimal(val, f"{label}.{key}")
        if key in STRICTLY_POSITIVE_FIELDS and dec <= 0:
            raise ValueError(f"{label}.{key} must be positive")
        if key in NONNEGATIVE_FIELDS and dec < 0:
            raise ValueError(f"{label}.{key} must be nonnegative")
        if key == "total_liabilities":
            if label == "current" and dec <= 0:
                raise ValueError("current.total_liabilities must be positive")
            if label == "prior" and dec < 0:
                raise ValueError("prior.total_liabilities must be nonnegative")
        parsed[key] = dec

    parsed.setdefault("long_term_securities", Decimal(0))
    if "total_liabilities" in parsed and (
        parsed["current_liabilities"] + parsed["long_term_debt"] > parsed["total_liabilities"]
    ):
        raise ValueError(
            f"{label}.current_liabilities + {label}.long_term_debt cannot exceed "
            f"{label}.total_liabilities (exclude current portion of debt from long_term_debt)"
        )
    if "cash" in parsed and parsed["cash"] > parsed["current_assets"]:
        raise ValueError(f"{label}.cash cannot exceed {label}.current_assets")
    if (
        "short_term_debt" in parsed
        and "taxes_payable" in parsed
        and parsed["short_term_debt"] + parsed["taxes_payable"] > parsed["current_liabilities"]
    ):
        raise ValueError(
            f"{label}.short_term_debt + {label}.taxes_payable cannot exceed {label}.current_liabilities"
        )
    return parsed


def compute_beneish(prior, current):
    if prior["receivables"] == 0:
        raise ValueError("prior.receivables must be positive to compute Beneish DSRI")
    if prior["sga"] == 0:
        raise ValueError("prior.sga must be positive to compute Beneish SGAI")
    if current["depreciation"] == 0:
        raise ValueError("current.depreciation must be positive to compute Beneish DEPI")
    if prior["ppe"] + prior["depreciation"] == 0:
        raise ValueError(
            "prior.ppe + prior.depreciation must be positive to compute Beneish DEPI"
        )

    gm_prior = (prior["revenue"] - prior["cogs"]) / prior["revenue"]
    gm_curr = (current["revenue"] - current["cogs"]) / current["revenue"]
    if gm_prior <= 0 or gm_curr <= 0:
        raise ValueError(
            "Gross margin (revenue - cogs) must be positive in both years to compute Beneish GMI"
        )

    soft_prior = (
        prior["total_assets"]
        - prior["current_assets"]
        - prior["ppe"]
        - prior["long_term_securities"]
    )
    soft_curr = (
        current["total_assets"]
        - current["current_assets"]
        - current["ppe"]
        - current["long_term_securities"]
    )
    if soft_prior < 0:
        raise ValueError(
            "prior.current_assets + prior.ppe + prior.long_term_securities cannot exceed prior.total_assets"
        )
    if soft_curr < 0:
        raise ValueError(
            "current.current_assets + current.ppe + current.long_term_securities cannot exceed current.total_assets"
        )
    if soft_prior == 0:
        raise ValueError(
            "prior non-current non-PP&E soft assets must be positive to compute Beneish AQI"
        )

    dsri = (current["receivables"] / current["revenue"]) / (
        prior["receivables"] / prior["revenue"]
    )
    gmi = gm_prior / gm_curr
    aqi = (soft_curr / current["total_assets"]) / (soft_prior / prior["total_assets"])
    sgi = current["revenue"] / prior["revenue"]
    dep_rate_prior = prior["depreciation"] / (prior["ppe"] + prior["depreciation"])
    dep_rate_curr = current["depreciation"] / (current["ppe"] + current["depreciation"])
    depi = dep_rate_prior / dep_rate_curr
    sgai = (current["sga"] / current["revenue"]) / (prior["sga"] / prior["revenue"])
    lvgi = (
        (current["current_liabilities"] + current["long_term_debt"])
        / current["total_assets"]
    ) / (
        (prior["current_liabilities"] + prior["long_term_debt"]) / prior["total_assets"]
    )
    tata = (current["net_income"] - current["operating_cash_flow"]) / current[
        "total_assets"
    ]

    m_score = (
        Decimal("-4.84")
        + Decimal("0.920") * dsri
        + Decimal("0.528") * gmi
        + Decimal("0.404") * aqi
        + Decimal("0.892") * sgi
        + Decimal("0.115") * depi
        - Decimal("0.172") * sgai
        + Decimal("4.679") * tata
        - Decimal("0.327") * lvgi
    )
    threshold = Decimal("-1.78")
    flagged = m_score > threshold

    return {
        "m_score": _out(m_score),
        "threshold": float(threshold),
        "flagged": flagged,
        "classification": "elevated_manipulation_risk" if flagged else "not_flagged",
        "components": {
            "DSRI": _out(dsri),
            "GMI": _out(gmi),
            "AQI": _out(aqi),
            "SGI": _out(sgi),
            "DEPI": _out(depi),
            "SGAI": _out(sgai),
            "LVGI": _out(lvgi),
            "TATA": _out(tata),
        },
    }


def compute_altman(current, model):
    ta = current["total_assets"]
    tl = current["total_liabilities"]
    x1 = (current["current_assets"] - current["current_liabilities"]) / ta
    x2 = current["retained_earnings"] / ta
    x3 = current["ebit"] / ta

    if model == "z_1968":
        x4 = current["market_value_of_equity"] / tl
        x5 = current["revenue"] / ta
        score = (
            Decimal("1.2") * x1
            + Decimal("1.4") * x2
            + Decimal("3.3") * x3
            + Decimal("0.6") * x4
            + Decimal("1.0") * x5
        )
        safe_cut, distress_cut = Decimal("2.99"), Decimal("1.81")
        components = {
            "X1": _out(x1),
            "X2": _out(x2),
            "X3": _out(x3),
            "X4": _out(x4),
            "X5": _out(x5),
        }
    else:
        x4 = current["book_value_of_equity"] / tl
        base = (
            Decimal("6.56") * x1
            + Decimal("3.26") * x2
            + Decimal("6.72") * x3
            + Decimal("1.05") * x4
        )
        if model == "z_double_prime_1995":
            score = base
            safe_cut, distress_cut = Decimal("2.60"), Decimal("1.10")
        else:
            score = Decimal("3.25") + base
            safe_cut, distress_cut = Decimal("5.85"), Decimal("4.35")
        components = {
            "X1": _out(x1),
            "X2": _out(x2),
            "X3": _out(x3),
            "X4": _out(x4),
        }

    if score > safe_cut:
        zone = "safe"
    elif score >= distress_cut:
        zone = "grey"
    else:
        zone = "distress"

    return {
        "model": model,
        "score": _out(score),
        "zone": zone,
        "thresholds": {
            "safe_above": float(safe_cut),
            "distress_below": float(distress_cut),
        },
        "components": components,
    }


def compute_piotroski(prior, current, prior_beginning_total_assets=None):
    if prior_beginning_total_assets is not None:
        ta_t2 = prior_beginning_total_assets
        ta_t1 = prior["total_assets"]
        ta_t = current["total_assets"]
        roa_prior = prior["net_income"] / ta_t2
        roa_curr = current["net_income"] / ta_t1
        cfo_curr = current["operating_cash_flow"] / ta_t1
        lever_prior = prior["long_term_debt"] / ((ta_t2 + ta_t1) / Decimal(2))
        lever_curr = current["long_term_debt"] / ((ta_t1 + ta_t) / Decimal(2))
        turn_prior = prior["revenue"] / ta_t2
        turn_curr = current["revenue"] / ta_t1
        scaling = "piotroski_2000_beginning_and_average"
    else:
        roa_prior = prior["net_income"] / prior["total_assets"]
        roa_curr = current["net_income"] / current["total_assets"]
        cfo_curr = current["operating_cash_flow"] / current["total_assets"]
        lever_prior = prior["long_term_debt"] / prior["total_assets"]
        lever_curr = current["long_term_debt"] / current["total_assets"]
        turn_prior = prior["revenue"] / prior["total_assets"]
        turn_curr = current["revenue"] / current["total_assets"]
        scaling = "ending_total_assets"

    cr_prior = prior["current_assets"] / prior["current_liabilities"]
    cr_curr = current["current_assets"] / current["current_liabilities"]
    gm_prior = (prior["revenue"] - prior["cogs"]) / prior["revenue"]
    gm_curr = (current["revenue"] - current["cogs"]) / current["revenue"]

    if "equity_issued" in current:
        eq_pass = not current["equity_issued"]
        eq_detail = "equity_issued_flag"
    else:
        eq_pass = current["shares_outstanding"] <= prior["shares_outstanding"]
        eq_detail = "shares_outstanding_comparison"

    lever_pass = lever_curr < lever_prior or (
        current["long_term_debt"] == 0 and prior["long_term_debt"] == 0
    )

    signal_defs = [
        ("roa", roa_curr > 0, _out(roa_curr)),
        ("cfo", cfo_curr > 0, _out(cfo_curr)),
        ("delta_roa", roa_curr > roa_prior, _out(roa_curr - roa_prior)),
        ("accrual", current["operating_cash_flow"] > current["net_income"], _out(cfo_curr - roa_curr)),
        ("delta_lever", lever_pass, _out(lever_curr - lever_prior)),
        ("delta_liquid", cr_curr > cr_prior, _out(cr_curr - cr_prior)),
        ("eq_offer", eq_pass, eq_detail),
        ("delta_margin", gm_curr > gm_prior, _out(gm_curr - gm_prior)),
        ("delta_turn", turn_curr > turn_prior, _out(turn_curr - turn_prior)),
    ]

    signals = {
        name: {"pass": bool(passed), "points": 1 if passed else 0, "metric": metric}
        for name, passed, metric in signal_defs
    }
    f_score = sum(item["points"] for item in signals.values())
    if f_score >= 8:
        classification = "strong"
    elif f_score <= 2:
        classification = "weak"
    else:
        classification = "moderate"

    return {
        "f_score": f_score,
        "max_score": 9,
        "classification": classification,
        "asset_scaling": scaling,
        "signals": signals,
    }


def compute_sloan(prior, current, method):
    avg_assets = (prior["total_assets"] + current["total_assets"]) / Decimal(2)
    if method == "cash_flow":
        accruals = current["net_income"] - current["operating_cash_flow"]
    else:
        delta_ca = current["current_assets"] - prior["current_assets"]
        delta_cash = current["cash"] - prior["cash"]
        delta_cl = current["current_liabilities"] - prior["current_liabilities"]
        delta_std = current["short_term_debt"] - prior["short_term_debt"]
        delta_tp = current["taxes_payable"] - prior["taxes_payable"]
        accruals = (
            (delta_ca - delta_cash)
            - (delta_cl - delta_std - delta_tp)
            - current["depreciation"]
        )

    ratio = accruals / avg_assets
    high_cut = Decimal("0.10")
    low_cut = Decimal("-0.10")
    if ratio > high_cut:
        classification = "high_accruals_flag"
    elif ratio < low_cut:
        classification = "low_accruals_cash_backed"
    else:
        classification = "normal"

    return {
        "method": method,
        "accruals": _out(accruals),
        "average_total_assets": _out(avg_assets),
        "ratio": _out(ratio),
        "thresholds": {
            "high_accruals_above": float(high_cut),
            "low_accruals_below": float(low_cut),
        },
        "classification": classification,
    }


def analyze(payload):
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    unknown_top = sorted(set(payload) - ALLOWED_TOP_KEYS)
    if unknown_top:
        raise ValueError(f"Unknown top-level field(s): {', '.join(unknown_top)}")

    for req in ("model", "prior", "current"):
        if req not in payload:
            raise ValueError(f"Missing required top-level field: {req}")

    model = payload["model"]
    if not isinstance(model, str) or model not in ALLOWED_MODELS:
        raise ValueError(
            "model must be one of: " + ", ".join(sorted(ALLOWED_MODELS))
        )

    accruals_method = payload.get("accruals_method", "cash_flow")
    if not isinstance(accruals_method, str) or accruals_method not in ALLOWED_ACCRUALS_METHODS:
        raise ValueError(
            "accruals_method must be one of: " + ", ".join(sorted(ALLOWED_ACCRUALS_METHODS))
        )

    prior_req = set(REQUIRED_BOTH_YEARS)
    curr_req = set(REQUIRED_BOTH_YEARS | REQUIRED_CURRENT_EXTRA)
    if model == "z_1968":
        curr_req.add("market_value_of_equity")
    else:
        curr_req.add("book_value_of_equity")

    if accruals_method == "balance_sheet":
        bs_fields = {"cash", "short_term_debt", "taxes_payable"}
        prior_req |= bs_fields
        curr_req |= bs_fields

    prior = _parse_year(payload["prior"], "prior", ALLOWED_PRIOR_KEYS, prior_req)
    current = _parse_year(payload["current"], "current", ALLOWED_CURRENT_KEYS, curr_req)

    prior_beg_ta = None
    if "prior_beginning_total_assets" in payload and payload["prior_beginning_total_assets"] is not None:
        prior_beg_ta = _to_decimal(
            payload["prior_beginning_total_assets"], "prior_beginning_total_assets"
        )
        if prior_beg_ta <= 0:
            raise ValueError("prior_beginning_total_assets must be positive")

    return {
        "beneish": compute_beneish(prior, current),
        "altman": compute_altman(current, model),
        "piotroski": compute_piotroski(prior, current, prior_beg_ta),
        "sloan": compute_sloan(prior, current, accruals_method),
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
