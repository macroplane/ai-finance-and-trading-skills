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
SKILL_DIR = REPO / "skills" / "event-study"
SCRIPT_PATH = SKILL_DIR / "scripts" / "event_study.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("event_study", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


ES = _load_module()


def market_model_case():
    """32 estimation obs, beta=2, alpha=0.001, residual s=0.005 exactly.

    Estimation market returns: 16 x +0.01 and 16 x -0.01 (mean 0, Sxx=0.0032).
    Residuals: in the +0.01 group 7 x +0.005, 7 x -0.005, 2 zeros; in the
    -0.001 group 8 x +0.005, 8 x -0.005. Sum eps=0 and sum x*eps=0, so OLS
    recovers alpha=0.001 and beta=2. SSE = 30 * 0.005^2 = 0.00075; df = 30;
    s^2 = 0.000025, s = 0.005.
    Event market returns [-1,0,+1] = [+0.01, +0.02, -0.01]; raw stock returns
    [+0.015, +0.06, -0.005] give ARs [-0.006, +0.019, +0.014], CAR=0.027.
    """
    plus = [0.005] * 7 + [-0.005] * 7 + [0.0, 0.0]
    minus = [0.005] * 8 + [-0.005] * 8
    eps = plus + minus
    market_est = [0.01] * 16 + [-0.01] * 16
    stock_est = [round(0.001 + 2 * x + e, 10) for x, e in zip(market_est, eps)]
    event_market = [0.01, 0.02, -0.01]
    event_stock = [0.015, 0.06, -0.005]
    return {
        "label": "hand market model",
        "event_index": 33,
        "estimation_window": [-33, -2],
        "event_window": [-1, 1],
        "model": "market_model",
        "stock_returns": stock_est + event_stock,
        "market_returns": market_est + event_market,
    }


def market_adjusted_case(label="hand market adjusted", event_diffs=None, date=None):
    """31 estimation obs with diffs 15 x +0.002, 15 x -0.002, 1 x 0.

    Sample std of diffs = sqrt(30*0.002^2 / 30) = 0.002 exactly.
    """
    diffs = [0.002] * 15 + [-0.002] * 15 + [0.0]
    market_est = [0.001] * 31
    stock_est = [round(m + d, 10) for m, d in zip(market_est, diffs)]
    if event_diffs is None:
        event_diffs = [0.03, -0.01, 0.004]
    event_market = [0.01, -0.02, 0.005]
    event_stock = [round(m + d, 10) for m, d in zip(event_market, event_diffs)]
    event = {
        "label": label,
        "event_index": 32,
        "estimation_window": [-32, -2],
        "event_window": [-1, 1],
        "model": "market_adjusted",
        "stock_returns": stock_est + event_stock,
        "market_returns": market_est + event_market,
    }
    if date is not None:
        event["date"] = date
    return event


NORTHWIND = {
    "events": [
        {
            "label": "Northwind Components Q2 contract award",
            "date": "2025-03-12",
            "event_index": 36,
            "estimation_window": [-36, -2],
            "event_window": [-1, 1],
            "model": "market_model",
            "stock_returns": [
                0.018, -0.0059, -0.0022, -0.016, 0.0206, 0.0031, -0.0021, -0.0045,
                -0.0122, 0.0028, 0.0111, -0.0082, 0.0087, 0.007, 0.0034, -0.0019,
                -0.0351, -0.0071, -0.0158, 0.0115, 0.0053, 0.0355, -0.0044, 0.0112,
                -0.0104, 0.0216, -0.0051, 0.013, 0.015, -0.0122, -0.0003, -0.0137,
                0.0069, -0.0087, 0.0193, -0.021, 0.0829, 0.0092,
            ],
            "market_returns": [
                0.0043, 0.0113, -0.008, -0.0103, 0.0039, -0.0057, -0.0158, -0.0041,
                -0.0057, 0.0134, 0.0022, -0.0121, 0.0019, 0.0126, -0.0007, -0.0082,
                -0.0075, -0.0057, -0.0025, -0.005, 0.0048, 0.0159, -0.0047, 0.003,
                -0.008, 0.0127, -0.0044, 0.0024, 0.0084, -0.0143, 0.0074, -0.009,
                0.004, -0.0026, 0.0148, 0.0006, 0.0032, 0.0005,
            ],
        },
        {
            "label": "Northwind Components guidance cut",
            "date": "2025-09-17",
            "event_index": 36,
            "estimation_window": [-36, -2],
            "event_window": [-1, 1],
            "model": "market_model",
            "stock_returns": [
                0.0161, 0.011, -0.0249, 0.001, -0.0029, -0.009, 0.0031, 0.0133,
                -0.01, 0.0015, -0.0391, -0.0365, 0.0228, -0.0031, 0.0118, -0.0085,
                -0.0053, -0.0024, -0.0081, 0.0069, -0.0351, 0.0122, 0.0228, -0.0012,
                -0.0064, 0.0126, -0.0067, -0.0054, -0.0061, -0.0233, 0.0045, -0.0333,
                -0.021, 0.027, 0.0009, -0.0054, -0.0494, -0.0136,
            ],
            "market_returns": [
                0.0068, 0.0025, -0.0174, -0.0103, 0.0027, 0.0093, 0.0192, 0.0006,
                0.0092, 0.001, -0.0233, -0.0104, 0.0048, -0.0013, -0.0056, 0.0029,
                -0.0096, -0.0083, 0.0114, -0.0074, -0.003, -0.001, 0.0051, 0.0018,
                -0.0125, 0.0016, 0.0085, -0.0062, -0.0069, -0.0226, 0.0058, -0.0138,
                -0.0118, -0.001, -0.0013, 0.0028, -0.0116, 0.0018,
            ],
        },
    ]
}


class EventStudyTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        result = ES.analyze(copy.deepcopy(NORTHWIND))
        first, second = result["events"]

        self.assertEqual(first["alpha"], 0.001728)
        self.assertEqual(first["beta"], 1.086251)
        self.assertEqual(first["residual_std"], 0.010172)
        self.assertEqual(first["abnormal_returns"][0]["abnormal_return"], -0.02338)
        self.assertEqual(first["abnormal_returns"][1]["abnormal_return"], 0.077696)
        self.assertEqual(first["abnormal_returns"][2]["abnormal_return"], 0.006929)
        self.assertEqual(first["car"], 0.061246)
        self.assertEqual(first["raw_car"], 0.0711)
        self.assertEqual(first["car_std_error_simple"], 0.017618)
        self.assertEqual(first["car_std_error_corrected"], 0.018389)
        self.assertEqual(first["t_stat"], 3.476228)
        self.assertTrue(first["significant_5pct"])
        self.assertEqual(first["t_stat_corrected"], 3.330627)

        self.assertEqual(second["alpha"], -0.001264)
        self.assertEqual(second["beta"], 0.950988)
        self.assertEqual(second["residual_std"], 0.014509)
        self.assertEqual(second["car"], -0.057951)
        self.assertEqual(second["raw_car"], -0.0684)
        self.assertEqual(second["car_std_error_simple"], 0.02513)
        self.assertEqual(second["car_std_error_corrected"], 0.026185)
        self.assertEqual(second["t_stat"], -2.306038)
        self.assertTrue(second["significant_5pct"])

        self.assertEqual(result["cross_sectional"]["mean_car"], 0.001647)
        self.assertEqual(result["cross_sectional"]["std_dev_car"], 0.084284)
        self.assertEqual(result["cross_sectional"]["std_error"], 0.059598)
        self.assertEqual(result["cross_sectional"]["t_stat"], 0.027643)
        self.assertFalse(result["cross_sectional"]["significant_5pct"])
        self.assertEqual(result["cross_sectional"]["share_positive"], 0.5)
        self.assertEqual(len(result["warnings"]), 4)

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

    def test_hand_market_model_ols_car_and_mackinlay_correction(self):
        result = ES.analyze({"events": [market_model_case()]})
        event = result["events"][0]
        self.assertEqual(event["alpha"], 0.001)
        self.assertEqual(event["beta"], 2.0)
        self.assertEqual(event["residual_std"], 0.005)
        self.assertEqual(event["estimation_observations"], 32)
        self.assertEqual([row["abnormal_return"] for row in event["abnormal_returns"]],
                         [-0.006, 0.019, 0.014])
        self.assertEqual(event["car"], 0.027)
        self.assertEqual(event["raw_car"], 0.07)
        # se_simple = 0.005 * sqrt(3) = 0.008660254 -> 0.00866
        self.assertEqual(event["car_std_error_simple"], 0.00866)
        # Var = 0.005^2 * (3 + 9/32 + 0.02^2/0.0032) = 0.00008515625
        # se_corrected = sqrt(0.00008515625) = 0.009227 -> 0.009228
        self.assertEqual(event["car_std_error_corrected"], 0.009228)
        # t = 0.027 / 0.005*sqrt(3) = 3.117691...; corrected 2.925873...
        self.assertEqual(event["t_stat"], 3.117691)
        self.assertEqual(event["t_stat_corrected"], 2.925873)
        self.assertTrue(event["significant_5pct"])
        self.assertTrue(event["significant_5pct_corrected"])
        self.assertIsNone(result["cross_sectional"])
        self.assertTrue(any("fewer than 100" in w for w in result["warnings"]))

    def test_hand_market_adjusted_model_and_cross_section(self):
        first = market_adjusted_case(
            "event one", event_diffs=[0.03, -0.01, 0.004], date="2025-01-15"
        )
        second = market_adjusted_case(
            "event two", event_diffs=[-0.02, 0.006, 0.010], date="2025-06-10"
        )
        result = ES.analyze({"events": [first, second]})
        ev1, ev2 = result["events"]
        self.assertIsNone(ev1["alpha"])
        self.assertIsNone(ev1["beta"])
        self.assertEqual(ev1["residual_std"], 0.002)
        self.assertEqual([row["abnormal_return"] for row in ev1["abnormal_returns"]],
                         [0.03, -0.01, 0.004])
        self.assertEqual(ev1["car"], 0.024)
        # raw_car = stock returns 0.04 + (-0.03) + 0.009 = 0.019
        self.assertEqual(ev1["raw_car"], 0.019)
        self.assertEqual(ev1["car_std_error_simple"], 0.003464)
        self.assertEqual(ev1["car_std_error_corrected"], 0.003464)
        self.assertEqual(ev1["t_stat"], 6.928203)
        self.assertEqual(ev2["car"], -0.004)

        cross = result["cross_sectional"]
        # mean=(0.024-0.004)/2=0.01; sd=0.019798989; se=0.014; t=0.714286
        self.assertEqual(cross["n_events"], 2)
        self.assertEqual(cross["mean_car"], 0.01)
        self.assertEqual(cross["std_dev_car"], 0.019799)
        self.assertEqual(cross["std_error"], 0.014)
        self.assertEqual(cross["t_stat"], 0.714286)
        self.assertFalse(cross["significant_5pct"])
        self.assertEqual(cross["share_positive"], 0.5)
        self.assertTrue(any("fewer than 10 events" in w for w in result["warnings"]))
        self.assertTrue(any("independent" in w for w in result["warnings"]))
        self.assertFalse(any("overlap in calendar time" in w for w in result["warnings"]))

    def test_overlap_detection_and_missing_date_warning(self):
        event_a = market_adjusted_case("day one", date="2025-01-15")
        event_b = market_adjusted_case("day two", date="2025-01-16")
        result = ES.analyze({"events": [event_a, event_b]})
        self.assertTrue(
            any(
                "overlap in calendar time" in w and "day one" in w and "day two" in w
                for w in result["warnings"]
            )
        )

        event_b.pop("date")
        result = ES.analyze({"events": [event_a, event_b]})
        self.assertTrue(
            any("no date supplied" in w and "day two" in w for w in result["warnings"])
        )
        self.assertFalse(any("overlap in calendar time" in w for w in result["warnings"]))

    def test_beta_outside_range_warning(self):
        event = market_model_case()
        # Replace estimation residuals with beta=4: stock = 0.001 + 4*market + eps.
        market_est = event["market_returns"][:32]
        eps = [0.005 if i % 2 == 0 else -0.005 for i in range(32)]
        event["stock_returns"][:32] = [0.001 + 4 * m + e for m, e in zip(market_est, eps)]
        result = ES.analyze({"events": [event]})
        self.assertEqual(result["events"][0]["beta"], 4.0)
        self.assertTrue(
            any("outside the range -1 to 3" in w for w in result["warnings"])
        )

    def test_zero_residual_and_zero_cross_sectional_variance_give_null_t(self):
        # Perfect linear fit over estimation and event windows -> s=0.
        event = market_model_case()
        market_all = event["market_returns"]
        event["stock_returns"] = [0.001 + 2 * m for m in market_all]
        result = ES.analyze({"events": [event]})
        self.assertEqual(result["events"][0]["residual_std"], 0.0)
        self.assertIsNone(result["events"][0]["t_stat"])
        self.assertIsNone(result["events"][0]["significant_5pct"])
        self.assertTrue(
            any("residual standard deviation is zero" in w for w in result["warnings"])
        )

        # Two identical events: cross-sectional standard error is zero.
        single = market_adjusted_case("same A", date="2025-01-15")
        twin = market_adjusted_case("same B", date="2025-06-10")
        result = ES.analyze({"events": [single, twin]})
        self.assertEqual(result["cross_sectional"]["std_error"], 0.0)
        self.assertIsNone(result["cross_sectional"]["t_stat"])
        self.assertIsNone(result["cross_sectional"]["significant_5pct"])
        self.assertTrue(
            any("cross-sectional standard error is zero" in w for w in result["warnings"])
        )

    def test_validation_errors(self):
        base = market_adjusted_case()
        cases = [
            ("not a dict", []),
            ("missing events", {}),
            ("extra top key", {"events": [base], "model": "market_model"}),
            ("empty events", {"events": []}),
            ("missing field", {"events": [{k: v for k, v in base.items() if k != "label"}]}),
            ("unknown field", {"events": [{**base, "extra": 1}]}),
            ("empty label", {"events": [{**base, "label": "  "}]}),
            ("misaligned", {"events": [{**base, "stock_returns": base["stock_returns"][:-1]}]}),
            ("below -100%", {"events": [{**base,
                "stock_returns": [-1.01] + base["stock_returns"][1:]}]}),
            ("nan return", {"events": [{**base,
                "stock_returns": [float("nan")] + base["stock_returns"][1:]}]}),
            ("string return", {"events": [{**base,
                "market_returns": ["0.01"] + base["market_returns"][1:]}]}),
            ("bool return", {"events": [{**base,
                "market_returns": [True] + base["market_returns"][1:]}]}),
            ("event index out of range", {"events": [{**base, "event_index": 999}]}),
            ("event index bool", {"events": [{**base, "event_index": True}]}),
            ("bad window", {"events": [{**base, "estimation_window": [-2, -32]}]}),
            ("bad window length", {"events": [{**base, "event_window": [-1]}]}),
            ("bad model", {"events": [{**base, "model": "fama_french"}]}),
            ("bad date", {"events": [{**base, "date": "2025-13-40"}]}),
            ("estimation overlaps event", {"events": [{**base,
                "estimation_window": [-32, -1]}]}),
            ("estimation ends after event day", {"events": [{**base,
                "estimation_window": [-32, 2], "event_window": [3, 4]}]}),
            ("estimation outside start", {"events": [{**base,
                "event_index": 20, "estimation_window": [-32, -2]}]}),
            ("estimation outside end", {"events": [{**base,
                "estimation_window": [-2, 30]}]}),
            ("event window outside", {"events": [{**base, "event_window": [-1, 5]}]}),
            ("too few observations", {"events": [{**base,
                "event_index": 30, "estimation_window": [-30, -2],
                "stock_returns": base["stock_returns"][:30] + [0.0, 0.0, 0.0],
                "market_returns": base["market_returns"][:30] + [0.0, 0.0, 0.0]}]}),
        ]
        for name, payload in cases:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    ES.analyze(payload)

    def test_zero_market_variance_is_error(self):
        event = market_adjusted_case()
        event["market_returns"] = [0.0] * len(event["market_returns"])
        event["model"] = "market_model"
        with self.assertRaises(ValueError) as ctx:
            ES.analyze({"events": [event]})
        self.assertIn("zero variance", str(ctx.exception))

    def test_cli_stdin_file_and_error_contract(self):
        payload = json.dumps({"events": [market_adjusted_case()]})
        stdin = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input=payload, text=True, capture_output=True,
        )
        self.assertEqual(stdin.returncode, 0)
        self.assertEqual(json.loads(stdin.stdout)["events"][0]["car"], 0.024)
        self.assertIsNone(stdin.stderr or None)

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write(payload)
            path = handle.name
        try:
            from_file = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), path],
                text=True, capture_output=True,
            )
        finally:
            Path(path).unlink()
        self.assertEqual(from_file.returncode, 0)
        self.assertEqual(from_file.stdout, stdin.stdout)

        bad = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input='{"events": [{"label": "x"}]}', text=True, capture_output=True,
        )
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout, "")
        self.assertEqual(len(bad.stderr.strip().splitlines()), 1)
        self.assertIn("Invalid event study input:", bad.stderr)

        nan_input = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input='{"events": [{"label":"x","stock_returns":[NaN],"market_returns":[0],"event_index":0}]}',
            text=True, capture_output=True,
        )
        self.assertNotEqual(nan_input.returncode, 0)
        self.assertEqual(nan_input.stdout, "")

        malformed = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)], input="{", text=True, capture_output=True
        )
        self.assertNotEqual(malformed.returncode, 0)
        self.assertEqual(malformed.stdout, "")


if __name__ == "__main__":
    unittest.main()
