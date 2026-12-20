"""Classify and summarize SEC Form 4 non-derivative insider transactions.

Reads a JSON payload of Form 4 non-derivative transactions (file path argument
or stdin) and writes a structured summary to stdout. Uses Python 3.9+ standard
library only, performs no network I/O, and rounds only at output.

Primary regulatory sources and conventions:
1. SEC Form 4 General Instruction 8 (Transaction Codes), under Exchange Act
   Section 16(a) and Rule 16a-3 (17 CFR 240.16a-3):
   - General: P (open market/private purchase), S (open market/private sale),
     V (voluntarily reported earlier than required).
   - Rule 16b-3: A (grant/award under 16b-3(d)), D (disposition to issuer under
     16b-3(e)), F (payment of exercise price or tax liability by delivering or
     withholding securities), I (discretionary transaction under 16b-3(f)),
     M (exercise or conversion of derivative security exempt under Rule 16b-3).
   - Derivative: C (conversion), E (expiration of short derivative), H (expiration
     or cancellation of long derivative with value received), O (exercise of
     out-of-the-money derivative), X (exercise of in/at-the-money derivative).
   - Other Section 16(b) exempt / small acquisition: G (bona fide gift), L (small
     acquisition under Rule 16a-6), W (will or laws of descent and distribution),
     Z (deposit into or withdrawal from voting trust).
   - Other: J (other acquisition/disposition; see footnote), K (equity swap or
     similar instrument), U (tender of shares in a change of control).
   All 20 code descriptions in FORM4_CODES were verified against SEC Form 4
   General Instruction 8.

2. Rule 10b5-1(c) trading plans (SEC 2022 amendments, Release No. 33-11138 /
   34-96492): Code S sales with rule_10b5_1=true are broken out separately from
   unscheduled discretionary sales. The small-sample warning (< 3) counts
   non-10b5-1 open-market P and S transactions.

3. Late Form 4 filings (Exchange Act Section 16(a)(2)(C), Rule 16a-3(g)): Form 4
   is generally due before the end of the second business day after transaction
   execution. Business days are counted Monday-Friday strictly after
   transaction_date through filing_date, IGNORING US federal/market holidays.

4. Per-insider implied holdings percent change:
     implied_shares_before = latest_open_market_shares_after - net_open_market_shares
     implied_holdings_pct_change = (net_open_market_shares / implied_shares_before) * 100
   If implied_shares_before <= 0, outputs null with a warning.

5. Cluster buying detection: finds the rolling window [start, start + window_days]
   (inclusive, default 30 days) containing the most distinct insiders with code P
   purchases; ties break by total value, transaction count, shortest span, and
   most recent end date.
"""

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import sys

# Verified against SEC Form 4 General Instruction 8 (Transaction Codes)
FORM4_CODES = {
    "P": "Open market or private purchase of non-derivative or derivative security",
    "S": "Open market or private sale of non-derivative or derivative security",
    "V": "Transaction voluntarily reported earlier than required",
    "A": "Grant, award, or other acquisition pursuant to Rule 16b-3(d)",
    "D": "Disposition to the issuer of issuer equity securities pursuant to Rule 16b-3(e)",
    "F": "Payment of exercise price or tax liability by delivering or withholding securities incident to receipt, exercise, or vesting of a security",
    "I": "Discretionary transaction in accordance with Rule 16b-3(f) resulting in acquisition or disposition of issuer securities",
    "M": "Exercise or conversion of derivative security exempted pursuant to Rule 16b-3",
    "C": "Conversion of derivative security",
    "E": "Expiration of short derivative position",
    "H": "Expiration (or cancellation) of long derivative position with value received",
    "O": "Exercise of out-of-the-money derivative security",
    "X": "Exercise of in-the-money or at-the-money derivative security",
    "G": "Bona fide gift",
    "L": "Small acquisition under Rule 16a-6",
    "W": "Acquisition or disposition by will or the laws of descent and distribution",
    "Z": "Deposit into or withdrawal from voting trust",
    "J": "Other acquisition or disposition (describe transaction in footnote)",
    "K": "Transaction in equity swap or instrument with similar characteristics",
    "U": "Disposition pursuant to a tender of shares in a change of control transaction",
}

