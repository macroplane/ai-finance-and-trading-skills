import importlib.util
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "options-payoff-and-greeks"
SCRIPT = SKILL_DIR / "scripts" / "option_legs.py"
EXAMPLE_JSON = SKILL_DIR / "references" / "call_spread.json"
EXAMPLE_MD = SKILL_DIR / "references" / "example.md"

SPEC = importlib.util.spec_from_file_location("option_legs", SCRIPT)
OPTIONS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(OPTIONS)


def base(**overrides):
    data = {
        "legs": [
            {"type": "call", "side": "long", "strike": 100, "quantity": 1, "premium": 5.0},
        ]
    }
    data.update(overrides)
    return data


class OptionsPayoffAndGreeksTest(unittest.TestCase):
    def test_worked_example_numbers_exactly(self):
        inputs = json.loads(EXAMPLE_JSON.read_text())
        result = OPTIONS.evaluate(inputs)
        self.assertEqual(result["net_premium"], 300.0)
        self.assertEqual(result["net_premium_type"], "debit")
        self.assertEqual(result["break_even_points"], [103.0])
        self.assertEqual(result["max_profit"], 200.0)
        self.assertFalse(result["max_profit_unbounded"])
        self.assertEqual(result["max_loss"], -300.0)
        self.assertFalse(result["max_loss_unbounded"])
        self.assertIn("zero", result["max_loss_note"])
        self.assertEqual(result["payoff_grid"], [
            {"underlying": 95.0, "pnl": -300.0},
            {"underlying": 100.0, "pnl": -300.0},
            {"underlying": 102.0, "pnl": -100.0},
            {"underlying": 103.0, "pnl": 0.0},
            {"underlying": 105.0, "pnl": 200.0},
            {"underlying": 110.0, "pnl": 200.0},
        ])
        pricing = result["pricing"]
        self.assertEqual(pricing["position"], {
            "theoretical_value": 239.6,
            "mark_to_market_pnl": -60.4,
            "delta": 12.8406,
            "gamma": -0.0924,
            "vega": -0.7208,
            "theta": 0.0012,
            "rho": 2.6754,
        })
        long_leg, short_leg = pricing["per_leg"]
        self.assertEqual(long_leg["theoretical_price"], 7.6241)
        self.assertEqual(long_leg["delta"], 60.7836)
        self.assertEqual(long_leg["gamma"], 2.5116)
        self.assertEqual(long_leg["vega"], 19.5982)
        self.assertEqual(long_leg["theta"], -3.8175)
        self.assertEqual(long_leg["rho"], 13.5938)
        self.assertEqual(short_leg["theoretical_price"], 5.2281)
        self.assertEqual(short_leg["delta"], -47.943)
        self.assertEqual(short_leg["gamma"], -2.604)
        self.assertEqual(short_leg["vega"], -20.319)
        self.assertEqual(short_leg["theta"], 3.8187)
        self.assertEqual(short_leg["rho"], -10.9184)

    def test_example_markdown_reproduced_by_command(self):
        text = EXAMPLE_MD.read_text()
        marker = "Exact output:\n\n```json\n"
        start = text.index(marker) + len(marker)
        end = text.index("\n```", start)
        expected = text[start:end]
        outcome = subprocess.run(
            [sys.executable, "scripts/option_legs.py", "references/call_spread.json"],
            cwd=SKILL_DIR, text=True, capture_output=True)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertEqual(outcome.stderr, "")
        self.assertEqual(outcome.stdout.rstrip("\n"), expected)

    def test_cli_reads_stdin(self):
        data = json.loads(EXAMPLE_JSON.read_text())
        outcome = subprocess.run(
            [sys.executable, str(SCRIPT)], text=True, capture_output=True,
            input=json.dumps(data))
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertEqual(json.loads(outcome.stdout)["break_even_points"], [103.0])

    def test_hull_textbook_prices_and_put_call_parity(self):
        call = OPTIONS.bsm_price("call", 42, 40, 0.5, 0.10, 0.0, 0.20)
        put = OPTIONS.bsm_price("put", 42, 40, 0.5, 0.10, 0.0, 0.20)
        self.assertAlmostEqual(call, 4.76, places=2)
        self.assertAlmostEqual(put, 0.81, places=2)
        self.assertAlmostEqual(call - put, 42 - 40 * math.exp(-0.10 * 0.5), places=10)
        for spot, strike, years, rate, dividend, vol in [
            (100, 95, 1.25, 0.03, 0.015, 0.28),
            (7.5, 8.0, 0.08, 0.045, 0.0, 0.65),
            (210, 200, 2.0, -0.005, 0.02, 0.18),
        ]:
            c = OPTIONS.bsm_price("call", spot, strike, years, rate, dividend, vol)
            p = OPTIONS.bsm_price("put", spot, strike, years, rate, dividend, vol)
            self.assertAlmostEqual(
                c - p,
                spot * math.exp(-dividend * years) - strike * math.exp(-rate * years),
                places=9)
            with_q = OPTIONS.bsm_greeks("call", spot, strike, years, rate, dividend, vol)
            with_q_put = OPTIONS.bsm_greeks("put", spot, strike, years, rate, dividend, vol)
            self.assertAlmostEqual(with_q["gamma"], with_q_put["gamma"], places=12)
            self.assertAlmostEqual(with_q["vega"], with_q_put["vega"], places=12)
            self.assertAlmostEqual(
                with_q["delta"] - with_q_put["delta"],
                math.exp(-dividend * years), places=12)

    def test_hull_greeks_against_formula_values(self):
        call = OPTIONS.bsm_greeks("call", 42, 40, 0.5, 0.10, 0.0, 0.20)
        put = OPTIONS.bsm_greeks("put", 42, 40, 0.5, 0.10, 0.0, 0.20)
        self.assertAlmostEqual(call["delta"], 0.779131, places=6)
        self.assertAlmostEqual(call["gamma"], 0.049963, places=6)
        self.assertAlmostEqual(call["vega"], 8.813415, places=6)
        self.assertAlmostEqual(call["theta"], -4.559092, places=6)
        self.assertAlmostEqual(call["rho"], 13.982046, places=6)
        self.assertAlmostEqual(put["delta"], -0.220869, places=6)
        self.assertAlmostEqual(put["theta"], -0.754174, places=6)
        self.assertAlmostEqual(put["rho"], -5.042543, places=6)
        self.assertEqual(OPTIONS.normal_cdf(0.0), 0.5)
        self.assertAlmostEqual(OPTIONS.normal_cdf(1.96), 0.975002, places=6)

    def test_long_call_hand_computed(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "call", "side": "long", "strike": 50,
                      "quantity": 2, "premium": 3}],
            "underlying_prices": [40, 50, 53, 60],
        })
        self.assertEqual(result["net_premium"], 600.0)
        self.assertEqual(result["net_premium_type"], "debit")
        self.assertEqual(result["break_even_points"], [53.0])
        self.assertIsNone(result["max_profit"])
        self.assertTrue(result["max_profit_unbounded"])
        self.assertIsNotNone(result["max_profit_note"])
        self.assertEqual(result["max_loss"], -600.0)
        self.assertFalse(result["max_loss_unbounded"])
        self.assertEqual([row["pnl"] for row in result["payoff_grid"]],
                         [-600.0, -600.0, 0.0, 1400.0])
        self.assertIsNone(result["pricing"])

    def test_short_put_hand_computed(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "put", "side": "short", "strike": 60,
                      "quantity": 3, "premium": 4}],
            "underlying_prices": [0, 56, 60, 70],
        })
        self.assertEqual(result["net_premium"], -1200.0)
        self.assertEqual(result["net_premium_type"], "credit")
        self.assertEqual(result["break_even_points"], [56.0])
        self.assertEqual(result["max_profit"], 1200.0)
        self.assertFalse(result["max_profit_unbounded"])
        self.assertEqual(result["max_loss"], -16800.0)
        self.assertFalse(result["max_loss_unbounded"])
        self.assertIn("zero", result["max_loss_note"])
        self.assertEqual([row["pnl"] for row in result["payoff_grid"]],
                         [-16800.0, 0.0, 1200.0, 1200.0])

    def test_covered_call_with_stock_leg_hand_computed(self):
        result = OPTIONS.evaluate({
            "legs": [
                {"type": "stock", "side": "long", "quantity": 100, "premium": 98},
                {"type": "call", "side": "short", "strike": 105,
                 "quantity": 1, "premium": 2.5},
            ],
            "underlying_prices": [0, 95.5, 100, 105, 120],
        })
        self.assertEqual(result["net_premium"], 9550.0)
        self.assertEqual(result["net_premium_type"], "debit")
        self.assertEqual(result["break_even_points"], [95.5])
        self.assertEqual(result["max_profit"], 950.0)
        self.assertFalse(result["max_profit_unbounded"])
        self.assertEqual(result["max_loss"], -9550.0)
        self.assertFalse(result["max_loss_unbounded"])
        self.assertEqual([row["pnl"] for row in result["payoff_grid"]],
                         [-9550.0, 0.0, 450.0, 950.0, 950.0])

    def test_naked_short_call_unbounded_loss(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "call", "side": "short", "strike": 50,
                      "quantity": 1, "premium": 2}],
            "underlying_prices": [50, 52, 60],
        })
        self.assertEqual(result["net_premium"], -200.0)
        self.assertEqual(result["break_even_points"], [52.0])
        self.assertEqual(result["max_profit"], 200.0)
        self.assertFalse(result["max_profit_unbounded"])
        self.assertIsNone(result["max_loss"])
        self.assertTrue(result["max_loss_unbounded"])
        self.assertEqual(result["payoff_grid"][-1]["pnl"], -800.0)

    def test_long_put_bounded_and_break_even_below_strike(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "put", "side": "long", "strike": 100,
                      "quantity": 1, "premium": 4}],
            "underlying_prices": [0, 96, 100, 120],
        })
        self.assertEqual(result["break_even_points"], [96.0])
        self.assertEqual(result["max_profit"], 9600.0)
        self.assertFalse(result["max_profit_unbounded"])
        self.assertEqual(result["max_loss"], -400.0)
        self.assertFalse(result["max_loss_unbounded"])
        self.assertIsNone(result["max_loss_note"])
        self.assertEqual([row["pnl"] for row in result["payoff_grid"]],
                         [9600.0, 0.0, -400.0, -400.0])

    def test_long_straddle_two_break_even_points(self):
        result = OPTIONS.evaluate({
            "legs": [
                {"type": "call", "side": "long", "strike": 100,
                 "quantity": 1, "premium": 5},
                {"type": "put", "side": "long", "strike": 100,
                 "quantity": 1, "premium": 4},
            ],
            "underlying_prices": [80, 91, 100, 109, 120],
        })
        self.assertEqual(result["break_even_points"], [91.0, 109.0])
        self.assertEqual(result["net_premium"], 900.0)
        self.assertEqual(result["max_loss"], -900.0)
        self.assertIsNone(result["max_profit"])
        self.assertTrue(result["max_profit_unbounded"])
        self.assertEqual([row["pnl"] for row in result["payoff_grid"]],
                         [1100.0, 0.0, -900.0, 0.0, 1100.0])

    def test_custom_multiplier_and_auto_grid(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "call", "side": "long", "strike": 50,
                      "quantity": 1, "premium": 2, "multiplier": 10}],
        })
        self.assertEqual(result["net_premium"], 20.0)
        self.assertEqual(result["break_even_points"], [52.0])
        self.assertEqual(result["max_loss"], -20.0)
        self.assertTrue(result["max_profit_unbounded"])
        prices = [row["underlying"] for row in result["payoff_grid"]]
        self.assertEqual(prices, sorted(prices))
        self.assertIn(0.0, prices)
        self.assertIn(50.0, prices)
        self.assertIn(75.0, prices)

    def test_stock_only_position(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "stock", "side": "short", "quantity": 50,
                      "premium": 20}],
            "underlying_prices": [0, 10, 20, 30],
        })
        self.assertEqual(result["net_premium"], -1000.0)
        self.assertEqual(result["net_premium_type"], "credit")
        self.assertEqual(result["break_even_points"], [20.0])
        self.assertEqual(result["max_profit"], 1000.0)
        self.assertFalse(result["max_profit_unbounded"])
        self.assertIsNone(result["max_loss"])
        self.assertTrue(result["max_loss_unbounded"])

    def test_stock_leg_pricing_delta_and_mark_to_market(self):
        result = OPTIONS.evaluate({
            "legs": [{"type": "stock", "side": "long", "quantity": 100, "premium": 50}],
            "underlying_prices": [50],
            "spot": 55, "time_to_expiry": 0.25,
            "risk_free_rate": 0.04, "dividend_yield": 0.0,
        })
        pricing = result["pricing"]
        self.assertEqual(pricing["per_leg"][0]["delta"], 100.0)
        self.assertEqual(pricing["per_leg"][0]["vega"], 0.0)
        self.assertEqual(pricing["position"]["theoretical_value"], 5500.0)
        self.assertEqual(pricing["position"]["mark_to_market_pnl"], 500.0)
        self.assertEqual(pricing["position"]["delta"], 100.0)
        self.assertEqual(pricing["position"]["gamma"], 0.0)

    def test_validation_errors(self):
        cases = [
            ("not object", []),
            ("unknown top field", {**base(), "extra": 1}),
            ("missing legs", {}),
            ("empty legs", {"legs": []}),
            ("legs not list", {"legs": {}}),
            ("leg not object", {"legs": ["call"]}),
            ("missing type", {"legs": [{"side": "long", "quantity": 1, "premium": 1, "strike": 10}]}),
            ("missing side", {"legs": [{"type": "call", "quantity": 1, "premium": 1, "strike": 10}]}),
            ("missing quantity", {"legs": [{"type": "call", "side": "long", "premium": 1, "strike": 10}]}),
            ("missing premium", {"legs": [{"type": "call", "side": "long", "quantity": 1, "strike": 10}]}),
            ("missing strike", {"legs": [{"type": "call", "side": "long", "quantity": 1, "premium": 1}]}),
            ("bad type", base(legs=[{"type": "future", "side": "long", "quantity": 1, "premium": 1}])),
            ("bad side", base(legs=[{"type": "call", "side": "buy", "quantity": 1, "premium": 1, "strike": 10}])),
            ("unknown leg field", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": 1, "strike": 10, "foo": 1}])),
            ("stock strike", {"legs": [{"type": "stock", "side": "long", "quantity": 1, "premium": 10, "strike": 10}]}),
            ("stock multiplier", {"legs": [{"type": "stock", "side": "long", "quantity": 1, "premium": 10, "multiplier": 100}]}),
            ("stock iv", {"legs": [{"type": "stock", "side": "long", "quantity": 1, "premium": 10, "implied_volatility": 0.2}]}),
            ("bool quantity", base(legs=[{"type": "call", "side": "long", "quantity": True, "premium": 1, "strike": 10}])),
            ("string premium", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": "1", "strike": 10}])),
            ("nan quantity", base(legs=[{"type": "call", "side": "long", "quantity": float("nan"), "premium": 1, "strike": 10}])),
            ("inf strike", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": 1, "strike": float("inf")}])),
            ("zero quantity", base(legs=[{"type": "call", "side": "long", "quantity": 0, "premium": 1, "strike": 10}])),
            ("negative quantity", base(legs=[{"type": "call", "side": "long", "quantity": -1, "premium": 1, "strike": 10}])),
            ("negative premium", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": -1, "strike": 10}])),
            ("zero strike", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": 1, "strike": 0}])),
            ("negative strike", base(legs=[{"type": "put", "side": "long", "quantity": 1, "premium": 1, "strike": -5}])),
            ("zero multiplier", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": 1, "strike": 10, "multiplier": 0}])),
            ("negative multiplier", base(legs=[{"type": "call", "side": "long", "quantity": 1, "premium": 1, "strike": 10, "multiplier": -100}])),
            ("grid not list", base(underlying_prices=100)),
            ("grid empty", base(underlying_prices=[])),
            ("grid negative", base(underlying_prices=[-1])),
            ("grid nonfinite", base(underlying_prices=[float("nan")])),
            ("grid bool", base(underlying_prices=[True])),
            ("partial bsm", base(spot=100)),
            ("missing dividend", base(spot=100, time_to_expiry=0.25, risk_free_rate=0.04)),
            ("missing iv for pricing", base(spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("zero spot", base(spot=0, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("negative spot", base(spot=-1, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("zero time", base(spot=100, time_to_expiry=0.0, risk_free_rate=0.04, dividend_yield=0.0)),
            ("negative time", base(spot=100, time_to_expiry=-0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("time too large", base(spot=100, time_to_expiry=31, risk_free_rate=0.04, dividend_yield=0.0)),
            ("rate too low", base(spot=100, time_to_expiry=0.25, risk_free_rate=-1, dividend_yield=0.0)),
            ("rate too high", base(spot=100, time_to_expiry=0.25, risk_free_rate=1.1, dividend_yield=0.0)),
            ("yield too low", base(spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=-1)),
            ("yield too high", base(spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=1.1)),
            ("bool spot", base(spot=True, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("nan rate", base(spot=100, time_to_expiry=0.25, risk_free_rate=float("nan"), dividend_yield=0.0)),
            ("zero iv", base(legs=[{"type": "call", "side": "long", "strike": 100, "quantity": 1, "premium": 5, "implied_volatility": 0.0}], spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("negative iv", base(legs=[{"type": "call", "side": "long", "strike": 100, "quantity": 1, "premium": 5, "implied_volatility": -0.2}], spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("iv too high", base(legs=[{"type": "call", "side": "long", "strike": 100, "quantity": 1, "premium": 5, "implied_volatility": 6}], spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
            ("nonfinite iv", base(legs=[{"type": "call", "side": "long", "strike": 100, "quantity": 1, "premium": 5, "implied_volatility": float("inf")}], spot=100, time_to_expiry=0.25, risk_free_rate=0.04, dividend_yield=0.0)),
        ]
        for label, inputs in cases:
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    OPTIONS.evaluate(inputs)

    def test_cli_failure_is_one_line_with_nonzero_exit(self):
        bad_inputs = [
            '{not json',
            json.dumps({"legs": []}),
            json.dumps({"legs": [{"type": "call", "side": "long", "strike": 0,
                                  "quantity": 1, "premium": 1}]}),
        ]
        for raw in bad_inputs:
            with self.subTest(raw=raw):
                outcome = subprocess.run(
                    [sys.executable, str(SCRIPT)], text=True, capture_output=True,
                    input=raw)
                self.assertNotEqual(outcome.returncode, 0)
                self.assertEqual(outcome.stdout, "")
                lines = outcome.stderr.strip().splitlines()
                self.assertEqual(len(lines), 1)
                self.assertTrue(lines[0].startswith("Invalid position:"))
        missing = subprocess.run(
            [sys.executable, str(SCRIPT), str(SKILL_DIR / "references" / "missing.json")],
            text=True, capture_output=True)
        self.assertNotEqual(missing.returncode, 0)
        self.assertEqual(missing.stdout, "")
        self.assertTrue(missing.stderr.startswith("Invalid position:"))

    def test_bsm_direct_validation(self):
        for args in [
            ("call", 0, 100, 1, 0.05, 0, 0.2),
            ("call", 100, 0, 1, 0.05, 0, 0.2),
            ("call", 100, 100, 0, 0.05, 0, 0.2),
            ("call", 100, 100, 1, 0.05, 0, 0),
            ("wrong", 100, 100, 1, 0.05, 0, 0.2),
        ]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    OPTIONS.bsm_price(*args)
                with self.assertRaises(ValueError):
                    OPTIONS.bsm_greeks(*args)


if __name__ == "__main__":
    unittest.main()
