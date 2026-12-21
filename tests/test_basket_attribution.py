import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/macroplane-baskets"
SCRIPT = SKILL / "scripts/basket_attribution.py"
spec = importlib.util.spec_from_file_location("basket_attribution", SCRIPT)
basket_attribution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(basket_attribution)


class BasketAttributionTest(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((SKILL / "references/holdings.json").read_text())

    def test_worked_example_matches_hand_calculation(self):
        result = basket_attribution.attribute(self.payload, benchmark_return_pct=5)
        self.assertEqual(result["exposures"], {"long_pct": 90.0, "short_pct": 10.0, "net_pct": 80.0, "gross_pct": 100.0})
        self.assertEqual(result["concentration"]["effective_positions"], 4.44)
        self.assertEqual((result["coverage_pct"], result["return_on_covered_pp"], result["excess_pp"]), (85.0, 7.5, 2.5))
        self.assertEqual([(p["ticker"], p["contribution_pp"]) for p in result["top_contributors"]],
                         [("NWTR", 6.0), ("DNUT", 3.0), ("CDSW", 1.0)])
        self.assertEqual([(p["ticker"], p["contribution_pp"]) for p in result["top_detractors"]], [("HBCB", -2.5)])
        self.assertEqual(result["excluded_no_return"], [{"ticker": "ELMT", "weight_pct": 15.0}])
        self.assertEqual((result["positions_helping"], result["positions_hurting"]), (3, 1))

    def test_example_document_quotes_the_real_output(self):
        output = subprocess.run(
            [sys.executable, str(SCRIPT), str(SKILL / "references/holdings.json"), "--benchmark", "5"],
            capture_output=True, text=True, check=True,
        ).stdout
        printed = json.loads(output)
        example = (SKILL / "references/example.md").read_text()
        quoted = json.loads(example.split("```json\n", 1)[1].split("```", 1)[0])
        self.assertEqual(quoted, {k: printed[k] for k in quoted})

    def test_equal_weight_long_only_basket_is_the_average_return(self):
        rows = [{"ticker": t, "weight_pct": 25, "change_6m_pct": r} for t, r in (("A", 10), ("B", -20), ("C", 4), ("D", 2))]
        result = basket_attribution.attribute(rows)
        self.assertEqual(result["return_on_covered_pp"], -1.0)
        self.assertEqual(result["concentration"]["effective_positions"], 4.0)
        self.assertEqual(result["exposures"]["net_pct"], 100.0)
        self.assertNotIn("excess_pp", result)
        self.assertEqual(result["warnings"], [])

    def test_short_that_rises_loses_and_period_field_is_selectable(self):
        rows = [{"ticker": "S", "side": "short", "weight_pct": 50, "change_5d_pct": 8, "change_6m_pct": -8},
                {"ticker": "L", "side": "long", "weight_pct": 50, "change_5d_pct": 2, "change_6m_pct": 2}]
        self.assertEqual(basket_attribution.attribute(rows, period="change_5d_pct")["return_on_covered_pp"], -3.0)
        self.assertEqual(basket_attribution.attribute(rows)["return_on_covered_pp"], 5.0)

    def test_stale_series_is_flagged_and_all_missing_returns_give_no_total(self):
        rows = [{"ticker": "X", "weight_pct": 60, "change_6m_pct": 0, "volatility_90d_pct": None},
                {"ticker": "Y", "weight_pct": 40, "change_6m_pct": 5, "volatility_90d_pct": 30}]
        self.assertEqual(basket_attribution.attribute(rows)["possibly_stale"], ["X"])
        missing = basket_attribution.attribute([{"ticker": "Z", "weight_pct": 100, "change_6m_pct": None}], benchmark_return_pct=3)
        self.assertIsNone(missing["return_on_covered_pp"])
        self.assertEqual(missing["coverage_pct"], 0.0)
        self.assertNotIn("excess_pp", missing)

    def test_invalid_input_is_rejected(self):
        base = self.payload["holdings"][0]
        cases = {
            "non-empty list": {"holdings": []},
            "side must be long or short": [dict(base, side="flat")],
            "weight_pct must be positive": [dict(base, weight_pct=-10)],
            "weight_pct must be a finite number": [dict(base, weight_pct=None)],
            "change_6m_pct must be a finite number": [dict(base, change_6m_pct="20")],
            "a long cannot lose 100% or more": [dict(base, change_6m_pct=-120)],
        }
        for message, payload in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(basket_attribution.InputError, message):
                    basket_attribution.attribute(copy.deepcopy(payload))
        with self.assertRaisesRegex(basket_attribution.InputError, "benchmark return must be a finite number"):
            basket_attribution.attribute(self.payload, benchmark_return_pct=float("nan"))

    def test_command_line_reports_errors_without_a_traceback(self):
        run = subprocess.run([sys.executable, str(SCRIPT)], input="[]", capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertTrue(run.stderr.startswith("error: "))


if __name__ == "__main__":
    unittest.main()
