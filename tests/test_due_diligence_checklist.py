import copy
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "due-diligence-checklist"
SCRIPT_PATH = SKILL_DIR / "scripts" / "diligence_ledger.py"
CATALOGUE_PATH = SKILL_DIR / "references" / "checklist.json"
SAMPLE_FINDINGS_PATH = SKILL_DIR / "references" / "sample_findings.json"

ALLOWED_SIBLING_SKILLS = {
    "macroplane-investment-research",
    "macroplane-supply-chain",
    "macroplane-theme-to-trade",
    "earnings-review",
    "event-study",
    "due-diligence-checklist",
    "sec-filing-due-diligence",
    "earnings-quality-forensics",
    "capital-structure-and-dilution",
    "insider-and-institutional-ownership",
    "reverse-dcf-valuation",
    "comparable-company-analysis",
    "trade-idea-construction",
    "pair-trade-construction",
    "merger-arbitrage",
    "position-sizing",
    "options-payoff-and-greeks",
    "backtest-overfitting-audit",
    "macroplane-trade-ideas",
    "macroplane-baskets",
    "research-report-writing",
    "macroplane-reports",
    "macroplane-portfolio-review",
    "macroplane-risk-backtest",
    "macroplane-portfolio-rebalance",
    "macroplane-accounts",
}