PRIMARY_NON_DISCRETIONARY_CODES = ("A", "M", "F", "G", "D")
ALLOWED_TOP_KEYS = {"transactions", "as_of", "window_days"}
REQUIRED_TXN_KEYS = {
    "insider_name", "role", "transaction_date", "filing_date",
    "acquired_or_disposed", "shares", "price", "shares_owned_after",
}
ALLOWED_TXN_KEYS = REQUIRED_TXN_KEYS | {"transaction_code", "rule_10b5_1", "direct_or_indirect"}

QUANT_2 = Decimal("0.01")
QUANT_4 = Decimal("0.0001")
MAX_ABS = Decimal("1e15")
STALE_DAYS_THRESHOLD = 180
MIN_DISCRETIONARY_SAMPLE = 3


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


def _parse_date(value, name):
    if not isinstance(value, str) or len(value.strip()) != 10:
        raise ValueError(f"{name} must be an ISO date string (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError(f"{name} must be a valid ISO date (YYYY-MM-DD)") from exc


def _round2(value):
    return float(value.quantize(QUANT_2, rounding=ROUND_HALF_UP))


def _round4(value):
    return float(value.quantize(QUANT_4, rounding=ROUND_HALF_UP))


def _sum_dec(txns, field):
    return sum((t[field] for t in txns), Decimal(0))


def count_business_days(start_date, end_date):
    """Count weekdays (Monday-Friday, ignoring holidays) after start_date up to end_date."""
    if end_date <= start_date:
        return 0
    full_weeks, remainder = divmod((end_date - start_date).days, 7)
    start_wd = start_date.weekday()
    return full_weeks * 5 + sum(1 for d in range(1, remainder + 1) if (start_wd + d) % 7 < 5)


def _parse_transaction(raw, idx, warnings):
    label = f"transactions[{idx}]"
    if not isinstance(raw, dict):
        raise ValueError(f"{label} must be a JSON object")
    unknown = sorted(set(raw) - ALLOWED_TXN_KEYS)
    if unknown:
        raise ValueError(f"Unknown field(s) in {label}: {', '.join(unknown)}")
    missing = sorted(REQUIRED_TXN_KEYS - set(raw))
    if missing:
        raise ValueError(f"Missing required field(s) in {label}: {', '.join(missing)}")

    insider_name = raw["insider_name"]
    if not isinstance(insider_name, str) or not insider_name.strip():
        raise ValueError(f"{label}.insider_name must be a non-empty string")
    insider_name = insider_name.strip()

    role = raw["role"]
    if not isinstance(role, str) or not role.strip():
        raise ValueError(f"{label}.role must be a non-empty string")
    role = role.strip()

    txn_date = _parse_date(raw["transaction_date"], f"{label}.transaction_date")
    filing_date = _parse_date(raw["filing_date"], f"{label}.filing_date")
    if filing_date < txn_date:
        raise ValueError(f"{label}.filing_date cannot precede transaction_date")

    a_or_d = raw["acquired_or_disposed"]
    if not isinstance(a_or_d, str) or a_or_d.strip().upper() not in ("A", "D"):
        raise ValueError(f"{label}.acquired_or_disposed must be 'A' or 'D'")
    a_or_d = a_or_d.strip().upper()

    raw_code = raw.get("transaction_code")
    if raw_code is None or (isinstance(raw_code, str) and not raw_code.strip()):
        code = None
        warnings.append(
            f"Transaction #{idx + 1} ({insider_name} on {txn_date.isoformat()}) is missing "
            "transaction_code; excluded from discretionary open-market totals."
        )
    elif isinstance(raw_code, str):
        code = raw_code.strip().upper()
        if code not in FORM4_CODES:
            raise ValueError(
                f"{label}.transaction_code '{code}' is not a valid SEC Form 4 General Instruction 8 code"
            )
    else:
        raise ValueError(f"{label}.transaction_code must be a string or null")

    if code == "P" and a_or_d != "A":
        raise ValueError(f"{label}: code 'P' (purchase) must have acquired_or_disposed='A'")
    if code == "S" and a_or_d != "D":
        raise ValueError(f"{label}: code 'S' (sale) must have acquired_or_disposed='D'")

    shares = _to_decimal(raw["shares"], f"{label}.shares")
    if shares <= 0:
        raise ValueError(f"{label}.shares must be positive")

    raw_price = raw["price"]
    if raw_price is None:
        price, price_missing = Decimal(0), True
    else:
        price = _to_decimal(raw_price, f"{label}.price")
        if price < 0:
            raise ValueError(f"{label}.price must be nonnegative")
        price_missing = False

    if code in ("P", "S") and (price == 0 or price_missing):
        warnings.append(
            f"Transaction #{idx + 1} ({insider_name}, code {code} on {txn_date.isoformat()}) "
            "has price of 0 or null; open-market dollar totals may be understated or misclassified."
        )

    shares_after = _to_decimal(raw["shares_owned_after"], f"{label}.shares_owned_after")
    if shares_after < 0:
        raise ValueError(f"{label}.shares_owned_after must be nonnegative")

    raw_10b5_1 = raw.get("rule_10b5_1", False)
    if raw_10b5_1 is None:
        rule_10b5_1 = False
    elif isinstance(raw_10b5_1, bool):
        rule_10b5_1 = raw_10b5_1
    else:
        raise ValueError(f"{label}.rule_10b5_1 must be a boolean")

    raw_di = raw.get("direct_or_indirect", "D")
    if raw_di is None:
        direct_or_indirect = "D"
    elif isinstance(raw_di, str) and raw_di.strip().upper() in ("D", "DIRECT", "I", "INDIRECT"):
        direct_or_indirect = "D" if raw_di.strip().upper().startswith("D") else "I"
    else:
        raise ValueError(f"{label}.direct_or_indirect must be 'D', 'I', 'direct', or 'indirect'")

    return {
        "index": idx,
        "insider_name": insider_name,
        "role": role,
        "transaction_date": txn_date,
        "filing_date": filing_date,
        "transaction_code": code,
        "acquired_or_disposed": a_or_d,
        "shares": shares,
        "price": price,
        "value": shares * price,
        "shares_owned_after": shares_after,
        "rule_10b5_1": rule_10b5_1,
        "direct_or_indirect": direct_or_indirect,
        "business_days_to_file": count_business_days(txn_date, filing_date),
    }


def _bucket_summary(txns):
    return {
        "count": len(txns),
        "shares": _round4(_sum_dec(txns, "shares")),
        "value": _round2(_sum_dec(txns, "value")),
    }


def classify_transactions(txns):
    buys = [t for t in txns if t["transaction_code"] == "P"]
    buys_10b5 = [t for t in buys if t["rule_10b5_1"]]
    sells = [t for t in txns if t["transaction_code"] == "S"]
    sells_10b5 = [t for t in sells if t["rule_10b5_1"]]
    sells_non_10b5 = [t for t in sells if not t["rule_10b5_1"]]

    non_disc = {
        code: {
            "description": FORM4_CODES[code],
            **_bucket_summary([t for t in txns if t["transaction_code"] == code]),
        }
        for code in PRIMARY_NON_DISCRETIONARY_CODES
    }
    other_txns = [
        t for t in txns
        if t["transaction_code"] is not None
        and t["transaction_code"] not in ("P", "S", *PRIMARY_NON_DISCRETIONARY_CODES)
    ]
    non_disc["other_codes"] = {
        code: {
            "description": FORM4_CODES[code],
            **_bucket_summary([t for t in other_txns if t["transaction_code"] == code]),
        }
        for code in sorted({t["transaction_code"] for t in other_txns})
    }
    non_disc["missing_code"] = {
        "description": "Missing transaction code (excluded from discretionary totals)",
        **_bucket_summary([t for t in txns if t["transaction_code"] is None]),
    }

    buys_shares, buys_value = _sum_dec(buys, "shares"), _sum_dec(buys, "value")
    sells_shares, sells_value = _sum_dec(sells, "shares"), _sum_dec(sells, "value")
    sells_non_shares, sells_non_value = _sum_dec(sells_non_10b5, "shares"), _sum_dec(sells_non_10b5, "value")
    sells_10b5_shares, sells_10b5_value = _sum_dec(sells_10b5, "shares"), _sum_dec(sells_10b5, "value")
    discretionary_count = sum(
        1 for t in txns if t["transaction_code"] in ("P", "S") and not t["rule_10b5_1"]
    )

    classification = {
        "open_market_purchases": {
            "code": "P",
            "description": FORM4_CODES["P"],
            **_bucket_summary(buys),
            "rule_10b5_1_count": len(buys_10b5),
            "rule_10b5_1_shares": _round4(_sum_dec(buys_10b5, "shares")),
            "rule_10b5_1_value": _round2(_sum_dec(buys_10b5, "value")),
        },
        "open_market_sales": {
            "code": "S",
            "description": FORM4_CODES["S"],
            **_bucket_summary(sells),
            "non_10b5_1": _bucket_summary(sells_non_10b5),
            "rule_10b5_1": _bucket_summary(sells_10b5),
        },
        "non_discretionary": non_disc,
    }

    open_market_totals = {
        "open_market_transaction_count": len(buys) + len(sells),
        "discretionary_transaction_count": discretionary_count,
        "buys_count": len(buys),
        "buys_shares": _round4(buys_shares),
        "buys_value": _round2(buys_value),
        "sells_total_count": len(sells),
        "sells_total_shares": _round4(sells_shares),
        "sells_total_value": _round2(sells_value),
        "sells_non_10b5_1_count": len(sells_non_10b5),
        "sells_non_10b5_1_shares": _round4(sells_non_shares),
        "sells_non_10b5_1_value": _round2(sells_non_value),
        "sells_10b5_1_count": len(sells_10b5),
        "sells_10b5_1_shares": _round4(sells_10b5_shares),
        "sells_10b5_1_value": _round2(sells_10b5_value),
        "net_shares_all_sales": _round4(buys_shares - sells_shares),
        "net_value_all_sales": _round2(buys_value - sells_value),
        "net_shares_excl_10b5_1": _round4(buys_shares - sells_non_shares),
        "net_value_excl_10b5_1": _round2(buys_value - sells_non_value),
    }
    return classification, open_market_totals


def _latest_shares_by_buckets(txns):
    by_bucket = {t["direct_or_indirect"]: t["shares_owned_after"] for t in txns}
    return sum(by_bucket.values(), Decimal(0)), set(by_bucket)


def summarize_insiders(txns, warnings):
    grouped = {}
    for t in txns:
        grouped.setdefault(t["insider_name"], []).append(t)

    summaries = []
    for name in sorted(grouped):
        rows = sorted(grouped[name], key=lambda t: (t["transaction_date"], t["filing_date"], t["index"]))
        roles = list(dict.fromkeys(r["role"] for r in rows))
        buys = [r for r in rows if r["transaction_code"] == "P"]
        sells = [r for r in rows if r["transaction_code"] == "S"]
        sells_10b5 = [r for r in sells if r["rule_10b5_1"]]
        open_market = [r for r in rows if r["transaction_code"] in ("P", "S")]
        non_disc = [r for r in rows if r["transaction_code"] not in ("P", "S")]

        buys_shares, buys_value = _sum_dec(buys, "shares"), _sum_dec(buys, "value")
        sells_shares, sells_value = _sum_dec(sells, "shares"), _sum_dec(sells, "value")
        sells_10b5_shares, sells_10b5_value = _sum_dec(sells_10b5, "shares"), _sum_dec(sells_10b5, "value")
        net_shares, net_value = buys_shares - sells_shares, buys_value - sells_value

        latest_all_after, all_buckets = _latest_shares_by_buckets(rows)
        if len(all_buckets) > 1:
            warnings.append(
                f"{name} has both direct (D) and indirect (I) transactions; Form 4 reports "
                "shares_owned_after separately per ownership bucket, so holdings change is approximate."
            )

        if open_market:
            latest_om_after, om_buckets = _latest_shares_by_buckets(open_market)
            first_om_d, last_om_d = open_market[0]["transaction_date"], open_market[-1]["transaction_date"]
            intervening = [
                r for r in non_disc
                if r["direct_or_indirect"] in om_buckets and first_om_d < r["transaction_date"] < last_om_d
            ]
            if intervening:
                warnings.append(
                    f"{name} had {len(intervening)} non-discretionary transaction(s) between "
                    "open-market trades; implied_shares_before is approximate."
                )
            implied_before = latest_om_after - net_shares
        else:
            latest_om_after = implied_before = latest_all_after

        if implied_before <= 0:
            pct_change = None
            warnings.append(
                f"{name}: implied prior holdings <= 0 (new position from zero shares or "
                "intervening non-discretionary disposition); implied_holdings_pct_change set to null."
            )
        else:
            pct_change = _round2((net_shares / implied_before) * Decimal(100))

        summaries.append({
            "insider_name": name,
            "role": "; ".join(roles),
            "open_market_buys_shares": _round4(buys_shares),
            "open_market_buys_value": _round2(buys_value),
            "open_market_sells_shares": _round4(sells_shares),
            "open_market_sells_value": _round2(sells_value),
            "open_market_sells_10b5_1_shares": _round4(sells_10b5_shares),
            "open_market_sells_10b5_1_value": _round2(sells_10b5_value),
            "net_open_market_shares": _round4(net_shares),
            "net_open_market_value": _round2(net_value),
            "latest_open_market_shares_after": _round4(latest_om_after),
            "latest_shares_owned_after": _round4(latest_all_after),
            "implied_shares_before": _round4(implied_before),
            "implied_holdings_pct_change": pct_change,
            "non_discretionary_transaction_count": len(non_disc),
            "late_filing_count": sum(1 for r in rows if r["business_days_to_file"] > 2),
        })
    return summaries


def detect_largest_cluster(txns, window_days):
    buys = sorted(
        (t for t in txns if t["transaction_code"] == "P"),
        key=lambda t: (t["transaction_date"], t["index"]),
    )
    if not buys:
        return {
            "window_days": window_days, "distinct_insiders": 0,
            "meets_three_insider_cluster": False, "start_date": None, "end_date": None,
            "span_days": 0, "transaction_count": 0, "total_shares": 0.0,
            "total_value": 0.0, "insiders": [],
        }

    best_key, best_window = None, None
    for start_d in sorted({t["transaction_date"] for t in buys}):
        end_limit = start_d + timedelta(days=window_days)
        in_win = [t for t in buys if start_d <= t["transaction_date"] <= end_limit]
        insiders = sorted({t["insider_name"] for t in in_win})
        actual_end = max(t["transaction_date"] for t in in_win)
        total_value, total_shares = _sum_dec(in_win, "value"), _sum_dec(in_win, "shares")
        span_days = (actual_end - start_d).days
        rank_key = (len(insiders), total_value, len(in_win), -span_days, actual_end)
        if best_key is None or rank_key > best_key:
            best_key = rank_key
            best_window = {
                "window_days": window_days,
                "distinct_insiders": len(insiders),
                "meets_three_insider_cluster": len(insiders) >= 3,
                "start_date": start_d.isoformat(),
                "end_date": actual_end.isoformat(),
                "span_days": span_days,
                "transaction_count": len(in_win),
                "total_shares": _round4(total_shares),
                "total_value": _round2(total_value),
                "insiders": insiders,
            }
    return best_window


def detect_late_filings(txns):
    late = [
        {
            "insider_name": t["insider_name"],
            "role": t["role"],
            "transaction_code": t["transaction_code"],
            "acquired_or_disposed": t["acquired_or_disposed"],
            "transaction_date": t["transaction_date"].isoformat(),
            "filing_date": t["filing_date"].isoformat(),
            "business_days_to_file": t["business_days_to_file"],
            "business_days_late": t["business_days_to_file"] - 2,
        }
        for t in sorted(txns, key=lambda r: (r["transaction_date"], r["filing_date"], r["index"]))
        if t["business_days_to_file"] > 2
    ]
    return {
        "deadline_business_days": 2,
        "business_day_convention": "Monday-Friday, ignoring US federal and market holidays",
        "count": len(late),
        "filings": late,
    }


def analyze(payload):
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    unknown_top = sorted(set(payload) - ALLOWED_TOP_KEYS)
    if unknown_top:
        raise ValueError(f"Unknown top-level field(s): {', '.join(unknown_top)}")
    if "transactions" not in payload:
        raise ValueError("Missing required top-level field: transactions")
    raw_txns = payload["transactions"]
    if not isinstance(raw_txns, list) or not raw_txns:
        raise ValueError("transactions must be a non-empty list")

    raw_window = payload.get("window_days", 30)
    if isinstance(raw_window, bool) or not isinstance(raw_window, int) or raw_window <= 0:
        raise ValueError("window_days must be a positive integer")
    if raw_window > 3650:
        raise ValueError("window_days must not exceed 3650")

    as_of_date = _parse_date(payload["as_of"], "as_of") if payload.get("as_of") is not None else None
    warnings = []
    txns = [_parse_transaction(raw, idx, warnings) for idx, raw in enumerate(raw_txns)]

    classification, open_market_totals = classify_transactions(txns)
    if open_market_totals["discretionary_transaction_count"] < MIN_DISCRETIONARY_SAMPLE:
        warnings.append(
            f"Only {open_market_totals['discretionary_transaction_count']} discretionary "
            f"open-market transaction(s) (non-10b5-1 P/S) in sample (< {MIN_DISCRETIONARY_SAMPLE}); "
            "insider flow ratios are unreliable."
        )

    insiders = summarize_insiders(txns, warnings)
    cluster = detect_largest_cluster(txns, raw_window)
    late_filings = detect_late_filings(txns)

    earliest_txn = min(t["transaction_date"] for t in txns)
    latest_txn = max(t["transaction_date"] for t in txns)
    latest_filing = max(t["filing_date"] for t in txns)

    if as_of_date is not None:
        if latest_txn > as_of_date or latest_filing > as_of_date:
            warnings.append(
                f"Input contains transaction or filing date(s) after as_of ({as_of_date.isoformat()}); "
                "check for look-ahead bias."
            )
        age_days = (as_of_date - latest_filing).days
        if age_days > STALE_DAYS_THRESHOLD:
            warnings.append(
                f"Latest filing date ({latest_filing.isoformat()}) is {age_days} days before "
                f"as_of ({as_of_date.isoformat()}); ownership sample may be stale."
            )

    return {
        "metadata": {
            "transaction_count": len(txns),
            "distinct_insiders": len(insiders),
            "earliest_transaction_date": earliest_txn.isoformat(),
            "latest_transaction_date": latest_txn.isoformat(),
            "latest_filing_date": latest_filing.isoformat(),
            "as_of": as_of_date.isoformat() if as_of_date is not None else None,
            "window_days": raw_window,
        },
        "classification": classification,
        "open_market_totals": open_market_totals,
        "insiders": insiders,
        "largest_purchase_cluster": cluster,
        "late_filings": late_filings,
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
