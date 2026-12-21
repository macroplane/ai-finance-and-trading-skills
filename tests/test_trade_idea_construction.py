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
SKILL_DIR = REPO / "skills" / "trade-idea-construction"
SCRIPT_PATH = SKILL_DIR / "scripts" / "trade_plan.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("trade_plan", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


TP = _load_module()

CRESTLINE_SHORT = {
    "direction": "short",
    "entry": 100.0,
    "target": 76.0,
    "stop": 112.0,
    "horizon_days": 180,
    "annual_volatility": 0.36,
    "costs": {
        "round_trip_bps": 25,
        "borrow_annual_pct": 4.5,
        "dividend_yield_pct": 2.0,
    },
    "scenarios": [
        {"name": "thesis_plays_out", "price": 76.0, "probability": 0.40},
        {"name": "partial_derating", "price": 88.0, "probability": 0.25},
        {"name": "status_quo", "price": 100.0, "probability": 0.15},
        {"name": "squeeze_above_stop", "price": 118.0, "probability": 0.20},
    ],
}


class TradeIdeaConstructionTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        result = TP.analyze(copy.deepcopy(CRESTLINE_SHORT))

        # Payoff: reward = 24%, risk = 12%, R = 2.0, p_BE = 1/3 = 0.3333
        self.assertEqual(result["payoff"]["reward_pct"], 24.0)
        self.assertEqual(result["payoff"]["risk_pct"], 12.0)
        self.assertEqual(result["payoff"]["reward_to_risk"], 2.0)
        self.assertEqual(result["payoff"]["break_even_win_rate"], 0.3333)

        # Costs: 0.25% + 4.5*(180/365) + 2.0*(180/365) = 3.4555%
        self.assertEqual(result["costs"]["round_trip_pct"], 0.25)
        self.assertEqual(result["costs"]["borrow_drag_pct"], 2.2192)
        self.assertEqual(result["costs"]["dividend_drag_pct"], 0.9863)
        self.assertEqual(result["costs"]["total_cost_drag_pct"], 3.4555)
        self.assertEqual(result["costs"]["net_reward_pct"], 20.5445)
        self.assertEqual(result["costs"]["net_risk_pct"], 15.4555)
        self.assertEqual(result["costs"]["net_reward_to_risk"], 1.3293)
        self.assertEqual(result["costs"]["break_even_win_rate_after_costs"], 0.4293)

        # No-edge baseline: (100 - 112)/(76 - 112) = 1/3, required_edge = 3.455479/36 = 0.0960
        self.assertEqual(result["no_edge_baseline"]["baseline_win_probability"], 0.3333)
        self.assertEqual(result["no_edge_baseline"]["required_edge"], 0.096)

        # Volatility & reachability (hand-verified)
        self.assertEqual(result["volatility"]["source"], "annual_volatility")
        self.assertEqual(result["volatility"]["annual_volatility"], 0.36)
        self.assertEqual(result["volatility"]["daily_volatility"], 0.0227)
        self.assertEqual(result["reachability"]["horizon_years"], 0.4932)
        self.assertEqual(result["reachability"]["horizon_volatility"], 0.2528)
        self.assertEqual(result["reachability"]["horizon_volatility_pct"], 25.2809)
        self.assertEqual(result["reachability"]["target_distance_horizon_vol"], 1.0856)
        self.assertEqual(result["reachability"]["stop_distance_horizon_vol"], 0.4483)
        self.assertEqual(result["reachability"]["stop_distance_daily_vol"], 4.9973)
        self.assertEqual(result["reachability"]["target_touch_probability"], 0.3171)
        self.assertEqual(result["reachability"]["target_terminal_probability"], 0.1687)
        self.assertEqual(result["reachability"]["stop_touch_probability"], 0.6165)
        self.assertEqual(result["reachability"]["stop_terminal_probability"], 0.2828)

        # Scenarios: E[P] = 91.0, E[r] = 9.0%, net = 5.5445%
        self.assertEqual(result["scenarios"]["expected_price"], 91.0)
        self.assertEqual(result["scenarios"]["expected_return_pct"], 9.0)
        self.assertEqual(result["scenarios"]["expected_return_after_costs_pct"], 5.5445)
        self.assertTrue(result["scenarios"]["has_outcome_beyond_stop"])
        self.assertEqual(result["scenarios"]["probability_at_or_beyond_stop"], 0.2)
        self.assertEqual(result["warnings"], [])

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

    def test_hand_computed_long_from_closes_and_zero_bankruptcy_scenario(self):
        # Construct 61 daily closes (60 log returns alternating +0.02 and -0.02).
        # Mean log return = 0 exactly; sample var = 60*(0.02^2)/59 ->
        # daily_vol = 0.02 * sqrt(60/59) = 0.020168779...
        # annual_vol = daily_vol * sqrt(252) = 0.320169446...
        closes = [50.0]
        for i in range(60):
            step = 0.02 if i % 2 == 0 else -0.02
            closes.append(closes[-1] * math.exp(step))

        case = {
            "direction": "long",
            "entry": 50.0,
            "target": 65.0,
            "stop": 45.0,
            "horizon_days": 365,
            "closes": closes,
            "costs": {"round_trip_bps": 40},
            "scenarios": [
                {"name": "bull", "price": 70.0, "probability": 0.30},
                {"name": "base", "price": 60.0, "probability": 0.50},
                {"name": "wipeout", "price": 0.0, "probability": 0.20},
            ],
        }
        res = TP.analyze(case)

        # Payoff: reward = 30%, risk = 10%, R = 3.0, p_BE = 0.25
        self.assertEqual(res["payoff"]["reward_pct"], 30.0)
        self.assertEqual(res["payoff"]["risk_pct"], 10.0)
        self.assertEqual(res["payoff"]["reward_to_risk"], 3.0)
        self.assertEqual(res["payoff"]["break_even_win_rate"], 0.25)

        # Costs: 40 bps = 0.40%, net_reward = 29.6%, net_risk = 10.4%
        # net R = 29.6/10.4 = 2.8461538 -> 2.8462; p_BE_net = 10.4/40 = 0.26
        self.assertEqual(res["costs"]["total_cost_drag_pct"], 0.4)
        self.assertEqual(res["costs"]["net_reward_to_risk"], 2.8462)
        self.assertEqual(res["costs"]["break_even_win_rate_after_costs"], 0.26)
        self.assertEqual(res["no_edge_baseline"]["baseline_win_probability"], 0.25)
        self.assertEqual(res["no_edge_baseline"]["required_edge"], 0.01)

        # Volatility from 61 closes (no <60 warning)
        expected_daily = 0.02 * math.sqrt(60.0 / 59.0)
        expected_annual = expected_daily * math.sqrt(252.0)
        self.assertEqual(res["volatility"]["source"], "closes")
        self.assertEqual(res["volatility"]["closes_count"], 61)
        self.assertAlmostEqual(res["volatility"]["daily_volatility"], expected_daily, places=4)
        self.assertAlmostEqual(res["volatility"]["annual_volatility"], expected_annual, places=4)

        # Target distance in horizon vol (t = 1 year): ln(65/50) / sigma = 0.262364 / 0.320169 = 0.8195
        self.assertEqual(res["reachability"]["horizon_years"], 1.0)
        self.assertEqual(res["reachability"]["target_distance_horizon_vol"], 0.8195)
        # Stop distance in daily vol: |ln(45/50)| / daily_vol = 0.105361 / 0.020169 = 5.2239
        self.assertEqual(res["reachability"]["stop_distance_daily_vol"], 5.2239)

        # Scenarios with price = 0 wipeout:
        # bull: +40% (0.3 -> +12), base: +20% (0.5 -> +10), wipeout: -100% (0.2 -> -20) => +2.0% gross
        self.assertEqual(res["scenarios"]["expected_price"], 51.0)
        self.assertEqual(res["scenarios"]["expected_return_pct"], 2.0)
        self.assertEqual(res["scenarios"]["expected_return_after_costs_pct"], 1.6)
        self.assertTrue(res["scenarios"]["has_outcome_beyond_stop"])
        self.assertEqual(res["warnings"], [])

    def test_barrier_touch_hand_computed_driftless_symmetry_and_bounds(self):
        # 1. Hand-computed zero-log-drift (mu = 0) reflection principle:
        #    entry = 100, a = 0.2, sigma = 0.2, t = 1 => z = -a/(sigma*sqrt(t)) = -1.0
        #    Phi(-1) = 0.15865525393145707, P(touch) = 2 * Phi(-1) = 0.31731050786291415
        entry = 100.0
        up_barrier = entry * math.exp(0.2)
        down_barrier = entry * math.exp(-0.2)
        p_up, term_up = TP.barrier_touch_probability(entry, up_barrier, 0.2, 1.0, drift=0.0)
        p_down, term_down = TP.barrier_touch_probability(entry, down_barrier, 0.2, 1.0, drift=0.0)

        phi_minus_1 = 0.5 * math.erfc(1.0 / math.sqrt(2.0))
        self.assertAlmostEqual(term_up, phi_minus_1, places=12)
        self.assertAlmostEqual(term_down, phi_minus_1, places=12)
        self.assertAlmostEqual(p_up, 2.0 * phi_minus_1, places=12)
        self.assertAlmostEqual(p_down, 2.0 * phi_minus_1, places=12)
        self.assertAlmostEqual(p_up, p_down, places=12)

        # 2. Exact numeraire-change symmetry for driftless lognormal price (mu = -0.5*sigma^2):
        #    For equal log-distance a, P_lower(a) == exp(a) * P_upper(a) identically.
        for a, sigma, t in [(0.10, 0.25, 0.5), (0.20, 0.30, 1.0), (0.35, 0.50, 0.25)]:
            p_u, term_u = TP.barrier_touch_probability(entry, entry * math.exp(a), sigma, t)
            p_d, term_d = TP.barrier_touch_probability(entry, entry * math.exp(-a), sigma, t)
            self.assertAlmostEqual(p_d, math.exp(a) * p_u, places=12)

            # Monte-Carlo-free sanity bounds:
            # - Lower barrier has positive effective drift (+sigma^2/2), so strictly:
            #   P(S_T <= B) < P_touch < 2 * P(S_T <= B).
            self.assertGreater(p_d, term_d)
            self.assertLess(p_d, 2.0 * term_d)

            # - Upper barrier has negative effective drift (-sigma^2/2), so strictly:
            #   P(S_T >= B) < 2 * P(S_T >= B) < P_touch < 2 * Phi(-a / (sigma*sqrt(t))),
            #   and for small drift (sigma^2*t << a) P_touch sits tightly near 2 * P(S_T >= B).
            zero_drift_touch = 2.0 * TP.norm_cdf(-a / (sigma * math.sqrt(t)))
            self.assertGreater(p_u, term_u)
            self.assertLess(p_u, zero_drift_touch)

        # Small-drift tightness check: sigma = 0.05, t = 0.25 -> sigma^2*t/2 = 0.0003125
        p_small_u, term_small_u = TP.barrier_touch_probability(100.0, 105.0, 0.05, 0.25)
        p_small_d, term_small_d = TP.barrier_touch_probability(100.0, 95.0, 0.05, 0.25)
        self.assertGreater(p_small_d, term_small_d)
        self.assertLess(p_small_d, 2.0 * term_small_d)
        self.assertGreater(p_small_u, term_small_u)
        self.assertAlmostEqual(p_small_u / term_small_u, 2.0, delta=0.05)

        # 3. Direction swap symmetry in analyze():
        #    long(entry=100, target=120, stop=90) vs short(entry=100, target=90, stop=120)
        long_res = TP.analyze(
            {
                "direction": "long",
                "entry": 100,
                "target": 120,
                "stop": 90,
                "horizon_days": 90,
                "annual_volatility": 0.30,
            }
        )
        short_res = TP.analyze(
            {
                "direction": "short",
                "entry": 100,
                "target": 90,
                "stop": 120,
                "horizon_days": 90,
                "annual_volatility": 0.30,
            }
        )
        self.assertEqual(
            long_res["reachability"]["target_touch_probability"],
            short_res["reachability"]["stop_touch_probability"],
        )
        self.assertEqual(
            long_res["reachability"]["stop_touch_probability"],
            short_res["reachability"]["target_touch_probability"],
        )
        # And complementary optional-stopping baselines sum to 1:
        self.assertAlmostEqual(
            long_res["no_edge_baseline"]["baseline_win_probability"]
            + short_res["no_edge_baseline"]["baseline_win_probability"],
            1.0,
            places=4,
        )

        # 4. Extreme lower barrier (exp_arg > 500) uses asymptotic Mills branch safely
        p_far, term_far = TP.barrier_touch_probability(100.0, 1e-250, 0.30, 1.0)
        self.assertTrue(math.isfinite(p_far))
        self.assertGreaterEqual(p_far, 0.0)
        self.assertLessEqual(p_far, 1.0)
        self.assertEqual(term_far, 0.0)

    def test_warnings_and_null_ratios(self):
        # 1. Stop inside 1 day's vol, target > 2 horizon sigma, < 60 closes, no scenario beyond stop
        short_closes = [100.0, 103.0, 99.0, 102.0, 98.0, 101.0, 97.0, 100.0, 104.0, 100.0]
        res = TP.analyze(
            {
                "direction": "long",
                "entry": 100.0,
                "target": 150.0,
                "stop": 99.0,
                "horizon_days": 30,
                "closes": short_closes,
                "scenarios": [
                    {"name": "bull", "price": 150.0, "probability": 0.5},
                    {"name": "flat", "price": 100.0, "probability": 0.5},
                ],
            }
        )
        joined = " | ".join(res["warnings"])
        self.assertIn("Only 10 daily closes", joined)
        self.assertIn("inside one day's volatility", joined)
        self.assertIn("horizon standard deviations", joined)
        self.assertIn("no outcome reaching or beyond the stop", joined)
        self.assertFalse(res["scenarios"]["has_outcome_beyond_stop"])

        # 2. Worst scenario equals stop exactly -> warns about missing gap risk strictly beyond stop
        at_stop = TP.analyze(
            {
                "direction": "short",
                "entry": 100.0,
                "target": 85.0,
                "stop": 110.0,
                "horizon_days": 90,
                "annual_volatility": 0.30,
                "scenarios": [
                    {"name": "target", "price": 85.0, "probability": 0.6},
                    {"name": "stopped", "price": 110.0, "probability": 0.4},
                ],
            }
        )
        self.assertFalse(at_stop["scenarios"]["has_outcome_beyond_stop"])
        self.assertEqual(at_stop["scenarios"]["probability_at_or_beyond_stop"], 0.4)
        self.assertTrue(any("strictly beyond the stop" in w for w in at_stop["warnings"]))

        # 3. Costs exceed gross reward -> null net R:R, null break-even after costs, null required_edge
        costly = TP.analyze(
            {
                "direction": "short",
                "entry": 100.0,
                "target": 95.0,
                "stop": 110.0,
                "horizon_days": 365,
                "annual_volatility": 0.25,
                "costs": {
                    "round_trip_bps": 50,
                    "borrow_annual_pct": 6.0,
                    "dividend_yield_pct": 1.0,
                },
            }
        )
        self.assertEqual(costly["costs"]["total_cost_drag_pct"], 7.5)
        self.assertEqual(costly["costs"]["net_reward_pct"], -2.5)
        self.assertIsNone(costly["costs"]["net_reward_to_risk"])
        self.assertIsNone(costly["costs"]["break_even_win_rate_after_costs"])
        self.assertIsNone(costly["no_edge_baseline"]["required_edge"])
        self.assertTrue(any("equals or exceeds gross reward" in w for w in costly["warnings"]))

        # 4. Zero-volatility closes -> null reachability, warning, no crash
        flat = TP.analyze(
            {
                "direction": "long",
                "entry": 50.0,
                "target": 60.0,
                "stop": 45.0,
                "horizon_days": 90,
                "closes": [50.0] * 60,
            }
        )
        self.assertEqual(flat["volatility"]["annual_volatility"], 0.0)
        self.assertIsNone(flat["reachability"])
        self.assertTrue(any("zero price variation" in w for w in flat["warnings"]))

        # 5. Neither volatility nor closes -> null volatility & reachability, warning
        no_vol = TP.analyze(
            {
                "direction": "long",
                "entry": 50.0,
                "target": 60.0,
                "stop": 45.0,
                "horizon_days": 90,
            }
        )
        self.assertIsNone(no_vol["volatility"])
        self.assertIsNone(no_vol["reachability"])
        self.assertIsNone(no_vol["scenarios"])
        self.assertTrue(any("Neither annual_volatility nor closes" in w for w in no_vol["warnings"]))

        # 6. Long trade with borrow/dividend costs, huge annual_volatility, sub-day horizon
        long_flags = TP.analyze(
            {
                "direction": "long",
                "entry": 50.0,
                "target": 55.0,
                "stop": 48.0,
                "horizon_days": 0.5,
                "annual_volatility": 6.0,
                "costs": {
                    "round_trip_bps": 10,
                    "borrow_annual_pct": 3.0,
                    "dividend_yield_pct": 2.0,
                },
            }
        )
        self.assertEqual(long_flags["costs"]["borrow_drag_pct"], 0.0)
        self.assertEqual(long_flags["costs"]["dividend_drag_pct"], 0.0)
        self.assertEqual(long_flags["costs"]["total_cost_drag_pct"], 0.1)
        joined_flags = " | ".join(long_flags["warnings"])
        self.assertIn("borrow_annual_pct", joined_flags)
        self.assertIn("dividend_yield_pct", joined_flags)
        self.assertIn("decimal convention", joined_flags)
        self.assertIn("less than 1 calendar day", joined_flags)

        # 7. Scenario probabilities within 1e-6 tolerance succeed
        tol_ok = TP.analyze(
            {
                "direction": "long",
                "entry": 100.0,
                "target": 120.0,
                "stop": 90.0,
                "horizon_days": 90,
                "annual_volatility": 0.25,
                "scenarios": [
                    {"name": "up", "price": 120.0, "probability": 0.333333},
                    {"name": "mid", "price": 100.0, "probability": 0.333333},
                    {"name": "down", "price": 80.0, "probability": 0.333334},
                ],
            }
        )
        self.assertEqual(tol_ok["scenarios"]["expected_price"], 100.0)

    def test_validation_errors(self):
        with self.assertRaisesRegex(ValueError, "JSON object"):
            TP.analyze([CRESTLINE_SHORT])

        mutations = [
            ("unknown_top", lambda d: d.update({"extra": 1}), "Unknown top-level"),
            ("missing_entry", lambda d: d.pop("entry"), "Missing required"),
            ("bad_direction", lambda d: d.update({"direction": "pair"}), "direction must be"),
            ("zero_entry", lambda d: d.update({"entry": 0}), "entry must be positive"),
            ("neg_target", lambda d: d.update({"target": -10}), "target must be positive"),
            ("neg_stop", lambda d: d.update({"stop": -5}), "stop must be positive"),
            ("zero_horizon", lambda d: d.update({"horizon_days": 0}), "horizon_days must be positive"),
            ("bool_entry", lambda d: d.update({"entry": True}), "finite number"),
            ("nan_entry", lambda d: d.update({"entry": math.nan}), "finite"),
            ("inf_vol", lambda d: d.update({"annual_volatility": math.inf}), "finite"),
            ("huge_entry", lambda d: d.update({"entry": 1e16}), "magnitude"),
            # Ordering checks
            (
                "short_target_above_entry",
                lambda d: d.update({"target": 105.0}),
                "target < entry < stop",
            ),
            (
                "short_stop_below_entry",
                lambda d: d.update({"stop": 95.0}),
                "target < entry < stop",
            ),
            (
                "long_reversed_levels",
                lambda d: d.update({"direction": "long", "target": 90.0, "stop": 110.0}),
                "stop < entry < target",
            ),
            (
                "long_stop_eq_entry",
                lambda d: d.update({"direction": "long", "target": 120.0, "stop": 100.0}),
                "stop < entry < target",
            ),
            # Volatility validation
            ("zero_vol", lambda d: d.update({"annual_volatility": 0}), "annual_volatility must be positive"),
            (
                "both_vol_and_closes",
                lambda d: d.update({"closes": [100, 101, 102]}),
                "not both",
            ),
            (
                "single_close",
                lambda d: (d.pop("annual_volatility"), d.update({"closes": [100.0]})),
                "at least 3",
            ),
            (
                "two_closes",
                lambda d: (d.pop("annual_volatility"), d.update({"closes": [100.0, 101.0]})),
                "at least 3",
            ),
            (
                "nonpositive_close",
                lambda d: (d.pop("annual_volatility"), d.update({"closes": [100.0, 0.0, 102.0]})),
                "must be positive",
            ),
            # Costs validation
            ("costs_not_dict", lambda d: d.update({"costs": []}), "costs must be an object"),
            ("costs_unknown", lambda d: d["costs"].update({"tax_pct": 1}), "Unknown field"),
            ("costs_negative", lambda d: d["costs"].update({"round_trip_bps": -1}), "nonnegative"),
            # Scenarios validation
            ("scenarios_empty", lambda d: d.update({"scenarios": []}), "non-empty list"),
            ("scenarios_not_list", lambda d: d.update({"scenarios": {}}), "non-empty list"),
            ("scenario_not_dict", lambda d: d.update({"scenarios": ["bad"]}), "must be an object"),
            (
                "scenario_missing_key",
                lambda d: d.update({"scenarios": [{"name": "a", "price": 100}]}),
                "Missing required",
            ),
            (
                "scenario_unknown_key",
                lambda d: d.update(
                    {"scenarios": [{"name": "a", "price": 100, "probability": 1, "x": 1}]}
                ),
                "Unknown field",
            ),
            (
                "scenario_empty_name",
                lambda d: d.update({"scenarios": [{"name": "  ", "price": 100, "probability": 1}]}),
                "non-empty string",
            ),
            (
                "scenario_neg_price",
                lambda d: d.update({"scenarios": [{"name": "a", "price": -1, "probability": 1}]}),
                "nonnegative",
            ),
            (
                "scenario_prob_gt_1",
                lambda d: d.update({"scenarios": [{"name": "a", "price": 100, "probability": 1.1}]}),
                "between 0 and 1",
            ),
            (
                "scenario_prob_sum_off",
                lambda d: d.update(
                    {
                        "scenarios": [
                            {"name": "a", "price": 90, "probability": 0.5},
                            {"name": "b", "price": 110, "probability": 0.49},
                        ]
                    }
                ),
                "sum to 1",
            ),
        ]
        for label, mutate, pattern in mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(CRESTLINE_SHORT)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    TP.analyze(data)

        # Direct helper validation errors
        with self.assertRaisesRegex(ValueError, "positive"):
            TP.barrier_touch_probability(0.0, 100.0, 0.3, 1.0)
        with self.assertRaisesRegex(ValueError, "differ"):
            TP.barrier_touch_probability(100.0, 100.0, 0.3, 1.0)
        with self.assertRaisesRegex(ValueError, "positive"):
            TP.barrier_touch_probability(100.0, 110.0, 0.0, 1.0)

    def test_cli_file_argument_and_error_handling(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(CRESTLINE_SHORT, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["payoff"]["reward_to_risk"], 2.0)
            self.assertEqual(parsed["costs"]["break_even_win_rate_after_costs"], 0.4293)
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
