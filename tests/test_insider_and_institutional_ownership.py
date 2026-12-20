import copy
import datetime as dt
import importlib.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "insider-and-institutional-ownership"
SCRIPT_PATH = SKILL_DIR / "scripts" / "form4_summary.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("form4_summary", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


F4 = _load_module()

REDWOOD = {
    "as_of": "2026-03-05",
    "window_days": 30,
    "transactions": [
        {
            "insider_name": "Elena Vance",
            "role": "Chief Executive Officer",
            "transaction_date": "2026-02-02",
            "filing_date": "2026-02-04",
            "transaction_code": "P",
            "acquired_or_disposed": "A",
            "shares": 15000,
            "price": 24.00,
            "shares_owned_after": 165000,
            "rule_10b5_1": False,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "Elena Vance",
            "role": "Chief Executive Officer",
            "transaction_date": "2026-02-05",
            "filing_date": "2026-02-09",
            "transaction_code": "A",
            "acquired_or_disposed": "A",
            "shares": 20000,
            "price": 0,
            "shares_owned_after": 185000,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "Marcus Webb",
            "role": "Chief Financial Officer",
            "transaction_date": "2026-02-10",
            "filing_date": "2026-02-12",
            "transaction_code": "P",
            "acquired_or_disposed": "A",
            "shares": 10000,
            "price": 25.00,
            "shares_owned_after": 50000,
            "rule_10b5_1": False,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "David Kowalski",
            "role": "VP Sales",
            "transaction_date": "2026-02-12",
            "filing_date": "2026-02-16",
            "transaction_code": "M",
            "acquired_or_disposed": "A",
            "shares": 20000,
            "price": 12.00,
            "shares_owned_after": 70000,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "David Kowalski",
            "role": "VP Sales",
            "transaction_date": "2026-02-12",
            "filing_date": "2026-02-16",
            "transaction_code": "F",
            "acquired_or_disposed": "D",
            "shares": 8000,
            "price": 25.50,
            "shares_owned_after": 62000,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "Priya Nair",
            "role": "Director",
            "transaction_date": "2026-02-18",
            "filing_date": "2026-02-24",
            "transaction_code": "P",
            "acquired_or_disposed": "A",
            "shares": 5000,
            "price": 26.00,
            "shares_owned_after": 30000,
            "rule_10b5_1": False,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "David Kowalski",
            "role": "VP Sales",
            "transaction_date": "2026-02-19",
            "filing_date": "2026-02-23",
            "transaction_code": "S",
            "acquired_or_disposed": "D",
            "shares": 12000,
            "price": 26.00,
            "shares_owned_after": 50000,
            "rule_10b5_1": True,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "Hannah Lin",
            "role": "Chief Operating Officer",
            "transaction_date": "2026-02-25",
            "filing_date": "2026-02-27",
            "transaction_code": "S",
            "acquired_or_disposed": "D",
            "shares": 4000,
            "price": 27.50,
            "shares_owned_after": 76000,
            "rule_10b5_1": False,
            "direct_or_indirect": "D",
        },
        {
            "insider_name": "Hannah Lin",
            "role": "Chief Operating Officer",
            "transaction_date": "2026-02-26",
            "filing_date": "2026-03-02",
            "transaction_code": "G",
            "acquired_or_disposed": "D",
            "shares": 2000,
            "price": 0,
            "shares_owned_after": 74000,
            "direct_or_indirect": "D",
        },
    ],
}


def _txn(**overrides):
    base = {
        "insider_name": "Alex Rivera",
        "role": "Director",
        "transaction_date": "2026-03-02",
        "filing_date": "2026-03-04",
        "transaction_code": "P",
        "acquired_or_disposed": "A",
        "shares": 1000,
        "price": 20.0,
        "shares_owned_after": 11000,
        "rule_10b5_1": False,
        "direct_or_indirect": "D",
    }
    base.update(overrides)
    return base


