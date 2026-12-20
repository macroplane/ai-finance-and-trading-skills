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
SKILL_DIR = REPO / "skills" / "pair-trade-construction"
SCRIPT_PATH = SKILL_DIR / "scripts" / "pair_stats.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("pair_stats", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


PS = _load_module()

# 5 aligned observations, no market, lookback 3.
CASE_A = {
    "long": {"name": "Alpha", "closes": [100, 110, 99, 108, 105],
             "dividend_yield_pct": 2.0},
    "short": {"name": "Beta", "closes": [50, 52, 49, 51, 50],
              "dividend_yield_pct": 1.0, "borrow_annual_pct": 1.5},
    "gross_capital": 10000,
    "lookback": 3,
}

# 6 aligned observations, positive market betas, lookback 4.
CASE_B = {
    "long": {"name": "Gamma", "closes": [20, 21, 22, 21, 23, 24],
             "dividend_yield_pct": 1.0},
    "short": {"name": "Delta", "closes": [10, 10.5, 11, 10.8, 11.5, 12],
              "dividend_yield_pct": 0.5, "borrow_annual_pct": 2.0},
    "market": {"name": "Index", "closes": [100, 102, 106, 104, 109, 113]},
    "gross_capital": 50000,
    "lookback": 4,
}

# Negative return correlation, so beta_long_on_short is negative.
CASE_C = {
    "long": {"name": "Pos", "closes": [100, 110, 100, 110, 100]},
    "short": {"name": "Neg", "closes": [50, 45, 55, 45, 55]},
    "gross_capital": 10000,
    "lookback": 3,
}


