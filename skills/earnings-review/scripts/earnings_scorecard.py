"""Compute quarterly earnings scorecard: surprises, SUE, guidance, implied remainder, organic growth, and margins.

Reads JSON (from a file path argument or stdin) describing a quarterly earnings release
and writes structured scorecard metrics plus a `warnings` list to stdout. Uses Python 3.9+
standard library only, performs no network I/O, and rounds only at output.

Formulas and sources:
1. Earnings surprises and Standardised Unexpected Earnings (SUE):
   - Absolute surprise = Actual - Consensus
   - Percent surprise = (Actual - Consensus) / Consensus * 100. Suppressed (null + warning)
     when Consensus <= 0 or |Actual - Consensus| > Consensus (practitioner guard against
     zero, negative, or near-zero bases producing distorted percentages).
   - Standardised surprise (SUE) = (Actual - Consensus) / s_hist, where s_hist is the
     sample standard deviation (divisor n - 1) of past surprises (Actual - Consensus).
     Requires n >= 4 observations and s_hist > 0; otherwise null with a warning. Adapts
     the forecast-error standardization of Foster, Olsen & Shevlin (1984, The Accounting
     Review 59(4), 574-603) and Bernard & Thomas (1989, Journal of Accounting Research
     27(Suppl.), 1-36) to analyst-consensus surprises.
   - YoY and QoQ growth = (Actual - Prior) / Prior * 100 when Prior > 0; else null + warning.

2. Guidance and implied full-year remainder:
   - Midpoint = (Low + High) / 2; Range width % = (High - Low) / Midpoint * 100 (Midpoint > 0).
   - Change vs prior guidance = Midpoint - PriorMidpoint; vs consensus = Midpoint - Consensus.
   - Implied remainder (low / mid / high) = Full-year guidance (low / mid / high) - YTD actual.
   - Implied per-quarter = Implied remainder / quarters_remaining.
   - Implied remainder growth % = (Implied remainder - Prior-year remainder) / Prior-year remainder * 100
     when Prior-year remainder > 0; otherwise null with a warning.
   - Beat-vs-raise check: when prior full-year guidance and a positive quarter_beat are
     supplied and (FY midpoint change) < quarter_beat, warns of an implied cut to remainder.

3. Organic growth bridge (additive percentage-point decomposition, standard issuer convention):
   - Organic growth (pp) = Reported growth (%) - FX effect (pp) - Acquisition effect (pp),
     with tailwinds positive and headwinds / divestitures negative.

4. Operating margin and incremental margin:
   - Margin (%) = Operating Income / Revenue * 100; Change (bps) = (Curr - Prior) * 10000.
   - Incremental margin (%) = (Current OI - Prior OI) / (Current Rev - Prior Rev) * 100.
     Suppressed (null + warning) when revenue change <= 0 (zero denominator or sign reversal
     on declining revenue); warns on small-denominator noise when 0 < rev growth < 1%.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import sys

ALLOWED_TOP_KEYS = {"metrics", "guidance", "full_year", "organic", "margin"}
ALLOWED_BASES = {"gaap", "adjusted"}
ALLOWED_METRIC_KEYS = {
    "name", "unit", "basis", "consensus_basis", "actual", "consensus",
    "prior_year", "prior_quarter", "surprise_history",
}
ALLOWED_GUIDANCE_KEYS = {
    "name", "period", "unit", "basis", "consensus_basis", "low", "high",
    "prior_low", "prior_high", "consensus",
}
ALLOWED_FULL_YEAR_KEYS = {
    "name", "unit", "guidance_low", "guidance_high", "prior_guidance_low",
    "prior_guidance_high", "ytd_actual", "quarters_remaining",
    "prior_year_remainder", "quarter_beat",
}
ALLOWED_ORGANIC_KEYS = {"reported_growth_pct", "fx_effect_pct", "acquisition_effect_pct"}
ALLOWED_MARGIN_KEYS = {
    "basis", "current_revenue", "current_operating_income",
    "prior_revenue", "prior_operating_income",
}

MIN_SUE_HISTORY = 4
SMALL_REV_GROWTH_RATIO = Decimal("0.01")
MAX_ABS = Decimal("1e18")
QUANT_2 = Decimal("0.01")
QUANT_4 = Decimal("0.0001")
HUNDRED = Decimal("100")
TEN_THOUSAND = Decimal("10000")
TWO = Decimal("2")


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


def _req_str(obj, key, ctx):
    if key not in obj or not isinstance(obj[key], str) or not obj[key].strip():
        raise ValueError(f"{ctx}.{key} must be a non-empty string")
    return obj[key].strip()


def _opt_str(obj, key, ctx):
    val = obj.get(key)
    if val is None:
        return None
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{ctx}.{key} must be a non-empty string when provided")
    return val.strip()


def _opt_basis(obj, key, ctx):
    val = obj.get(key)
    if val is None:
        return None
    if not isinstance(val, str) or val not in ALLOWED_BASES:
        raise ValueError(f"{ctx}.{key} must be one of: adjusted, gaap")
    return val


def _opt_decimal(obj, key, ctx):
    val = obj.get(key)
    return None if val is None else _to_decimal(val, f"{ctx}.{key}")


def _check_keys(obj, allowed, ctx):
    if not isinstance(obj, dict):
        raise ValueError(f"{ctx} must be a JSON object")
    unknown = sorted(set(obj) - allowed)
    if unknown:
        raise ValueError(f"Unknown field(s) in {ctx}: {', '.join(unknown)}")


def _round2(value):
    return float(value.quantize(QUANT_2, rounding=ROUND_HALF_UP))


def _round4(value):
    return float(value.quantize(QUANT_4, rounding=ROUND_HALF_UP))


def _pct_against_consensus(diff, consensus, label, desc, warnings):
    if consensus == 0:
        warnings.append(f"{label}: consensus is zero; {desc} percent is undefined")
        return None
    if consensus < 0:
        warnings.append(
            f"{label}: consensus is negative ({_round4(consensus)}); {desc} percent on a negative base is not meaningful"
        )
        return None
    if abs(diff) > consensus:
        warnings.append(
            f"{label}: consensus base ({_round4(consensus)}) is smaller than the absolute "
            f"difference ({_round4(abs(diff))}); {desc} percent suppressed to avoid near-zero base distortion"
        )
        return None
    return _round2(diff / consensus * HUNDRED)


def _pct_growth(actual, prior, label, period_label, warnings):
    if prior == 0:
        warnings.append(f"{label}: {period_label} is zero; {period_label} percent growth is undefined")
        return None
    if prior < 0:
        warnings.append(
            f"{label}: {period_label} is negative ({_round4(prior)}); {period_label} percent growth on a negative base is not meaningful"
        )
        return None
    return _round2((actual - prior) / prior * HUNDRED)


def _sample_std(values):
    n = Decimal(len(values))
    mean = sum(values, Decimal(0)) / n
    sq_sum = sum(((x - mean) ** 2 for x in values), Decimal(0))
    return (sq_sum / (n - Decimal(1))).sqrt()


def compute_metric(raw, idx, warnings):
    ctx = f"metrics[{idx}]"
    _check_keys(raw, ALLOWED_METRIC_KEYS, ctx)
    name = _req_str(raw, "name", ctx)
    unit = _req_str(raw, "unit", ctx)
    basis = _opt_basis(raw, "basis", ctx)
    consensus_basis = _opt_basis(raw, "consensus_basis", ctx)

    if "actual" not in raw or raw["actual"] is None:
        raise ValueError(f"{ctx}.actual is required")
    actual = _to_decimal(raw["actual"], f"{ctx}.actual")
    consensus = _opt_decimal(raw, "consensus", ctx)
    prior_year = _opt_decimal(raw, "prior_year", ctx)
    prior_quarter = _opt_decimal(raw, "prior_quarter", ctx)

    if basis is None:
        warnings.append(
            f"{name}: accounting basis is not stated; confirm actual and consensus share the same GAAP or adjusted basis"
        )
    elif consensus_basis is not None and basis != consensus_basis:
        warnings.append(
            f"{name}: basis mismatch — actual is '{basis}' while consensus is '{consensus_basis}'; surprise is not apples-to-apples"
        )

    surprise, surprise_pct = None, None
    if consensus is not None:
        diff = actual - consensus
        surprise = _round4(diff)
        surprise_pct = _pct_against_consensus(diff, consensus, name, "surprise", warnings)

    yoy_change, yoy_growth_pct = None, None
    if prior_year is not None:
        yoy_change = _round4(actual - prior_year)
        yoy_growth_pct = _pct_growth(actual, prior_year, name, "prior_year", warnings)

    qoq_change, qoq_growth_pct = None, None
    if prior_quarter is not None:
        qoq_change = _round4(actual - prior_quarter)
        qoq_growth_pct = _pct_growth(actual, prior_quarter, name, "prior_quarter", warnings)

    standardized_surprise, history_count, history_std = None, None, None
    if "surprise_history" in raw and raw["surprise_history"] is not None:
        hist_raw = raw["surprise_history"]
        if not isinstance(hist_raw, list):
            raise ValueError(f"{ctx}.surprise_history must be a list of numbers")
        hist = [_to_decimal(v, f"{ctx}.surprise_history[{i}]") for i, v in enumerate(hist_raw)]
        history_count = len(hist)
        if consensus is None:
            warnings.append(f"{name}: surprise_history provided without consensus; standardized surprise is null")
        elif history_count < MIN_SUE_HISTORY:
            warnings.append(
                f"{name}: surprise_history has {history_count} observation(s); at least {MIN_SUE_HISTORY} are required for standardized surprise"
            )
        else:
            std = _sample_std(hist)
            history_std = _round4(std)
            if std == 0:
                warnings.append(f"{name}: sample standard deviation of surprise_history is zero; standardized surprise is undefined")
            else:
                standardized_surprise = _round4((actual - consensus) / std)

    return {
        "name": name,
        "unit": unit,
        "basis": basis,
        "consensus_basis": consensus_basis,
        "actual": _round4(actual),
        "consensus": _round4(consensus) if consensus is not None else None,
        "surprise": surprise,
        "surprise_pct": surprise_pct,
        "yoy_change": yoy_change,
        "yoy_growth_pct": yoy_growth_pct,
        "qoq_change": qoq_change,
        "qoq_growth_pct": qoq_growth_pct,
        "standardized_surprise": standardized_surprise,
        "surprise_history_count": history_count,
        "surprise_history_std": history_std,
    }


def compute_guidance_item(raw, idx, warnings):
    ctx = f"guidance[{idx}]"
    _check_keys(raw, ALLOWED_GUIDANCE_KEYS, ctx)
    name = _req_str(raw, "name", ctx)
    period = _req_str(raw, "period", ctx)
    unit = _opt_str(raw, "unit", ctx)
    basis = _opt_basis(raw, "basis", ctx)
    consensus_basis = _opt_basis(raw, "consensus_basis", ctx)
    label = f"{name} ({period})"

    if "low" not in raw or raw["low"] is None or "high" not in raw or raw["high"] is None:
        raise ValueError(f"{ctx} requires both low and high")
    low = _to_decimal(raw["low"], f"{ctx}.low")
    high = _to_decimal(raw["high"], f"{ctx}.high")
    if high < low:
        raise ValueError(f"{ctx}.high ({high}) cannot be less than {ctx}.low ({low})")

    prior_low = _opt_decimal(raw, "prior_low", ctx)
    prior_high = _opt_decimal(raw, "prior_high", ctx)
    if (prior_low is None) != (prior_high is None):
        raise ValueError(f"{ctx}.prior_low and {ctx}.prior_high must be provided together")
    if prior_low is not None and prior_high < prior_low:
        raise ValueError(f"{ctx}.prior_high ({prior_high}) cannot be less than {ctx}.prior_low ({prior_low})")

    consensus = _opt_decimal(raw, "consensus", ctx)
    if basis is not None and consensus_basis is not None and basis != consensus_basis:
        warnings.append(
            f"{label}: guidance basis mismatch — guidance is '{basis}' while consensus is '{consensus_basis}'"
        )

    midpoint = (low + high) / TWO
    range_width = high - low
    if midpoint <= 0:
        warnings.append(
            f"{label}: guidance midpoint ({_round4(midpoint)}) is zero or negative; range width as percent of midpoint is not meaningful"
        )
        range_width_pct = None
    else:
        range_width_pct = _round2(range_width / midpoint * HUNDRED)

    prior_midpoint, midpoint_change, midpoint_change_pct = None, None, None
    if prior_low is not None:
        pm = (prior_low + prior_high) / TWO
        prior_midpoint = _round4(pm)
        midpoint_change = _round4(midpoint - pm)
        midpoint_change_pct = _pct_growth(midpoint, pm, label, "prior_midpoint", warnings)

    vs_consensus, vs_consensus_pct = None, None
    if consensus is not None:
        diff = midpoint - consensus
        vs_consensus = _round4(diff)
        vs_consensus_pct = _pct_against_consensus(diff, consensus, label, "guidance vs consensus", warnings)

    return {
        "name": name,
        "period": period,
        "unit": unit,
        "basis": basis,
        "consensus_basis": consensus_basis,
        "low": _round4(low),
        "high": _round4(high),
        "midpoint": _round4(midpoint),
        "range_width": _round4(range_width),
        "range_width_pct": range_width_pct,
        "prior_midpoint": prior_midpoint,
        "midpoint_change": midpoint_change,
        "midpoint_change_pct": midpoint_change_pct,
        "vs_consensus": vs_consensus,
        "vs_consensus_pct": vs_consensus_pct,
    }


def compute_full_year(raw, warnings):
    ctx = "full_year"
    _check_keys(raw, ALLOWED_FULL_YEAR_KEYS, ctx)
    name = _opt_str(raw, "name", ctx) or "Full-year metric"
    unit = _opt_str(raw, "unit", ctx)

    for req in ("guidance_low", "guidance_high", "ytd_actual", "quarters_remaining"):
        if req not in raw or raw[req] is None:
            raise ValueError(f"{ctx}.{req} is required")

    g_low = _to_decimal(raw["guidance_low"], f"{ctx}.guidance_low")
    g_high = _to_decimal(raw["guidance_high"], f"{ctx}.guidance_high")
    if g_high < g_low:
        raise ValueError(f"{ctx}.guidance_high ({g_high}) cannot be less than {ctx}.guidance_low ({g_low})")
    ytd = _to_decimal(raw["ytd_actual"], f"{ctx}.ytd_actual")

    q_rem = raw["quarters_remaining"]
    if isinstance(q_rem, bool) or not isinstance(q_rem, int) or not (1 <= q_rem <= 4):
        raise ValueError(f"{ctx}.quarters_remaining must be an integer between 1 and 4")
    q_dec = Decimal(q_rem)

    prior_low = _opt_decimal(raw, "prior_guidance_low", ctx)
    prior_high = _opt_decimal(raw, "prior_guidance_high", ctx)
    if (prior_low is None) != (prior_high is None):
        raise ValueError(f"{ctx}.prior_guidance_low and {ctx}.prior_guidance_high must be provided together")
    if prior_low is not None and prior_high < prior_low:
        raise ValueError(
            f"{ctx}.prior_guidance_high ({prior_high}) cannot be less than {ctx}.prior_guidance_low ({prior_low})"
        )

    prior_rem = _opt_decimal(raw, "prior_year_remainder", ctx)
    quarter_beat = _opt_decimal(raw, "quarter_beat", ctx)

    g_mid = (g_low + g_high) / TWO
    rem_low, rem_mid, rem_high = g_low - ytd, g_mid - ytd, g_high - ytd

    if g_low > 0 and rem_low < 0:
        warnings.append(
            f"{name} (full_year): ytd_actual ({_round4(ytd)}) exceeds guidance_low ({_round4(g_low)}), "
            f"producing a negative implied remainder; verify units and scope"
        )

    growth_pct = None
    if prior_rem is not None:
        if prior_rem <= 0:
            warnings.append(
                f"{name} (full_year): prior_year_remainder ({_round4(prior_rem)}) is zero or negative; "
                f"implied remainder percent growth is not meaningful"
            )
        else:
            growth_pct = {
                "low": _round2((rem_low - prior_rem) / prior_rem * HUNDRED),
                "midpoint": _round2((rem_mid - prior_rem) / prior_rem * HUNDRED),
                "high": _round2((rem_high - prior_rem) / prior_rem * HUNDRED),
            }

    prior_g_mid, g_mid_change, raise_minus_beat = None, None, None
    if prior_low is not None:
        pm = (prior_low + prior_high) / TWO
        prior_g_mid = _round4(pm)
        delta_mid = g_mid - pm
        g_mid_change = _round4(delta_mid)
        if quarter_beat is not None:
            rmb = delta_mid - quarter_beat
            raise_minus_beat = _round4(rmb)
            if quarter_beat > 0 and delta_mid < quarter_beat:
                warnings.append(
                    f"{name} (full_year): guidance midpoint change ({_round4(delta_mid)}) is smaller than "
                    f"the quarter beat ({_round4(quarter_beat)}), implying a {_round4(rmb)} cut to the remaining {q_rem} quarter(s)"
                )
    elif quarter_beat is not None:
        warnings.append(
            f"{name} (full_year): quarter_beat provided without prior_guidance_low/prior_guidance_high; raise_minus_beat is null"
        )

    return {
        "name": name,
        "unit": unit,
        "guidance_low": _round4(g_low),
        "guidance_high": _round4(g_high),
        "guidance_midpoint": _round4(g_mid),
        "ytd_actual": _round4(ytd),
        "quarters_remaining": q_rem,
        "implied_remainder": {"low": _round4(rem_low), "midpoint": _round4(rem_mid), "high": _round4(rem_high)},
        "implied_per_quarter": {
            "low": _round4(rem_low / q_dec),
            "midpoint": _round4(rem_mid / q_dec),
            "high": _round4(rem_high / q_dec),
        },
        "prior_year_remainder": _round4(prior_rem) if prior_rem is not None else None,
        "implied_remainder_growth_pct": growth_pct,
        "prior_guidance_midpoint": prior_g_mid,
        "guidance_midpoint_change": g_mid_change,
        "quarter_beat": _round4(quarter_beat) if quarter_beat is not None else None,
        "raise_minus_beat": raise_minus_beat,
    }


def compute_organic(raw):
    ctx = "organic"
    _check_keys(raw, ALLOWED_ORGANIC_KEYS, ctx)
    for req in ("reported_growth_pct", "fx_effect_pct", "acquisition_effect_pct"):
        if req not in raw or raw[req] is None:
            raise ValueError(f"{ctx}.{req} is required")
    reported = _to_decimal(raw["reported_growth_pct"], f"{ctx}.reported_growth_pct")
    fx = _to_decimal(raw["fx_effect_pct"], f"{ctx}.fx_effect_pct")
    acq = _to_decimal(raw["acquisition_effect_pct"], f"{ctx}.acquisition_effect_pct")
    return {
        "reported_growth_pct": _round2(reported),
        "fx_effect_pct": _round2(fx),
        "acquisition_effect_pct": _round2(acq),
        "organic_growth_pct": _round2(reported - fx - acq),
    }


def compute_margin(raw, warnings):
    ctx = "margin"
    _check_keys(raw, ALLOWED_MARGIN_KEYS, ctx)
    basis = _opt_basis(raw, "basis", ctx)
    for req in ("current_revenue", "current_operating_income", "prior_revenue", "prior_operating_income"):
        if req not in raw or raw[req] is None:
            raise ValueError(f"{ctx}.{req} is required")

    curr_rev = _to_decimal(raw["current_revenue"], f"{ctx}.current_revenue")
    curr_oi = _to_decimal(raw["current_operating_income"], f"{ctx}.current_operating_income")
    prior_rev = _to_decimal(raw["prior_revenue"], f"{ctx}.prior_revenue")
    prior_oi = _to_decimal(raw["prior_operating_income"], f"{ctx}.prior_operating_income")
    if curr_rev <= 0:
        raise ValueError(f"{ctx}.current_revenue must be positive")
    if prior_rev <= 0:
        raise ValueError(f"{ctx}.prior_revenue must be positive")

    curr_margin = curr_oi / curr_rev
    prior_margin = prior_oi / prior_rev
    rev_change = curr_rev - prior_rev
    oi_change = curr_oi - prior_oi

    incremental_margin_pct = None
    if rev_change == 0:
        warnings.append("margin: revenue change is zero; incremental margin is undefined")
    elif rev_change < 0:
        if oi_change < 0:
            warnings.append(
                "margin: revenue and operating income both declined; incremental margin is null "
                "because a negative denominator yields a misleading positive decremental ratio"
            )
        else:
            warnings.append(
                "margin: revenue declined while operating income did not fall; incremental margin ratio is not meaningful"
            )
    else:
        incremental_margin_pct = _round2(oi_change / rev_change * HUNDRED)
        if rev_change / prior_rev < SMALL_REV_GROWTH_RATIO:
            warnings.append("margin: revenue grew by less than 1%; incremental margin is sensitive to small-denominator noise")

    return {
        "basis": basis,
        "current_revenue": _round4(curr_rev),
        "current_operating_income": _round4(curr_oi),
        "prior_revenue": _round4(prior_rev),
        "prior_operating_income": _round4(prior_oi),
        "current_margin_pct": _round2(curr_margin * HUNDRED),
        "prior_margin_pct": _round2(prior_margin * HUNDRED),
        "margin_change_bps": _round2((curr_margin - prior_margin) * TEN_THOUSAND),
        "revenue_change": _round4(rev_change),
        "operating_income_change": _round4(oi_change),
        "incremental_margin_pct": incremental_margin_pct,
    }


def analyze(payload):
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    unknown_top = sorted(set(payload) - ALLOWED_TOP_KEYS)
    if unknown_top:
        raise ValueError(f"Unknown top-level field(s): {', '.join(unknown_top)}")
    if "metrics" not in payload or not isinstance(payload["metrics"], list) or not payload["metrics"]:
        raise ValueError("metrics must be a non-empty list")

    warnings = []
    metrics_out = [compute_metric(item, idx, warnings) for idx, item in enumerate(payload["metrics"])]

    guidance_raw = payload.get("guidance")
    if guidance_raw is None:
        guidance_out = []
    else:
        if not isinstance(guidance_raw, list):
            raise ValueError("guidance must be a list")
        guidance_out = [compute_guidance_item(item, idx, warnings) for idx, item in enumerate(guidance_raw)]

    full_year_raw = payload.get("full_year")
    organic_raw = payload.get("organic")
    margin_raw = payload.get("margin")

    return {
        "metrics": metrics_out,
        "guidance": guidance_out,
        "full_year": compute_full_year(full_year_raw, warnings) if full_year_raw is not None else None,
        "organic": compute_organic(organic_raw) if organic_raw is not None else None,
        "margin": compute_margin(margin_raw, warnings) if margin_raw is not None else None,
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
