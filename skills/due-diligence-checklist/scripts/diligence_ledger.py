"""Track public-company due diligence coverage, evidence freshness, and decision blockers.

Reads a JSON diligence findings payload (from a file path argument or stdin) together
with the structured checklist catalogue (`references/checklist.json`) and writes a
deterministic due diligence ledger to stdout. Uses Python standard library only and
performs no network I/O. Rounds coverage ratios only at output.

This tool outputs an audit ledger—never a numeric quality score or a buy/sell verdict.

Ledger definitions and primary regulatory references:
1. Coverage (overall and per area):
     applicable_items = total_items - not_applicable_items
     checked_items    = count of catalogue items with status in {clear, concern, red_flag}
     unchecked_items  = applicable_items - checked_items  (explicit not_checked + omitted)
     coverage_ratio   = checked_items / applicable_items  (null when applicable_items == 0)
     coverage_pct     = 100 * checked_items / applicable_items  (null when applicable_items == 0)
2. Evidence freshness:
     evidence_age_days = (as_of - evidence_date).days
     A dated finding is stale when evidence_age_days > max_evidence_age_days (default 120).
     An evidence_date later than as_of is rejected as a point-in-time error.
3. Source verification:
     Any checked finding (clear, concern, red_flag) with source_type != "primary" is
     flagged in non_primary_findings for verification against primary issuer filings.
4. Decision blockers:
     blockers = all catalogue red_flag findings + all unchecked catalogue items whose
     criticality is "critical".
5. Catalogue references follow primary public disclosure rules where applicable:
     SEC Exchange Act Forms 10-K (Items 1, 1A, 1B, 1C, 3, 5, 7, 7A, 8, 9, 9A, 9B, 13, 14),
     10-Q, 8-K (Items 1.01, 1.05, 2.01, 2.02, 2.04, 3.01, 3.02, 4.01, 4.02, 5.02, 5.07),
     12b-25, DEF 14A (Regulation S-K Item 404), Form 4, Schedules 13D/13G, Form 13F,
     Regulation G / Item 10(e), and US GAAP / IFRS (ASC 205-40, 260-10-45, 280-10-50-42,
     326, 350, 405-50, 450-20, 606, 718, 740, 842, 850; IFRS 8, 15, 16).
"""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import sys

DEFAULT_CATALOGUE_PATH = Path(__file__).resolve().parents[1] / "references" / "checklist.json"
DEFAULT_MAX_EVIDENCE_AGE_DAYS = 120
MAX_AGE_LIMIT_DAYS = 36500

ALLOWED_TOP_KEYS = {"company", "as_of", "max_evidence_age_days", "findings"}
ALLOWED_FINDING_KEYS = {
    "item_id",
    "status",
    "evidence",
    "source_type",
    "evidence_date",
    "note",
}
ALLOWED_STATUSES = {"clear", "concern", "red_flag", "not_checked", "not_applicable"}
CHECKED_STATUSES = {"clear", "concern", "red_flag"}
ALLOWED_SOURCE_TYPES = {"primary", "secondary", "none"}

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
QUANT_4 = Decimal("0.0001")
QUANT_2 = Decimal("0.01")


def _parse_iso_date(value, field_name):
    if not isinstance(value, str) or not ISO_DATE_RE.match(value):
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date string")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid calendar date: {value}") from exc


