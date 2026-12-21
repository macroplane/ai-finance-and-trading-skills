import copy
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
SKILL_DIR = REPO / "skills" / "earnings-review"
SCRIPT_PATH = SKILL_DIR / "scripts" / "earnings_scorecard.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("earnings_scorecard", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


ES = _load_module()

ALDER = {
    "metrics": [
        {
            "name": "Revenue",
            "unit": "USD_M",
            "basis": "gaap",
            "consensus_basis": "gaap",
            "actual": 540,
            "consensus": 525,
            "prior_year": 480,
            "prior_quarter": 520,
            "surprise_history": [-2, 4, 5, 6, 12],
        },
        {
            "name": "Adjusted Diluted EPS",
            "unit": "USD/share",
            "basis": "adjusted",
            "consensus_basis": "adjusted",
            "actual": 1.14,
            "consensus": 1.08,
            "prior_year": 1.00,
            "prior_quarter": 1.05,
            "surprise_history": [0.02, 0.04, 0.03],
        },
        {
            "name": "GAAP Diluted EPS",
            "unit": "USD/share",
            "basis": "gaap",
            "actual": 0.82,
            "prior_year": 0.80,
            "prior_quarter": 0.78,
        },
    ],
    "guidance": [
        {
            "name": "Revenue",
            "period": "Q3 FY2026",
            "unit": "USD_M",
            "basis": "gaap",
            "consensus_basis": "gaap",
            "low": 545,
            "high": 565,
            "consensus": 560,
        },
        {
            "name": "Revenue",
            "period": "FY2026",
            "unit": "USD_M",
            "basis": "gaap",
            "consensus_basis": "gaap",
            "low": 2180,
            "high": 2220,
            "prior_low": 2170,
            "prior_high": 2210,
            "consensus": 2205,
        },
    ],
    "full_year": {
        "name": "Revenue",
        "unit": "USD_M",
        "guidance_low": 2180,
        "guidance_high": 2220,
        "prior_guidance_low": 2170,
        "prior_guidance_high": 2210,
        "ytd_actual": 1060,
        "quarters_remaining": 2,
        "prior_year_remainder": 1000,
        "quarter_beat": 15,
    },
    "organic": {
        "reported_growth_pct": 12.5,
        "fx_effect_pct": -1.5,
        "acquisition_effect_pct": 6.0,
    },
    "margin": {
        "basis": "adjusted",
        "current_revenue": 540,
        "current_operating_income": 113.4,
        "prior_revenue": 480,
        "prior_operating_income": 96.0,
    },
}


class EarningsReviewTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        res = ES.analyze(copy.deepcopy(ALDER))

        rev, adj_eps, gaap_eps = res["metrics"]
        # Revenue: +15 / 525 = 2.86%, YoY 60/480 = 12.5%, QoQ 20/520 = 3.85%, SUE = 15/5 = 3.0
        self.assertEqual(rev["surprise"], 15.0)
        self.assertEqual(rev["surprise_pct"], 2.86)
        self.assertEqual(rev["yoy_change"], 60.0)
        self.assertEqual(rev["yoy_growth_pct"], 12.5)
        self.assertEqual(rev["qoq_change"], 20.0)
        self.assertEqual(rev["qoq_growth_pct"], 3.85)
        self.assertEqual(rev["surprise_history_count"], 5)
        self.assertEqual(rev["surprise_history_std"], 5.0)
        self.assertEqual(rev["standardized_surprise"], 3.0)

        # Adjusted EPS: +0.06 / 1.08 = 5.56%, YoY +14.0%, QoQ +8.57%, <4 history -> SUE null
        self.assertEqual(adj_eps["surprise"], 0.06)
        self.assertEqual(adj_eps["surprise_pct"], 5.56)
        self.assertEqual(adj_eps["yoy_growth_pct"], 14.0)
        self.assertEqual(adj_eps["qoq_growth_pct"], 8.57)
        self.assertIsNone(adj_eps["standardized_surprise"])
        self.assertEqual(adj_eps["surprise_history_count"], 3)

        # GAAP EPS (no consensus): YoY +2.5%, QoQ +5.13%
        self.assertIsNone(gaap_eps["surprise"])
        self.assertIsNone(gaap_eps["surprise_pct"])
        self.assertEqual(gaap_eps["yoy_growth_pct"], 2.5)
        self.assertEqual(gaap_eps["qoq_growth_pct"], 5.13)

        # Guidance Q3 & FY2026
        q3_g, fy_g = res["guidance"]
        self.assertEqual(q3_g["midpoint"], 555.0)
        self.assertEqual(q3_g["range_width"], 20.0)
        self.assertEqual(q3_g["range_width_pct"], 3.6)
        self.assertEqual(q3_g["vs_consensus"], -5.0)
        self.assertEqual(q3_g["vs_consensus_pct"], -0.89)

        self.assertEqual(fy_g["midpoint"], 2200.0)
        self.assertEqual(fy_g["prior_midpoint"], 2190.0)
        self.assertEqual(fy_g["midpoint_change"], 10.0)
        self.assertEqual(fy_g["midpoint_change_pct"], 0.46)
        self.assertEqual(fy_g["vs_consensus"], -5.0)
        self.assertEqual(fy_g["vs_consensus_pct"], -0.23)
        self.assertEqual(fy_g["range_width_pct"], 1.82)

        # Full-year implied remainder
        fy = res["full_year"]
        self.assertEqual(fy["implied_remainder"], {"low": 1120.0, "midpoint": 1140.0, "high": 1160.0})
        self.assertEqual(fy["implied_per_quarter"], {"low": 560.0, "midpoint": 570.0, "high": 580.0})
        self.assertEqual(fy["implied_remainder_growth_pct"], {"low": 12.0, "midpoint": 14.0, "high": 16.0})
        self.assertEqual(fy["guidance_midpoint_change"], 10.0)
        self.assertEqual(fy["raise_minus_beat"], -5.0)

        # Organic & margin
        self.assertEqual(res["organic"]["organic_growth_pct"], 8.0)
        self.assertEqual(res["margin"]["current_margin_pct"], 21.0)
        self.assertEqual(res["margin"]["prior_margin_pct"], 20.0)
        self.assertEqual(res["margin"]["margin_change_bps"], 100.0)
        self.assertEqual(res["margin"]["incremental_margin_pct"], 29.0)

        # Two expected warnings: <4 EPS surprises and FY raise < Q2 beat
        self.assertEqual(len(res["warnings"]), 2)
        self.assertIn("at least 4", res["warnings"][0])
        self.assertIn("smaller than the quarter beat", res["warnings"][1])

        # Verify SKILL.md command reproduces references/example.md output byte for byte
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        example_md = (SKILL_DIR / "references" / "example.md").read_text(encoding="utf-8")
        self.assertIn("(references/example.md)", skill_md)
        for link in re.findall(r"\]\(([^)]+)\)", example_md):
            target = (SKILL_DIR / "references" / link).resolve()
            self.assertIn(SKILL_DIR, target.parents)
            self.assertTrue(target.is_file(), link)

        cmd = skill_md.split("```sh\n")[1].split("\n```")[0]
        expected_output = (
            example_md.split("## Script output\n\n```json\n")[1].split("\n```")[0] + "\n"
        )
        proc = subprocess.run(
            cmd, shell=True, cwd=SKILL_DIR, text=True, capture_output=True, check=True
        )
        self.assertEqual(proc.stdout, expected_output)

    def test_hand_computed_clean_beat_and_raise_with_investment_margin(self):
        # Independent case 1: Q1 beat-and-raise (3 quarters remaining), 4-obs SUE,
        # FX tailwind (+2.5 pp) + divestiture (-3.5 pp), and negative incremental margin on growth.
        case = {
            "metrics": [
                {
                    "name": "Adjusted EPS",
                    "unit": "USD/share",
                    "basis": "adjusted",
                    "consensus_basis": "adjusted",
                    "actual": 2.50,
                    "consensus": 2.00,
                    "prior_year": 2.00,
                    "prior_quarter": 2.25,
                    "surprise_history": [0.10, 0.30, 0.30, 0.50],
                }
            ],
            "guidance": [
                {
                    "name": "Adjusted EPS",
                    "period": "FY2026",
                    "unit": "USD/share",
                    "basis": "adjusted",
                    "consensus_basis": "adjusted",
                    "low": 10.20,
                    "high": 10.60,
                    "prior_low": 9.40,
                    "prior_high": 9.80,
                    "consensus": 10.00,
                }
            ],
            "full_year": {
                "name": "Adjusted EPS",
                "unit": "USD/share",
                "guidance_low": 10.20,
                "guidance_high": 10.60,
                "prior_guidance_low": 9.40,
                "prior_guidance_high": 9.80,
                "ytd_actual": 2.50,
                "quarters_remaining": 3,
                "prior_year_remainder": 7.50,
                "quarter_beat": 0.50,
            },
            "organic": {
                "reported_growth_pct": 10.0,
                "fx_effect_pct": 2.5,
                "acquisition_effect_pct": -3.5,
            },
            "margin": {
                "basis": "gaap",
                "current_revenue": 300,
                "current_operating_income": 54,
                "prior_revenue": 250,
                "prior_operating_income": 60,
            },
        }
        res = ES.analyze(case)
        self.assertEqual(res["warnings"], [])

        m = res["metrics"][0]
        # mean=0.30, sum_sq=0.08, sample var=0.08/3, std=0.1632993... -> 0.1633
        # SUE = 0.50 / sqrt(0.08/3) = 3.061862... -> 3.0619
        self.assertEqual(m["surprise"], 0.5)
        self.assertEqual(m["surprise_pct"], 25.0)
        self.assertEqual(m["yoy_growth_pct"], 25.0)
        self.assertEqual(m["qoq_growth_pct"], 11.11)
        self.assertEqual(m["surprise_history_std"], 0.1633)
        self.assertEqual(m["standardized_surprise"], 3.0619)

        g = res["guidance"][0]
        self.assertEqual(g["midpoint"], 10.4)
        self.assertEqual(g["prior_midpoint"], 9.6)
        self.assertEqual(g["midpoint_change"], 0.8)
        self.assertEqual(g["midpoint_change_pct"], 8.33)
        self.assertEqual(g["vs_consensus"], 0.4)
        self.assertEqual(g["vs_consensus_pct"], 4.0)
        self.assertEqual(g["range_width_pct"], 3.85)

        fy = res["full_year"]
        self.assertEqual(fy["implied_remainder"], {"low": 7.7, "midpoint": 7.9, "high": 8.1})
        self.assertEqual(fy["implied_per_quarter"], {"low": 2.5667, "midpoint": 2.6333, "high": 2.7})
        self.assertEqual(fy["implied_remainder_growth_pct"], {"low": 2.67, "midpoint": 5.33, "high": 8.0})
        self.assertEqual(fy["raise_minus_beat"], 0.3)

        # Organic: 10.0 - 2.5 - (-3.5) = 11.0
        self.assertEqual(res["organic"]["organic_growth_pct"], 11.0)

        # Margin: 18% vs 24% (-600 bps), incremental margin = -6 / 50 = -12.0%
        self.assertEqual(res["margin"]["current_margin_pct"], 18.0)
        self.assertEqual(res["margin"]["prior_margin_pct"], 24.0)
        self.assertEqual(res["margin"]["margin_change_bps"], -600.0)
        self.assertEqual(res["margin"]["incremental_margin_pct"], -12.0)

    def test_hand_computed_edge_cases_bases_warnings_and_decremental_margin(self):
        # Independent case 2: unstated basis, basis mismatch, near-zero/negative/zero bases,
        # zero-std history, single observation history, negative guidance midpoint,
        # negative prior_year_remainder, ytd > guidance_low, and declining revenue/OI.
        case = {
            "metrics": [
                {
                    "name": "Near-Zero EPS",
                    "unit": "USD/share",
                    "actual": 0.08,
                    "consensus": 0.02,
                    "prior_year": -0.10,
                    "prior_quarter": 0.0,
                    "surprise_history": [0.05, 0.05, 0.05, 0.05],
                },
                {
                    "name": "Negative Base EPS",
                    "unit": "USD/share",
                    "basis": "adjusted",
                    "consensus_basis": "gaap",
                    "actual": -0.35,
                    "consensus": -0.50,
                },
                {
                    "name": "Zero Consensus EPS",
                    "unit": "USD/share",
                    "basis": "gaap",
                    "actual": 0.05,
                    "consensus": 0.0,
                    "surprise_history": [0.02],
                },
            ],
            "guidance": [
                {
                    "name": "GAAP EPS",
                    "period": "Q4 FY2026",
                    "basis": "gaap",
                    "consensus_basis": "adjusted",
                    "low": -0.40,
                    "high": -0.20,
                    "prior_low": -0.50,
                    "prior_high": -0.30,
                    "consensus": -0.25,
                }
            ],
            "full_year": {
                "name": "Operating Income",
                "guidance_low": 100,
                "guidance_high": 110,
                "ytd_actual": 120,
                "quarters_remaining": 1,
                "prior_year_remainder": -10,
                "quarter_beat": 5,
            },
            "margin": {
                "current_revenue": 400,
                "current_operating_income": 60,
                "prior_revenue": 500,
                "prior_operating_income": 100,
            },
        }
        res = ES.analyze(case)

        m0, m1, m2 = res["metrics"]
        self.assertEqual(m0["surprise"], 0.06)
        self.assertIsNone(m0["surprise_pct"])
        self.assertEqual(m0["yoy_change"], 0.18)
        self.assertIsNone(m0["yoy_growth_pct"])
        self.assertEqual(m0["qoq_change"], 0.08)
        self.assertIsNone(m0["qoq_growth_pct"])
        self.assertEqual(m0["surprise_history_std"], 0.0)
        self.assertIsNone(m0["standardized_surprise"])

        self.assertEqual(m1["surprise"], 0.15)
        self.assertIsNone(m1["surprise_pct"])

        self.assertEqual(m2["surprise"], 0.05)
        self.assertIsNone(m2["surprise_pct"])
        self.assertIsNone(m2["standardized_surprise"])
        self.assertEqual(m2["surprise_history_count"], 1)

        g = res["guidance"][0]
        self.assertEqual(g["midpoint"], -0.3)
        self.assertEqual(g["midpoint_change"], 0.1)
        self.assertEqual(g["vs_consensus"], -0.05)
        self.assertEqual(g["range_width"], 0.2)
        self.assertIsNone(g["range_width_pct"])
        self.assertIsNone(g["midpoint_change_pct"])
        self.assertIsNone(g["vs_consensus_pct"])

        fy = res["full_year"]
        self.assertEqual(fy["implied_remainder"], {"low": -20.0, "midpoint": -15.0, "high": -10.0})
        self.assertIsNone(fy["implied_remainder_growth_pct"])
        self.assertIsNone(fy["raise_minus_beat"])

        # Margin: 15% vs 20% = -500 bps, declining rev & OI -> incremental_margin_pct is null
        self.assertEqual(res["margin"]["current_margin_pct"], 15.0)
        self.assertEqual(res["margin"]["prior_margin_pct"], 20.0)
        self.assertEqual(res["margin"]["margin_change_bps"], -500.0)
        self.assertIsNone(res["margin"]["incremental_margin_pct"])

        joined = "\n".join(res["warnings"])
        for needle in (
            "accounting basis is not stated",
            "near-zero base distortion",
            "prior_year is negative",
            "prior_quarter is zero",
            "standard deviation of surprise_history is zero",
            "basis mismatch",
            "consensus is negative",
            "consensus is zero",
            "has 1 observation(s)",
            "guidance basis mismatch",
            "guidance midpoint (-0.3) is zero or negative",
            "exceeds guidance_low",
            "prior_year_remainder (-10.0) is zero or negative",
            "without prior_guidance_low/prior_guidance_high",
            "decremental ratio",
        ):
            self.assertIn(needle, joined)

    def test_minimal_payload_and_additional_margin_and_history_edge_cases(self):
        # Minimal payload: only metrics, history without consensus
        minimal = {
            "metrics": [
                {
                    "name": "Bookings",
                    "unit": "USD_M",
                    "basis": "gaap",
                    "actual": 200,
                    "surprise_history": [1, 2, 3, 4],
                }
            ]
        }
        res = ES.analyze(minimal)
        self.assertEqual(res["guidance"], [])
        self.assertIsNone(res["full_year"])
        self.assertIsNone(res["organic"])
        self.assertIsNone(res["margin"])
        self.assertIsNone(res["metrics"][0]["standardized_surprise"])
        self.assertIn("without consensus", res["warnings"][0])

        # Margin: zero revenue change
        res_zero = ES.analyze({
            "metrics": [{"name": "Rev", "unit": "USD_M", "basis": "gaap", "actual": 500}],
            "margin": {
                "current_revenue": 500, "current_operating_income": 110,
                "prior_revenue": 500, "prior_operating_income": 100,
            },
        })
        self.assertIsNone(res_zero["margin"]["incremental_margin_pct"])
        self.assertIn("revenue change is zero", res_zero["warnings"][0])

        # Margin: declining revenue with rising operating income (cost cutting)
        res_cut = ES.analyze({
            "metrics": [{"name": "Rev", "unit": "USD_M", "basis": "gaap", "actual": 450}],
            "margin": {
                "current_revenue": 450, "current_operating_income": 110,
                "prior_revenue": 500, "prior_operating_income": 100,
            },
        })
        self.assertIsNone(res_cut["margin"]["incremental_margin_pct"])
        self.assertIn("operating income did not fall", res_cut["warnings"][0])

        # Margin: small positive revenue growth (<1%) -> computes value + warns
        res_tiny = ES.analyze({
            "metrics": [{"name": "Rev", "unit": "USD_M", "basis": "gaap", "actual": 502}],
            "margin": {
                "current_revenue": 502, "current_operating_income": 110,
                "prior_revenue": 500, "prior_operating_income": 100,
            },
        })
        self.assertEqual(res_tiny["margin"]["incremental_margin_pct"], 500.0)
        self.assertIn("less than 1%", res_tiny["warnings"][0])

    def test_validation_errors(self):
        with self.assertRaisesRegex(ValueError, "JSON object"):
            ES.analyze([])

        mutations = [
            ("unknown_top", lambda d: d.update({"bogus": 1}), "Unknown top-level"),
            ("missing_metrics", lambda d: d.pop("metrics"), "non-empty list"),
            ("empty_metrics", lambda d: d.update({"metrics": []}), "non-empty list"),
            ("metric_not_dict", lambda d: d.update({"metrics": ["bad"]}), "JSON object"),
            ("metric_unknown", lambda d: d["metrics"][0].update({"foo": 1}), "Unknown field"),
            ("metric_empty_name", lambda d: d["metrics"][0].update({"name": "  "}), "non-empty string"),
            ("metric_missing_unit", lambda d: d["metrics"][0].pop("unit"), "non-empty string"),
            ("metric_bad_basis", lambda d: d["metrics"][0].update({"basis": "non_gaap"}), "adjusted, gaap"),
            ("metric_bad_cbasis", lambda d: d["metrics"][0].update({"consensus_basis": "ifrs"}), "adjusted, gaap"),
            ("metric_missing_actual", lambda d: d["metrics"][0].pop("actual"), "actual is required"),
            ("metric_bool_actual", lambda d: d["metrics"][0].update({"actual": True}), "finite number"),
            ("metric_nan", lambda d: d["metrics"][0].update({"actual": math.nan}), "finite"),
            ("metric_inf", lambda d: d["metrics"][0].update({"consensus": math.inf}), "finite"),
            ("metric_huge", lambda d: d["metrics"][0].update({"actual": 1e19}), "magnitude"),
            ("history_not_list", lambda d: d["metrics"][0].update({"surprise_history": "1,2"}), "must be a list"),
            ("history_bool", lambda d: d["metrics"][0].update({"surprise_history": [1, False]}), "finite number"),
            ("guidance_not_list", lambda d: d.update({"guidance": {}}), "guidance must be a list"),
            ("guidance_unknown", lambda d: d["guidance"][0].update({"x": 1}), "Unknown field"),
            ("guidance_empty_unit", lambda d: d["guidance"][0].update({"unit": ""}), "non-empty string"),
            ("guidance_missing_high", lambda d: d["guidance"][0].pop("high"), "both low and high"),
            ("guidance_high_lt_low", lambda d: d["guidance"][0].update({"low": 600, "high": 500}), "cannot be less"),
            ("guidance_unpaired_prior", lambda d: d["guidance"][0].update({"prior_low": 500}), "provided together"),
            ("guidance_prior_inv", lambda d: d["guidance"][1].update({"prior_low": 2300, "prior_high": 2200}), "cannot be less"),
            ("fy_not_dict", lambda d: d.update({"full_year": []}), "JSON object"),
            ("fy_unknown", lambda d: d["full_year"].update({"x": 1}), "Unknown field"),
            ("fy_missing_ytd", lambda d: d["full_year"].pop("ytd_actual"), "ytd_actual is required"),
            ("fy_high_lt_low", lambda d: d["full_year"].update({"guidance_low": 3000}), "cannot be less"),
            ("fy_unpaired_prior", lambda d: d["full_year"].pop("prior_guidance_high"), "provided together"),
            ("fy_prior_inv", lambda d: d["full_year"].update({"prior_guidance_low": 2500}), "cannot be less"),
            ("fy_q_zero", lambda d: d["full_year"].update({"quarters_remaining": 0}), "integer between 1 and 4"),
            ("fy_q_five", lambda d: d["full_year"].update({"quarters_remaining": 5}), "integer between 1 and 4"),
            ("fy_q_float", lambda d: d["full_year"].update({"quarters_remaining": 2.5}), "integer between 1 and 4"),
            ("fy_q_bool", lambda d: d["full_year"].update({"quarters_remaining": True}), "integer between 1 and 4"),
            ("org_not_dict", lambda d: d.update({"organic": []}), "JSON object"),
            ("org_unknown", lambda d: d["organic"].update({"x": 1}), "Unknown field"),
            ("org_missing_fx", lambda d: d["organic"].pop("fx_effect_pct"), "fx_effect_pct is required"),
            ("margin_not_dict", lambda d: d.update({"margin": []}), "JSON object"),
            ("margin_unknown", lambda d: d["margin"].update({"x": 1}), "Unknown field"),
            ("margin_missing_oi", lambda d: d["margin"].pop("prior_operating_income"), "required"),
            ("margin_zero_curr_rev", lambda d: d["margin"].update({"current_revenue": 0}), "must be positive"),
            ("margin_neg_prior_rev", lambda d: d["margin"].update({"prior_revenue": -10}), "must be positive"),
            ("margin_bad_basis", lambda d: d["margin"].update({"basis": "cash"}), "adjusted, gaap"),
        ]
        for label, mutate, pattern in mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(ALDER)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    ES.analyze(data)

    def test_cli_file_argument_and_error_handling(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(ALDER, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["metrics"][0]["standardized_surprise"], 3.0)
        finally:
            tmp_path.unlink(missing_ok=True)

        # Invalid JSON on stdin
        bad = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input="{broken",
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout, "")
        self.assertEqual(len(bad.stderr.strip().splitlines()), 1)
        self.assertTrue(bad.stderr.startswith("Invalid input:"))

        # Empty stdin
        empty = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input="   ",
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(empty.returncode, 0)
        self.assertEqual(empty.stdout, "")
        self.assertIn("Empty input", empty.stderr)

        # Too many CLI arguments
        extra = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "a.json", "b.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(extra.returncode, 0)
        self.assertEqual(extra.stdout, "")

        # Missing file path
        missing = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "/nonexistent/earnings_input.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertEqual(missing.stdout, "")
        self.assertTrue(missing.stderr.startswith("Invalid input:"))


if __name__ == "__main__":
    unittest.main()
