"""Normalize SEC EDGAR XBRL companyfacts into aligned fiscal periods, derived Q4, and TTM sums.

Sources and conventions:
- SEC EDGAR XBRL Data API (`companyfacts`, U.S. Securities and Exchange Commission, 2021):
  `facts -> <taxonomy> -> <concept> -> units -> <unit> -> [fact, ...]`.
  Note that `fy` and `fp` on a fact describe the *filing* that reported the fact, not the
  period of the fact itself (comparatives from prior years carry the later filing's `fy`/`fp`).
- XBRL 2.1 Specification (XBRL International, 2003): period types are `duration` (`start` and
  `end` dates) or `instant` (point-in-time `end` date only, used for balance-sheet items).

Formulas and duration bands (exact Decimal arithmetic internally; converted on output):
- Inclusive period length: `duration_days = (end - start).days + 1`.
- Duration bands (accommodating calendar and 52/53-week retail calendars):
  quarter = 75-105 days (~90d), ytd_6m = 165-195 days (~180d),
  ytd_9m = 255-285 days (~270d), annual = 345-385 days (~365d), other = all else.
- Most recently filed value per `(start, end)` period wins (tie-broken by amended form `/A`,
  then accession number). Any distinct earlier value flags `restated = true`.
- Derived Q4 (only when no standalone Q4 quarter ends on `annual.end`):
  `Q4 = Annual - YTD_9M`, requiring `YTD_9M.start == Annual.start` and derived span 75-105 days.
- Trailing twelve months (TTM):
  `TTM = Q_{t-3} + Q_{t-2} + Q_{t-1} + Q_t` strictly for four consecutive true quarters
  (`Q[i+1].start == Q[i].end + 1 day`) spanning 345-385 days. Mismatched durations are refused.
"""

import argparse
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import json
import sys

DURATION_BANDS = (
    ("quarter", 75, 105),
    ("ytd_6m", 165, 195),
    ("ytd_9m", 255, 285),
    ("annual", 345, 385),
)
ANNUAL_MIN_DAYS = 345
ANNUAL_MAX_DAYS = 385
QUARTER_MIN_DAYS = 75
QUARTER_MAX_DAYS = 105
PERIOD_ORDER = {
    "instant": 0,
    "quarter": 1,
    "ytd_6m": 2,
    "ytd_9m": 3,
    "annual": 4,
    "other": 5,
}
PREFERRED_TAXONOMIES = ("us-gaap", "ifrs-full", "dei")


def parse_iso_date(value, field_name):
    if not isinstance(value, str):
        raise ValueError(f"Field '{field_name}' must be an ISO date string (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO date for '{field_name}': {value!r}") from exc


def parse_decimal(value, field_name="val"):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"Field '{field_name}' must be a finite number")
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"Field '{field_name}' is not a valid decimal number") from exc
    if not number.is_finite():
        raise ValueError(f"Field '{field_name}' must be finite")
    return number


def to_json_number(value):
    if not isinstance(value, Decimal):
        value = parse_decimal(value)
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def classify_duration(start_date, end_date):
    if start_date is None:
        return "instant", None
    if start_date > end_date:
        raise ValueError(
            f"Fact start date ({start_date.isoformat()}) is after end date ({end_date.isoformat()})"
        )
    days = (end_date - start_date).days + 1
    for label, low, high in DURATION_BANDS:
        if low <= days <= high:
            return label, days
    return "other", days


def _filing_sort_key(item):
    is_amended = 1 if item["form"].upper().endswith("/A") else 0
    return (item["filed_date"], is_amended, item["accn"], item["index"])


