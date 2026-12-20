import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/macroplane-supply-chain"
SCRIPT = SKILL / "scripts/customer_exposure.py"
spec = importlib.util.spec_from_file_location("customer_exposure", SCRIPT)
customer_exposure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(customer_exposure)


class CustomerExposureTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "references/exposure.json").read_text())

    def test_worked_example_matches_hand_calculation(self):
        result = customer_exposure.analyse(self.data)
        self.assertEqual(result["concentration"]["hhi_lower_bound"], 1514.0)
        self.assertEqual(result["concentration"]["unnamed_share_pct"], 42.0)
        shock = result["shock"]
        self.assertEqual((shock["revenue_change"], shock["revenue_change_pct"]), (-42.0, -10.5))
        self.assertEqual((shock["operating_income_change"], shock["operating_income_after"]), (-18.9, 41.1))
        self.assertEqual((shock["operating_margin_before_pct"], shock["operating_margin_after_pct"]), (15.0, 11.48))
        self.assertEqual((shock["operating_income_change_pct"], shock["break_even_change_pct"]), (-31.5, -95.24))

    def test_example_document_quotes_the_real_output(self):
        output = subprocess.run(
            [sys.executable, str(SCRIPT), str(SKILL / "references/exposure.json")], capture_output=True, text=True, check=True
        ).stdout
        example = (SKILL / "references/example.md").read_text()
        quoted = example.split("It prints:\n\n```json\n", 1)[1].split("```", 1)[0]
        self.assertEqual(quoted, output)

    def test_single_customer_gain_without_margin_shows_revenue_only(self):
        result = customer_exposure.analyse({
            "revenue": 1000,
            "customers": [{"name": "Only", "share_pct": 100, "basis": "disclosed"}],
            "shock": {"customer": "Only", "change_pct": 10},
        })
        self.assertEqual(result["concentration"]["hhi_lower_bound"], 10000.0)
        self.assertEqual(result["concentration"]["equivalent_equal_customers"], 1.0)
        self.assertEqual(result["shock"]["revenue_change"], 100.0)
        self.assertNotIn("operating_income_change", result["shock"])
        self.assertIn("no decremental margin supplied: only the revenue effect is shown", result["warnings"])

    def test_concentration_without_a_shock(self):
        result = customer_exposure.analyse({
            "revenue": 50,
            "customers": [{"name": "A", "share_pct": 20, "basis": "disclosed"}, {"name": "B", "share_pct": 20, "basis": "disclosed"}],
        })
        self.assertIsNone(result["shock"])
        # 20^2 + 20^2 = 800, 10000 / 800 = 12.5
        self.assertEqual((result["concentration"]["hhi_lower_bound"], result["concentration"]["equivalent_equal_customers"]), (800.0, 12.5))
        self.assertEqual(result["warnings"], [])

    def test_small_customer_cannot_erase_operating_income(self):
        data = copy.deepcopy(self.data)
        data["shock"] = {"customer": "Elm Mobile", "change_pct": -100}
        result = customer_exposure.analyse(data)
        # 400 * 8% = 32 lost, 32 * 45% = 14.4 of 60
        self.assertEqual(result["shock"]["operating_income_after"], 45.6)
        self.assertIsNone(result["shock"]["break_even_change_pct"])
        self.assertIn("the shocked customer's share is estimated, so the result is a sensitivity to an assumption", result["warnings"])

    def test_loss_making_supplier_reports_no_break_even(self):
        data = copy.deepcopy(self.data)
        data["operating_income"] = -10
        shock = customer_exposure.analyse(data)["shock"]
        self.assertEqual(shock["operating_income_after"], -28.9)
        self.assertNotIn("break_even_change_pct", shock)

    def test_invalid_input_is_rejected(self):
        def changed(**kw):
            data = copy.deepcopy(self.data)
            data.update(kw)
            return data

        customer = self.data["customers"][0]
        cases = {
            "revenue must be positive": changed(revenue=0),
            "revenue is required": changed(revenue=None),
            "decremental_margin_pct must be above 0": changed(decremental_margin_pct=0),
            "customers must be a non-empty list": changed(customers=[]),
            "listed twice": changed(customers=[customer, customer]),
            "share_pct must be above 0": changed(customers=[dict(customer, share_pct=0)]),
            "basis must be disclosed or estimated": changed(customers=[dict(customer, basis="confirmed")]),
            "above 100%": changed(customers=[customer, {"name": "B", "share_pct": 70, "basis": "estimated"}]),
            "customer must match a listed customer name": changed(shock={"customer": "Nobody", "change_pct": -5}),
            "change_pct cannot be below -100": changed(shock={"customer": "Harbor Cloud", "change_pct": -150}),
            "share_pct must be a finite number": changed(customers=[dict(customer, share_pct="35")]),
        }
        for message, data in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(customer_exposure.InputError, message):
                    customer_exposure.analyse(data)
        with self.assertRaisesRegex(customer_exposure.InputError, "expected a JSON object"):
            customer_exposure.analyse([])

    def test_command_line_reports_errors_without_a_traceback(self):
        run = subprocess.run([sys.executable, str(SCRIPT)], input="{}", capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertEqual(run.stderr.strip(), "error: input: revenue is required")


if __name__ == "__main__":
    unittest.main()