def _parse_nonempty_str(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _parse_optional_str(value, field_name):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string or null")
    return value.strip()


def _round_ratio(checked, applicable):
    if applicable == 0:
        return None, None
    ratio = Decimal(checked) / Decimal(applicable)
    pct = Decimal(checked * 100) / Decimal(applicable)
    return (
        float(ratio.quantize(QUANT_4, rounding=ROUND_HALF_UP)),
        float(pct.quantize(QUANT_2, rounding=ROUND_HALF_UP)),
    )


def load_catalogue(path=None):
    """Load and validate a checklist catalogue JSON file."""
    cat_path = Path(path) if path is not None else DEFAULT_CATALOGUE_PATH
    raw = json.loads(cat_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Catalogue must be a JSON object")

    crit_order = raw.get("criticality_order")
    if not isinstance(crit_order, list) or not crit_order or not all(
        isinstance(c, str) and c for c in crit_order
    ):
        raise ValueError("Catalogue must define a non-empty criticality_order list")
    if "critical" not in crit_order:
        raise ValueError("Catalogue criticality_order must include 'critical'")
    crit_rank = {level: idx for idx, level in enumerate(crit_order)}

    areas = raw.get("areas")
    if not isinstance(areas, list) or not areas:
        raise ValueError("Catalogue must define a non-empty areas list")
    area_map = {}
    for area in areas:
        if not isinstance(area, dict) or "id" not in area or "label" not in area:
            raise ValueError("Each catalogue area must include id and label")
        area_id = _parse_nonempty_str(area["id"], "catalogue.area.id")
        if area_id in area_map:
            raise ValueError(f"Duplicate catalogue area id: {area_id}")
        area_map[area_id] = {
            "id": area_id,
            "label": _parse_nonempty_str(area["label"], f"catalogue.area[{area_id}].label"),
        }

    items = raw.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("Catalogue must define a non-empty items list")
    seen_ids = set()
    validated_items = []
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f"Catalogue item at index {idx} must be an object")
        item_id = _parse_nonempty_str(item.get("id"), f"catalogue.items[{idx}].id")
        if item_id in seen_ids:
            raise ValueError(f"Duplicate catalogue item id: {item_id}")
        seen_ids.add(item_id)

        area_id = _parse_nonempty_str(item.get("area"), f"catalogue.items[{item_id}].area")
        if area_id not in area_map:
            raise ValueError(f"Catalogue item {item_id} references unknown area: {area_id}")

        crit = _parse_nonempty_str(
            item.get("criticality"), f"catalogue.items[{item_id}].criticality"
        )
        if crit not in crit_rank:
            raise ValueError(f"Catalogue item {item_id} has unknown criticality: {crit}")

        sibling = item.get("sibling_skill")
        if sibling is not None and (not isinstance(sibling, str) or not sibling.strip()):
            raise ValueError(
                f"Catalogue item {item_id} sibling_skill must be a non-empty string or null"
            )

        validated_items.append({
            "index": idx,
            "id": item_id,
            "area": area_id,
            "criticality": crit,
            "criticality_rank": crit_rank[crit],
            "question": _parse_nonempty_str(
                item.get("question"), f"catalogue.items[{item_id}].question"
            ),
            "where_to_find": _parse_nonempty_str(
                item.get("where_to_find"), f"catalogue.items[{item_id}].where_to_find"
            ),
            "red_flag": _parse_nonempty_str(
                item.get("red_flag"), f"catalogue.items[{item_id}].red_flag"
            ),
            "sibling_skill": sibling.strip() if isinstance(sibling, str) else None,
        })

    return {
        "version": str(raw.get("version", "1.0")),
        "criticality_order": list(crit_order),
        "areas": list(area_map.values()),
        "items": validated_items,
    }


def _parse_findings(raw_findings, as_of):
    if not isinstance(raw_findings, list):
        raise ValueError("findings must be a list of finding objects")

    parsed = []
    seen_ids = set()
    for idx, entry in enumerate(raw_findings):
        label = f"findings[{idx}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{label} must be a JSON object")
        unknown_keys = sorted(set(entry) - ALLOWED_FINDING_KEYS)
        if unknown_keys:
            raise ValueError(f"Unknown field(s) in {label}: {', '.join(unknown_keys)}")

        for req in ("item_id", "status", "source_type"):
            if req not in entry:
                raise ValueError(f"Missing required field '{req}' in {label}")

        item_id = _parse_nonempty_str(entry["item_id"], f"{label}.item_id")
        if item_id in seen_ids:
            raise ValueError(f"Duplicate item_id in findings: {item_id}")
        seen_ids.add(item_id)

        status = entry["status"]
        if not isinstance(status, str) or status not in ALLOWED_STATUSES:
            raise ValueError(
                f"{label}.status must be one of: {', '.join(sorted(ALLOWED_STATUSES))}"
            )

        source_type = entry["source_type"]
        if not isinstance(source_type, str) or source_type not in ALLOWED_SOURCE_TYPES:
            raise ValueError(
                f"{label}.source_type must be one of: {', '.join(sorted(ALLOWED_SOURCE_TYPES))}"
            )

        evidence = _parse_optional_str(entry.get("evidence"), f"{label}.evidence")
        note = _parse_optional_str(entry.get("note"), f"{label}.note")

        raw_date = entry.get("evidence_date")
        if raw_date is None or raw_date == "":
            ev_date = None
            ev_date_str = None
            age_days = None
        else:
            ev_date = _parse_iso_date(raw_date, f"{label}.evidence_date")
            if ev_date > as_of:
                raise ValueError(
                    f"{label}.evidence_date ({raw_date}) cannot be after as_of ({as_of.isoformat()})"
                )
            ev_date_str = ev_date.isoformat()
            age_days = (as_of - ev_date).days

        parsed.append({
            "item_id": item_id,
            "status": status,
            "evidence": evidence,
            "source_type": source_type,
            "evidence_date": ev_date_str,
            "evidence_age_days": age_days,
            "note": note,
        })
    return parsed