def resolve_concept_facts(payload, concept=None, taxonomy=None, unit=None):
    if not isinstance(payload, dict):
        raise ValueError("Input JSON must be an object")

    if "companyfacts" in payload and isinstance(payload["companyfacts"], dict):
        cf = payload["companyfacts"]
        concept = concept or payload.get("concept")
        taxonomy = taxonomy or payload.get("taxonomy")
        unit = unit or payload.get("unit")
    else:
        cf = payload
        concept = concept or payload.get("concept")
        taxonomy = taxonomy or payload.get("taxonomy")
        unit = unit or payload.get("unit")

    facts_root = cf.get("facts")
    if not isinstance(facts_root, dict) or not facts_root:
        raise ValueError("Input JSON must contain a non-empty 'facts' object")

    if not concept or not isinstance(concept, str):
        raise ValueError("Specify a concept via --concept or top-level 'concept' field")

    if taxonomy:
        tax_map = facts_root.get(taxonomy)
        if not isinstance(tax_map, dict):
            raise ValueError(f"Taxonomy {taxonomy!r} not found in facts")
        if concept not in tax_map:
            raise ValueError(f"Concept {concept!r} not found in taxonomy {taxonomy!r}")
        resolved_taxonomy = taxonomy
    else:
        matches = [
            tax for tax, concepts in facts_root.items()
            if isinstance(concepts, dict) and concept in concepts
        ]
        if not matches:
            raise ValueError(f"Concept {concept!r} not found in any taxonomy")
        if len(matches) == 1:
            resolved_taxonomy = matches[0]
        else:
            preferred = [t for t in PREFERRED_TAXONOMIES if t in matches]
            if len(preferred) == 1:
                resolved_taxonomy = preferred[0]
            else:
                raise ValueError(
                    f"Concept {concept!r} exists in multiple taxonomies "
                    f"({', '.join(sorted(matches))}); specify --taxonomy"
                )

    concept_obj = facts_root[resolved_taxonomy][concept]
    if not isinstance(concept_obj, dict) or not isinstance(concept_obj.get("units"), dict):
        raise ValueError(f"Concept {concept!r} is missing a valid 'units' object")

    units_map = concept_obj["units"]
    if not units_map:
        raise ValueError(f"Concept {concept!r} has no units")

    if unit:
        if unit not in units_map:
            available = ", ".join(sorted(units_map))
            raise ValueError(f"Unit {unit!r} not found for {concept!r} (available: {available})")
        resolved_unit = unit
    elif len(units_map) == 1:
        resolved_unit = next(iter(units_map))
    else:
        available = ", ".join(sorted(units_map))
        raise ValueError(
            f"Concept {concept!r} has multiple units ({available}); specify --unit"
        )

    raw_facts = units_map[resolved_unit]
    if not isinstance(raw_facts, list) or not raw_facts:
        raise ValueError(f"No fact entries found for {concept!r} in unit {resolved_unit!r}")

    meta = {
        "cik": cf.get("cik"),
        "entity_name": cf.get("entityName"),
        "taxonomy": resolved_taxonomy,
        "concept": concept,
        "unit": resolved_unit,
    }
    return meta, raw_facts


