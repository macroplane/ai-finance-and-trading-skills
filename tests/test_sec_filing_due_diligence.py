from decimal import Decimal
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "sec-filing-due-diligence"
SCRIPT_PATH = SKILL_DIR / "scripts" / "xbrl_periods.py"
FIXTURE_PATH = SKILL_DIR / "references" / "companyfacts.json"
EXAMPLE_PATH = SKILL_DIR / "references" / "example.md"
SKILL_MD_PATH = SKILL_DIR / "SKILL.md"


def load_module():
    spec = importlib.util.spec_from_file_location("xbrl_periods", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


xbrl = load_module()


def make_cf(concept, facts, taxonomy="us-gaap", unit="USD", cik=2000002, entity="Test Corp"):
    return {
        "cik": cik,
        "entityName": entity,
        "facts": {taxonomy: {concept: {"units": {unit: facts}}}},
    }


def make_fact(end, val, filed, form="10-Q", accn="0002000002-24-000001", start=None, fy=2024, fp="Q1", frame=None):
    row = {
        "end": end,
        "val": val,
        "accn": accn,
        "fy": fy,
        "fp": fp,
        "form": form,
        "filed": filed,
    }
    if start is not None:
        row["start"] = start
    if frame is not None:
        row["frame"] = frame
    return row


class SecFilingDueDiligenceTest(unittest.TestCase):
    def run_cli(self, args=None, stdin_text=None, cwd=SKILL_DIR):
        cmd = [sys.executable, str(SCRIPT_PATH)] + (args or [])
        return subprocess.run(cmd, input=stdin_text, text=True, capture_output=True, cwd=cwd)

    def test_worked_example_matches_skill_command_and_hand_calculations(self):
        skill_text = SKILL_MD_PATH.read_text(encoding="utf-8")
        example_text = EXAMPLE_PATH.read_text(encoding="utf-8")

        # Extract the shell command shown in SKILL.md and run it from SKILL_DIR.
        sh_blocks = re.findall(r"```sh\n(.*?)\n```", skill_text, flags=re.DOTALL)
        self.assertEqual(len(sh_blocks), 1)
        shell_cmd = sh_blocks[0].strip()

        proc = subprocess.run(shell_cmd, shell=True, cwd=SKILL_DIR, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # Extract the input JSON and output JSON blocks from references/example.md.
        json_blocks = re.findall(r"```json\n(.*?)\n```", example_text, flags=re.DOTALL)
        self.assertEqual(len(json_blocks), 2)
        self.assertEqual(json.loads(json_blocks[0]), json.loads(FIXTURE_PATH.read_text(encoding="utf-8")))
        self.assertEqual(proc.stdout.strip(), json_blocks[1].strip())

        # Verify every link inside example.md points to a file inside SKILL_DIR.
        for link in re.findall(r"\]\(([^)]+)\)", example_text):
            target = (EXAMPLE_PATH.parent / link).resolve()
            self.assertIn(SKILL_DIR, target.parents)
            self.assertTrue(target.is_file(), link)

        # Hand-computed assertions for Northwind Components Inc.
        out = json.loads(proc.stdout)
        self.assertEqual(out["fact_kind"], "duration")
        self.assertEqual(out["warnings"], [])

        by_key = {(p["start"], p["end"]): p for p in out["periods"]}
        q1_25 = by_key[("2024-02-01", "2024-04-30")]
        self.assertEqual(q1_25["period_type"], "quarter")
        self.assertEqual(q1_25["duration_days"], 90)
        self.assertEqual(q1_25["val"], 120000000)
        self.assertTrue(q1_25["restated"])
        self.assertEqual(q1_25["filing_count"], 3)
        self.assertEqual(q1_25["filing_fy"], 2026)  # comparative from FY2026 Q1 10-Q
        self.assertEqual(q1_25["prior_values"][0]["val"], 122000000)
        self.assertEqual(q1_25["prior_values"][0]["delta"], -2000000)

        self.assertEqual(by_key[("2024-02-01", "2024-07-31")]["period_type"], "ytd_6m")
        self.assertEqual(by_key[("2024-02-01", "2024-07-31")]["duration_days"], 182)
        self.assertEqual(by_key[("2024-02-01", "2024-10-31")]["period_type"], "ytd_9m")
        self.assertEqual(by_key[("2024-02-01", "2024-10-31")]["duration_days"], 274)

        q4_25 = by_key[("2024-11-01", "2025-01-31")]
        self.assertEqual(q4_25["period_type"], "quarter")
        self.assertEqual(q4_25["duration_days"], 92)
        self.assertEqual(q4_25["val"], 135000000)  # 510M - 375M
        self.assertTrue(q4_25["derived"])
        self.assertEqual(q4_25["derivation"], "annual_minus_ytd_9m")

        fy_25 = by_key[("2024-02-01", "2025-01-31")]
        self.assertEqual(fy_25["period_type"], "annual")
        self.assertEqual(fy_25["duration_days"], 366)
        self.assertEqual(fy_25["val"], 510000000)

        q1_26 = by_key[("2025-02-01", "2025-04-30")]
        self.assertEqual(q1_26["duration_days"], 89)
        self.assertEqual(q1_26["val"], 132000000)

        # Two consecutive 4-quarter TTM windows: 510M and 522M.
        self.assertEqual(len(out["ttm"]), 2)
        self.assertEqual(out["ttm"][0]["end"], "2025-01-31")
        self.assertEqual(out["ttm"][0]["val"], 510000000)
        self.assertEqual(out["ttm"][0]["duration_days"], 366)
        self.assertTrue(out["ttm"][0]["includes_derived_q4"])
        self.assertTrue(out["ttm"][0]["includes_restated"])

        self.assertEqual(out["ttm"][1]["end"], "2025-04-30")
        self.assertEqual(out["ttm"][1]["val"], 522000000)
        self.assertEqual(out["ttm"][1]["duration_days"], 365)
        self.assertTrue(out["ttm"][1]["includes_derived_q4"])
        self.assertFalse(out["ttm"][1]["includes_restated"])

    def test_53_week_ifrs_with_reported_q4_and_negative_values(self):
        # Independent hand-computed case: Boreal Retail Group (53-week FY, IFRS, EUR, reported 14-week Q4).
        # Q1 (91d)=14.50, Q2 (91d)=-3.25, Q3 (91d)=8.75, 9M (273d)=20.00,
        # Reported Q4 (98d)=-25.00, FY (371d)=-5.00.
        # TTM = 14.50 - 3.25 + 8.75 - 25.00 = -5.00; no derived Q4 should be created.
        facts = [
            make_fact("2023-04-29", Decimal("14.50"), "2023-06-01", "6-K", "0003000003-23-000001", start="2023-01-29", fy=2024, fp="Q1"),
            make_fact("2023-07-29", Decimal("-3.25"), "2023-09-01", "6-K", "0003000003-23-000002", start="2023-04-30", fy=2024, fp="Q2"),
            make_fact("2023-10-28", Decimal("8.75"), "2023-12-01", "6-K", "0003000003-23-000003", start="2023-07-30", fy=2024, fp="Q3"),
            make_fact("2023-10-28", Decimal("20.00"), "2023-12-01", "6-K", "0003000003-23-000003", start="2023-01-29", fy=2024, fp="Q3"),
            make_fact("2024-02-03", Decimal("-25.00"), "2024-04-10", "20-F", "0003000003-24-000004", start="2023-10-29", fy=2024, fp="FY"),
            make_fact("2024-02-03", Decimal("-5.00"), "2024-04-10", "20-F", "0003000003-24-000004", start="2023-01-29", fy=2024, fp="FY"),
        ]
        cf = make_cf("ProfitLoss", facts, taxonomy="ifrs-full", unit="EUR", cik=3000003, entity="Boreal Retail Group")
        out = xbrl.analyze_companyfacts(cf, concept="ProfitLoss")

        self.assertEqual(out["taxonomy"], "ifrs-full")
        self.assertEqual(out["unit"], "EUR")
        quarters = [p for p in out["periods"] if p["period_type"] == "quarter"]
        self.assertEqual(len(quarters), 4)
        self.assertFalse(any(q["derived"] for q in quarters))
        self.assertEqual(quarters[-1]["duration_days"], 98)
        self.assertEqual(quarters[-1]["val"], -25)

        annuals = [p for p in out["periods"] if p["period_type"] == "annual"]
        self.assertEqual(len(annuals), 1)
        self.assertEqual(annuals[0]["duration_days"], 371)

        self.assertEqual(len(out["ttm"]), 1)
        self.assertEqual(out["ttm"][0]["val"], -5)
        self.assertEqual(out["ttm"][0]["duration_days"], 371)
        self.assertFalse(out["ttm"][0]["includes_derived_q4"])

    def test_instant_facts_restatement_single_observation_and_same_day_amendment(self):
        # Single observation with zero value.
        single = make_cf(
            "CashAndCashEquivalentsAtCarryingValue",
            [make_fact("2025-12-31", 0, "2026-02-20", "10-K", "0004000004-26-000001", fy=2025, fp="FY")],
        )
        out_single = xbrl.analyze_companyfacts(single, concept="CashAndCashEquivalentsAtCarryingValue")
        self.assertEqual(out_single["fact_kind"], "instant")
        self.assertEqual(out_single["ttm"], [])
        self.assertEqual(len(out_single["periods"]), 1)
        self.assertEqual(out_single["periods"][0]["val"], 0)
        self.assertIsNone(out_single["periods"][0]["start"])
        self.assertIsNone(out_single["periods"][0]["duration_days"])

        # Same-day 10-K vs 10-K/A tie-break plus comparative restatement check.
        facts = [
            make_fact("2024-12-31", 80000000, "2025-02-25", "10-K", "0004000004-25-000010", fy=2024, fp="FY"),
            make_fact("2024-12-31", 78500000, "2025-02-25", "10-K/A", "0004000004-25-000005", fy=2024, fp="FY"),
        ]
        cf = make_cf("CashAndCashEquivalentsAtCarryingValue", facts)
        out = xbrl.analyze_companyfacts(cf, concept="CashAndCashEquivalentsAtCarryingValue")
        row = out["periods"][0]
        self.assertEqual(row["val"], 78500000)
        self.assertEqual(row["form"], "10-K/A")
        self.assertTrue(row["restated"])
        self.assertEqual(row["prior_values"][0]["delta"], -1500000)

        # Fixture cash concept via CLI.
        proc = self.run_cli([
            str(FIXTURE_PATH),
            "--concept", "CashAndCashEquivalentsAtCarryingValue",
            "--unit", "USD",
        ])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cash_out = json.loads(proc.stdout)
        self.assertEqual(cash_out["fact_kind"], "instant")
        self.assertEqual([p["val"] for p in cash_out["periods"]], [84000000, 91500000])
        self.assertEqual(cash_out["ttm"], [])

    def test_gap_blocks_ttm_and_warnings_fire_on_restatement_mismatch_and_eps(self):
        # Missing Q2 creates a gap between Q1 and Q3 -> must NOT compute TTM even with 4 quarters.
        gapped_facts = [
            make_fact("2024-03-31", 100, "2024-05-01", "10-Q", "0005-24-0001", start="2024-01-01"),
            make_fact("2024-09-30", 110, "2024-11-01", "10-Q", "0005-24-0003", start="2024-07-01"),
            make_fact("2024-12-31", 120, "2025-02-20", "10-K", "0005-25-0001", start="2024-10-01"),
            make_fact("2025-03-31", 130, "2025-05-01", "10-Q", "0005-25-0002", start="2025-01-01"),
            # Stub period (45 days) must classify as 'other'.
            make_fact("2023-12-31", 40, "2024-02-20", "10-K", "0005-24-0000", start="2023-11-17"),
        ]
        out_gap = xbrl.analyze_companyfacts(make_cf("Revenues", gapped_facts), concept="Revenues")
        self.assertEqual(out_gap["ttm"], [])
        other_rows = [p for p in out_gap["periods"] if p["period_type"] == "other"]
        self.assertEqual(len(other_rows), 1)
        self.assertEqual(other_rows[0]["duration_days"], 45)

        # Restated annual subtracted by un-restated 9M + Q1-Q3 sum != 9M + per-share unit warning.
        eps_facts = [
            make_fact("2024-03-31", Decimal("1.00"), "2024-05-01", "10-Q", "0006-24-0001", start="2024-01-01"),
            make_fact("2024-06-30", Decimal("1.10"), "2024-08-01", "10-Q", "0006-24-0002", start="2024-04-01"),
            make_fact("2024-09-30", Decimal("1.20"), "2024-11-01", "10-Q", "0006-24-0003", start="2024-07-01"),
            make_fact("2024-09-30", Decimal("3.35"), "2024-11-01", "10-Q", "0006-24-0003", start="2024-01-01"),
            make_fact("2024-12-31", Decimal("4.80"), "2025-02-20", "10-K", "0006-25-0001", start="2024-01-01"),
            make_fact("2024-12-31", Decimal("4.75"), "2025-05-15", "10-K/A", "0006-25-0009", start="2024-01-01"),
        ]
        out_eps = xbrl.analyze_companyfacts(
            make_cf("EarningsPerShareDiluted", eps_facts, unit="USD/shares"),
            concept="EarningsPerShareDiluted",
        )
        # Derived Q4 = 4.75 - 3.35 = 1.40; TTM = 1.00 + 1.10 + 1.20 + 1.40 = 4.70.
        q4 = [p for p in out_eps["periods"] if p["derived"]][0]
        self.assertEqual(q4["val"], 1.4)
        self.assertEqual(out_eps["ttm"][0]["val"], 4.7)
        joined_warnings = " | ".join(out_eps["warnings"])
        self.assertIn("differs from sum of standalone Q1-Q3", joined_warnings)
        self.assertIn("subtracts un-restated 9M YTD", joined_warnings)
        self.assertIn("per-share or ratio metric", joined_warnings)

    def test_refuses_to_sum_mismatched_durations_and_invalid_ttm_inputs(self):
        q1 = {"period_type": "quarter", "start": "2024-01-01", "end": "2024-03-31", "val": 100, "unit": "USD"}
        q2 = {"period_type": "quarter", "start": "2024-04-01", "end": "2024-06-30", "val": 110, "unit": "USD"}
        q3 = {"period_type": "quarter", "start": "2024-07-01", "end": "2024-09-30", "val": 120, "unit": "USD"}
        q4 = {"period_type": "quarter", "start": "2024-10-01", "end": "2024-12-31", "val": 130, "unit": "USD"}
        ytd9 = {"period_type": "ytd_9m", "start": "2024-01-01", "end": "2024-09-30", "val": 330, "unit": "USD"}
        ann = {"period_type": "annual", "start": "2024-01-01", "end": "2024-12-31", "val": 460, "unit": "USD"}
        inst = {"period_type": "instant", "start": None, "end": "2024-12-31", "val": 500, "unit": "USD"}
        stub = {"period_type": "other", "start": "2024-01-01", "end": "2024-02-15", "val": 50, "unit": "USD"}

        # Valid 4-quarter sum -> 460.
        self.assertEqual(xbrl.compute_ttm_from_quarters([q1, q2, q3, q4])["val"], 460)

        # Mismatched durations refused.
        for bad in ([q1, ytd9], [q1, ann], [q1, q2, q3, ytd9]):
            with self.assertRaisesRegex(ValueError, "mismatched period durations"):
                xbrl.compute_ttm_from_quarters(bad)

        # Instant and other refused.
        with self.assertRaisesRegex(ValueError, "instant"):
            xbrl.sum_periods([inst])
        with self.assertRaisesRegex(ValueError, "unclassified"):
            xbrl.sum_periods([stub])

        # Wrong count or non-quarter type refused for TTM.
        with self.assertRaisesRegex(ValueError, "exactly 4"):
            xbrl.compute_ttm_from_quarters([q1, q2, q3])
        with self.assertRaisesRegex(ValueError, "quarter periods only"):
            xbrl.compute_ttm_from_quarters([ann])

        # Non-consecutive quarters (gap) and overlapping quarters refused.
        q3_gap = {**q3, "start": "2024-07-02"}
        with self.assertRaisesRegex(ValueError, "non-consecutive"):
            xbrl.compute_ttm_from_quarters([q1, q2, q3_gap, q4])
        q2_overlap = {**q2, "start": "2024-03-31"}
        with self.assertRaisesRegex(ValueError, "non-consecutive"):
            xbrl.compute_ttm_from_quarters([q1, q2_overlap, q3, q4])

        # Mismatched units refused.
        q4_eur = {**q4, "unit": "EUR"}
        with self.assertRaisesRegex(ValueError, "mismatched units"):
            xbrl.compute_ttm_from_quarters([q1, q2, q3, q4_eur])

        # CLI --sum-periods refuses quarter + 9M YTD, and succeeds on 4 consecutive quarters.
        bad_cli = self.run_cli([
            str(FIXTURE_PATH),
            "--concept", "RevenueFromContractWithCustomerExcludingAssessedTax",
            "--unit", "USD",
            "--sum-periods", "2024-02-01:2024-04-30,2024-02-01:2024-10-31",
        ])
        self.assertNotEqual(bad_cli.returncode, 0)
        self.assertEqual(bad_cli.stdout, "")
        self.assertIn("mismatched period durations", bad_cli.stderr)

        good_cli = self.run_cli([
            str(FIXTURE_PATH),
            "--concept", "RevenueFromContractWithCustomerExcludingAssessedTax",
            "--unit", "USD",
            "--sum-periods",
            "2024-05-01:2024-07-31,2024-08-01:2024-10-31,2024-11-01:2025-01-31,2025-02-01:2025-04-30",
        ])
        self.assertEqual(good_cli.returncode, 0, good_cli.stderr)
        self.assertEqual(json.loads(good_cli.stdout)["requested_ttm"]["val"], 522000000)

        # Stdin envelope JSON works without CLI flags.
        envelope = {
            "concept": "RevenueFromContractWithCustomerExcludingAssessedTax",
            "unit": "USD",
            "companyfacts": json.loads(FIXTURE_PATH.read_text(encoding="utf-8")),
        }
        stdin_cli = self.run_cli([], stdin_text=json.dumps(envelope))
        self.assertEqual(stdin_cli.returncode, 0, stdin_cli.stderr)
        self.assertEqual(json.loads(stdin_cli.stdout)["ttm"][-1]["val"], 522000000)

    def test_validation_error_paths(self):
        # Bad JSON and non-object root via CLI.
        for bad_stdin in ("{not json", "[]", "{}"):
            proc = self.run_cli(["--concept", "Revenues"], stdin_text=bad_stdin)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertTrue(proc.stderr.startswith("Invalid input:"))

        # Non-existent file path.
        missing_file = self.run_cli(["does-not-exist.json", "--concept", "Revenues"])
        self.assertNotEqual(missing_file.returncode, 0)
        self.assertIn("Invalid input:", missing_file.stderr)

        # Missing concept, unknown taxonomy/concept/unit, ambiguous taxonomy/unit, empty list.
        base = make_cf("Revenues", [make_fact("2024-03-31", 10, "2024-05-01", start="2024-01-01")])
        with self.assertRaises(ValueError):
            xbrl.analyze_companyfacts(base)  # no concept
        with self.assertRaises(ValueError):
            xbrl.analyze_companyfacts(base, concept="Revenues", taxonomy="unknown")
        with self.assertRaises(ValueError):
            xbrl.analyze_companyfacts(base, concept="DoesNotExist")
        with self.assertRaises(ValueError):
            xbrl.analyze_companyfacts(base, concept="Revenues", unit="EUR")

        ambig_tax = {
            "facts": {
                "custom-a": {"Rev": {"units": {"USD": [make_fact("2024-03-31", 10, "2024-05-01", start="2024-01-01")]}}},
                "custom-b": {"Rev": {"units": {"USD": [make_fact("2024-03-31", 10, "2024-05-01", start="2024-01-01")]}}},
            }
        }
        with self.assertRaisesRegex(ValueError, "multiple taxonomies"):
            xbrl.analyze_companyfacts(ambig_tax, concept="Rev")

        multi_unit = {
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "units": {
                            "USD": [make_fact("2024-03-31", 10, "2024-05-01", start="2024-01-01")],
                            "EUR": [make_fact("2024-03-31", 9, "2024-05-01", start="2024-01-01")],
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(ValueError, "multiple units"):
            xbrl.analyze_companyfacts(multi_unit, concept="Revenues")

        # Bad fact entries: empty list, missing fields, non-finite/bool val, bad date, start > end, mixed instant/duration.
        invalid_fact_lists = [
            [],
            [{"val": 10, "filed": "2024-05-01", "accn": "0001-24-0001", "form": "10-Q"}],  # missing end
            [make_fact("2024-03-31", True, "2024-05-01", start="2024-01-01")],  # bool val
            [make_fact("2024-03-31", float("nan"), "2024-05-01", start="2024-01-01")],  # NaN
            [make_fact("2024-03-31", float("inf"), "2024-05-01", start="2024-01-01")],  # Inf
            [make_fact("2024-13-40", 10, "2024-05-01", start="2024-01-01")],  # bad date
            [make_fact("2024-01-01", 10, "2024-05-01", start="2024-03-31")],  # start > end
            [
                make_fact("2024-03-31", 10, "2024-05-01", start="2024-01-01"),
                make_fact("2024-03-31", 10, "2024-05-01", start=None),
            ],  # mixed duration + instant
        ]
        for bad_facts in invalid_fact_lists:
            with self.subTest(bad_facts=bad_facts):
                with self.assertRaises(ValueError):
                    xbrl.analyze_companyfacts(make_cf("Revenues", bad_facts), concept="Revenues")


if __name__ == "__main__":
    unittest.main()