class PairTradeConstructionTest(unittest.TestCase):
    def run_cli(self, payload):
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            text=True,
            capture_output=True,
            input=payload if isinstance(payload, str) else json.dumps(payload),
        )

    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        example_md = (SKILL_DIR / "references" / "example.md").read_text(
            encoding="utf-8"
        )
        cmd = skill_md.split("```sh\n")[1].split("\n```")[0]
        expected_output = (
            example_md.split("## Script output\n\n```json\n")[1].split("\n```")[0]
            + "\n"
        )
        proc = subprocess.run(
            cmd, shell=True, cwd=SKILL_DIR, text=True, capture_output=True, check=True
        )
        self.assertEqual(proc.stdout, expected_output)
        result = json.loads(proc.stdout)

        self.assertEqual(result["observations"], 120)
        self.assertEqual(result["return_observations"], 119)
        self.assertEqual(result["long"]["annualised_volatility_pct"], 26.635)
        self.assertEqual(result["short"]["annualised_volatility_pct"], 17.4297)
        self.assertEqual(result["daily_log_return_correlation"], 0.7873)
        self.assertEqual(
            result["beta_long_on_short"],
            {"beta": 1.2031, "standard_error": 0.0871, "r_squared": 0.6199},
        )
        self.assertEqual(result["market_betas"], {"long": 0.9939, "short": 0.8611})
        self.assertEqual(
            result["sizing"]["dollar_neutral"],
            {
                "long_notional": 50000.0,
                "short_notional": 50000.0,
                "long_shares": 333.2445,
                "short_shares": 1224.5898,
                "residual_net_market_beta_dollars": 6639.5238,
            },
        )
        self.assertEqual(
            result["sizing"]["beta_neutral"],
            {
                "long_notional": 45389.9073,
                "short_notional": 54610.0927,
                "long_shares": 302.5187,
                "short_shares": 1337.4992,
                "residual_net_market_beta_dollars": -1912.5325,
            },
        )
        self.assertEqual(
            result["sizing"]["market_beta_neutral"],
            {
                "long_notional": 46420.8818,
                "short_notional": 53579.1182,
                "long_shares": 309.39,
                "short_shares": 1312.2488,
                "residual_net_market_beta_dollars": 0.0,
            },
        )
        self.assertEqual(
            result["spread"],
            {
                "hedge_ratio": 0.9302,
                "intercept": 1.5568,
                "lookback": 60,
                "mean": -0.0022,
                "std": 0.0121,
                "latest": 0.0037,
                "latest_zscore": 0.4809,
                "ar1_phi": 0.7394,
                "half_life_days": 2.2962,
            },
        )
        self.assertEqual(result["engle_granger"]["t_statistic"], -4.3593)
        self.assertEqual(
            result["engle_granger"]["critical_values"],
            {"1pct": -3.896, "5pct": -3.336, "10pct": -3.046},
        )
        self.assertTrue(result["engle_granger"]["reject_at_10pct"])
        self.assertIn("mean reversion", result["engle_granger"]["conclusion"])
        self.assertEqual(
            result["annual_carry_pct_of_gross"],
            {
                "dollar_neutral": -0.05,
                "beta_neutral": -0.2482,
                "market_beta_neutral": -0.2039,
            },
        )
        self.assertEqual(result["warnings"], [])

    def test_hand_computed_case_a_without_market(self):
        # Returns are ln(P_t/P_{t-1}); all formulas checked independently by hand:
        # beta = cov/var(short) = 1.9877988...; corr = 0.9991049...;
        # hedge ratio OLS ln(long) on ln(short) = 1.8785522...; intercept -2.7161522...
        res = PS.analyse(copy.deepcopy(CASE_A))
        self.assertEqual(res["observations"], 5)
        self.assertEqual(res["return_observations"], 4)
        self.assertEqual(res["long"]["annualised_volatility_pct"], 153.2372)
        self.assertEqual(res["short"]["annualised_volatility_pct"], 77.0199)
        self.assertEqual(res["daily_log_return_correlation"], 0.9991)
        self.assertEqual(
            res["beta_long_on_short"],
            {"beta": 1.9878, "standard_error": 0.0595, "r_squared": 0.9982},
        )
        self.assertIsNone(res["market_betas"])
        self.assertEqual(res["sizing"]["dollar_neutral"]["long_notional"], 5000.0)
        self.assertEqual(res["sizing"]["dollar_neutral"]["long_shares"], 47.619)
        self.assertEqual(res["sizing"]["dollar_neutral"]["short_shares"], 100.0)
        self.assertIsNone(
            res["sizing"]["dollar_neutral"]["residual_net_market_beta_dollars"]
        )
        self.assertEqual(res["sizing"]["beta_neutral"]["long_notional"], 3346.9455)
        self.assertEqual(res["sizing"]["beta_neutral"]["short_notional"], 6653.0545)
        self.assertIsNone(res["sizing"]["beta_neutral"]["residual_net_market_beta_dollars"])
        self.assertIsNone(res["sizing"]["market_beta_neutral"])
        self.assertEqual(
            res["spread"],
            {
                "hedge_ratio": 1.8786,
                "intercept": -2.7162,
                "lookback": 3,
                "mean": 0.0112,
                "std": 0.0105,
                "latest": 0.0212,
                "latest_zscore": 0.9519,
                "ar1_phi": 0.6839,
                "half_life_days": 1.8242,
            },
        )
        self.assertEqual(res["engle_granger"]["t_statistic"], -1.3987)
        self.assertFalse(res["engle_granger"]["reject_at_10pct"])
        self.assertIn(
            "no evidence of mean reversion", res["engle_granger"]["conclusion"]
        )
        # Carry dollar-neutral: (5000*2% - 5000*1% - 5000*1.5%) / 10000 = -0.25%
        self.assertEqual(res["annual_carry_pct_of_gross"]["dollar_neutral"], -0.25)
        self.assertEqual(res["annual_carry_pct_of_gross"]["beta_neutral"], -0.9939)
        self.assertIsNone(res["annual_carry_pct_of_gross"]["market_beta_neutral"])
        self.assertEqual(len(res["warnings"]), 1)
        self.assertIn("Fewer than 120", res["warnings"][0])

    def test_hand_computed_case_b_market_neutral_and_negative_phi(self):
        # Market betas from OLS of each leg's log returns on market log returns:
        # long 1.8141..., short 1.1382...; market-neutral split uses short/long
        # ratio = beta_long/beta_short. AR(1) phi is negative -> null half-life.
        res = PS.analyse(copy.deepcopy(CASE_B))
        self.assertEqual(res["daily_log_return_correlation"], 0.9863)
        self.assertEqual(
            res["beta_long_on_short"],
            {"beta": 1.5732, "standard_error": 0.1521, "r_squared": 0.9727},
        )
        self.assertEqual(res["market_betas"], {"long": 1.8141, "short": 1.1382})
        self.assertEqual(res["sizing"]["dollar_neutral"]["long_notional"], 25000.0)
        self.assertEqual(
            res["sizing"]["dollar_neutral"]["residual_net_market_beta_dollars"],
            16897.475,
        )
        self.assertEqual(res["sizing"]["beta_neutral"]["long_notional"], 19431.1365)
        self.assertEqual(
            res["sizing"]["beta_neutral"]["residual_net_market_beta_dollars"],
            456.0515,
        )
        self.assertEqual(
            res["sizing"]["market_beta_neutral"],
            {
                "long_notional": 19276.6676,
                "short_notional": 30723.3324,
                "long_shares": 803.1945,
                "short_shares": 2560.2777,
                "residual_net_market_beta_dollars": 0.0,
            },
        )
        self.assertEqual(res["spread"]["hedge_ratio"], 1.0182)
        self.assertEqual(res["spread"]["intercept"], 0.6449)
        self.assertEqual(res["spread"]["ar1_phi"], -0.1988)
        self.assertIsNone(res["spread"]["half_life_days"])
        self.assertEqual(res["engle_granger"]["t_statistic"], -2.4931)
        self.assertIn(
            "no evidence of mean reversion", res["engle_granger"]["conclusion"]
        )
        self.assertEqual(res["annual_carry_pct_of_gross"]["dollar_neutral"], -0.75)
        self.assertEqual(res["annual_carry_pct_of_gross"]["beta_neutral"], -1.1398)
        self.assertEqual(
            res["annual_carry_pct_of_gross"]["market_beta_neutral"], -1.1506
        )
        self.assertTrue(
            any("outside (0, 1)" in w for w in res["warnings"]), res["warnings"]
        )

    def test_negative_beta_and_low_correlation_are_warnings_not_crashes(self):
        res = PS.analyse(copy.deepcopy(CASE_C))
        self.assertEqual(res["daily_log_return_correlation"], -0.9823)
        self.assertEqual(res["beta_long_on_short"]["beta"], -0.5201)
        self.assertIsNone(res["sizing"]["beta_neutral"])
        self.assertIsNone(res["annual_carry_pct_of_gross"]["beta_neutral"])
        self.assertTrue(any("below 0.5" in w for w in res["warnings"]))
        self.assertTrue(any("beta_long_on_short <= 0" in w for w in res["warnings"]))

    def test_negative_hedge_ratio_is_not_reported_as_mean_reversion(self):
        res = PS.analyse(copy.deepcopy(CASE_C))
        self.assertLess(res["spread"]["hedge_ratio"], 0)
        self.assertTrue(any("not a long-short pair" in w for w in res["warnings"]))
        text = json.dumps(res)
        self.assertNotIn("evidence of mean reversion (an asymptotic", text)
        self.assertIn("Not applicable: the hedge ratio is not positive", text)

    def test_positive_hedge_ratio_has_no_pair_warning(self):
        res = PS.analyse(copy.deepcopy(CASE_B))
        self.assertGreater(res["spread"]["hedge_ratio"], 0)
        self.assertFalse(any("not a long-short pair" in w for w in res["warnings"]))

    def test_half_life_longer_than_lookback_warns(self):
        payload = json.loads(
            (SKILL_DIR / "SKILL.md")
            .read_text(encoding="utf-8")
            .split("```sh\n")[1]
            .split("\n```")[0]
            .split("<<'JSON'\n")[1]
            .split("\nJSON")[0]
        )
        payload["lookback"] = 2
        res = PS.analyse(payload)
        self.assertTrue(
            any("longer than the lookback" in w for w in res["warnings"]),
            res["warnings"],
        )

    def test_zero_variance_legs_return_nulls_with_warnings(self):
        flat_long = {
            "long": {"name": "Flat", "closes": [100, 100, 100, 100, 100]},
            "short": {"name": "Var", "closes": [50, 52, 49, 51, 50]},
            "gross_capital": 10000,
            "lookback": 3,
        }
        res = PS.analyse(flat_long)
        self.assertEqual(res["long"]["annualised_volatility_pct"], 0.0)
        self.assertIsNone(res["daily_log_return_correlation"])
        self.assertEqual(res["beta_long_on_short"]["beta"], 0.0)
        self.assertIsNone(res["spread"]["latest_zscore"])
        self.assertIsNone(res["spread"]["ar1_phi"])
        self.assertIsNone(res["spread"]["half_life_days"])
        self.assertIsNone(res["engle_granger"]["t_statistic"])
        self.assertIsNone(res["sizing"]["beta_neutral"])
        self.assertTrue(any("zero return variance" in w for w in res["warnings"]))

        # Zero variance in the short prices makes the log-price hedge ratio undefined.
        with self.assertRaises(ValueError):
            PS.analyse({
                "long": {"name": "A", "closes": [100, 110, 99, 108, 105]},
                "short": {"name": "B", "closes": [50, 50, 50, 50, 50]},
                "gross_capital": 10000,
            })

        # Zero variance market returns yields null market betas plus warnings.
        flat_market = copy.deepcopy(CASE_A)
        flat_market["market"] = {"name": "FlatMkt", "closes": [100] * 5}
        res = PS.analyse(flat_market)
        self.assertEqual(res["market_betas"], {"long": None, "short": None})
        self.assertIsNone(res["sizing"]["market_beta_neutral"])
        self.assertTrue(any("Market beta undefined" in w for w in res["warnings"]))

    def test_validation_errors_exit_nonzero_with_clear_message(self):
        base = copy.deepcopy(CASE_A)
        patches = [
            ("unequal lengths", {**base, "short": {"name": "B", "closes": [50, 52, 49, 51]}}),
            ("zero price", {**base, "long": {"name": "A", "closes": [100, 0, 99, 108, 105]}}),
            ("negative price", {**base, "short": {"name": "B", "closes": [50, -52, 49, 51, 50]}}),
            ("missing gross", {k: v for k, v in base.items() if k != "gross_capital"}),
            ("missing long", {k: v for k, v in base.items() if k != "long"}),
            ("empty name", {**base, "long": {"name": " ", "closes": [100, 110, 99, 108, 105]}}),
            ("unknown top field", {**base, "currency": "USD"}),
            ("unknown leg field", {**base, "long": {"name": "A", "closes": [100, 110, 99, 108, 105], "borrow_annual_pct": 1}}),
            ("negative borrow", {**base, "short": {"name": "B", "closes": [50, 52, 49, 51, 50], "borrow_annual_pct": -1}}),
            ("negative dividend", {**base, "long": {"name": "A", "closes": [100, 110, 99, 108, 105], "dividend_yield_pct": -0.1}}),
            ("zero gross", {**base, "gross_capital": 0}),
            ("negative gross", {**base, "gross_capital": -100}),
            ("lookback too small", {**base, "lookback": 1}),
            ("lookback too large", {**base, "lookback": 10}),
            ("lookback float", {**base, "lookback": 3.5}),
            ("market length mismatch", {**base, "market": {"name": "M", "closes": [100, 101, 102, 103]}}),
            ("single observation", {**base, "long": {"name": "A", "closes": [100]}, "short": {"name": "B", "closes": [50]}}),
            ("two observations", {**base, "long": {"name": "A", "closes": [100, 110]}, "short": {"name": "B", "closes": [50, 52]}}),
            ("non-numeric close", {**base, "long": {"name": "A", "closes": [100, "x", 99, 108, 105]}}),
            ("bool close", {**base, "long": {"name": "A", "closes": [100, True, 99, 108, 105]}}),
            ("nan close", {**base, "long": {"name": "A", "closes": [100, float("nan"), 99, 108, 105]}}),
            ("inf gross", {**base, "gross_capital": float("inf")}),
            ("bad json", "{not json"),
            ("not object", "[1, 2, 3]"),
        ]
        for label, payload in patches:
            with self.subTest(label=label):
                outcome = self.run_cli(payload)
                self.assertNotEqual(outcome.returncode, 0, label)
                self.assertIn("Invalid input", outcome.stderr)
                self.assertEqual(outcome.stdout, "")

    def test_file_path_argument_and_stdin_match(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(CASE_A, handle)
            path = handle.name
        try:
            from_file = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), path],
                text=True,
                capture_output=True,
                check=True,
            )
            from_stdin = self.run_cli(CASE_A)
            self.assertEqual(json.loads(from_file.stdout), json.loads(from_stdin.stdout))
        finally:
            Path(path).unlink()

    def test_critical_values_are_reported(self):
        res = PS.analyse(copy.deepcopy(CASE_A))
        self.assertEqual(
            res["engle_granger"]["critical_values"],
            {"1pct": -3.896, "5pct": -3.336, "10pct": -3.046},
        )
        # Sanity check the half-life formula on a hand-computed phi.
        phi = 0.5
        self.assertAlmostEqual(-math.log(2) / math.log(phi), 1.0)


if __name__ == "__main__":
    unittest.main()