def normalize_facts(raw_facts, unit):
    parsed = []
    seen_kinds = set()
    for idx, raw in enumerate(raw_facts):
        if not isinstance(raw, dict):
            raise ValueError(f"Fact at index {idx} must be a JSON object")
        for req in ("end", "val", "filed", "accn", "form"):
            if req not in raw or raw[req] is None:
                raise ValueError(f"Fact at index {idx} is missing required field '{req}'")
        if not isinstance(raw["accn"], str) or not raw["accn"].strip():
            raise ValueError(f"Fact at index {idx} has invalid 'accn'")
        if not isinstance(raw["form"], str) or not raw["form"].strip():
            raise ValueError(f"Fact at index {idx} has invalid 'form'")

        start_raw = raw.get("start")
        start_date = None if start_raw is None else parse_iso_date(start_raw, "start")
        end_date = parse_iso_date(raw["end"], "end")
        filed_date = parse_iso_date(raw["filed"], "filed")
        val = parse_decimal(raw["val"], "val")

        period_type, duration_days = classify_duration(start_date, end_date)
        seen_kinds.add("instant" if start_date is None else "duration")
        if len(seen_kinds) > 1:
            raise ValueError("Concept mixes instant (no start) and duration (with start) facts")

        parsed.append({
            "index": idx,
            "start": None if start_date is None else start_date.isoformat(),
            "start_date": start_date,
            "end": end_date.isoformat(),
            "end_date": end_date,
            "duration_days": duration_days,
            "period_type": period_type,
            "val": val,
            "filed": filed_date.isoformat(),
            "filed_date": filed_date,
            "accn": raw["accn"],
            "form": raw["form"],
            "filing_fy": raw.get("fy"),
            "filing_fp": raw.get("fp"),
            "frame": raw.get("frame"),
            "unit": unit,
        })

    fact_kind = next(iter(seen_kinds))
    grouped = {}
    for item in parsed:
        key = (item["start"], item["end"])
        grouped.setdefault(key, []).append(item)

    warnings = []
    periods = []
    for key, items in grouped.items():
        items.sort(key=_filing_sort_key)
        latest = items[-1]

        by_accn = {}
        for item in items:
            by_accn.setdefault(item["accn"], set()).add(item["val"])
        for accn, vals in by_accn.items():
            if len(vals) > 1:
                period_desc = f"{latest['start']}..{latest['end']}" if latest["start"] else latest["end"]
                warnings.append(
                    f"Accession {accn} reported multiple distinct values for {period_desc}; "
                    f"kept last entry."
                )

        prior_values = []
        seen_prior = set()
        for item in items[:-1]:
            if item["val"] != latest["val"]:
                sig = (item["val"], item["accn"])
                if sig not in seen_prior:
                    seen_prior.add(sig)
                    prior_values.append({
                        "val": to_json_number(item["val"]),
                        "delta": to_json_number(latest["val"] - item["val"]),
                        "filed": item["filed"],
                        "form": item["form"],
                        "accn": item["accn"],
                    })

        row = {
            "period_type": latest["period_type"],
            "start": latest["start"],
            "end": latest["end"],
            "duration_days": latest["duration_days"],
            "val": to_json_number(latest["val"]),
            "_val": latest["val"],
            "unit": unit,
            "derived": False,
            "restated": len(prior_values) > 0,
            "filed": latest["filed"],
            "form": latest["form"],
            "accn": latest["accn"],
            "filing_fy": latest["filing_fy"],
            "filing_fp": latest["filing_fp"],
            "frame": latest["frame"],
            "filing_count": len(items),
        }
        if prior_values:
            row["prior_values"] = prior_values
        periods.append(row)

    periods.sort(key=lambda r: (r["end"], PERIOD_ORDER[r["period_type"]], r["start"] or ""))
    return fact_kind, periods, warnings