def _load_module():
    spec = importlib.util.spec_from_file_location("diligence_ledger", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


DL = _load_module()


def _mini_catalogue():
    """Small 6-item, 3-area synthetic catalogue for independent hand-computed tests."""
    return {
        "version": "test-1.0",
        "criticality_order": ["critical", "high", "standard"],
        "areas": [
            {"id": "integrity", "label": "Period and filing integrity"},
            {"id": "controls", "label": "Governance and controls"},
            {"id": "market", "label": "Market structure"},
        ],
        "items": [
            {
                "index": 0,
                "id": "int_timely",
                "area": "integrity",
                "criticality": "critical",
                "criticality_rank": 0,
                "question": "Are periodic filings timely?",
                "where_to_find": "Form 12b-25 and EDGAR submissions",
                "red_flag": "Late filing notice citing audit issues",
                "sibling_skill": "sec-filing-due-diligence",
            },
            {
                "index": 1,
                "id": "int_nongaap",
                "area": "integrity",
                "criticality": "high",
                "criticality_rank": 1,
                "question": "Do non-GAAP metrics reconcile cleanly to GAAP?",
                "where_to_find": "Form 8-K Item 2.02",
                "red_flag": "Recurring one-time adjustments",
                "sibling_skill": "sec-filing-due-diligence",
            },
            {
                "index": 2,
                "id": "ctl_icfr",
                "area": "controls",
                "criticality": "critical",
                "criticality_rank": 0,
                "question": "Are internal controls effective?",
                "where_to_find": "Form 10-K Item 9A",
                "red_flag": "Unremediated material weakness",
                "sibling_skill": "sec-filing-due-diligence",
            },
            {
                "index": 3,
                "id": "ctl_related",
                "area": "controls",
                "criticality": "high",
                "criticality_rank": 1,
                "question": "Are related-party transactions arm's length?",
                "where_to_find": "DEF 14A Regulation S-K Item 404",
                "red_flag": "Material insider supplier contract",
                "sibling_skill": "sec-filing-due-diligence",
            },
            {
                "index": 4,
                "id": "mkt_float",
                "area": "market",
                "criticality": "high",
                "criticality_rank": 1,
                "question": "Is free float liquid?",
                "where_to_find": "Exchange ADV and 10-K cover page",
                "red_flag": "Thin ADV and wide spread",
                "sibling_skill": None,
            },
            {
                "index": 5,
                "id": "mkt_borrow",
                "area": "market",
                "criticality": "standard",
                "criticality_rank": 2,
                "question": "Is stock borrow available at general collateral?",
                "where_to_find": "Prime-broker stock-loan desk",
                "red_flag": "Hard-to-borrow special fee",
                "sibling_skill": None,
            },
        ],
    }


class DueDiligenceChecklistTest(unittest.TestCase):
    def test_catalogue_completeness_and_skill_structure(self):
        cat = DL.load_catalogue(CATALOGUE_PATH)
        self.assertGreaterEqual(len(cat["items"]), 45)
        self.assertLessEqual(len(cat["items"]), 60)
        self.assertEqual(len(cat["items"]), 52)
        self.assertEqual(len(cat["areas"]), 10)

        expected_areas = {
            "business_and_unit_economics",
            "financial_statements_and_period_integrity",
            "accounting_quality",
            "capital_structure_liquidity_and_dilution",
            "governance_auditor_and_controls",
            "ownership_and_insider_activity",
            "legal_regulatory_and_contingent_liabilities",
            "customers_suppliers_and_concentration",
            "valuation_and_expectations",
            "market_structure",
        }
        self.assertEqual({a["id"] for a in cat["areas"]}, expected_areas)

        for item in cat["items"]:
            if item["sibling_skill"] is not None:
                self.assertIn(item["sibling_skill"], ALLOWED_SIBLING_SKILLS)

        # Verify required primary-source references appear in the catalogue
        raw_cat_text = CATALOGUE_PATH.read_text(encoding="utf-8")
        for needle in (
            "Item 4.01",
            "Item 4.02",
            "12b-25",
            "Item 9A",
            "Item 1A",
            "Item 3",
            "going-concern",
            "Critical Audit Matters",
            "Item 404",
            "ASC 280",
        ):
            self.assertIn(needle, raw_cat_text)

        # Verify SKILL.md links and example.md internal-only links
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("(references/example.md)", skill_md)
        body = skill_md.split("---\n", 2)[2].lstrip("\n")
        self.assertGreaterEqual(len(body.splitlines()), 40)
        self.assertLessEqual(len(body.splitlines()), 85)

        example_md = (SKILL_DIR / "references" / "example.md").read_text(encoding="utf-8")
        for link in re.findall(r"\]\(([^)]+)\)", example_md):
            target = (SKILL_DIR / "references" / link).resolve()
            self.assertIn(SKILL_DIR.resolve(), target.parents)
            self.assertTrue(target.is_file(), f"Broken link in example.md: {link}")

    def test_worked_example_exact_numbers_and_byte_for_byte_reproducibility(self):
        payload = json.loads(SAMPLE_FINDINGS_PATH.read_text(encoding="utf-8"))
        res = DL.build_ledger(payload)

        # No numeric score or buy/sell verdict keys anywhere at top level
        for forbidden in ("score", "grade", "rating", "verdict", "recommendation"):
            self.assertNotIn(forbidden, res)

        # Hand-computed overall coverage: 9 checked / (52 - 1 N/A = 51 applicable)
        cov = res["overall_coverage"]
        self.assertEqual(cov["total_items"], 52)
        self.assertEqual(cov["not_applicable_items"], 1)
        self.assertEqual(cov["applicable_items"], 51)
        self.assertEqual(cov["checked_items"], 9)
        self.assertEqual(cov["unchecked_items"], 42)
        self.assertEqual(cov["coverage_ratio"], 0.1765)  # 9/51 = 0.1764705...
        self.assertEqual(cov["coverage_pct"], 17.65)
        self.assertEqual(
            cov["status_counts"],
            {
                "clear": 6,
                "concern": 2,
                "red_flag": 1,
                "not_checked": 2,
                "not_applicable": 1,
                "omitted": 40,
            },
        )

        # Hand-computed per-area coverage
        by_area = {row["area"]: row for row in res["coverage_by_area"]}
        self.assertEqual(by_area["business_and_unit_economics"]["coverage_ratio"], 0.2)
        self.assertEqual(
            by_area["financial_statements_and_period_integrity"]["coverage_ratio"], 0.5
        )
        self.assertEqual(by_area["accounting_quality"]["applicable_items"], 5)
        self.assertEqual(by_area["accounting_quality"]["coverage_ratio"], 0.2)
        self.assertEqual(
            by_area["capital_structure_liquidity_and_dilution"]["coverage_ratio"], 0.3333
        )
        self.assertEqual(
            by_area["governance_auditor_and_controls"]["coverage_ratio"], 0.1667
        )
        self.assertEqual(by_area["ownership_and_insider_activity"]["coverage_ratio"], 0.0)
        self.assertEqual(
            by_area["legal_regulatory_and_contingent_liabilities"]["coverage_ratio"], 0.0
        )
        self.assertEqual(
            by_area["customers_suppliers_and_concentration"]["coverage_ratio"], 0.2
        )
        self.assertEqual(by_area["valuation_and_expectations"]["coverage_ratio"], 0.0)
        self.assertEqual(by_area["market_structure"]["coverage_ratio"], 0.0)

        # Blockers = 1 red_flag + 7 unchecked critical = 8
        self.assertEqual(len(res["blockers"]), 8)
        self.assertEqual(res["blockers"][0]["blocker_type"], "red_flag")
        self.assertEqual(res["blockers"][0]["item_id"], "gov_internal_controls_icfr")
        unchecked_crit_ids = [
            b["item_id"] for b in res["blockers"] if b["blocker_type"] == "unchecked_critical"
        ]
        self.assertEqual(
            unchecked_crit_ids,
            [
                "acc_revenue_recognition_receivables",
                "cap_diluted_share_count_overhang",
                "gov_auditor_change_cams",
                "gov_related_party_transactions",
                "leg_litigation_contingencies",
                "leg_regulatory_investigations",
                "val_ev_bridge_integrity",
            ],
        )
        # First unchecked_critical was explicitly recorded as not_checked
        self.assertEqual(res["blockers"][1]["status"], "not_checked")
        self.assertEqual(res["blockers"][2]["status"], "omitted")

        # Red flags, concerns, non-primary, stale, unknown, warnings
        self.assertEqual([r["item_id"] for r in res["red_flags"]], ["gov_internal_controls_icfr"])
        self.assertEqual(
            [c["item_id"] for c in res["concerns"]],
            ["acc_cash_conversion_accruals", "csc_customer_concentration"],
        )
        self.assertEqual(
            [n["item_id"] for n in res["non_primary_findings"]],
            ["cap_debt_maturity_covenants"],
        )
        self.assertEqual(
            [(s["item_id"], s["evidence_age_days"]) for s in res["stale_findings"]],
            [
                ("cap_going_concern_runway", 168),
                ("csc_customer_concentration", 168),
            ],
        )
        self.assertEqual(res["unknown_item_ids"], [])
        self.assertEqual(len(res["warnings"]), 2)

        # Unchecked items must be ordered strictly by criticality: critical -> high -> standard
        rank_map = {"critical": 0, "high": 1, "standard": 2}
        ranks = [rank_map[u["criticality"]] for u in res["unchecked_items"]]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(len(res["unchecked_items"]), 42)

        # Verify SKILL.md command reproduces references/example.md output byte for byte
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        example_md = (SKILL_DIR / "references" / "example.md").read_text(encoding="utf-8")
        cmd = skill_md.split("```sh\n")[1].split("\n```")[0]
        expected_output = (
            example_md.split("## Script output\n\n```json\n")[1].split("\n```")[0] + "\n"
        )
        proc = subprocess.run(
            cmd, shell=True, cwd=SKILL_DIR, text=True, capture_output=True, check=True
        )
        self.assertEqual(proc.stdout, expected_output)

    def test_hand_computed_clean_full_coverage_and_staleness_boundary(self):
        # Independent hand-computed case 1: 6-item catalogue, 5 checked primary fresh
        # (including one at exact 120-day boundary: 2026-08-15 - 2026-04-17 = 120 days)
        # and 1 justified non-critical not_applicable -> 5/5 = 100%, 0 blockers, 0 warnings.
        cat = _mini_catalogue()
        payload = {
            "company": "Cedar Valley Manufacturing",
            "as_of": "2026-08-15",
            "findings": [
                {
                    "item_id": "int_timely",
                    "status": "clear",
                    "evidence": "EDGAR submissions Q2 2026",
                    "source_type": "primary",
                    "evidence_date": "2026-08-15",  # 0 days old
                    "note": "All filings timely.",
                },
                {
                    "item_id": "int_nongaap",
                    "status": "clear",
                    "evidence": "Form 8-K Item 2.02",
                    "source_type": "primary",
                    "evidence_date": "2026-04-17",  # exactly 120 days old (not stale)
                    "note": "Clean GAAP reconciliation.",
                },
                {
                    "item_id": "ctl_icfr",
                    "status": "clear",
                    "evidence": "Form 10-K Item 9A and Q2 10-Q Item 4",
                    "source_type": "primary",
                    "evidence_date": "2026-08-01",
                    "note": "ICFR effective.",
                },
                {
                    "item_id": "ctl_related",
                    "status": "clear",
                    "evidence": "DEF 14A Item 404",
                    "source_type": "primary",
                    "evidence_date": "2026-05-01",
                    "note": "No related-party transactions above $120k.",
                },
                {
                    "item_id": "mkt_float",
                    "status": "clear",
                    "evidence": "Exchange 90d ADV and 10-K cover",
                    "source_type": "primary",
                    "evidence_date": "2026-08-14",
                    "note": "$45M daily dollar volume, 88% free float.",
                },
                {
                    "item_id": "mkt_borrow",
                    "status": "not_applicable",
                    "evidence": "Long-only mandate scope",
                    "source_type": "primary",
                    "evidence_date": "2026-08-15",
                    "note": "Long-only review; borrow fee applies only to short positions.",
                },
            ],
        }
        res = DL.build_ledger(payload, catalogue=cat)
        self.assertEqual(res["max_evidence_age_days"], 120)
        self.assertEqual(res["overall_coverage"]["applicable_items"], 5)
        self.assertEqual(res["overall_coverage"]["checked_items"], 5)
        self.assertEqual(res["overall_coverage"]["coverage_ratio"], 1.0)
        self.assertEqual(res["overall_coverage"]["coverage_pct"], 100.0)
        self.assertEqual(res["blockers"], [])
        self.assertEqual(res["unchecked_items"], [])
        self.assertEqual(res["stale_findings"], [])
        self.assertEqual(res["non_primary_findings"], [])
        self.assertEqual(res["warnings"], [])

        # Pushing int_nongaap back by 1 day (2026-04-16 -> 121 days) triggers staleness
        payload_stale = copy.deepcopy(payload)
        payload_stale["findings"][1]["evidence_date"] = "2026-04-16"
        res_stale = DL.build_ledger(payload_stale, catalogue=cat)
        self.assertEqual(
            [(s["item_id"], s["evidence_age_days"]) for s in res_stale["stale_findings"]],
            [("int_nongaap", 121)],
        )
        self.assertEqual(len(res_stale["warnings"]), 1)

    def test_hand_computed_unknown_ids_non_primary_warnings_and_blockers(self):
        # Independent hand-computed case 2:
        # 6-item mini catalogue:
        #   - int_timely (critical): omitted -> unchecked_critical blocker
        #   - int_nongaap (high): concern, secondary, 2026-01-15 (age 212d > 90d), blank evidence
        #   - ctl_icfr (critical): not_applicable without note -> warns unjustified & critical N/A
        #   - ctl_related (high): not_checked with source_type="secondary" -> warns source mismatch
        #   - mkt_float (high): red_flag, primary, missing evidence_date -> red_flag blocker + missing date warning
        #   - mkt_borrow (standard): clear, none source, 2026-03-01 (age 167d > 90d)
        #   - custom_unknown (unknown): red_flag -> excluded from coverage & blockers, placed in unknown_item_ids
        # Applicable = 6 - 1 (ctl_icfr N/A) = 5.
        # Checked = 3 (int_nongaap, mkt_float, mkt_borrow) -> 3/5 = 0.6 (60.0%).
        # Unchecked = 2 (int_timely critical omitted, ctl_related high not_checked).
        # Blockers = 1 non-critical red_flag (mkt_float) + 1 unchecked_critical (int_timely) = 2.
        # Stale (>90d) ordered oldest first: int_nongaap (212d), mkt_borrow (167d).
        cat = _mini_catalogue()
        payload = {
            "company": "Boreal Marine Logistics",
            "as_of": "2026-08-15",
            "max_evidence_age_days": 90,
            "findings": [
                {
                    "item_id": "int_nongaap",
                    "status": "concern",
                    "evidence": "",
                    "source_type": "secondary",
                    "evidence_date": "2026-01-15",
                    "note": "Aggregator flags large EBITDA add-backs.",
                },
                {
                    "item_id": "ctl_icfr",
                    "status": "not_applicable",
                    "evidence": "",
                    "source_type": "none",
                    "evidence_date": None,
                    "note": "",
                },
                {
                    "item_id": "ctl_related",
                    "status": "not_checked",
                    "evidence": "News clipping",
                    "source_type": "secondary",
                    "evidence_date": None,
                    "note": "Proxy statement not downloaded yet.",
                },
                {
                    "item_id": "mkt_float",
                    "status": "red_flag",
                    "evidence": "Exchange volume report",
                    "source_type": "primary",
                    "evidence_date": None,
                    "note": "Daily dollar volume below $250k.",
                },
                {
                    "item_id": "mkt_borrow",
                    "status": "clear",
                    "evidence": "Desk chat note",
                    "source_type": "none",
                    "evidence_date": "2026-03-01",
                    "note": "Verbally described as easy to borrow.",
                },
                {
                    "item_id": "custom_unknown",
                    "status": "red_flag",
                    "evidence": "Press release",
                    "source_type": "secondary",
                    "evidence_date": "2026-08-10",
                    "note": "Typo ID test.",
                },
            ],
        }
        res = DL.build_ledger(payload, catalogue=cat)

        cov = res["overall_coverage"]
        self.assertEqual(cov["applicable_items"], 5)
        self.assertEqual(cov["checked_items"], 3)
        self.assertEqual(cov["unchecked_items"], 2)
        self.assertEqual(cov["coverage_ratio"], 0.6)
        self.assertEqual(cov["coverage_pct"], 60.0)

        # Area coverage: integrity 1/2=0.5, controls 0/1=0.0, market 2/2=1.0
        by_area = {row["area"]: row for row in res["coverage_by_area"]}
        self.assertEqual(by_area["integrity"]["coverage_ratio"], 0.5)
        self.assertEqual(by_area["controls"]["applicable_items"], 1)
        self.assertEqual(by_area["controls"]["coverage_ratio"], 0.0)
        self.assertEqual(by_area["market"]["coverage_ratio"], 1.0)

        # Blockers: mkt_float (red_flag) then int_timely (unchecked_critical)
        self.assertEqual(
            [(b["blocker_type"], b["item_id"]) for b in res["blockers"]],
            [("red_flag", "mkt_float"), ("unchecked_critical", "int_timely")],
        )

        # Unchecked ordering: critical before high
        self.assertEqual(
            [(u["item_id"], u["criticality"], u["recorded"]) for u in res["unchecked_items"]],
            [("int_timely", "critical", False), ("ctl_related", "high", True)],
        )

        # Non-primary checked findings: int_nongaap (secondary) and mkt_borrow (none)
        self.assertEqual(
            [(n["item_id"], n["source_type"]) for n in res["non_primary_findings"]],
            [("int_nongaap", "secondary"), ("mkt_borrow", "none")],
        )

        # Stale findings (>90d): 2026-01-15 -> 16+28+31+30+31+30+31+15 = 212d; 2026-03-01 -> 30+30+31+30+31+15 = 167d
        self.assertEqual(
            [(s["item_id"], s["evidence_age_days"]) for s in res["stale_findings"]],
            [("int_nongaap", 212), ("mkt_borrow", 167)],
        )

        self.assertEqual(res["unknown_item_ids"], ["custom_unknown"])

        # Warnings cover every single condition triggered above
        joined = "\n".join(res["warnings"])
        for expected_phrase in (
            "Unknown item_id 'custom_unknown'",
            "2 checked finding(s) rely on non-primary sources",
            "2 finding(s) have evidence older than 90 days",
            "missing evidence_date",
            "missing an evidence source description",
            "without a justification note",
            "Critical item(s) marked not_applicable",
            "marked not_checked with source_type != 'none'",
        ):
            self.assertIn(expected_phrase, joined)

    def test_edge_cases_zero_denominators_empty_single_and_leap_year(self):
        cat = _mini_catalogue()

        # Edge 1: all items marked not_applicable -> null ratios + warnings, no crash
        all_na = {
            "company": "Shell Corp",
            "as_of": "2026-08-15",
            "findings": [
                {
                    "item_id": item["id"],
                    "status": "not_applicable",
                    "evidence": "Pre-merger SPAC shell",
                    "source_type": "primary",
                    "evidence_date": "2026-08-01",
                    "note": "Not applicable to blank-check entity.",
                }
                for item in cat["items"]
            ],
        }
        res_na = DL.build_ledger(all_na, catalogue=cat)
        self.assertIsNone(res_na["overall_coverage"]["coverage_ratio"])
        self.assertIsNone(res_na["overall_coverage"]["coverage_pct"])
        for area_row in res_na["coverage_by_area"]:
            self.assertIsNone(area_row["coverage_ratio"])
            self.assertIsNone(area_row["coverage_pct"])
        self.assertIn(
            "All catalogue items are marked not_applicable; overall coverage_ratio is null.",
            res_na["warnings"],
        )

        # Edge 2: empty findings list against real 52-item catalogue
        empty_res = DL.build_ledger(
            {"company": "Empty Check Inc.", "as_of": "2026-08-15", "findings": []}
        )
        self.assertEqual(empty_res["overall_coverage"]["checked_items"], 0)
        self.assertEqual(empty_res["overall_coverage"]["applicable_items"], 52)
        self.assertEqual(empty_res["overall_coverage"]["coverage_ratio"], 0.0)
        self.assertEqual(len(empty_res["unchecked_items"]), 52)
        self.assertEqual(len(empty_res["blockers"]), 15)  # all 15 critical items
        self.assertIn(
            "No applicable catalogue items have been checked yet.",
            empty_res["warnings"],
        )

        # Edge 3: single finding on real 52-item catalogue -> 1/52 = 0.01923... -> 0.0192 (1.92%)
        single_res = DL.build_ledger(
            {
                "company": "Single Finding Co.",
                "as_of": "2024-03-01",  # leap-year date check
                "max_evidence_age_days": 0,
                "findings": [
                    {
                        "item_id": "fin_filing_timeliness",
                        "status": "clear",
                        "evidence": "EDGAR submissions",
                        "source_type": "primary",
                        "evidence_date": "2024-02-29",  # 1 day old (> 0 -> stale)
                        "note": "Timely.",
                    }
                ],
            }
        )
        self.assertEqual(single_res["overall_coverage"]["coverage_ratio"], 0.0192)
        self.assertEqual(single_res["overall_coverage"]["coverage_pct"], 1.92)
        self.assertEqual(single_res["stale_findings"][0]["evidence_age_days"], 1)

        # Edge 4: max_evidence_age_days = None falls back to default 120
        null_age_res = DL.build_ledger(
            {
                "company": "Null Age Co.",
                "as_of": "2026-08-15",
                "max_evidence_age_days": None,
                "findings": [],
            },
            catalogue=cat,
        )
        self.assertEqual(null_age_res["max_evidence_age_days"], 120)

    def test_validation_errors(self):
        base = {
            "company": "Northwind Precision",
            "as_of": "2026-08-15",
            "findings": [
                {
                    "item_id": "fin_filing_timeliness",
                    "status": "clear",
                    "evidence": "10-Q",
                    "source_type": "primary",
                    "evidence_date": "2026-08-05",
                    "note": "Timely.",
                }
            ],
        }

        cases = [
            ("non_dict_root", lambda _: [], "JSON object"),
            ("unknown_top_key", lambda d: {**d, "extra": 1}, "Unknown top-level"),
            ("missing_company", lambda d: {k: v for k, v in d.items() if k != "company"}, "Missing required"),
            ("missing_as_of", lambda d: {k: v for k, v in d.items() if k != "as_of"}, "Missing required"),
            ("missing_findings", lambda d: {k: v for k, v in d.items() if k != "findings"}, "Missing required"),
            ("blank_company", lambda d: {**d, "company": "   "}, "non-empty string"),
            ("bad_as_of_format", lambda d: {**d, "as_of": "2026-8-15"}, "YYYY-MM-DD"),
            ("bad_as_of_calendar", lambda d: {**d, "as_of": "2025-02-29"}, "calendar date"),
            ("neg_max_age", lambda d: {**d, "max_evidence_age_days": -1}, "between 0 and"),
            ("bool_max_age", lambda d: {**d, "max_evidence_age_days": True}, "nonnegative integer"),
            ("float_max_age", lambda d: {**d, "max_evidence_age_days": 120.5}, "nonnegative integer"),
            ("huge_max_age", lambda d: {**d, "max_evidence_age_days": 50000}, "between 0 and"),
            ("findings_not_list", lambda d: {**d, "findings": {}}, "must be a list"),
            ("finding_not_dict", lambda d: {**d, "findings": ["bad"]}, "JSON object"),
            (
                "unknown_finding_key",
                lambda d: {**d, "findings": [{**d["findings"][0], "score": 5}]},
                "Unknown field",
            ),
            (
                "missing_item_id",
                lambda d: {**d, "findings": [{k: v for k, v in d["findings"][0].items() if k != "item_id"}]},
                "Missing required field 'item_id'",
            ),
            (
                "missing_status",
                lambda d: {**d, "findings": [{k: v for k, v in d["findings"][0].items() if k != "status"}]},
                "Missing required field 'status'",
            ),
            (
                "missing_source_type",
                lambda d: {**d, "findings": [{k: v for k, v in d["findings"][0].items() if k != "source_type"}]},
                "Missing required field 'source_type'",
            ),
            (
                "blank_item_id",
                lambda d: {**d, "findings": [{**d["findings"][0], "item_id": ""}]},
                "non-empty string",
            ),
            (
                "duplicate_item_id",
                lambda d: {**d, "findings": [d["findings"][0], dict(d["findings"][0])]},
                "Duplicate item_id",
            ),
            (
                "duplicate_unknown_id",
                lambda d: {
                    **d,
                    "findings": [
                        {**d["findings"][0], "item_id": "bogus_id"},
                        {**d["findings"][0], "item_id": "bogus_id"},
                    ],
                },
                "Duplicate item_id",
            ),
            (
                "invalid_status",
                lambda d: {**d, "findings": [{**d["findings"][0], "status": "pass"}]},
                "status must be one of",
            ),
            (
                "invalid_source_type",
                lambda d: {**d, "findings": [{**d["findings"][0], "source_type": "filing"}]},
                "source_type must be one of",
            ),
            (
                "non_str_evidence",
                lambda d: {**d, "findings": [{**d["findings"][0], "evidence": 123}]},
                "string or null",
            ),
            (
                "non_str_note",
                lambda d: {**d, "findings": [{**d["findings"][0], "note": ["a"]}]},
                "string or null",
            ),
            (
                "bad_evidence_date_format",
                lambda d: {**d, "findings": [{**d["findings"][0], "evidence_date": "08/05/2026"}]},
                "YYYY-MM-DD",
            ),
            (
                "bad_evidence_date_calendar",
                lambda d: {**d, "findings": [{**d["findings"][0], "evidence_date": "2026-02-30"}]},
                "calendar date",
            ),
            (
                "future_evidence_date",
                lambda d: {**d, "findings": [{**d["findings"][0], "evidence_date": "2026-08-16"}]},
                "cannot be after as_of",
            ),
        ]

        for label, transform, pattern in cases:
            with self.subTest(case=label):
                mutated = transform(copy.deepcopy(base))
                with self.assertRaisesRegex(ValueError, pattern):
                    DL.build_ledger(mutated)

    def test_cli_stdin_file_catalogue_and_error_exits(self):
        sample_text = SAMPLE_FINDINGS_PATH.read_text(encoding="utf-8")

        # Stdin mode matches file mode
        stdin_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input=sample_text,
            text=True,
            capture_output=True,
        )
        self.assertEqual(stdin_proc.returncode, 0, stdin_proc.stderr)
        parsed = json.loads(stdin_proc.stdout)
        self.assertEqual(parsed["overall_coverage"]["coverage_pct"], 17.65)

        # Custom --catalogue flag
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as cat_tmp:
            json.dump(
                {
                    "version": "cli-1",
                    "criticality_order": ["critical", "high", "standard"],
                    "areas": [{"id": "a1", "label": "Area 1"}],
                    "items": [
                        {
                            "id": "i1",
                            "area": "a1",
                            "criticality": "critical",
                            "question": "Q1?",
                            "where_to_find": "10-K",
                            "red_flag": "Bad",
                            "sibling_skill": None,
                        }
                    ],
                },
                cat_tmp,
            )
            cat_path = Path(cat_tmp.name)
        try:
            cli_cat = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--catalogue", str(cat_path)],
                input=json.dumps({"company": "CLI Co", "as_of": "2026-08-15", "findings": []}),
                text=True,
                capture_output=True,
            )
            self.assertEqual(cli_cat.returncode, 0, cli_cat.stderr)
            out = json.loads(cli_cat.stdout)
            self.assertEqual(out["overall_coverage"]["total_items"], 1)
            self.assertEqual(len(out["blockers"]), 1)
        finally:
            cat_path.unlink(missing_ok=True)

        # CLI error cases: single-line stderr starting with "Invalid input:", empty stdout
        for label, argv, stdin_data in [
            ("bad_json", [str(SCRIPT_PATH)], "{bad"),
            ("empty_stdin", [str(SCRIPT_PATH)], "   \n"),
            ("too_many_args", [str(SCRIPT_PATH), "a.json", "b.json"], ""),
            ("unknown_flag", [str(SCRIPT_PATH), "--bogus"], ""),
            ("missing_cat_arg", [str(SCRIPT_PATH), "--catalogue"], ""),
            ("missing_file", [str(SCRIPT_PATH), "/nonexistent/path.json"], ""),
        ]:
            with self.subTest(cli_error=label):
                err = subprocess.run(
                    [sys.executable, *argv],
                    input=stdin_data,
                    text=True,
                    capture_output=True,
                )
                self.assertNotEqual(err.returncode, 0)
                self.assertEqual(err.stdout, "")
                self.assertEqual(len(err.stderr.strip().splitlines()), 1)
                self.assertTrue(err.stderr.startswith("Invalid input:"))


if __name__ == "__main__":
    unittest.main()