class Form4SummaryTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        res = F4.analyze(copy.deepcopy(REDWOOD))

        # Open-market totals (hand-computed)
        # Buys: 15k*24 + 10k*25 + 5k*26 = 360k + 250k + 130k = 740,000 (30,000 shares)
        # Sells: 4k*27.50 = 110k (non-10b5-1) + 12k*26 = 312k (10b5-1) = 422,000 (16,000 shares)
        totals = res["open_market_totals"]
        self.assertEqual(totals["open_market_transaction_count"], 5)
        self.assertEqual(totals["discretionary_transaction_count"], 4)
        self.assertEqual(totals["buys_shares"], 30000.0)
        self.assertEqual(totals["buys_value"], 740000.0)
        self.assertEqual(totals["sells_total_shares"], 16000.0)
        self.assertEqual(totals["sells_total_value"], 422000.0)
        self.assertEqual(totals["sells_non_10b5_1_shares"], 4000.0)
        self.assertEqual(totals["sells_non_10b5_1_value"], 110000.0)
        self.assertEqual(totals["sells_10b5_1_shares"], 12000.0)
        self.assertEqual(totals["sells_10b5_1_value"], 312000.0)
        self.assertEqual(totals["net_shares_all_sales"], 14000.0)
        self.assertEqual(totals["net_value_all_sales"], 318000.0)
        self.assertEqual(totals["net_shares_excl_10b5_1"], 26000.0)
        self.assertEqual(totals["net_value_excl_10b5_1"], 630000.0)

        # Non-discretionary groups
        non_disc = res["classification"]["non_discretionary"]
        self.assertEqual(non_disc["A"]["shares"], 20000.0)
        self.assertEqual(non_disc["M"]["shares"], 20000.0)
        self.assertEqual(non_disc["M"]["value"], 240000.0)
        self.assertEqual(non_disc["F"]["shares"], 8000.0)
        self.assertEqual(non_disc["F"]["value"], 204000.0)
        self.assertEqual(non_disc["G"]["shares"], 2000.0)
        self.assertEqual(non_disc["D"]["count"], 0)
        self.assertEqual(non_disc["other_codes"], {})
        self.assertEqual(non_disc["missing_code"]["count"], 0)

        # Per-insider implied holdings % changes (hand-computed)
        by_name = {row["insider_name"]: row for row in res["insiders"]}
        self.assertEqual(by_name["Elena Vance"]["implied_shares_before"], 150000.0)
        self.assertEqual(by_name["Elena Vance"]["implied_holdings_pct_change"], 10.0)
        self.assertEqual(by_name["Elena Vance"]["latest_shares_owned_after"], 185000.0)
        self.assertEqual(by_name["Marcus Webb"]["implied_holdings_pct_change"], 25.0)
        self.assertEqual(by_name["Priya Nair"]["implied_holdings_pct_change"], 20.0)
        # Kowalski: -12000 / 62000 = -19.3548... -> -19.35
        self.assertEqual(by_name["David Kowalski"]["implied_shares_before"], 62000.0)
        self.assertEqual(by_name["David Kowalski"]["implied_holdings_pct_change"], -19.35)
        # Lin: -4000 / 80000 = -5.0%
        self.assertEqual(by_name["Hannah Lin"]["implied_shares_before"], 80000.0)
        self.assertEqual(by_name["Hannah Lin"]["implied_holdings_pct_change"], -5.0)
        self.assertEqual(by_name["Hannah Lin"]["latest_shares_owned_after"], 74000.0)

        # Cluster: 3 insiders between 2026-02-02 and 2026-02-18 (16-day span)
        cluster = res["largest_purchase_cluster"]
        self.assertEqual(cluster["distinct_insiders"], 3)
        self.assertTrue(cluster["meets_three_insider_cluster"])
        self.assertEqual(cluster["start_date"], "2026-02-02")
        self.assertEqual(cluster["end_date"], "2026-02-18")
        self.assertEqual(cluster["span_days"], 16)
        self.assertEqual(cluster["total_value"], 740000.0)

        # Late filings: Priya Nair (Wed 2026-02-18 -> Tue 2026-02-24 = 4 biz days, 2 late)
        self.assertEqual(res["late_filings"]["count"], 1)
        self.assertEqual(res["late_filings"]["filings"][0]["insider_name"], "Priya Nair")
        self.assertEqual(res["late_filings"]["filings"][0]["business_days_to_file"], 4)
        self.assertEqual(res["late_filings"]["filings"][0]["business_days_late"], 2)
        self.assertEqual(res["warnings"], [])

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

        # Verify SKILL.md structure and self-contained example.md links
        body_lines = skill_md.split("---\n", 2)[2].splitlines()
        self.assertGreaterEqual(len(body_lines), 40)
        self.assertLessEqual(len(body_lines), 85)
        self.assertIn("(references/example.md)", skill_md)
        for link in re.findall(r"\]\(([^)]+)\)", example_md):
            target = (SKILL_DIR / "references" / link).resolve()
            self.assertIn(SKILL_DIR, target.parents)
            self.assertTrue(target.is_file(), link)

    def test_hand_computed_multi_window_clusters_other_codes_and_business_days(self):
        # Independently hand-computed case:
        # - window_days=14 with two separate buying waves:
        #     Wave 1 (Jan 5-12): 2 insiders (A: $40k, B: $50k = $90k)
        #     Wave 2 (Feb 2-16): 3 insiders (C: $20k, D: $30k, A: $10k = $60k; span=14 days)
        #     Plus E on Feb 17 ($100k): Feb 3..Feb 17 has D, A, E (3 insiders, $140k) -> WINS tie-break on dollar value!
        # - Non-primary SEC Form 4 codes: D (issuer disposition), I (16b-3(f)), C (conversion), J (other), U (tender)
        # - Full exit for seller F: 25,000 sold -> shares_owned_after=0 -> implied_before=25,000 -> -100.0%
        # - Multi-trade insider A: P +4,000 @ $10 (Jan 5, after=24,000), P +1,000 @ $10 (Feb 16, after=25,000)
        #     -> net=+5,000, latest_om_after=25,000, prior=20,000 -> +25.0%
        case = {
            "window_days": 14,
            "transactions": [
                _txn(
                    insider_name="Alice Park",
                    role="CEO",
                    transaction_date="2026-01-05",
                    filing_date="2026-01-07",  # Mon->Wed: 2 biz days (on time)
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=4000,
                    price=10.0,
                    shares_owned_after=24000,
                ),
                _txn(
                    insider_name="Ben Ortiz",
                    role="CFO",
                    transaction_date="2026-01-12",
                    filing_date="2026-01-15",  # Mon->Thu: 3 biz days (1 late)
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=5000,
                    price=10.0,
                    shares_owned_after=55000,
                ),
                _txn(
                    insider_name="Clara Wu",
                    role="Director",
                    transaction_date="2026-02-02",
                    filing_date="2026-02-04",
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=2000,
                    price=10.0,
                    shares_owned_after=12000,
                ),
                _txn(
                    insider_name="Dan Brooks",
                    role="Director",
                    transaction_date="2026-02-06",  # Fri
                    filing_date="2026-02-10",  # Tue: 2 biz days (on time)
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=3000,
                    price=10.0,
                    shares_owned_after=33000,
                ),
                _txn(
                    insider_name="Alice Park",
                    role="CEO",
                    transaction_date="2026-02-16",
                    filing_date="2026-02-18",
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=1000,
                    price=10.0,
                    shares_owned_after=25000,
                ),
                _txn(
                    insider_name="Eva Gomez",
                    role="10% Owner",
                    transaction_date="2026-02-17",
                    filing_date="2026-02-19",
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=10000,
                    price=10.0,
                    shares_owned_after=510000,
                ),
                _txn(
                    insider_name="Frank Meyer",
                    role="VP Engineering",
                    transaction_date="2026-02-07",  # Saturday!
                    filing_date="2026-02-11",  # Wed: Mon(1), Tue(2), Wed(3) -> 1 day late
                    transaction_code="S",
                    acquired_or_disposed="D",
                    shares=25000,
                    price=12.0,
                    shares_owned_after=0,
                ),
                # Non-discretionary & other Form 4 codes
                _txn(
                    insider_name="Ben Ortiz",
                    role="CFO",
                    transaction_date="2026-02-07",  # Saturday!
                    filing_date="2026-02-10",  # Tue: Mon(1), Tue(2) -> on time
                    transaction_code="D",
                    acquired_or_disposed="D",
                    shares=1000,
                    price=11.0,
                    shares_owned_after=54000,
                ),
                _txn(
                    insider_name="Clara Wu",
                    role="Director",
                    transaction_date="2026-02-18",
                    filing_date="2026-02-20",
                    transaction_code="I",
                    acquired_or_disposed="A",
                    shares=500,
                    price=11.5,
                    shares_owned_after=12500,
                ),
                _txn(
                    insider_name="Dan Brooks",
                    role="Director",
                    transaction_date="2026-02-18",
                    filing_date="2026-02-20",
                    transaction_code="C",
                    acquired_or_disposed="A",
                    shares=2000,
                    price=0,
                    shares_owned_after=35000,
                ),
                _txn(
                    insider_name="Eva Gomez",
                    role="10% Owner",
                    transaction_date="2026-02-18",
                    filing_date="2026-02-20",
                    transaction_code="J",
                    acquired_or_disposed="D",
                    shares=5000,
                    price=0,
                    shares_owned_after=505000,
                ),
            ],
        }

        res = F4.analyze(case)

        # Open-market totals: buys = 25,000 sh ($250,000), sells = 25,000 sh ($300,000) -> net 0 sh, -$50,000
        totals = res["open_market_totals"]
        self.assertEqual(totals["buys_shares"], 25000.0)
        self.assertEqual(totals["buys_value"], 250000.0)
        self.assertEqual(totals["sells_total_shares"], 25000.0)
        self.assertEqual(totals["sells_total_value"], 300000.0)
        self.assertEqual(totals["net_shares_all_sales"], 0.0)
        self.assertEqual(totals["net_value_all_sales"], -50000.0)

        # Cluster tie-break: 2026-02-06..2026-02-17 (span 11d <= 14d): Dan, Alice, Eva = 3 insiders, $140,000
        # beats 2026-02-02..2026-02-16 (3 insiders, $60,000)
        cluster = res["largest_purchase_cluster"]
        self.assertEqual(cluster["distinct_insiders"], 3)
        self.assertEqual(cluster["start_date"], "2026-02-06")
        self.assertEqual(cluster["end_date"], "2026-02-17")
        self.assertEqual(cluster["span_days"], 11)
        self.assertEqual(cluster["total_shares"], 14000.0)
        self.assertEqual(cluster["total_value"], 140000.0)
        self.assertEqual(cluster["insiders"], ["Alice Park", "Dan Brooks", "Eva Gomez"])

        # Per-insider checks
        by_name = {r["insider_name"]: r for r in res["insiders"]}
        self.assertEqual(by_name["Alice Park"]["net_open_market_shares"], 5000.0)
        self.assertEqual(by_name["Alice Park"]["implied_shares_before"], 20000.0)
        self.assertEqual(by_name["Alice Park"]["implied_holdings_pct_change"], 25.0)
        self.assertEqual(by_name["Frank Meyer"]["implied_shares_before"], 25000.0)
        self.assertEqual(by_name["Frank Meyer"]["implied_holdings_pct_change"], -100.0)

        # Other codes listed individually with SEC descriptions
        non_disc = res["classification"]["non_discretionary"]
        self.assertEqual(non_disc["D"]["shares"], 1000.0)
        self.assertEqual(sorted(non_disc["other_codes"].keys()), ["C", "I", "J"])
        self.assertEqual(non_disc["other_codes"]["I"]["value"], 5750.0)
        self.assertIn("Rule 16b-3(f)", non_disc["other_codes"]["I"]["description"])

        # Late filings: Ben Ortiz (3 biz days) and Frank Meyer (Sat->Wed = 3 biz days); Ben Ortiz D (Sat->Tue = 2) on time
        self.assertEqual(res["late_filings"]["count"], 2)
        late_names = [f["insider_name"] for f in res["late_filings"]["filings"]]
        self.assertEqual(late_names, ["Ben Ortiz", "Frank Meyer"])
        self.assertEqual([f["business_days_late"] for f in res["late_filings"]["filings"]], [1, 1])
        self.assertEqual(res["warnings"], [])

    def test_hand_computed_warnings_and_edge_cases(self):
        # Independently hand-computed edge case triggering every warning category:
        # 1. Zero price on code P and null price on code S
        # 2. Missing transaction_code (omitted & empty string)
        # 3. Fewer than 3 discretionary non-10b5-1 trades (1 P + 1 10b5-1 S => 1 discretionary < 3)
        # 4. New position from 0 shares (shares=5000, shares_owned_after=5000 -> implied_before=0 -> pct_change=None)
        # 5. Mixed Direct (D) and Indirect (I) transactions for one insider
        # 6. Stale as_of (> 180 days after latest filing)
        case = {
            "as_of": "2026-12-01",
            "transactions": [
                _txn(
                    insider_name="Grace Cho",
                    role="Director",
                    transaction_date="2026-01-10",
                    filing_date="2026-01-12",
                    transaction_code="P",
                    acquired_or_disposed="A",
                    shares=5000,
                    price=0,
                    shares_owned_after=5000,
                    direct_or_indirect="D",
                ),
                _txn(
                    insider_name="Grace Cho",
                    role="Director",
                    transaction_date="2026-01-15",
                    filing_date="2026-01-16",
                    transaction_code="G",
                    acquired_or_disposed="D",
                    shares=500,
                    price=0,
                    shares_owned_after=1500,
                    direct_or_indirect="I",
                ),
                _txn(
                    insider_name="Henry Patel",
                    role="CFO",
                    transaction_date="2026-01-20",
                    filing_date="2026-01-22",
                    transaction_code="S",
                    acquired_or_disposed="D",
                    shares=2000,
                    price=None,
                    shares_owned_after=8000,
                    rule_10b5_1=True,
                ),
                {
                    "insider_name": "Iris Kim",
                    "role": "Officer",
                    "transaction_date": "2026-01-22",
                    "filing_date": "2026-01-23",
                    "acquired_or_disposed": "A",
                    "shares": 1000,
                    "price": 15.0,
                    "shares_owned_after": 11000,
                },
            ],
        }
        res = F4.analyze(case)

        self.assertEqual(res["open_market_totals"]["discretionary_transaction_count"], 1)
        self.assertEqual(res["open_market_totals"]["buys_value"], 0.0)
        self.assertEqual(res["open_market_totals"]["sells_10b5_1_shares"], 2000.0)
        self.assertEqual(res["classification"]["non_discretionary"]["missing_code"]["count"], 1)

        by_name = {r["insider_name"]: r for r in res["insiders"]}
        self.assertEqual(by_name["Grace Cho"]["implied_shares_before"], 0.0)
        self.assertIsNone(by_name["Grace Cho"]["implied_holdings_pct_change"])
        # Henry Patel: -2000 / (8000 - (-2000)) = -2000 / 10000 = -20.0%
        self.assertEqual(by_name["Henry Patel"]["implied_holdings_pct_change"], -20.0)
        # Iris Kim: no open-market trades -> 0.0%
        self.assertEqual(by_name["Iris Kim"]["implied_holdings_pct_change"], 0.0)

        joined = "\n".join(res["warnings"])
        self.assertIn("price of 0 or null", joined)
        self.assertIn("missing transaction_code", joined)
        self.assertIn("Only 1 discretionary open-market transaction(s)", joined)
        self.assertIn("direct (D) and indirect (I)", joined)
        self.assertIn("implied prior holdings <= 0", joined)
        self.assertIn("may be stale", joined)

        # Single-observation non-discretionary input: no purchases, cluster empty, no crash
        single = F4.analyze({"transactions": [_txn(transaction_code="G", acquired_or_disposed="D", price=0, shares_owned_after=0)]})
        self.assertEqual(single["largest_purchase_cluster"]["distinct_insiders"], 0)
        self.assertIsNone(single["largest_purchase_cluster"]["start_date"])
        self.assertIsNone(single["insiders"][0]["implied_holdings_pct_change"])

        # Look-ahead as_of warning and intervening non-discretionary warning
        lookahead = F4.analyze({
            "as_of": "2026-02-01",
            "transactions": [
                _txn(transaction_date="2026-02-02", filing_date="2026-02-03", shares=1000, shares_owned_after=11000),
                _txn(transaction_date="2026-02-05", filing_date="2026-02-06", transaction_code="A", shares=5000, price=0, shares_owned_after=16000),
                _txn(transaction_date="2026-02-10", filing_date="2026-02-11", shares=1000, shares_owned_after=17000),
                _txn(insider_name="Other Insider", transaction_date="2026-02-12", filing_date="2026-02-13", shares=1000, shares_owned_after=5000),
            ],
        })
        la_warn = "\n".join(lookahead["warnings"])
        self.assertIn("look-ahead bias", la_warn)
        self.assertIn("non-discretionary transaction(s) between open-market trades", la_warn)

    def test_count_business_days_boundaries(self):
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 2), dt.date(2026, 2, 2)), 0)
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 2), dt.date(2026, 2, 4)), 2)
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 5), dt.date(2026, 2, 9)), 2)
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 6), dt.date(2026, 2, 10)), 2)
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 7), dt.date(2026, 2, 10)), 2)
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 7), dt.date(2026, 2, 11)), 3)
        self.assertEqual(F4.count_business_days(dt.date(2026, 2, 2), dt.date(2026, 2, 9)), 5)

    def test_validation_errors(self):
        invalid_payloads = [
            ("non_dict", [], "JSON object"),
            ("unknown_top", {"transactions": [_txn()], "extra": 1}, "Unknown top-level"),
            ("missing_txns", {"window_days": 30}, "Missing required top-level"),
            ("empty_txns", {"transactions": []}, "non-empty list"),
            ("window_zero", {"transactions": [_txn()], "window_days": 0}, "positive integer"),
            ("window_bool", {"transactions": [_txn()], "window_days": True}, "positive integer"),
            ("window_huge", {"transactions": [_txn()], "window_days": 9999}, "3650"),
            ("bad_as_of", {"transactions": [_txn()], "as_of": "2026-02-30"}, "valid ISO date"),
            ("non_dict_txn", {"transactions": ["bad"]}, "JSON object"),
            ("unknown_txn_key", {"transactions": [{**_txn(), "foo": 1}]}, "Unknown field"),
            ("missing_role", {"transactions": [{k: v for k, v in _txn().items() if k != "role"}]}, "Missing required"),
            ("empty_name", {"transactions": [_txn(insider_name="  ")]}, "insider_name"),
            ("empty_role", {"transactions": [_txn(role="")]}, "role"),
            ("filing_before_txn", {"transactions": [_txn(transaction_date="2026-03-05", filing_date="2026-03-04")]}, "cannot precede"),
            ("bad_a_or_d", {"transactions": [_txn(acquired_or_disposed="X")]}, "acquired_or_disposed"),
            ("invalid_code", {"transactions": [_txn(transaction_code="Q")]}, "not a valid SEC Form 4"),
            ("code_not_str", {"transactions": [_txn(transaction_code=4)]}, "string or null"),
            ("p_with_d", {"transactions": [_txn(transaction_code="P", acquired_or_disposed="D")]}, "code 'P'"),
            ("s_with_a", {"transactions": [_txn(transaction_code="S", acquired_or_disposed="A")]}, "code 'S'"),
            ("zero_shares", {"transactions": [_txn(shares=0)]}, "shares must be positive"),
            ("neg_shares", {"transactions": [_txn(shares=-5)]}, "shares must be positive"),
            ("bool_shares", {"transactions": [_txn(shares=True)]}, "finite number"),
            ("nan_shares", {"transactions": [_txn(shares=math.nan)]}, "finite"),
            ("inf_price", {"transactions": [_txn(price=math.inf)]}, "finite"),
            ("neg_price", {"transactions": [_txn(price=-0.01)]}, "price must be nonnegative"),
            ("neg_after", {"transactions": [_txn(shares_owned_after=-1)]}, "shares_owned_after"),
            ("huge_shares", {"transactions": [_txn(shares=1e16)]}, "magnitude"),
            ("bad_10b5_1", {"transactions": [_txn(rule_10b5_1="yes")]}, "boolean"),
            ("bad_di", {"transactions": [_txn(direct_or_indirect="X")]}, "direct_or_indirect"),
        ]
        for label, payload, pattern in invalid_payloads:
            with self.subTest(case=label):
                with self.assertRaisesRegex(ValueError, pattern):
                    F4.analyze(payload)

    def test_cli_file_argument_and_error_handling(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(REDWOOD, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["open_market_totals"]["buys_value"], 740000.0)
        finally:
            tmp_path.unlink(missing_ok=True)

        bad_json = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input="{broken",
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(bad_json.returncode, 0)
        self.assertEqual(bad_json.stdout, "")
        self.assertEqual(len(bad_json.stderr.strip().splitlines()), 1)
        self.assertTrue(bad_json.stderr.startswith("Invalid input:"))

        empty = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input="   ",
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(empty.returncode, 0)
        self.assertEqual(empty.stdout, "")
        self.assertIn("Empty input", empty.stderr)

        extra_args = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "a.json", "b.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(extra_args.returncode, 0)
        self.assertEqual(extra_args.stdout, "")


if __name__ == "__main__":
    unittest.main()