def derive_missing_q4(periods, warnings):
    existing_quarter_ends = {
        r["end"] for r in periods if r["period_type"] == "quarter"
    }
    quarters_by_start = {}
    for r in periods:
        if r["period_type"] == "quarter":
            quarters_by_start.setdefault(r["start"], []).append(r)

    ytd9_by_start = {}
    for r in periods:
        if r["period_type"] == "ytd_9m":
            ytd9_by_start.setdefault(r["start"], []).append(r)

    derived_rows = []
    for ann in periods:
        if ann["period_type"] != "annual":
            continue
        if ann["end"] in existing_quarter_ends:
            continue
        ann_start = date.fromisoformat(ann["start"])
        ann_end = date.fromisoformat(ann["end"])
        candidates = [
            y for y in ytd9_by_start.get(ann["start"], [])
            if date.fromisoformat(y["end"]) < ann_end
        ]
        if not candidates:
            continue
        candidates.sort(key=lambda y: (y["end"], y["filed"]))
        ytd9 = candidates[-1]
        ytd9_end = date.fromisoformat(ytd9["end"])
        q4_start = ytd9_end + timedelta(days=1)
        q4_days = (ann_end - q4_start).days + 1
        if not (QUARTER_MIN_DAYS <= q4_days <= QUARTER_MAX_DAYS):
            warnings.append(
                f"Skipped Q4 derivation for annual ending {ann['end']}: implied Q4 span "
                f"({q4_start.isoformat()}..{ann['end']}, {q4_days} days) is outside {QUARTER_MIN_DAYS}-{QUARTER_MAX_DAYS} days."
            )
            continue

        # Check whether standalone Q1-Q3 quarters reconcile with the 9M YTD figure.
        chain = _find_quarter_chain(quarters_by_start, ann["start"], ytd9["end"], 3)
        if chain is not None:
            q123_sum = sum((q["_val"] for q in chain), Decimal(0))
            if q123_sum != ytd9["_val"]:
                diff = ytd9["_val"] - q123_sum
                warnings.append(
                    f"9M YTD ending {ytd9['end']} ({to_json_number(ytd9['_val'])}) differs from "
                    f"sum of standalone Q1-Q3 ({to_json_number(q123_sum)}) by {to_json_number(diff)}; "
                    f"check for mid-year restatements or rounding."
                )

        if ann["restated"] and not ytd9["restated"] and ytd9["filed"] < ann["filed"]:
            warnings.append(
                f"Derived Q4 ending {ann['end']} subtracts un-restated 9M YTD (filed {ytd9['filed']}) "
                f"from restated annual (filed {ann['filed']}); verify whether Q1-Q3 were also restated."
            )

        q4_val = ann["_val"] - ytd9["_val"]
        derived_rows.append({
            "period_type": "quarter",
            "start": q4_start.isoformat(),
            "end": ann["end"],
            "duration_days": q4_days,
            "val": to_json_number(q4_val),
            "_val": q4_val,
            "unit": ann["unit"],
            "derived": True,
            "derivation": "annual_minus_ytd_9m",
            "restated": ann["restated"] or ytd9["restated"],
            "filed": max(ann["filed"], ytd9["filed"]),
            "form": ann["form"],
            "accn": ann["accn"],
            "filing_fy": ann["filing_fy"],
            "filing_fp": "Q4 (derived)",
            "frame": None,
            "filing_count": 0,
            "source_periods": {
                "annual": {
                    "start": ann["start"],
                    "end": ann["end"],
                    "val": ann["val"],
                    "filed": ann["filed"],
                    "form": ann["form"],
                    "accn": ann["accn"],
                },
                "ytd_9m": {
                    "start": ytd9["start"],
                    "end": ytd9["end"],
                    "val": ytd9["val"],
                    "filed": ytd9["filed"],
                    "form": ytd9["form"],
                    "accn": ytd9["accn"],
                },
            },
        })

    combined = periods + derived_rows
    combined.sort(key=lambda r: (r["end"], PERIOD_ORDER[r["period_type"]], r["start"] or ""))
    return combined


def _find_quarter_chain(quarters_by_start, start_iso, target_end_iso, count):
    def walk(cur_start, remaining):
        for q in quarters_by_start.get(cur_start, []):
            if remaining == 1:
                if q["end"] == target_end_iso:
                    return [q]
            else:
                nxt = (date.fromisoformat(q["end"]) + timedelta(days=1)).isoformat()
                rest = walk(nxt, remaining - 1)
                if rest is not None:
                    return [q] + rest
        return None

    return walk(start_iso, count)


