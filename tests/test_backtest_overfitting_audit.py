import importlib.util
import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "backtest-overfitting-audit"
SCRIPT_PATH = SKILL_DIR / "scripts" / "sharpe_audit.py"
SKILL_MD = SKILL_DIR / "SKILL.md"
EXAMPLE_MD = SKILL_DIR / "references" / "example.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("sharpe_audit", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


AUDIT = _load_module()


class BacktestOverfittingAuditTest(unittest.TestCase):
    def run_cli(self, payload_text, cwd=SKILL_DIR):
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input=payload_text,
            text=True,
            capture_output=True,
            cwd=str(cwd),
        )

    def test_normal_cdf_and_inv_cdf_precision(self):
        self.assertAlmostEqual(AUDIT.normal_cdf(0.0), 0.5, places=15)
        self.assertAlmostEqual(AUDIT.normal_inv_cdf(0.5), 0.0, places=15)
        self.assertAlmostEqual(AUDIT.normal_inv_cdf(0.95), 1.6448536269514722, places=14)
        self.assertAlmostEqual(AUDIT.normal_inv_cdf(0.975), 1.959963984540054, places=14)
        for p in [1e-6, 0.001, 0.025, 0.25, 0.5, 0.75, 0.975, 0.999, 1.0 - 1e-6]:
            z = AUDIT.normal_inv_cdf(p)
            self.assertAlmostEqual(AUDIT.normal_cdf(z), p, places=14)
            self.assertAlmostEqual(AUDIT.normal_cdf(-z), 1.0 - p, places=14)
        for bad_p in [0.0, 1.0, -0.1, 1.1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                AUDIT.normal_inv_cdf(bad_p)
        for bad_x in [float("nan"), float("inf"), float("-inf")]:
            with self.assertRaises(ValueError):
                AUDIT.normal_cdf(bad_x)

    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        skill_text = SKILL_MD.read_text(encoding="utf-8")
        example_text = EXAMPLE_MD.read_text(encoding="utf-8")

        cmd_match = re.search(r"```sh\n(.*?)\n```", skill_text, re.DOTALL)
        self.assertIsNotNone(cmd_match, "SKILL.md must include a copy-pasteable shell block")
        shell_cmd = cmd_match.group(1)

        out_match = re.search(
            r"## Script output\s+```json\n(.*?)\n```", example_text, re.DOTALL
        )
        self.assertIsNotNone(out_match, "example.md must include a Script output JSON block")
        expected_stdout = out_match.group(1) + "\n"

        proc = subprocess.run(
            ["/bin/sh", "-c", shell_cmd],
            cwd=str(SKILL_DIR),
            text=True,
            capture_output=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, expected_stdout)

        data = json.loads(proc.stdout)
        self.assertEqual(data["input_mode"], "returns")
        self.assertEqual(data["observations"], 24)
        self.assertEqual(data["periods_per_year"], 12)
        self.assertEqual(data["num_trials"], 40)
        self.assertEqual(data["sharpe_per_period"], 0.401526)
        self.assertEqual(data["annualized_sharpe_iid"], 1.390928)
        self.assertEqual(data["skewness"], -1.96959)
        self.assertEqual(data["kurtosis_raw"], 5.523334)
        self.assertEqual(data["sharpe_variance_factor"], 1.973159)
        self.assertEqual(data["sharpe_std_error_per_period"], 0.292898)
        self.assertEqual(data["benchmark_sharpe_per_period"], 0.144338)
        self.assertEqual(data["benchmark_annualized_sharpe"], 0.5)
        self.assertEqual(data["psr"], 0.81005)
        self.assertEqual(data["psr_vs_zero"], 0.914793)
        self.assertEqual(data["min_trl_periods"], 81.71)
        self.assertEqual(data["min_trl_years"], 6.81)
        self.assertEqual(data["trial_sharpe_variance_per_period"], 0.03)
        self.assertEqual(data["trial_annualized_sharpe_variance"], 0.36)
        self.assertEqual(data["trial_sharpe_variance_source"], "user_supplied")
        self.assertEqual(data["expected_max_sharpe_per_period"], 0.379229)
        self.assertEqual(data["expected_max_sharpe_annualized"], 1.313688)
        self.assertEqual(data["dsr"], 0.530341)
        self.assertEqual(data["lag1_autocorrelation"], 0.470467)
        self.assertEqual(data["lo_ar1_scaling_factor"], 2.192071)
        self.assertEqual(data["lo_ar1_annualized_sharpe"], 0.880174)
        self.assertEqual(
            data["drawdown"],
            {
                "max_drawdown": -0.099448,
                "max_drawdown_peak_to_trough_periods": 2,
                "max_drawdown_duration_periods": 8,
                "max_drawdown_recovered": True,
                "longest_underwater_periods": 7,
            },
        )

    def test_bailey_lopez_de_prado_2014_published_example(self):
        # Bailey & Lopez de Prado (2014), JPM 40(5), numerical example:
        # SR_ann = 2.5 over T = 1250 daily obs (q = 250), skew = -3, raw kurt = 10,
        # V_ann = 0.5 across N = 100 trials -> SR0_ann ~= 1.7894, DSR ~= 0.9004.
        # At N = 1000 trials -> SR0_ann ~= 2.3017, DSR ~= 0.6399.
        sr_per = 2.5 / math.sqrt(250.0)
        res_100 = AUDIT.audit_backtest(
            {
                "sharpe_per_period": sr_per,
                "observations": 1250,
                "skewness": -3.0,
                "kurtosis": 10.0,
                "periods_per_year": 250,
                "num_trials": 100,
                "trial_annualized_sharpe_variance": 0.5,
            }
        )
        self.assertEqual(res_100["input_mode"], "summary")
        self.assertAlmostEqual(res_100["annualized_sharpe_iid"], 2.5, places=6)
        self.assertAlmostEqual(res_100["expected_max_sharpe_annualized"], 1.789406, places=6)
        self.assertAlmostEqual(res_100["expected_max_sharpe_per_period"], 0.113172, places=6)
        self.assertAlmostEqual(res_100["dsr"], 0.900397, places=6)
        self.assertIsNone(res_100["drawdown"])
        self.assertIsNone(res_100["lag1_autocorrelation"])
        self.assertIn("Lo 2002", res_100["autocorrelation_warning"])

        # Equivalent per-period trial variance V_per = 0.5 / 250 = 0.002 matches identically
        res_per = AUDIT.audit_backtest(
            {
                "sharpe_per_period": sr_per,
                "observations": 1250,
                "skewness": -3.0,
                "kurtosis": 10.0,
                "periods_per_year": 250,
                "num_trials": 100,
                "trial_sharpe_variance_per_period": 0.002,
            }
        )
        self.assertEqual(res_per["dsr"], res_100["dsr"])

        res_1000 = AUDIT.audit_backtest(
            {
                "sharpe_per_period": sr_per,
                "observations": 1250,
                "skewness": -3.0,
                "kurtosis": 10.0,
                "periods_per_year": 250,
                "num_trials": 1000,
                "trial_annualized_sharpe_variance": 0.5,
            }
        )
        self.assertAlmostEqual(res_1000["expected_max_sharpe_annualized"], 2.301718, places=6)
        self.assertAlmostEqual(res_1000["dsr"], 0.639915, places=6)

    def test_hand_computed_closed_form_normal_case(self):
        # Exact closed-form hand computation:
        # sr_per = 0.5, benchmark = 0.0, T = 37 (sqrt(T-1) = 6), skew = 0, raw kurt = 3,
        # q = 12, N = 1 -> V_factor = 1 + (2/4)*(0.25) = 9/8 = 1.125,
        # SE = sqrt(1.125 / 36) = sqrt(1/32) = 1 / (4*sqrt(2)),
        # z = 0.5 / SE = 2*sqrt(2) = 2.8284271247..., PSR = Phi(2*sqrt(2)) = 0.997661,
        # MinTRL_95 = 1 + 1.125 * (1.64485362695 / 0.5)^2 = 13.17,
        # N = 1 -> expected_max = 0.0 and DSR = PSR(0).
        res = AUDIT.audit_backtest(
            {
                "sharpe_per_period": 0.5,
                "observations": 37,
                "skewness": 0.0,
                "kurtosis": 3.0,
                "periods_per_year": 12,
                "num_trials": 1,
            }
        )
        self.assertEqual(res["sharpe_variance_factor"], 1.125)
        self.assertAlmostEqual(res["sharpe_std_error_per_period"], 1.0 / (4.0 * math.sqrt(2.0)), places=6)
        self.assertAlmostEqual(res["annualized_sharpe_iid"], 0.5 * math.sqrt(12.0), places=6)
        self.assertEqual(res["psr"], 0.997661)
        self.assertEqual(res["dsr"], 0.997661)
        self.assertEqual(res["expected_max_sharpe_per_period"], 0.0)
        self.assertEqual(res["expected_max_sharpe_annualized"], 0.0)
        self.assertEqual(res["min_trl_periods"], 13.17)
        self.assertEqual(res["min_trl_years"], 1.1)

    def test_hand_computed_five_period_returns_with_rf_and_default_trial_var(self):
        # returns = [0.10, -0.20, -0.10, 0.25, 0.20], rf = 0.01, q = 4, N = 10
        # Exact hand moments:
        # mean = 0.05, excess_mean = 0.04, SS = 0.15, sample_var = 0.0375,
        # m2 = 0.03, m3 = -0.0015 -> skew = -sqrt(3)/6,
        # m4 = 0.001305 -> raw kurt = 1.45 exactly,
        # lag1_ac = 0.025 / 0.15 = 1/6 exactly,
        # drawdown: W = [1.0, 1.1, 0.88, 0.792, 0.99, 1.188] -> max_dd = -0.28,
        # peak_to_trough = 2, peak_to_recovery = 4, recovered = True, longest_underwater = 3,
        # default trial variance per period = 1 / (5 - 1) = 0.25 (annualized = 1.0).
        res = AUDIT.audit_backtest(
            {
                "returns": [0.10, -0.20, -0.10, 0.25, 0.20],
                "risk_free_rate_per_period": 0.01,
                "periods_per_year": 4,
                "num_trials": 10,
            }
        )
        expected_sr_per = 0.04 / math.sqrt(0.0375)
        self.assertAlmostEqual(res["sharpe_per_period"], expected_sr_per, places=6)
        self.assertAlmostEqual(res["annualized_sharpe_iid"], expected_sr_per * 2.0, places=6)
        self.assertAlmostEqual(res["skewness"], -math.sqrt(3.0) / 6.0, places=6)
        self.assertEqual(res["kurtosis_raw"], 1.45)
        self.assertAlmostEqual(res["lag1_autocorrelation"], 1.0 / 6.0, places=6)
        self.assertEqual(res["trial_sharpe_variance_source"], "null_iid_lower_bound")
        self.assertEqual(res["trial_sharpe_variance_per_period"], 0.25)
        self.assertEqual(res["trial_annualized_sharpe_variance"], 1.0)
        self.assertEqual(
            res["drawdown"],
            {
                "max_drawdown": -0.28,
                "max_drawdown_peak_to_trough_periods": 2,
                "max_drawdown_duration_periods": 4,
                "max_drawdown_recovered": True,
                "longest_underwater_periods": 3,
            },
        )

    def test_lo_2002_ar1_scaling_directions(self):
        # Lo (2002) AR(1) exact values for q = 12:
        # For rho = 0.5: sum_{k=1}^{11} (12-k)*2^-k = 10 + 2^-11,
        # denom = 12 + 2*(10 + 2^-11) = 32769/1024, eta = 12 / sqrt(32769/1024) = 384 / sqrt(32769).
        self.assertAlmostEqual(AUDIT.lo_ar1_scaling_factor(0.0, 12), math.sqrt(12.0), places=12)
        eta_pos = AUDIT.lo_ar1_scaling_factor(0.5, 12)
        self.assertAlmostEqual(eta_pos, 384.0 / math.sqrt(32769.0), places=12)
        self.assertLess(eta_pos, math.sqrt(12.0))
        eta_neg = AUDIT.lo_ar1_scaling_factor(-0.25, 12)
        self.assertGreater(eta_neg, math.sqrt(12.0))

        # Alternating returns have negative lag-1 autocorrelation -> Lo Sharpe > i.i.d. Sharpe
        alt_res = AUDIT.audit_backtest(
            {
                "returns": [0.04, -0.01, 0.04, -0.01, 0.04, -0.01, 0.04, -0.01],
                "periods_per_year": 12,
                "num_trials": 1,
            }
        )
        self.assertLess(alt_res["lag1_autocorrelation"], 0.0)
        self.assertGreater(alt_res["lo_ar1_annualized_sharpe"], alt_res["annualized_sharpe_iid"])

    def test_edge_cases_benchmark_drawdowns_and_small_samples(self):
        # Observed Sharpe <= benchmark -> MinTRL is None and PSR <= 0.5
        eq_res = AUDIT.audit_backtest(
            {
                "sharpe_per_period": 0.2,
                "benchmark_sharpe_per_period": 0.2,
                "observations": 30,
                "skewness": 0.0,
                "kurtosis": 3.0,
                "periods_per_year": 12,
                "num_trials": 1,
            }
        )
        self.assertEqual(eq_res["psr"], 0.5)
        self.assertIsNone(eq_res["min_trl_periods"])
        self.assertIsNone(eq_res["min_trl_years"])

        below_res = AUDIT.audit_backtest(
            {
                "sharpe_per_period": 0.1,
                "benchmark_sharpe_per_period": 0.2,
                "observations": 30,
                "skewness": 0.0,
                "kurtosis": 3.0,
                "periods_per_year": 12,
                "num_trials": 1,
            }
        )
        self.assertLess(below_res["psr"], 0.5)
        self.assertIsNone(below_res["min_trl_periods"])

        # Unrecovered drawdown
        unrec = AUDIT.max_drawdown_metrics([0.10, -0.25, 0.05])
        self.assertAlmostEqual(unrec["max_drawdown"], -0.25, places=12)
        self.assertEqual(unrec["max_drawdown_peak_to_trough_periods"], 1)
        self.assertEqual(unrec["max_drawdown_duration_periods"], 2)
        self.assertFalse(unrec["max_drawdown_recovered"])
        self.assertEqual(unrec["longest_underwater_periods"], 2)

        # Zero drawdown (monotonically non-negative returns)
        zero_dd = AUDIT.max_drawdown_metrics([0.01, 0.02, 0.0, 0.03])
        self.assertEqual(
            zero_dd,
            {
                "max_drawdown": 0.0,
                "max_drawdown_peak_to_trough_periods": 0,
                "max_drawdown_duration_periods": 0,
                "max_drawdown_recovered": True,
                "longest_underwater_periods": 0,
            },
        )

        # Boundary return = -1.0 (-100% wipeout)
        wipe = AUDIT.max_drawdown_metrics([0.10, -1.0, 0.50])
        self.assertEqual(wipe["max_drawdown"], -1.0)
        self.assertFalse(wipe["max_drawdown_recovered"])

        # Minimum sample size T = 2 and non-integer periods_per_year
        tiny = AUDIT.audit_backtest(
            {
                "returns": [0.02, -0.01],
                "periods_per_year": 12.5,
                "num_trials": 2,
            }
        )
        self.assertEqual(tiny["observations"], 2)
        self.assertIsNone(tiny["lag1_autocorrelation"])
        self.assertIsNone(tiny["lo_ar1_annualized_sharpe"])

    def test_cli_file_path_argument(self):
        payload = {
            "sharpe_per_period": 0.5,
            "observations": 37,
            "skewness": 0.0,
            "kurtosis": 3.0,
            "periods_per_year": 12,
            "num_trials": 1,
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(payload, handle)
            tmp_path = Path(handle.name)
        try:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["psr"], 0.997661)
        finally:
            tmp_path.unlink(missing_ok=True)

    def test_validation_error_paths(self):
        valid_summary = {
            "sharpe_per_period": 0.3,
            "observations": 36,
            "skewness": -0.5,
            "kurtosis": 4.0,
            "periods_per_year": 12,
            "num_trials": 10,
        }
        invalid_payloads = [
            [],
            42,
            {**valid_summary, "unknown_key": 1},
            {k: v for k, v in valid_summary.items() if k != "periods_per_year"},
            {k: v for k, v in valid_summary.items() if k != "num_trials"},
            {"periods_per_year": 12, "num_trials": 5},
            {**valid_summary, "returns": [0.01, 0.02, -0.01]},
            {k: v for k, v in valid_summary.items() if k != "kurtosis"},
            {**valid_summary, "risk_free_rate_per_period": 0.001},
            {
                **valid_summary,
                "benchmark_sharpe_per_period": 0.1,
                "benchmark_annualized_sharpe": 0.5,
            },
            {
                **valid_summary,
                "trial_sharpe_variance_per_period": 0.01,
                "trial_annualized_sharpe_variance": 0.12,
            },
            {**valid_summary, "observations": 1},
            {**valid_summary, "observations": 36.5},
            {"returns": [0.02], "periods_per_year": 12, "num_trials": 1},
            {"returns": "not-a-list", "periods_per_year": 12, "num_trials": 1},
            {"returns": [0.01, 0.01, 0.01], "periods_per_year": 12, "num_trials": 1},
            {"returns": [0.02, -1.05, 0.03], "periods_per_year": 12, "num_trials": 1},
            {**valid_summary, "kurtosis": 0.0},
            {**valid_summary, "kurtosis": 0.99},
            # Impossible moment combination yielding V_factor = 1 - 4 + 1 = -2 <= 0
            {**valid_summary, "sharpe_per_period": 2.0, "skewness": 2.0, "kurtosis": 2.0},
            {**valid_summary, "periods_per_year": 0},
            {**valid_summary, "periods_per_year": -12},
            {**valid_summary, "num_trials": 0},
            {**valid_summary, "num_trials": 10.5},
            {**valid_summary, "num_trials": True},
            {**valid_summary, "trial_sharpe_variance_per_period": 0.0},
            {**valid_summary, "trial_annualized_sharpe_variance": -0.1},
            {**valid_summary, "confidence_level": 0.5},
            {**valid_summary, "confidence_level": 1.0},
            {**valid_summary, "sharpe_per_period": True},
            {**valid_summary, "sharpe_per_period": float("nan")},
            {**valid_summary, "sharpe_per_period": float("inf")},
            {"returns": [1e100, -1e100, 0.0], "periods_per_year": 12, "num_trials": 1},
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises((ValueError, OverflowError)):
                    AUDIT.audit_backtest(payload)

        # CLI invalid inputs (empty stdin, bad JSON, missing file, too many args, NaN)
        for bad_stdin in ["", "{not json", '{"periods_per_year":0,"num_trials":1}']:
            outcome = self.run_cli(bad_stdin)
            self.assertNotEqual(outcome.returncode, 0)
            self.assertEqual(outcome.stdout, "")
            self.assertIn("Invalid input:", outcome.stderr)

        missing = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "/nonexistent/path/to/file.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("Invalid input:", missing.stderr)

        too_many = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "a.json", "b.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(too_many.returncode, 0)
        self.assertIn("Invalid input:", too_many.stderr)


if __name__ == "__main__":
    unittest.main()
