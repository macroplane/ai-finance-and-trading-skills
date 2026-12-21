import copy
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "position-sizing"
SCRIPT = SKILL_DIR / "scripts" / "position_size.py"
FIXTURE = SKILL_DIR / "references" / "input.json"
EXAMPLE = SKILL_DIR / "references" / "example.md"

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("position_size", SCRIPT)
position_size = importlib.util.module_from_spec(spec)
spec.loader.exec_module(position_size)


class PositionSizingTest(unittest.TestCase):
    def calculate(self, **overrides):
        payload = {
            "account_equity": 50000,
            "risk_pct": 2,
            "direction": "long",
            "entry": 25,
            "stop": 22.5,
        }
        payload.update(overrides)
        return position_size.size_position(payload)

    def run_cli(self, payload=None, text=None, args=()):
        data = text if text is not None else json.dumps(payload)
        return subprocess.run([sys.executable, str(SCRIPT), *args], text=True,
                              capture_output=True, input=data, cwd=SKILL_DIR)

    def assert_invalid(self, payload, message):
        with self.assertRaises(ValueError) as caught:
            position_size.size_position(payload)
        self.assertIn(message, str(caught.exception))

    # Hand-computed independently of the script.
    def test_long_board_lot_without_target_or_costs(self):
        result = self.calculate()
        self.assertEqual(result["risk_budget"], 1000)
        self.assertEqual(result["risk_per_share"], 2.5)
        self.assertEqual(result["risk_per_share_with_costs"], 2.5)
        self.assertEqual(result["shares"], 400)
        self.assertEqual(result["risk_based_shares"], 400)
        self.assertEqual(result["notional_local"], 10000)
        self.assertEqual(result["notional_account"], 10000)
        self.assertEqual(result["position_pct_of_equity"], 20)
        self.assertEqual(result["planned_loss_at_stop"], 1000)
        self.assertEqual(result["actual_amount_at_risk"], 1000)
        self.assertEqual(result["actual_risk_pct_of_equity"], 2)
        self.assertIsNone(result["target"])
        self.assertIsNone(result["reward_to_risk"])
        self.assertIsNone(result["breakeven_win_rate"])
        self.assertIsNone(result["breakeven_win_rate_pct"])
        self.assertIsNone(result["kelly"])
        self.assertEqual(result["portfolio"], {
            "existing_risk": 0,
            "new_position_risk": 1000,
            "portfolio_heat": 1000,
            "portfolio_heat_pct_of_equity": 2,
            "max_heat_pct": None,
            "heat_limit": None,
            "heat_limit_breached": False,
            "heat_exceeded_by": 0,
        })
        self.assertEqual(result["warnings"], [])
        self.assertFalse(result["notional_cap_applied"])

    def test_short_with_costs_fx_heat_and_negative_kelly(self):
        result = self.calculate(
            account_equity=100000, risk_pct=1, direction="short",
            entry=80, stop=88, target=64, fx_rate=0.9,
            fee_per_share=0.05, slippage_per_share=0.10,
            existing_positions=[{"symbol": "Alpha", "risk_amount": 300}],
            max_heat_pct=1.5, win_probability=0.3, payoff_ratio=2,
        )
        self.assertEqual(result["risk_budget"], 1000)
        self.assertEqual(result["risk_per_share"], 8)
        self.assertEqual(result["risk_per_share_with_costs"], 8.15)
        self.assertEqual(result["shares"], 136)
        self.assertEqual(result["notional_local"], 10880)
        self.assertEqual(result["notional_account"], 9792)
        self.assertEqual(result["position_pct_of_equity"], 9.79)
        self.assertEqual(result["planned_loss_at_stop"], 979.2)
        self.assertEqual(result["actual_amount_at_risk"], 997.56)
        self.assertEqual(result["actual_risk_pct_of_equity"], 1)
        self.assertEqual(result["reward_to_risk"], 2)
        self.assertEqual(result["breakeven_win_rate"], 0.333333)
        self.assertEqual(result["breakeven_win_rate_pct"], 33.33)
        self.assertEqual(result["portfolio"]["existing_risk"], 300)
        self.assertEqual(result["portfolio"]["portfolio_heat"], 1297.56)
        self.assertEqual(result["portfolio"]["portfolio_heat_pct_of_equity"], 1.3)
        self.assertEqual(result["portfolio"]["heat_limit"], 1500)
        self.assertFalse(result["portfolio"]["heat_limit_breached"])
        self.assertEqual(result["portfolio"]["heat_exceeded_by"], 0)
        self.assertEqual(result["kelly"]["full_kelly_fraction"], -0.05)
        self.assertEqual(result["kelly"]["full_kelly_pct"], -5)
        self.assertEqual(result["kelly"]["half_kelly_fraction"], -0.025)
        self.assertEqual(result["kelly"]["half_kelly_pct"], -2.5)
        self.assertIn("zero or negative", result["kelly"]["warning"])
        self.assertEqual(result["warnings"], [result["kelly"]["warning"]])

    def test_small_unit_currency_rate_is_echoed_in_full(self):
        # A won-quoted share sized from a dollar account: 1 KRW = 0.00074433 USD.
        result = self.calculate(
            account_equity=100000, risk_pct=1, direction="long",
            entry=1270000, stop=947388, fx_rate=0.00074433,
        )
        self.assertEqual(result["fx_rate"], 0.00074433)
        # 1000 / (322612 * 0.00074433) = 4.16 -> 4 shares; 4 * 322612 * 0.00074433 = 960.52
        self.assertEqual(result["shares"], 4)
        self.assertEqual(result["actual_amount_at_risk"], 960.52)
        self.assertEqual(self.calculate(fx_rate=0.9)["fx_rate"], 0.9)
        self.assertEqual(self.calculate()["fx_rate"], 1)

    def test_notional_cap_reduces_shares_and_fractional_lot(self):
        result = self.calculate(account_equity=10000, risk_pct=10, entry=100, stop=90,
                                max_position_pct=5)
        self.assertEqual(result["risk_based_shares"], 100)
        self.assertEqual(result["shares"], 5)
        self.assertTrue(result["notional_cap_applied"])
        self.assertEqual(result["notional_local"], 500)
        self.assertEqual(result["position_pct_of_equity"], 5)
        self.assertEqual(result["actual_amount_at_risk"], 50)
        self.assertIn("reduced shares from 100 to 5", result["warnings"][0])

        fractional = self.calculate(account_equity=10000, risk_pct=0.95, entry=50,
                                    stop=40, lot_size=0.5)
        self.assertEqual(fractional["risk_budget"], 95)
        self.assertEqual(fractional["shares"], 9.5)
        self.assertEqual(fractional["notional_local"], 475)
        self.assertEqual(fractional["actual_amount_at_risk"], 95)

    def test_rounds_down_to_zero_when_budget_below_one_lot(self):
        result = self.calculate(account_equity=1000, risk_pct=0.1, entry=100, stop=90)
        self.assertEqual(result["risk_budget"], 1)
        self.assertEqual(result["shares"], 0)
        self.assertEqual(result["notional_account"], 0)
        self.assertEqual(result["actual_amount_at_risk"], 0)
        self.assertEqual(result["actual_risk_pct_of_equity"], 0)
        self.assertIn("rounded down to zero", result["warnings"][0])

    def test_round_trip_cost_warning_and_zero_existing_position(self):
        result = self.calculate(fee_per_share=1.5, slippage_per_share=1.0,
                                existing_positions=[{"symbol": "Zero Risk", "risk_amount": 0}])
        self.assertIn("at least the distance to the stop", result["warnings"][0])
        self.assertEqual(result["portfolio"]["existing_risk"], 0)
        self.assertEqual(result["portfolio"]["existing_risk"], 0)

    def test_heat_limit_exact_boundary_is_not_breached(self):
        result = self.calculate(account_equity=10000, risk_pct=1, entry=100, stop=90,
                                existing_positions=[{"symbol": "A", "risk_amount": 400}],
                                max_heat_pct=5)
        self.assertEqual(result["actual_amount_at_risk"], 100)
        self.assertEqual(result["portfolio"]["heat_limit"], 500)
        self.assertEqual(result["portfolio"]["portfolio_heat"], 500)
        self.assertFalse(result["portfolio"]["heat_limit_breached"])
        self.assertEqual(result["portfolio"]["heat_exceeded_by"], 0)

        breached = self.calculate(
            account_equity=10000, risk_pct=1, entry=100, stop=90,
            existing_positions=[{"symbol": "A", "risk_amount": 401}],
            max_heat_pct=5)
        self.assertTrue(breached["portfolio"]["heat_limit_breached"])
        self.assertEqual(breached["portfolio"]["heat_exceeded_by"], 1)
        self.assertIn("exceeds the 5% limit (500.00) by 1.00", breached["warnings"][0])

    def test_kelly_at_or_below_budget_has_no_warning(self):
        result = self.calculate(win_probability=0.5, payoff_ratio=2, risk_pct=25)
        self.assertEqual(result["kelly"]["full_kelly_fraction"], 0.25)
        self.assertEqual(result["kelly"]["full_kelly_pct"], 25)
        self.assertIsNone(result["kelly"]["warning"])
        self.assertEqual(result["warnings"], [])

        above = self.calculate(win_probability=0.5, payoff_ratio=2, risk_pct=10)
        self.assertEqual(above["kelly"]["full_kelly_fraction"], 0.25)
        self.assertIn("exceeds the stated risk budget of 10%", above["kelly"]["warning"])
        self.assertIn("half-Kelly is 12.50%", above["kelly"]["warning"])

    def test_kelly_helper_matches_published_formula(self):
        self.assertEqual(position_size.kelly_fraction(0.4, 3), Decimal("0.2"))
        self.assertEqual(position_size.kelly_fraction(0.5, 1), Decimal("0"))
        self.assertEqual(position_size.kelly_fraction(0.3, 2), Decimal("-0.05"))
        with self.assertRaises(ValueError):
            position_size.kelly_fraction(1, 2)
        with self.assertRaises(ValueError):
            position_size.kelly_fraction(0.4, 0)

    def test_tick_grid_and_case_insensitive_direction(self):
        result = self.calculate(direction=" LONG ", tick_size=0.5, entry=25, stop=22.5)
        self.assertEqual(result["direction"], "long")
        self.assert_invalid({
            "account_equity": 50000, "risk_pct": 2, "direction": "long",
            "entry": 25.1, "stop": 22.5, "tick_size": 0.5},
            "not a multiple of tick_size")

    # Validation paths.
    def test_invalid_container_fields_and_numbers(self):
        base = {"account_equity": 50000, "risk_pct": 2, "direction": "long",
                "entry": 25, "stop": 22.5}
        self.assert_invalid([], "JSON object")
        self.assert_invalid({**base, "extra": 1}, "Unknown fields: extra")
        missing = dict(base)
        missing.pop("stop")
        self.assert_invalid(missing, "Missing fields: stop")
        for field, value in [
            ("account_equity", True), ("account_equity", "50000"), ("account_equity", 0),
            ("account_equity", -1), ("account_equity", float("nan")),
            ("account_equity", float("inf")), ("account_equity", 1e16),
            ("risk_pct", 0), ("risk_pct", 100.1), ("risk_pct", False),
            ("risk_pct", float("nan")),
            ("direction", "sideways"), ("direction", 1),
            ("entry", 0), ("entry", -5), ("entry", float("inf")),
            ("stop", 0), ("stop", -1), ("stop", float("nan")),
            ("lot_size", 0), ("lot_size", -1), ("lot_size", True),
            ("tick_size", 0), ("tick_size", -0.01),
            ("fee_per_share", -0.01), ("fee_per_share", float("nan")),
            ("slippage_per_share", -0.01), ("slippage_per_share", True),
            ("fx_rate", 0), ("fx_rate", -1), ("fx_rate", float("nan")),
            ("max_position_pct", 0), ("max_position_pct", 101),
            ("max_heat_pct", 0), ("max_heat_pct", 101),
        ]:
            with self.subTest(field=field, value=value):
                self.assert_invalid({**base, field: value}, field)

        for field in ("account_equity", "risk_pct", "entry", "stop", "lot_size",
                      "tick_size", "fee_per_share", "slippage_per_share", "fx_rate",
                      "max_position_pct", "max_heat_pct", "win_probability", "payoff_ratio"):
            self.assert_invalid({**base, field: "x"}, field)

    def test_invalid_stop_and_target_sides(self):
        base = {"account_equity": 50000, "risk_pct": 2, "direction": "long",
                "entry": 25, "stop": 22.5}
        self.assert_invalid({**base, "stop": 25}, "stop must be below entry")
        self.assert_invalid({**base, "stop": 26}, "stop must be below entry")
        self.assert_invalid({**base, "direction": "short"}, "stop must be above entry")
        self.assert_invalid({**base, "direction": "short", "stop": 25},
                            "stop must be above entry")
        self.assert_invalid({**base, "target": 25}, "target must be above entry")
        self.assert_invalid({**base, "target": 24}, "target must be above entry")
        self.assert_invalid({**base, "target": 0}, "target must be positive")
        short = {**base, "direction": "short", "stop": 28}
        self.assert_invalid({**short, "target": 25}, "target must be below entry")
        self.assert_invalid({**short, "target": 26}, "target must be below entry")

    def test_invalid_existing_positions(self):
        base = {"account_equity": 50000, "risk_pct": 2, "direction": "long",
                "entry": 25, "stop": 22.5}
        self.assert_invalid({**base, "existing_positions": {}}, "must be a list")
        self.assert_invalid({**base, "existing_positions": [1]}, "must have exactly")
        self.assert_invalid({**base, "existing_positions": [{"symbol": "A"}]},
                            "must have exactly")
        self.assert_invalid({**base, "existing_positions": [
            {"symbol": "A", "risk_amount": 10, "extra": 1}]}, "must have exactly")
        self.assert_invalid({**base, "existing_positions": [
            {"symbol": "", "risk_amount": 10}]}, "non-empty string")
        self.assert_invalid({**base, "existing_positions": [
            {"symbol": 5, "risk_amount": 10}]}, "non-empty string")
        self.assert_invalid({**base, "existing_positions": [
            {"symbol": "A", "risk_amount": -1}]}, "risk_amount")

    def test_invalid_kelly_inputs(self):
        base = {"account_equity": 50000, "risk_pct": 2, "direction": "long",
                "entry": 25, "stop": 22.5}
        self.assert_invalid({**base, "win_probability": 0.4},
                            "Provide both win_probability and payoff_ratio")
        self.assert_invalid({**base, "payoff_ratio": 3},
                            "Provide both win_probability and payoff_ratio")
        for p in (0, 1, 1.2, -0.1, True):
            self.assert_invalid({**base, "win_probability": p, "payoff_ratio": 2},
                                "win_probability")
        for b in (0, -1, True, float("nan")):
            self.assert_invalid({**base, "win_probability": 0.4, "payoff_ratio": b},
                                "payoff_ratio")

    # CLI behavior, file input and the worked example.
    def test_cli_file_input_matches_worked_example_byte_for_byte(self):
        outcome = self.run_cli(args=(str(FIXTURE),))
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        blocks = re.findall(r"```json\n(.*?)\n```", EXAMPLE.read_text(encoding="utf-8"), re.S)
        self.assertEqual(len(blocks), 2)
        self.assertEqual(outcome.stdout, blocks[1] + "\n")
        data = json.loads(outcome.stdout)
        self.assertEqual(data["risk_budget"], 1500)
        self.assertEqual(data["risk_per_share_with_costs"], 4.05)
        self.assertEqual(data["shares"], 291)
        self.assertEqual(data["notional_local"], 11640)
        self.assertEqual(data["notional_account"], 14782.8)
        self.assertEqual(data["position_pct_of_equity"], 7.39)
        self.assertEqual(data["planned_loss_at_stop"], 1478.28)
        self.assertEqual(data["actual_amount_at_risk"], 1496.76)
        self.assertEqual(data["actual_risk_pct_of_equity"], 0.75)
        self.assertEqual(data["reward_to_risk"], 3)
        self.assertEqual(data["breakeven_win_rate"], 0.25)
        self.assertEqual(data["breakeven_win_rate_pct"], 25)
        self.assertEqual(data["portfolio"]["existing_risk"], 1460)
        self.assertEqual(data["portfolio"]["portfolio_heat"], 2956.76)
        self.assertEqual(data["portfolio"]["portfolio_heat_pct_of_equity"], 1.48)
        self.assertEqual(data["portfolio"]["heat_limit"], 2500)
        self.assertTrue(data["portfolio"]["heat_limit_breached"])
        self.assertEqual(data["portfolio"]["heat_exceeded_by"], 456.76)
        self.assertEqual(data["kelly"]["full_kelly_fraction"], 0.2)
        self.assertEqual(data["kelly"]["half_kelly_fraction"], 0.1)
        self.assertIn("exceeds the stated risk budget", data["kelly"]["warning"])
        self.assertEqual(len(data["warnings"]), 2)
        self.assertIn("Portfolio heat 2956.76", data["warnings"][0])

    def test_cli_stdin_and_invalid_inputs(self):
        payload = {"account_equity": 50000, "risk_pct": 2, "direction": "long",
                   "entry": 25, "stop": 22.5}
        outcome = self.run_cli(payload)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertEqual(json.loads(outcome.stdout)["shares"], 400)

        invalid = self.run_cli(payload={**payload, "account_equity": 0})
        self.assertNotEqual(invalid.returncode, 0)
        self.assertEqual(invalid.stdout, "")
        self.assertIn("Invalid input:", invalid.stderr)
        self.assertEqual(len(invalid.stderr.strip().splitlines()), 1)

        bad_json = self.run_cli(text="{not json")
        self.assertNotEqual(bad_json.returncode, 0)
        self.assertEqual(bad_json.stdout, "")
        self.assertIn("Invalid input:", bad_json.stderr)

        nan_json = self.run_cli(text=json.dumps(payload).replace("50000", "NaN"))
        self.assertNotEqual(nan_json.returncode, 0)
        self.assertIn("finite number", nan_json.stderr)

        missing_file = self.run_cli(args=("does-not-exist.json",))
        self.assertNotEqual(missing_file.returncode, 0)
        self.assertIn("Invalid input:", missing_file.stderr)

        too_many = self.run_cli(payload, args=("a.json", "b.json"))
        self.assertNotEqual(too_many.returncode, 0)
        self.assertIn("Usage:", too_many.stderr)


if __name__ == "__main__":
    unittest.main()