def sum_periods(periods):
    """Sum flow periods strictly after verifying matching durations, units, and contiguity."""
    if not isinstance(periods, list) or not periods:
        raise ValueError("Provide a non-empty list of periods to sum")

    types = []
    units = set()
    for p in periods:
        if not isinstance(p, dict):
            raise ValueError("Each period entry must be an object")
        ptype = p.get("period_type")
        if ptype == "instant":
            raise ValueError("Cannot sum instant (point-in-time) balance-sheet facts")
        if ptype not in PERIOD_ORDER:
            raise ValueError(f"Unknown period_type: {ptype!r}")
        types.append(ptype)
        if p.get("unit") is not None:
            units.add(p["unit"])

    unique_types = sorted(set(types), key=lambda t: PERIOD_ORDER[t])
    if len(unique_types) > 1:
        raise ValueError(
            f"Cannot sum mismatched period durations: {', '.join(unique_types)}"
        )
    if unique_types[0] == "other":
        raise ValueError("Cannot sum unclassified ('other') period durations")
    if len(units) > 1:
        raise ValueError(f"Cannot sum periods with mismatched units: {', '.join(sorted(units))}")

    ordered = sorted(
        periods,
        key=lambda p: (parse_iso_date(p["start"], "start"), parse_iso_date(p["end"], "end")),
    )
    for prev, curr in zip(ordered, ordered[1:]):
        prev_end = parse_iso_date(prev["end"], "end")
        curr_start = parse_iso_date(curr["start"], "start")
        expected_start = prev_end + timedelta(days=1)
        if curr_start != expected_start:
            raise ValueError(
                f"Cannot sum non-consecutive periods: {prev['start']}..{prev['end']} "
                f"followed by {curr['start']}..{curr['end']} "
                f"(expected next start {expected_start.isoformat()})"
            )

    total = Decimal(0)
    for p in ordered:
        raw_val = p["_val"] if "_val" in p else p["val"]
        total += parse_decimal(raw_val, "val")
    return total


def compute_ttm_from_quarters(quarters):
    """Compute a trailing-twelve-month sum strictly from four consecutive true quarters."""
    total = sum_periods(quarters)
    ptype = quarters[0]["period_type"]
    if ptype != "quarter":
        raise ValueError(
            f"TTM must be summed from quarter periods only; got {ptype!r}"
        )
    if len(quarters) != 4:
        raise ValueError(f"TTM requires exactly 4 consecutive quarters; got {len(quarters)}")

    ordered = sorted(quarters, key=lambda q: (q["start"], q["end"]))
    start_date = parse_iso_date(ordered[0]["start"], "start")
    end_date = parse_iso_date(ordered[-1]["end"], "end")
    total_days = (end_date - start_date).days + 1
    if not (ANNUAL_MIN_DAYS <= total_days <= ANNUAL_MAX_DAYS):
        raise ValueError(
            f"Four quarters span {total_days} days ({start_date.isoformat()}..{end_date.isoformat()}), "
            f"outside the {ANNUAL_MIN_DAYS}-{ANNUAL_MAX_DAYS} day annual range"
        )

    return {
        "start": ordered[0]["start"],
        "end": ordered[-1]["end"],
        "duration_days": total_days,
        "val": to_json_number(total),
        "includes_derived_q4": any(bool(q.get("derived")) for q in ordered),
        "includes_restated": any(bool(q.get("restated")) for q in ordered),
        "quarters": [
            {
                "start": q["start"],
                "end": q["end"],
                "val": to_json_number(q["_val"] if "_val" in q else q["val"]),
                "derived": bool(q.get("derived")),
                "restated": bool(q.get("restated")),
            }
            for q in ordered
        ],
    }


def compute_ttm_series(periods):
    quarters = [p for p in periods if p["period_type"] == "quarter"]
    quarters.sort(key=lambda q: (q["start"], q["end"]))
    by_start = {}
    for q in quarters:
        by_start.setdefault(q["start"], []).append(q)

    ttm_rows = []
    seen_windows = set()
    for q0 in quarters:
        chain = [q0]
        cur = q0
        while len(chain) < 4:
            nxt_start = (date.fromisoformat(cur["end"]) + timedelta(days=1)).isoformat()
            candidates = by_start.get(nxt_start)
            if not candidates:
                break
            cur = candidates[0]
            chain.append(cur)
        if len(chain) == 4:
            win_key = tuple((q["start"], q["end"]) for q in chain)
            if win_key in seen_windows:
                continue
            start_d = date.fromisoformat(chain[0]["start"])
            end_d = date.fromisoformat(chain[-1]["end"])
            span = (end_d - start_d).days + 1
            if ANNUAL_MIN_DAYS <= span <= ANNUAL_MAX_DAYS:
                seen_windows.add(win_key)
                ttm_rows.append(compute_ttm_from_quarters(chain))
    ttm_rows.sort(key=lambda r: (r["end"], r["start"]))
    return ttm_rows