def build_ledger(payload, catalogue=None):
    """Validate diligence findings and build a deterministic due diligence ledger."""
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")
    unknown_top = sorted(set(payload) - ALLOWED_TOP_KEYS)
    if unknown_top:
        raise ValueError(f"Unknown top-level field(s): {', '.join(unknown_top)}")

    for req in ("company", "as_of", "findings"):
        if req not in payload:
            raise ValueError(f"Missing required top-level field: {req}")

    company = _parse_nonempty_str(payload["company"], "company")
    as_of = _parse_iso_date(payload["as_of"], "as_of")

    raw_max_age = payload.get("max_evidence_age_days")
    if raw_max_age is None:
        max_age = DEFAULT_MAX_EVIDENCE_AGE_DAYS
    elif isinstance(raw_max_age, bool) or not isinstance(raw_max_age, int):
        raise ValueError("max_evidence_age_days must be a nonnegative integer")
    else:
        max_age = raw_max_age
    if max_age < 0 or max_age > MAX_AGE_LIMIT_DAYS:
        raise ValueError(
            f"max_evidence_age_days must be between 0 and {MAX_AGE_LIMIT_DAYS}"
        )

    cat = load_catalogue() if catalogue is None else catalogue
    items_by_id = {item["id"]: item for item in cat["items"]}
    findings = _parse_findings(payload["findings"], as_of)

    matched_by_id = {}
    unknown_item_ids = []
    warnings = []

    for finding in findings:
        item_id = finding["item_id"]
        if item_id in items_by_id:
            matched_by_id[item_id] = finding
        else:
            unknown_item_ids.append(item_id)
            warnings.append(
                f"Unknown item_id '{item_id}' (status='{finding['status']}') is not in "
                "the catalogue and was excluded from coverage and blocker counts."
            )

    status_counts = {
        "clear": 0,
        "concern": 0,
        "red_flag": 0,
        "not_checked": 0,
        "not_applicable": 0,
        "omitted": 0,
    }
    area_stats = {
        area["id"]: {
            "area": area["id"],
            "label": area["label"],
            "total_items": 0,
            "not_applicable_items": 0,
            "applicable_items": 0,
            "checked_items": 0,
            "unchecked_items": 0,
            "clear": 0,
            "concern": 0,
            "red_flag": 0,
        }
        for area in cat["areas"]
    }

    unchecked_raw = []
    red_flags_raw = []
    concerns_raw = []
    non_primary_raw = []
    stale_raw = []

    missing_date_ids = []
    blank_evidence_ids = []
    unjustified_na_ids = []
    critical_na_ids = []
    not_checked_with_source_ids = []

    for item in cat["items"]:
        item_id = item["id"]
        area_bucket = area_stats[item["area"]]
        area_bucket["total_items"] += 1
        finding = matched_by_id.get(item_id)

        if finding is None:
            status_counts["omitted"] += 1
            area_bucket["applicable_items"] += 1
            area_bucket["unchecked_items"] += 1
            unchecked_raw.append((
                item["criticality_rank"],
                item["index"],
                {
                    "item_id": item_id,
                    "area": item["area"],
                    "criticality": item["criticality"],
                    "recorded": False,
                    "question": item["question"],
                    "where_to_find": item["where_to_find"],
                    "sibling_skill": item["sibling_skill"],
                    "note": "",
                },
            ))
            continue

        status = finding["status"]
        status_counts[status] += 1

        if status == "not_applicable":
            area_bucket["not_applicable_items"] += 1
            if not finding["note"]:
                unjustified_na_ids.append(item_id)
            if item["criticality"] == "critical":
                critical_na_ids.append(item_id)
        elif status == "not_checked":
            area_bucket["applicable_items"] += 1
            area_bucket["unchecked_items"] += 1
            if finding["source_type"] != "none":
                not_checked_with_source_ids.append(item_id)
            unchecked_raw.append((
                item["criticality_rank"],
                item["index"],
                {
                    "item_id": item_id,
                    "area": item["area"],
                    "criticality": item["criticality"],
                    "recorded": True,
                    "question": item["question"],
                    "where_to_find": item["where_to_find"],
                    "sibling_skill": item["sibling_skill"],
                    "note": finding["note"],
                },
            ))
        else:
            # Checked: clear | concern | red_flag
            area_bucket["applicable_items"] += 1
            area_bucket["checked_items"] += 1
            area_bucket[status] += 1

            if finding["evidence_date"] is None:
                missing_date_ids.append(item_id)
            if not finding["evidence"]:
                blank_evidence_ids.append(item_id)

            if finding["source_type"] != "primary":
                non_primary_raw.append((
                    item["criticality_rank"],
                    item["index"],
                    {
                        "item_id": item_id,
                        "area": item["area"],
                        "criticality": item["criticality"],
                        "status": status,
                        "source_type": finding["source_type"],
                        "evidence": finding["evidence"],
                        "evidence_date": finding["evidence_date"],
                        "where_to_find": item["where_to_find"],
                        "note": finding["note"],
                    },
                ))

            detail = {
                "item_id": item_id,
                "area": item["area"],
                "criticality": item["criticality"],
                "question": item["question"],
                "evidence": finding["evidence"],
                "source_type": finding["source_type"],
                "evidence_date": finding["evidence_date"],
                "evidence_age_days": finding["evidence_age_days"],
                "note": finding["note"],
                "sibling_skill": item["sibling_skill"],
            }
            if status == "red_flag":
                red_flags_raw.append((item["criticality_rank"], item["index"], detail))
            elif status == "concern":
                concerns_raw.append((item["criticality_rank"], item["index"], detail))

        if (
            finding["evidence_age_days"] is not None
            and finding["evidence_age_days"] > max_age
        ):
            stale_raw.append((
                -finding["evidence_age_days"],
                item["criticality_rank"],
                item["index"],
                {
                    "item_id": item_id,
                    "area": item["area"],
                    "criticality": item["criticality"],
                    "status": status,
                    "evidence": finding["evidence"],
                    "source_type": finding["source_type"],
                    "evidence_date": finding["evidence_date"],
                    "evidence_age_days": finding["evidence_age_days"],
                    "max_evidence_age_days": max_age,
                },
            ))

    coverage_by_area = []
    for area in cat["areas"]:
        bucket = area_stats[area["id"]]
        ratio, pct = _round_ratio(bucket["checked_items"], bucket["applicable_items"])
        if bucket["applicable_items"] == 0:
            warnings.append(
                f"Area '{bucket['area']}' has 0 applicable items; coverage_ratio is null."
            )
        coverage_by_area.append({
            "area": bucket["area"],
            "label": bucket["label"],
            "total_items": bucket["total_items"],
            "not_applicable_items": bucket["not_applicable_items"],
            "applicable_items": bucket["applicable_items"],
            "checked_items": bucket["checked_items"],
            "unchecked_items": bucket["unchecked_items"],
            "coverage_ratio": ratio,
            "coverage_pct": pct,
            "clear": bucket["clear"],
            "concern": bucket["concern"],
            "red_flag": bucket["red_flag"],
        })

    total_items = len(cat["items"])
    na_total = status_counts["not_applicable"]
    applicable_total = total_items - na_total
    checked_total = status_counts["clear"] + status_counts["concern"] + status_counts["red_flag"]
    unchecked_total = applicable_total - checked_total
    overall_ratio, overall_pct = _round_ratio(checked_total, applicable_total)

    if applicable_total == 0:
        warnings.append(
            "All catalogue items are marked not_applicable; overall coverage_ratio is null."
        )
    elif checked_total == 0:
        warnings.append("No applicable catalogue items have been checked yet.")

    unchecked_items = [row for _, _, row in sorted(unchecked_raw, key=lambda r: (r[0], r[1]))]
    red_flags = [row for _, _, row in sorted(red_flags_raw, key=lambda r: (r[0], r[1]))]
    concerns = [row for _, _, row in sorted(concerns_raw, key=lambda r: (r[0], r[1]))]
    non_primary_findings = [
        row for _, _, row in sorted(non_primary_raw, key=lambda r: (r[0], r[1]))
    ]
    stale_findings = [
        row for _, _, _, row in sorted(stale_raw, key=lambda r: (r[0], r[1], r[2]))
    ]

    blockers = []
    for rf in red_flags:
        item = items_by_id[rf["item_id"]]
        blockers.append({
            "blocker_type": "red_flag",
            "item_id": rf["item_id"],
            "area": rf["area"],
            "criticality": rf["criticality"],
            "status": "red_flag",
            "question": rf["question"],
            "evidence": rf["evidence"],
            "source_type": rf["source_type"],
            "where_to_find": item["where_to_find"],
            "sibling_skill": rf["sibling_skill"],
            "note": rf["note"],
        })
    for uc in unchecked_items:
        if uc["criticality"] == "critical":
            blockers.append({
                "blocker_type": "unchecked_critical",
                "item_id": uc["item_id"],
                "area": uc["area"],
                "criticality": uc["criticality"],
                "status": "not_checked" if uc["recorded"] else "omitted",
                "question": uc["question"],
                "evidence": "",
                "source_type": "none",
                "where_to_find": uc["where_to_find"],
                "sibling_skill": uc["sibling_skill"],
                "note": uc["note"],
            })

    if non_primary_findings:
        warnings.append(
            f"{len(non_primary_findings)} checked finding(s) rely on non-primary sources "
            "and must be verified against primary filings."
        )
    if stale_findings:
        warnings.append(
            f"{len(stale_findings)} finding(s) have evidence older than "
            f"{max_age} days relative to {as_of.isoformat()}."
        )
    if missing_date_ids:
        warnings.append(
            "Checked finding(s) missing evidence_date (staleness unverified): "
            + ", ".join(missing_date_ids)
        )
    if blank_evidence_ids:
        warnings.append(
            "Checked finding(s) missing an evidence source description: "
            + ", ".join(blank_evidence_ids)
        )
    if unjustified_na_ids:
        warnings.append(
            "Item(s) marked not_applicable without a justification note: "
            + ", ".join(unjustified_na_ids)
        )
    if critical_na_ids:
        warnings.append(
            "Critical item(s) marked not_applicable (confirm zero exposure was not "
            "misclassified instead of clear): " + ", ".join(critical_na_ids)
        )
    if not_checked_with_source_ids:
        warnings.append(
            "Item(s) marked not_checked with source_type != 'none': "
            + ", ".join(not_checked_with_source_ids)
        )

    return {
        "company": company,
        "as_of": as_of.isoformat(),
        "max_evidence_age_days": max_age,
        "catalogue_version": cat["version"],
        "overall_coverage": {
            "total_items": total_items,
            "not_applicable_items": na_total,
            "applicable_items": applicable_total,
            "checked_items": checked_total,
            "unchecked_items": unchecked_total,
            "coverage_ratio": overall_ratio,
            "coverage_pct": overall_pct,
            "status_counts": status_counts,
        },
        "coverage_by_area": coverage_by_area,
        "blockers": blockers,
        "red_flags": red_flags,
        "concerns": concerns,
        "non_primary_findings": non_primary_findings,
        "stale_findings": stale_findings,
        "unknown_item_ids": unknown_item_ids,
        "unchecked_items": unchecked_items,
        "warnings": warnings,
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    catalogue_path = None
    positional = []

    idx = 0
    while idx < len(args):
        if args[idx] == "--catalogue":
            if idx + 1 >= len(args):
                sys.exit("Invalid input: --catalogue requires a file path")
            catalogue_path = args[idx + 1]
            idx += 2
        elif args[idx].startswith("--"):
            sys.exit(f"Invalid input: unknown option {args[idx]}")
        else:
            positional.append(args[idx])
            idx += 1

    if len(positional) > 1:
        sys.exit(
            "Invalid input: pass at most one JSON file path (optional --catalogue PATH) or pipe JSON on stdin"
        )

    try:
        if len(positional) == 1:
            raw_text = Path(positional[0]).read_text(encoding="utf-8")
        else:
            raw_text = sys.stdin.read()
        if not raw_text.strip():
            raise ValueError("Empty input; provide a JSON object via file argument or stdin")
        payload = json.loads(raw_text)
        catalogue = load_catalogue(catalogue_path)
        result = build_ledger(payload, catalogue=catalogue)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        sys.exit(f"Invalid input: {exc}")

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
