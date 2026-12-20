import copy
import importlib.util
import json
import math
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "merger-arbitrage"
SCRIPT_PATH = SKILL_DIR / "scripts" / "deal_spread.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("deal_spread", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


DS = _load_module()

MIXED_COLLAR = {
    "deal_type": "mixed",
    "target_price": 41.5,
    "cash_per_share": 8.0,
    "exchange_ratio": 0.8,
    "acquirer_price": 50.0,
    "collar": {"type": "fixed_ratio", "floor": 40.0, "cap": 45.0},
    "expected_close_days": 120,
    "later_close_days": 240,
    "target_dividend_per_share": 0.35,
    "acquirer_dividend_per_share": 1.0,
    "borrow_annual_pct": 4.0,
    "downside_price": 33.0,
    "risk_free_rate_pct": 4.0,
    "completion_probability": 0.65,
    "upside_price": 47.0,
    "upside_probability": 0.15,
}


class MergerArbitrageTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        result = DS.analyze(copy.deepcopy(MIXED_COLLAR))

        # Deal value = 8 + (0.8*45/50)*50 = 8 + 36 = 44
        self.assertEqual(result["deal_type"], "mixed")
        self.assertEqual(result["deal_value_per_share"], 44.0)
        self.assertEqual(result["effective_exchange_ratio"], 0.72)
        self.assertEqual(result["hedge_ratio"], 0.72)

        spread = result["spread"]
        self.assertEqual(spread["gross_spread"], 2.5)
        self.assertEqual(spread["gross_spread_pct"], 6.0241)
        self.assertEqual(spread["acquirer_dividend_owed"], 0.72)
        self.assertEqual(spread["borrow_cost"], 0.4734)
        self.assertEqual(spread["net_spread"], 1.6566)
        self.assertEqual(spread["net_spread_pct"], 3.9917)
        self.assertEqual(spread["base_close"]["close_days"], 120.0)
        self.assertEqual(spread["base_close"]["annualised_simple_pct"], 12.1416)
        self.assertEqual(spread["base_close"]["annualised_compounded_pct"], 12.6432)
        self.assertEqual(spread["later_close"]["borrow_cost"], 0.9468)
        self.assertEqual(spread["later_close"]["net_spread"], 1.1832)
        self.assertEqual(spread["later_close"]["net_spread_pct"], 2.851)
        self.assertEqual(spread["later_close"]["annualised_simple_pct"], 4.3358)
        self.assertEqual(spread["later_close"]["annualised_compounded_pct"], 4.3679)

        prob = result["probability"]
        self.assertEqual(prob["implied_completion_probability"], 0.772727)
        self.assertEqual(prob["discounted_deal_value"], 43.4363)
        self.assertEqual(prob["discounted_implied_completion_probability"], 0.814466)
        self.assertEqual(prob["loss_if_break"], 8.5)
        self.assertEqual(prob["loss_if_break_pct"], 20.4819)
        self.assertEqual(prob["break_even_completion_probability"], 0.836896)
        self.assertEqual(prob["expected_return"], 0.2018)
        self.assertEqual(prob["expected_return_pct"], 0.4862)
        self.assertEqual(result["warnings"], [])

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

    def test_hand_computed_cash_deal(self):
        case = {
            "deal_type": "cash",
            "target_price": 40,
            "cash_per_share": 42,
            "expected_close_days": 180,
            "later_close_days": 270,
            "target_dividend_per_share": 0.4,
            "downside_price": 34,
        }
        res = DS.analyze(case)

        # Gross 2, pct 5%; net 2.4, pct 6%.
        self.assertEqual(res["deal_value_per_share"], 42.0)
        self.assertIsNone(res["effective_exchange_ratio"])
        self.assertIsNone(res["hedge_ratio"])
        self.assertEqual(res["spread"]["gross_spread"], 2.0)
        self.assertEqual(res["spread"]["gross_spread_pct"], 5.0)
        self.assertEqual(res["spread"]["acquirer_dividend_owed"], 0.0)
        self.assertEqual(res["spread"]["borrow_cost"], 0.0)
        self.assertEqual(res["spread"]["net_spread"], 2.4)
        self.assertEqual(res["spread"]["net_spread_pct"], 6.0)
        # 6 * 365/180 = 12.1667%; (1.06)^(365/180) - 1 = 12.5420%.
        self.assertEqual(res["spread"]["base_close"]["annualised_simple_pct"], 12.1667)
        self.assertEqual(res["spread"]["base_close"]["annualised_compounded_pct"], 12.542)
        # 6 * 365/270 = 8.1111%; (1.06)^(365/270) - 1 = 8.1956%.
        self.assertEqual(res["spread"]["later_close"]["annualised_simple_pct"], 8.1111)
        self.assertEqual(res["spread"]["later_close"]["annualised_compounded_pct"], 8.1956)

        prob = res["probability"]
        # (40 - 34) / (42 - 34) = 6/8 = 0.75
        self.assertEqual(prob["implied_completion_probability"], 0.75)
        self.assertIsNone(prob["discounted_deal_value"])
        self.assertIsNone(prob["discounted_implied_completion_probability"])
        self.assertEqual(prob["loss_if_break"], 6.0)
        self.assertEqual(prob["loss_if_break_pct"], 15.0)
        # Break-even after net spread: 6 / (2.4 + 6) = 6/8.4 = 0.714286
        self.assertEqual(prob["break_even_completion_probability"], 0.714286)
        self.assertIsNone(prob["expected_return"])
        self.assertIsNone(prob["expected_return_pct"])
        self.assertEqual(res["warnings"], [])

    def test_hand_computed_stock_fixed_value_collar_below_floor(self):
        case = {
            "deal_type": "stock",
            "target_price": 33,
            "exchange_ratio": 1.0,
            "acquirer_price": 30,
            "collar": {
                "type": "fixed_value",
                "floor": 32,
                "cap": 40,
                "fixed_value": 36,
            },
            "expected_close_days": 60,
            "later_close_days": 120,
            "acquirer_dividend_per_share": 0.2,
            "borrow_annual_pct": 1.0,
            "downside_price": 26,
            "risk_free_rate_pct": 3.0,
            "completion_probability": 0.8,
        }
        res = DS.analyze(case)

        # Fixed-value below floor: ratio = 36/32 = 1.125; deal value = 1.125*30 = 33.75.
        self.assertEqual(res["effective_exchange_ratio"], 1.125)
        self.assertEqual(res["hedge_ratio"], 1.125)
        self.assertEqual(res["deal_value_per_share"], 33.75)
        # Gross 0.75 = 2.2727% of 33.
        self.assertEqual(res["spread"]["gross_spread"], 0.75)
        self.assertEqual(res["spread"]["gross_spread_pct"], 2.2727)
        # Acquirer dividend owed = 0.2*1.125 = 0.225.
        self.assertEqual(res["spread"]["acquirer_dividend_owed"], 0.225)
        # Short notional 33.75; borrow base = 33.75*1%*60/365 = 0.055479...
        self.assertEqual(res["spread"]["borrow_cost"], 0.0555)
        # Net base = 0.75 - 0.225 - 0.05547945 = 0.46952055 -> 0.4695; pct 1.4228.
        self.assertEqual(res["spread"]["net_spread"], 0.4695)
        self.assertEqual(res["spread"]["net_spread_pct"], 1.4228)
        self.assertEqual(res["spread"]["base_close"]["annualised_simple_pct"], 8.6553)
        self.assertEqual(res["spread"]["base_close"]["annualised_compounded_pct"], 8.9744)
        # Later borrow = 0.1109589; net later = 0.4140411 -> 0.414; pct 1.2547.
        self.assertEqual(res["spread"]["later_close"]["borrow_cost"], 0.111)
        self.assertEqual(res["spread"]["later_close"]["net_spread"], 0.414)
        self.assertEqual(res["spread"]["later_close"]["net_spread_pct"], 1.2547)
        self.assertEqual(res["spread"]["later_close"]["annualised_simple_pct"], 3.8163)
        self.assertEqual(res["spread"]["later_close"]["annualised_compounded_pct"], 3.8654)

        prob = res["probability"]
        # (33 - 26)/(33.75 - 26) = 7/7.75 = 0.903226
        self.assertEqual(prob["implied_completion_probability"], 0.903226)
        # PV = 33.75 / 1.03^(60/365) = 33.586407 -> 33.5864; p = 7/(33.586407-26) = 0.922703
        self.assertEqual(prob["discounted_deal_value"], 33.5864)
        self.assertEqual(prob["discounted_implied_completion_probability"], 0.922703)
        self.assertEqual(prob["loss_if_break"], 7.0)
        self.assertEqual(prob["loss_if_break_pct"], 21.2121)
        # Break-even = 7 / (0.46952055 + 7) = 0.937142
        self.assertEqual(prob["break_even_completion_probability"], 0.937142)
        # Expected = 0.8*0.46952055 + 0.2*(-7) = -1.0243836 -> -1.0244 per share, -3.1042%
        self.assertEqual(prob["expected_return"], -1.0244)
        self.assertEqual(prob["expected_return_pct"], -3.1042)
        self.assertEqual(res["warnings"], [])

    def test_collar_types_inside_and_both_sides_of_band(self):
        # fixed_ratio: ratio fixed inside, stock value fixed outside.
        for price, expected in [
            (Decimal("30"), Decimal("0.8") * 40 / 30),
            (Decimal("40"), Decimal("0.8")),
            (Decimal("42.5"), Decimal("0.8")),
            (Decimal("45"), Decimal("0.8")),
            (Decimal("50"), Decimal("0.8") * 45 / 50),
        ]:
            got = DS.effective_exchange_ratio(
                "stock",
                Decimal("0.8"),
                price,
                {"type": "fixed_ratio", "floor": Decimal("40"), "cap": Decimal("45")},
            )
            self.assertAlmostEqual(float(got), float(expected), places=12)

        # fixed_value: ratio floats inside, ratio fixed outside.
        for price, expected in [
            (Decimal("30"), Decimal("36") / 32),
            (Decimal("32"), Decimal("36") / 32),
            (Decimal("36"), Decimal("1")),
            (Decimal("40"), Decimal("36") / 40),
            (Decimal("50"), Decimal("36") / 40),
        ]:
            got = DS.effective_exchange_ratio(
                "stock",
                Decimal("1"),
                price,
                {
                    "type": "fixed_value",
                    "floor": Decimal("32"),
                    "cap": Decimal("40"),
                    "fixed_value": Decimal("36"),
                },
            )
            self.assertAlmostEqual(float(got), float(expected), places=12)

    def test_warnings_for_target_above_deal_downside_above_price_days_under_ten(self):
        # Target above deal and implied probability above 1.
        above = DS.analyze(
            {
                "deal_type": "cash",
                "target_price": 55,
                "cash_per_share": 50,
                "expected_close_days": 30,
                "later_close_days": 60,
                "downside_price": 45,
            }
        )
        self.assertEqual(above["probability"]["implied_completion_probability"], 2.0)
        self.assertTrue(any("above deal value" in w for w in above["warnings"]))
        self.assertTrue(any("implies" in w or "implied completion probability" in w for w in above["warnings"]))
        self.assertTrue(any("net spread is zero or negative" in w for w in above["warnings"]))

        # Downside above current price, implied above 1 as well.
        down = DS.analyze(
            {
                "deal_type": "cash",
                "target_price": 40,
                "cash_per_share": 45,
                "expected_close_days": 30,
                "later_close_days": 60,
                "downside_price": 48,
            }
        )
        self.assertTrue(any("Downside price" in w and "above the current target price" in w for w in down["warnings"]))
        self.assertEqual(down["probability"]["loss_if_break_pct"], -20.0)
        self.assertEqual(down["probability"]["implied_completion_probability"], 2.666667)

        # Both horizons under 10 days.
        short = DS.analyze(
            {
                "deal_type": "cash",
                "target_price": 40,
                "cash_per_share": 41,
                "expected_close_days": 5,
                "later_close_days": 8,
                "downside_price": 35,
            }
        )
        self.assertTrue(any("Base closing horizon" in w and "under 10 days" in w for w in short["warnings"]))
        self.assertTrue(any("Later closing horizon" in w and "under 10 days" in w for w in short["warnings"]))

    def test_zero_and_negative_denominator_edge_cases(self):
        # Deal value equals downside: implied and break-even denominators are zero.
        zero = DS.analyze(
            {
                "deal_type": "cash",
                "target_price": 38,
                "cash_per_share": 40,
                "expected_close_days": 30,
                "later_close_days": 60,
                "downside_price": 40,
                "risk_free_rate_pct": 0,
            }
        )
        self.assertIsNone(zero["probability"]["implied_completion_probability"])
        self.assertIsNone(zero["probability"]["discounted_implied_completion_probability"])
        self.assertIsNone(zero["probability"]["break_even_completion_probability"])
        self.assertTrue(any("Deal value equals downside price" in w for w in zero["warnings"]))
        self.assertTrue(any("Discounted deal value equals downside price" in w for w in zero["warnings"]))
        self.assertTrue(any("Net completion value equals downside price" in w for w in zero["warnings"]))

        # A net return below -100% makes the compounded annualisation undefined.
        deep = DS.analyze(
            {
                "deal_type": "stock",
                "target_price": 100,
                "exchange_ratio": 1,
                "acquirer_price": 100,
                "expected_close_days": 365,
                "later_close_days": 365,
                "borrow_annual_pct": 500,
                "downside_price": 50,
            }
        )
        self.assertIsNone(deep["spread"]["base_close"]["annualised_compounded_pct"])
        self.assertIsNone(deep["spread"]["later_close"]["annualised_compounded_pct"])
        self.assertEqual(deep["spread"]["base_close"]["annualised_simple_pct"], -500.0)
        self.assertTrue(any("Compounded base return is undefined" in w for w in deep["warnings"]))
        self.assertTrue(any("Compounded later return is undefined" in w for w in deep["warnings"]))

        # Equal base and later days are allowed (a single close date).
        equal = DS.analyze(
            {
                "deal_type": "cash",
                "target_price": 40,
                "cash_per_share": 41,
                "expected_close_days": 90,
                "later_close_days": 90,
                "downside_price": 36,
            }
        )
        self.assertEqual(equal["spread"]["base_close"]["net_spread"], equal["spread"]["later_close"]["net_spread"])
        self.assertEqual(equal["warnings"], [])

    def test_upside_warning_and_three_outcome_expected_return(self):
        case = {
            "deal_type": "cash",
            "target_price": 40,
            "cash_per_share": 45,
            "expected_close_days": 60,
            "later_close_days": 120,
            "target_dividend_per_share": 0.5,
            "downside_price": 34,
            "completion_probability": 0.7,
            "upside_price": 44,
            "upside_probability": 0.1,
        }
        res = DS.analyze(case)
        # Net base = 5 + 0.5 = 5.5; expected = 0.7*5.5 + 0.1*(44-40) + 0.2*(34-40) = 3.85+0.4-1.2 = 3.05
        self.assertEqual(res["probability"]["expected_return"], 3.05)
        self.assertEqual(res["probability"]["expected_return_pct"], 7.625)
        self.assertTrue(any("upside_price is not above deal value" in w for w in res["warnings"]))

    def test_validation_errors(self):
        base = copy.deepcopy(MIXED_COLLAR)
        with self.assertRaisesRegex(ValueError, "JSON object"):
            DS.analyze([base])
        with self.assertRaisesRegex(ValueError, "Unknown field"):
            DS.analyze({**base, "extra": 1})
        missing = copy.deepcopy(base)
        del missing["target_price"]
        with self.assertRaisesRegex(ValueError, "Missing required field"):
            DS.analyze(missing)

        bad_values = [
            ("bad_type_number", lambda d: d.update({"deal_type": 1}), "deal_type must be one of"),
            ("bad_type_string", lambda d: d.update({"deal_type": "bond"}), "deal_type must be one of"),
            ("zero_target", lambda d: d.update({"target_price": 0}), "target_price must be positive"),
            ("neg_target", lambda d: d.update({"target_price": -1}), "target_price must be positive"),
            ("zero_expected_days", lambda d: d.update({"expected_close_days": 0}), "expected_close_days must be positive"),
            ("neg_later_days", lambda d: d.update({"later_close_days": -2}), "later_close_days must be positive"),
            ("later_before_expected", lambda d: d.update({"later_close_days": 60}), "later_close_days must be greater"),
            ("zero_downside", lambda d: d.update({"downside_price": 0}), "downside_price must be positive"),
            ("bool_target", lambda d: d.update({"target_price": True}), "finite number"),
            ("nan_target", lambda d: d.update({"target_price": math.nan}), "finite"),
            ("inf_target", lambda d: d.update({"target_price": math.inf}), "finite"),
            ("huge_target", lambda d: d.update({"target_price": 1e16}), "magnitude"),
            ("neg_target_div", lambda d: d.update({"target_dividend_per_share": -0.1}), "nonnegative"),
            ("neg_acquirer_div", lambda d: d.update({"acquirer_dividend_per_share": -0.1}), "nonnegative"),
            ("neg_borrow", lambda d: d.update({"borrow_annual_pct": -1}), "nonnegative"),
            ("risk_free_minus_hundred", lambda d: d.update({"risk_free_rate_pct": -100}), "greater than -100"),
            ("prob_negative", lambda d: d.update({"completion_probability": -0.1}), "between 0 and 1"),
            ("prob_above_one", lambda d: d.update({"completion_probability": 1.1}), "between 0 and 1"),
            ("upside_prob_missing", lambda d: d.update({"upside_probability": None}), "upside_probability is required"),
            ("upside_price_missing", lambda d: d.update({"upside_price": None}), "upside_price is required"),
            ("upside_no_completion", lambda d: d.update({"completion_probability": None}), "completion_probability is required"),
            ("upside_sum_gt_one", lambda d: d.update({"completion_probability": 0.9, "upside_probability": 0.2}), "must not exceed 1"),
            ("upside_price_zero", lambda d: d.update({"upside_price": 0}), "upside_price must be positive"),
        ]
        for label, mutate, pattern in bad_values:
            with self.subTest(case=label):
                data = copy.deepcopy(base)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    DS.analyze(data)

        # Cash-specific and stock/mixed-specific validation.
        cash_base = {
            "deal_type": "cash",
            "target_price": 40,
            "cash_per_share": 42,
            "expected_close_days": 30,
            "later_close_days": 60,
            "downside_price": 35,
        }
        cash_mutations = [
            ("cash_missing_cash", lambda d: d.pop("cash_per_share"), "cash_per_share must be positive"),
            ("cash_zero_cash", lambda d: d.update({"cash_per_share": 0}), "cash_per_share must be positive"),
            ("cash_with_ratio", lambda d: d.update({"exchange_ratio": 0.5}), "exchange_ratio is not used"),
            ("cash_with_acquirer", lambda d: d.update({"acquirer_price": 50}), "acquirer_price is not used"),
            ("cash_with_collar", lambda d: d.update({"collar": {"type": "fixed_ratio", "floor": 40, "cap": 50}}), "collar is only valid"),
        ]
        for label, mutate, pattern in cash_mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(cash_base)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    DS.analyze(data)

        stock_base = {
            "deal_type": "stock",
            "target_price": 40,
            "exchange_ratio": 0.5,
            "acquirer_price": 50,
            "expected_close_days": 30,
            "later_close_days": 60,
            "downside_price": 35,
        }
        stock_mutations = [
            ("stock_missing_ratio", lambda d: d.pop("exchange_ratio"), "exchange_ratio must be positive"),
            ("stock_zero_ratio", lambda d: d.update({"exchange_ratio": 0}), "exchange_ratio must be positive"),
            ("stock_missing_acquirer", lambda d: d.pop("acquirer_price"), "acquirer_price must be positive"),
            ("stock_zero_acquirer", lambda d: d.update({"acquirer_price": -1}), "acquirer_price must be positive"),
            ("stock_with_cash", lambda d: d.update({"cash_per_share": 2}), "cash_per_share must be absent or 0"),
        ]
        for label, mutate, pattern in stock_mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(stock_base)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    DS.analyze(data)

        mixed_base = copy.deepcopy(MIXED_COLLAR)
        mixed_mutations = [
            ("mixed_missing_cash", lambda d: d.pop("cash_per_share"), "cash_per_share must be positive"),
            ("mixed_zero_cash", lambda d: d.update({"cash_per_share": 0}), "cash_per_share must be positive"),
        ]
        for label, mutate, pattern in mixed_mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(mixed_base)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    DS.analyze(data)

        # Collar validation.
        collar_mutations = [
            ("collar_not_object", lambda d: d.update({"collar": "fixed_ratio"}), "collar must be a JSON object"),
            ("collar_unknown_field", lambda d: d["collar"].update({"bogus": 1}), "Unknown collar field"),
            ("collar_missing_type", lambda d: d["collar"].pop("type"), "Missing required collar field: type"),
            ("collar_missing_floor", lambda d: d["collar"].pop("floor"), "Missing required collar field: floor"),
            ("collar_missing_cap", lambda d: d["collar"].pop("cap"), "Missing required collar field: cap"),
            ("collar_bad_type", lambda d: d["collar"].update({"type": "symmetric"}), "collar.type must be one of"),
            ("collar_zero_floor", lambda d: d["collar"].update({"floor": 0}), "collar.floor must be positive"),
            ("collar_cap_le_floor", lambda d: d["collar"].update({"cap": 40}), "collar.cap must be greater"),
            ("collar_neg_cap", lambda d: d["collar"].update({"cap": -1}), "collar.cap must be positive"),
            ("collar_fixed_value_missing_floor", lambda d: d["collar"].pop("floor"), "Missing required collar field"),
            ("collar_fixed_value_missing_value", lambda d: d["collar"].update({"type": "fixed_value"}), "collar.fixed_value is required"),
            ("collar_fixed_value_zero", lambda d: d["collar"].update({"type": "fixed_value", "fixed_value": 0}), "collar.fixed_value must be positive"),
            ("collar_fixed_ratio_with_value", lambda d: d["collar"].update({"fixed_value": 30}), "only valid for a fixed_value collar"),
        ]
        for label, mutate, pattern in collar_mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(mixed_base)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    DS.analyze(data)

    def test_cli_file_argument_and_error_handling(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(MIXED_COLLAR, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["deal_value_per_share"], 44.0)
        finally:
            tmp_path.unlink(missing_ok=True)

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