def _strip_internal(row):
    return {k: v for k, v in row.items() if k not in ("_val", "unit")}


def analyze_companyfacts(payload, concept=None, taxonomy=None, unit=None, sum_period_keys=None):
    meta, raw_facts = resolve_concept_facts(
        payload, concept=concept, taxonomy=taxonomy, unit=unit
    )
    fact_kind, periods, warnings = normalize_facts(raw_facts, meta["unit"])

    if fact_kind == "duration":
        periods = derive_missing_q4(periods, warnings)
        ttm = compute_ttm_series(periods)
        if "/" in meta["unit"]:
            warnings.append(
                f"Unit {meta['unit']!r} is a per-share or ratio metric: derived Q4 and TTM sums "
                f"are approximations because denominators vary by period."
            )
    else:
        ttm = []

    result = {
        "cik": meta["cik"],
        "entity_name": meta["entity_name"],
        "taxonomy": meta["taxonomy"],
        "concept": meta["concept"],
        "unit": meta["unit"],
        "fact_kind": fact_kind,
        "periods": [_strip_internal(r) for r in periods],
        "ttm": ttm,
        "warnings": warnings,
    }

    if sum_period_keys is None and isinstance(payload, dict) and "sum_periods" in payload:
        sum_period_keys = payload["sum_periods"]

    if sum_period_keys is not None:
        if not isinstance(sum_period_keys, list) or not sum_period_keys:
            raise ValueError("sum_periods must be a non-empty list of 'START:END' period keys")
        index = {}
        for row in periods:
            k = f"{row['start'] or ''}:{row['end']}"
            index[k] = row
        selected = []
        for raw_key in sum_period_keys:
            if not isinstance(raw_key, str) or raw_key not in index:
                raise ValueError(f"Requested period {raw_key!r} not found in normalized periods")
            selected.append(index[raw_key])
        result["requested_ttm"] = compute_ttm_from_quarters(selected)

    return result


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Normalize SEC EDGAR companyfacts JSON into aligned fiscal periods and TTM."
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Path to companyfacts JSON file (reads stdin when omitted or '-')",
    )
    parser.add_argument("--concept", help="XBRL concept name (e.g. Revenues)")
    parser.add_argument("--taxonomy", help="XBRL taxonomy namespace (e.g. us-gaap, ifrs-full)")
    parser.add_argument("--unit", help="Unit key inside concept units (e.g. USD, shares)")
    parser.add_argument(
        "--sum-periods",
        help="Comma-separated START:END keys to validate and sum as a 4-quarter TTM",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        if args.file and args.file != "-":
            with open(args.file, "r", encoding="utf-8") as fh:
                payload = json.load(fh, parse_float=Decimal)
        else:
            payload = json.load(sys.stdin, parse_float=Decimal)

        sum_keys = None
        if args.sum_periods is not None:
            sum_keys = [s.strip() for s in args.sum_periods.split(",") if s.strip()]
            if not sum_keys:
                raise ValueError("--sum-periods must list at least one START:END key")

        output = analyze_companyfacts(
            payload,
            concept=args.concept,
            taxonomy=args.taxonomy,
            unit=args.unit,
            sum_period_keys=sum_keys,
        )
        print(json.dumps(output, indent=2))
    except (OSError, ValueError, InvalidOperation, json.JSONDecodeError) as exc:
        sys.exit(f"Invalid input: {exc}")


if __name__ == "__main__":
    main()
