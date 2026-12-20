import copy
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "earnings-quality-forensics"
SCRIPT_PATH = SKILL_DIR / "scripts" / "forensic_scores.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("forensic_scores", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


FS = _load_module()

NORTHWIND = {
    "model": "z_1968",
    "accruals_method": "cash_flow",
    "prior": {
        "revenue": 400,
        "cogs": 240,
        "sga": 80,
        "depreciation": 20,
        "net_income": 40,
        "receivables": 50,
        "current_assets": 160,
        "ppe": 180,
        "total_assets": 400,
        "current_liabilities": 80,
        "long_term_debt": 100,
        "shares_outstanding": 50,
    },
    "current": {
        "revenue": 500,
        "cogs": 320,
        "sga": 95,
        "depreciation": 20,
        "ebit": 65,
        "net_income": 48,
        "operating_cash_flow": -12,
        "receivables": 100,
        "current_assets": 210,
        "ppe": 230,
        "total_assets": 550,
        "current_liabilities": 140,
        "long_term_debt": 157,
        "total_liabilities": 330,
        "retained_earnings": 110,
        "market_value_of_equity": 330,
        "shares_outstanding": 54,
    },
}


class ForensicScoresTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        result = FS.analyze(copy.deepcopy(NORTHWIND))

        # Beneish M-score hand-computed: -1.0292803... -> -1.0293
        self.assertEqual(result["beneish"]["m_score"], -1.0293)
        self.assertEqual(result["beneish"]["threshold"], -1.78)
        self.assertTrue(result["beneish"]["flagged"])
        self.assertEqual(result["beneish"]["classification"], "elevated_manipulation_risk")
        self.assertEqual(
            result["beneish"]["components"],
            {
                "DSRI": 1.6,
                "GMI": 1.1111,
                "AQI": 1.3333,
                "SGI": 1.25,
                "DEPI": 1.25,
                "SGAI": 0.95,
                "LVGI": 1.2,
                "TATA": 0.1091,
            },
        )

        # Altman Z-score (z_1968) hand-computed: 2.331818... -> 2.3318
        self.assertEqual(result["altman"]["model"], "z_1968")
        self.assertEqual(result["altman"]["score"], 2.3318)
        self.assertEqual(result["altman"]["zone"], "grey")
        self.assertEqual(
            result["altman"]["components"],
            {"X1": 0.1273, "X2": 0.2, "X3": 0.1182, "X4": 1.0, "X5": 0.9091},
        )

        # Piotroski F-score hand-computed: 1 / 9 (only roa passes)
        self.assertEqual(result["piotroski"]["f_score"], 1)
        self.assertEqual(result["piotroski"]["classification"], "weak")
        self.assertEqual(result["piotroski"]["asset_scaling"], "ending_total_assets")
        passed = [k for k, v in result["piotroski"]["signals"].items() if v["pass"]]
        self.assertEqual(passed, ["roa"])

        # Sloan accruals (cash_flow): (48 - (-12)) / 475 = 60 / 475 = 0.1263
        self.assertEqual(result["sloan"]["method"], "cash_flow")
        self.assertEqual(result["sloan"]["accruals"], 60.0)
        self.assertEqual(result["sloan"]["average_total_assets"], 475.0)
        self.assertEqual(result["sloan"]["ratio"], 0.1263)
        self.assertEqual(result["sloan"]["classification"], "high_accruals_flag")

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

    def test_hand_computed_healthy_non_manufacturer_balance_sheet_sloan(self):
        # Harbor Cloud Services: z_double_prime_1995, balance_sheet Sloan,
        # long_term_securities > 0, debt-free both years, equity_issued=False,
        # and prior_beginning_total_assets for Piotroski (2000) exact scaling.
        case = {
            "model": "z_double_prime_1995",
            "accruals_method": "balance_sheet",
            "prior_beginning_total_assets": 200,
            "prior": {
                "revenue": 200,
                "cogs": 60,
                "sga": 80,
                "depreciation": 10,
                "net_income": 20,
                "receivables": 20,
                "current_assets": 100,
                "cash": 50,
                "ppe": 40,
                "long_term_securities": 20,
                "total_assets": 200,
                "current_liabilities": 40,
                "short_term_debt": 0,
                "taxes_payable": 5,
                "long_term_debt": 0,
                "shares_outstanding": 100,
            },
            "current": {
                "revenue": 250,
                "cogs": 62.5,
                "sga": 100,
                "depreciation": 12,
                "ebit": 60,
                "net_income": 40,
                "operating_cash_flow": 60,
                "receivables": 20,
                "current_assets": 130,
                "cash": 85,
                "ppe": 38,
                "long_term_securities": 32,
                "total_assets": 250,
                "current_liabilities": 50,
                "short_term_debt": 0,
                "taxes_payable": 10,
                "long_term_debt": 0,
                "total_liabilities": 50,
                "retained_earnings": 100,
                "book_value_of_equity": 200,
                "shares_outstanding": 101,
                "equity_issued": False,
            },
        }
        res = FS.analyze(case)

        # Beneish: -4.84 + 0.736 + 0.4928 + 0.404 + 1.115 + 0.09583333 - 0.172 - 0.37432 - 0.327 = -2.86968667
        self.assertEqual(res["beneish"]["m_score"], -2.8697)
        self.assertFalse(res["beneish"]["flagged"])
        self.assertEqual(res["beneish"]["components"]["DSRI"], 0.8)
        self.assertEqual(res["beneish"]["components"]["GMI"], 0.9333)
        self.assertEqual(res["beneish"]["components"]["AQI"], 1.0)
        self.assertEqual(res["beneish"]["components"]["DEPI"], 0.8333)
        self.assertEqual(res["beneish"]["components"]["TATA"], -0.08)

        # Altman Z'': 6.56(0.32) + 3.26(0.40) + 6.72(0.24) + 1.05(4.0) = 9.216
        self.assertEqual(res["altman"]["model"], "z_double_prime_1995")
        self.assertEqual(res["altman"]["score"], 9.216)
        self.assertEqual(res["altman"]["zone"], "safe")
        self.assertNotIn("X5", res["altman"]["components"])

        # Piotroski: all 9 pass (including debt-free delta_lever and equity_issued=False override)
        self.assertEqual(res["piotroski"]["f_score"], 9)
        self.assertEqual(res["piotroski"]["classification"], "strong")
        self.assertEqual(
            res["piotroski"]["asset_scaling"], "piotroski_2000_beginning_and_average"
        )
        self.assertEqual(res["piotroski"]["signals"]["eq_offer"]["metric"], "equity_issued_flag")

        # Sloan balance-sheet: ((30 - 35) - (10 - 0 - 5) - 12) / 225 = -22 / 225 = -0.0978
        self.assertEqual(res["sloan"]["method"], "balance_sheet")
        self.assertEqual(res["sloan"]["accruals"], -22.0)
        self.assertEqual(res["sloan"]["average_total_assets"], 225.0)
        self.assertEqual(res["sloan"]["ratio"], -0.0978)
        self.assertEqual(res["sloan"]["classification"], "normal")

    def test_hand_computed_distressed_emerging_market_negative_equity(self):
        # Andes Freight Holdings: z_double_prime_em, negative equity/RE/EBIT/NI,
        # large negative cash-flow accruals from non-cash write-downs.
        case = {
            "model": "z_double_prime_em",
            "prior": {
                "revenue": 200,
                "cogs": 160,
                "sga": 40,
                "depreciation": 20,
                "net_income": -10,
                "receivables": 20,
                "current_assets": 60,
                "ppe": 100,
                "total_assets": 200,
                "current_liabilities": 80,
                "long_term_debt": 100,
                "shares_outstanding": 100,
            },
            "current": {
                "revenue": 160,
                "cogs": 144,
                "sga": 40,
                "depreciation": 20,
                "ebit": -40,
                "net_income": -60,
                "operating_cash_flow": -10,
                "receivables": 20,
                "current_assets": 40,
                "ppe": 100,
                "total_assets": 200,
                "current_liabilities": 100,
                "long_term_debt": 120,
                "total_liabilities": 240,
                "retained_earnings": -100,
                "book_value_of_equity": -40,
                "shares_outstanding": 100,
            },
        }
        res = FS.analyze(case)

        # Beneish: -2.98381666... -> -2.9838
        self.assertEqual(res["beneish"]["m_score"], -2.9838)
        self.assertFalse(res["beneish"]["flagged"])
        self.assertEqual(res["beneish"]["components"]["GMI"], 2.0)
        self.assertEqual(res["beneish"]["components"]["LVGI"], 1.2222)
        self.assertEqual(res["beneish"]["components"]["TATA"], -0.25)

        # Altman Z''_EM: 3.25 + 6.56(-0.30) + 3.26(-0.50) + 6.72(-0.20) + 1.05(-1/6) = -1.867
        self.assertEqual(res["altman"]["model"], "z_double_prime_em")
        self.assertEqual(res["altman"]["score"], -1.867)
        self.assertEqual(res["altman"]["zone"], "distress")
        self.assertEqual(res["altman"]["thresholds"], {"safe_above": 5.85, "distress_below": 4.35})

        # Piotroski: accrual (-10 > -60) and eq_offer (100 <= 100) pass -> 2 / 9
        self.assertEqual(res["piotroski"]["f_score"], 2)
        self.assertEqual(res["piotroski"]["classification"], "weak")
        passed = sorted(k for k, v in res["piotroski"]["signals"].items() if v["pass"])
        self.assertEqual(passed, ["accrual", "eq_offer"])

        # Sloan default method is cash_flow: (-60 - (-10)) / 200 = -0.25
        self.assertEqual(res["sloan"]["method"], "cash_flow")
        self.assertEqual(res["sloan"]["ratio"], -0.25)
        self.assertEqual(res["sloan"]["classification"], "low_accruals_cash_backed")

    def test_validation_errors_and_edge_cases(self):
        # Single observation (missing prior) and structural errors
        single_obs = copy.deepcopy(NORTHWIND)
        del single_obs["prior"]
        with self.assertRaisesRegex(ValueError, "Missing required top-level field: prior"):
            FS.analyze(single_obs)

        with self.assertRaisesRegex(ValueError, "JSON object"):
            FS.analyze([NORTHWIND])

        bad_top = {**copy.deepcopy(NORTHWIND), "extra_key": 1}
        with self.assertRaisesRegex(ValueError, "Unknown top-level field"):
            FS.analyze(bad_top)

        bad_model = {**copy.deepcopy(NORTHWIND), "model": "z_prime"}
        with self.assertRaisesRegex(ValueError, "model must be one of"):
            FS.analyze(bad_model)

        bad_acc = {**copy.deepcopy(NORTHWIND), "accruals_method": "hybrid"}
        with self.assertRaisesRegex(ValueError, "accruals_method must be one of"):
            FS.analyze(bad_acc)

        # Missing model-specific equity or balance-sheet Sloan fields
        no_mve = copy.deepcopy(NORTHWIND)
        del no_mve["current"]["market_value_of_equity"]
        with self.assertRaisesRegex(ValueError, "market_value_of_equity"):
            FS.analyze(no_mve)

        no_bve = copy.deepcopy(NORTHWIND)
        no_bve["model"] = "z_double_prime_1995"
        with self.assertRaisesRegex(ValueError, "book_value_of_equity"):
            FS.analyze(no_bve)

        no_bs = copy.deepcopy(NORTHWIND)
        no_bs["accruals_method"] = "balance_sheet"
        with self.assertRaisesRegex(ValueError, "cash"):
            FS.analyze(no_bs)

        # Unknown year key, non-bool equity_issued, non-finite / bool numbers, wrong signs
        mutations = [
            ("unknown_key", lambda d: d["prior"].update({"bogus": 1}), "Unknown field"),
            ("non_dict_prior", lambda d: d.update({"prior": []}), "must be an object"),
            ("bool_value", lambda d: d["prior"].update({"revenue": True}), "finite number"),
            ("nan_value", lambda d: d["current"].update({"ebit": math.nan}), "finite"),
            ("inf_value", lambda d: d["current"].update({"ebit": math.inf}), "finite"),
            ("huge_value", lambda d: d["current"].update({"ebit": 1e19}), "magnitude"),
            ("bad_eq_flag", lambda d: d["current"].update({"equity_issued": "no"}), "boolean"),
            ("neg_cogs", lambda d: d["prior"].update({"cogs": -1}), "nonnegative"),
            ("zero_rev", lambda d: d["prior"].update({"revenue": 0}), "must be positive"),
            ("neg_ta", lambda d: d["current"].update({"total_assets": -10}), "must be positive"),
            ("zero_cl", lambda d: d["prior"].update({"current_liabilities": 0}), "must be positive"),
            ("zero_tl", lambda d: d["current"].update({"total_liabilities": 0}), "must be positive"),
            ("zero_shares", lambda d: d["prior"].update({"shares_outstanding": 0}), "must be positive"),
            ("neg_prior_beg_ta", lambda d: d.update({"prior_beginning_total_assets": 0}), "must be positive"),
            # Zero and negative denominators in Beneish indices
            ("zero_prior_rec", lambda d: d["prior"].update({"receivables": 0}), "DSRI"),
            ("zero_prior_sga", lambda d: d["prior"].update({"sga": 0}), "SGAI"),
            ("zero_curr_dep", lambda d: d["current"].update({"depreciation": 0}), "DEPI"),
            ("zero_prior_ppe_dep", lambda d: d["prior"].update({"ppe": 0, "depreciation": 0}), "DEPI"),
            ("zero_gm", lambda d: d["current"].update({"cogs": 500}), "Gross margin"),
            ("neg_gm", lambda d: d["current"].update({"cogs": 550}), "Gross margin"),
            ("zero_soft_prior", lambda d: d["prior"].update({"ppe": 240}), "AQI"),
            ("neg_soft_curr", lambda d: d["current"].update({"ppe": 350}), "cannot exceed"),
            # Accounting identities
            ("cl_plus_ltd_gt_tl", lambda d: d["current"].update({"long_term_debt": 200}), "total_liabilities"),
            ("cash_gt_ca", lambda d: d["current"].update({"cash": 250}), "cannot exceed"),
            (
                "std_tp_gt_cl",
                lambda d: d["current"].update({"short_term_debt": 100, "taxes_payable": 50}),
                "current_liabilities",
            ),
        ]
        for label, mutate, pattern in mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(NORTHWIND)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    FS.analyze(data)

    def test_cli_file_argument_and_error_handling(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(NORTHWIND, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["beneish"]["m_score"], -1.0293)
        finally:
            tmp_path.unlink(missing_ok=True)

        # Invalid JSON on stdin
        bad_json = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input="{not json",
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(bad_json.returncode, 0)
        self.assertEqual(bad_json.stdout, "")
        self.assertEqual(len(bad_json.stderr.strip().splitlines()), 1)
        self.assertTrue(bad_json.stderr.startswith("Invalid input:"))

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
        extra_args = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "a.json", "b.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(extra_args.returncode, 0)
        self.assertEqual(extra_args.stdout, "")


if __name__ == "__main__":
    unittest.main()
