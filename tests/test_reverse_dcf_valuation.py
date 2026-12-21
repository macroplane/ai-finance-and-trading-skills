import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "reverse-dcf-valuation"
SCRIPT_PATH = SKILL_DIR / "scripts" / "reverse_dcf.py"
SKILL_MD_PATH = SKILL_DIR / "SKILL.md"
EXAMPLE_MD_PATH = SKILL_DIR / "references" / "example.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("reverse_dcf", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


MOD = _load_module()

ALDERBROOK_INPUT = {
    "share_price": 48.0,
    "diluted_shares": 60.0,
    "net_debt": 320.0,
    "other_claims": 40.0,
    "base_revenue": 900.0,
    "fcf_margins": [0.12, 0.135, 0.15, 0.165, 0.18],
    "terminal_fcf_margin": 0.18,
    "discount_rate": 0.095,
    "forecast_years": 5,
    "terminal_growth": 0.03,
    "discounting": "year_end",
}


class ReverseDCFValuationTest(unittest.TestCase):
    def run_cli(self, payload_text: str, args=None):
        cmd = [sys.executable, str(SCRIPT_PATH)]
        if args:
            cmd.extend(args)
        return subprocess.run(
            cmd,
            input=payload_text if not args else None,
            text=True,
            capture_output=True,
            cwd=str(SKILL_DIR),
        )

    def test_worked_example_matches_skill_command_byte_for_byte(self):
        skill_text = SKILL_MD_PATH.read_text(encoding="utf-8")
        example_text = EXAMPLE_MD_PATH.read_text(encoding="utf-8")

        sh_block = skill_text.split("```sh\n", 1)[1].split("\n```", 1)[0]
        proc = subprocess.run(
            sh_block,
            shell=True,
            text=True,
            capture_output=True,
            cwd=str(SKILL_DIR),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

        expected_json_block = (
            example_text.split("## Exact script output\n\n```json\n", 1)[1]
            .split("\n```", 1)[0]
            + "\n"
        )
        self.assertEqual(proc.stdout, expected_json_block)

        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["implied_revenue_cagr"], 0.094848)
        self.assertEqual(parsed["implied_revenue_cagr_pct"], 9.48)
        self.assertEqual(parsed["valuation_bridge"]["market_cap"], 2880.0)
        self.assertEqual(parsed["valuation_bridge"]["enterprise_value"], 3240.0)
        self.assertEqual(parsed["valuation_bridge"]["equity_value_per_share"], 48.0)
        self.assertEqual(parsed["pv_explicit_fcf"], 674.7)
        self.assertEqual(parsed["terminal_fcf"], 262.5)
        self.assertEqual(parsed["terminal_value_undiscounted"], 4038.39)
        self.assertEqual(parsed["pv_terminal_value"], 2565.3)
        self.assertEqual(parsed["terminal_value_share_of_ev_pct"], 79.18)

    def test_hand_computed_single_year_closed_form_year_end_and_mid_year(self):
        # Single explicit year (N=1): Rev0=100, m=0.20, r=0.10, g_term=0.02,
        # net_debt=0, diluted_shares=10.
        # At g=0.10 (year_end):
        #   Rev1 = 110, FCF1 = 22, PV(FCF1) = 22/1.10 = 20.0
        #   FCF2 = 110 * 1.02 * 0.20 = 22.44
        #   TV1  = 22.44 / (0.10 - 0.02) = 280.50
        #   PV(TV) = 280.50 / 1.10 = 255.0
        #   EV = 275.0, Equity/share = 27.50, TV share = 255/275 = 51/55
        fwd = MOD.run_analysis(
            {
                "mode": "forward",
                "revenue_growth": 0.10,
                "share_price": 25.0,
                "diluted_shares": 10.0,
                "net_debt": 0.0,
                "base_revenue": 100.0,
                "fcf_margins": 0.20,
                "discount_rate": 0.10,
                "forecast_years": 1,
                "terminal_growth": 0.02,
                "discounting": "year_end",
            }
        )
        self.assertEqual(fwd["pv_explicit_fcf"], 20.0)
        self.assertEqual(fwd["terminal_fcf"], 22.44)
        self.assertEqual(fwd["terminal_value_undiscounted"], 280.5)
        self.assertEqual(fwd["pv_terminal_value"], 255.0)
        self.assertEqual(fwd["valuation_bridge"]["enterprise_value"], 275.0)
        self.assertEqual(fwd["valuation_bridge"]["equity_value_per_share"], 27.5)
        self.assertEqual(fwd["valuation_bridge"]["value_minus_price"], 2.5)
        self.assertEqual(fwd["valuation_bridge"]["value_vs_price_pct"], 10.0)
        self.assertAlmostEqual(fwd["terminal_value_share_of_ev"], 51.0 / 55.0, places=6)

        # Reverse mode at share_price=27.50 recovers g=0.10 exactly.
        rev = MOD.run_analysis(
            {
                "mode": "reverse",
                "share_price": 27.50,
                "diluted_shares": 10.0,
                "net_debt": 0.0,
                "base_revenue": 100.0,
                "fcf_margins": [0.20],
                "discount_rate": 0.10,
                "forecast_years": 1,
                "terminal_growth": 0.02,
                "discounting": "year_end",
            }
        )
        self.assertAlmostEqual(rev["implied_revenue_cagr"], 0.10, places=6)
        self.assertEqual(rev["implied_revenue_cagr_pct"], 10.0)

        # Mid-year discounting multiplies EV by sqrt(1 + r) = sqrt(1.10)
        # while keeping TV share unchanged (51/55).
        mid_fwd = MOD.evaluate_dcf(
            base_revenue=100.0,
            revenue_growth=0.10,
            fcf_margins=[0.20],
            terminal_fcf_margin=0.20,
            discount_rate=0.10,
            terminal_growth=0.02,
            diluted_shares=10.0,
            net_debt=0.0,
            discounting="mid_year",
        )
        factor = math.sqrt(1.10)
        self.assertAlmostEqual(mid_fwd["enterprise_value"], 275.0 * factor, places=10)
        self.assertAlmostEqual(mid_fwd["pv_explicit_fcf"], 20.0 * factor, places=10)
        self.assertAlmostEqual(mid_fwd["pv_terminal_value"], 255.0 * factor, places=10)
        self.assertAlmostEqual(
            mid_fwd["terminal_value_share_of_ev"], 51.0 / 55.0, places=12
        )

        # Reverse mode under mid_year for share_price=27.50:
        # 250 * (1 + g) * sqrt(1.10) = 275 => g = sqrt(1.10) - 1
        g_mid, _ = MOD.solve_implied_growth(
            share_price=27.50,
            base_revenue=100.0,
            fcf_margins=[0.20],
            terminal_fcf_margin=0.20,
            discount_rate=0.10,
            terminal_growth=0.02,
            diluted_shares=10.0,
            net_debt=0.0,
            discounting="mid_year",
        )
        self.assertAlmostEqual(g_mid, math.sqrt(1.10) - 1.0, places=9)

    def test_hand_computed_net_cash_and_negative_early_margin(self):
        # Rev0=200, N=2, fcf_margins=[-0.05, 0.15], terminal_fcf_margin=0.20,
        # r=0.10, g_term=0.02, net_debt=-100 (net cash), other_claims=30,
        # non_operating_assets=20, diluted_shares=25, g=0.20 (year_end):
        #   Y1: Rev=240, FCF=-12, PV=-12/1.10
        #   Y2: Rev=288, FCF=43.2, PV=43.2/1.21
        #   PV(explicit) = (-13.2 + 43.2)/1.21 = 30.0/1.21
        #   FCF3 = 288 * 1.02 * 0.20 = 58.752
        #   TV2 = 58.752 / 0.08 = 734.40, PV(TV) = 734.40/1.21
        #   EV = 764.40/1.21
        #   Equity = EV - (-100) - 30 + 20 = EV + 90
        expected_ev = 764.40 / 1.21
        expected_equity = expected_ev + 90.0
        expected_ps = expected_equity / 25.0

        fwd = MOD.evaluate_dcf(
            base_revenue=200.0,
            revenue_growth=0.20,
            fcf_margins=[-0.05, 0.15],
            terminal_fcf_margin=0.20,
            discount_rate=0.10,
            terminal_growth=0.02,
            diluted_shares=25.0,
            net_debt=-100.0,
            other_claims=30.0,
            non_operating_assets=20.0,
            discounting="year_end",
        )
        self.assertAlmostEqual(fwd["pv_explicit_fcf"], 30.0 / 1.21, places=10)
        self.assertAlmostEqual(fwd["terminal_value_undiscounted"], 734.40, places=10)
        self.assertAlmostEqual(fwd["enterprise_value"], expected_ev, places=10)
        self.assertAlmostEqual(fwd["equity_value"], expected_equity, places=10)
        self.assertAlmostEqual(fwd["equity_value_per_share"], expected_ps, places=10)
        self.assertAlmostEqual(
            fwd["terminal_value_share_of_ev"], 734.40 / 764.40, places=12
        )

        # Reverse mode recovers g=0.20 despite negative Year 1 margin.
        solved_g, rev = MOD.solve_implied_growth(
            share_price=expected_ps,
            base_revenue=200.0,
            fcf_margins=[-0.05, 0.15],
            terminal_fcf_margin=0.20,
            discount_rate=0.10,
            terminal_growth=0.02,
            diluted_shares=25.0,
            net_debt=-100.0,
            other_claims=30.0,
            non_operating_assets=20.0,
            discounting="year_end",
        )
        self.assertAlmostEqual(solved_g, 0.20, places=9)
        self.assertAlmostEqual(rev["equity_value_per_share"], expected_ps, places=9)

    def test_file_argument_and_stdin_produce_identical_output(self):
        payload_text = json.dumps(ALDERBROOK_INPUT)
        stdin_res = self.run_cli(payload_text)
        self.assertEqual(stdin_res.returncode, 0, stdin_res.stderr)

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            tmp.write(payload_text)
            tmp_path = Path(tmp.name)
        try:
            file_res = self.run_cli("", args=[str(tmp_path)])
            self.assertEqual(file_res.returncode, 0, file_res.stderr)
            self.assertEqual(file_res.stdout, stdin_res.stdout)
        finally:
            tmp_path.unlink(missing_ok=True)

    def test_cli_rejects_extra_args_and_missing_file(self):
        extra = self.run_cli("", args=["a.json", "b.json"])
        self.assertNotEqual(extra.returncode, 0)
        self.assertIn("usage", extra.stderr)
        self.assertEqual(extra.stdout, "")

        missing = self.run_cli("", args=["nonexistent_reverse_dcf_input.json"])
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("Error:", missing.stderr)
        self.assertEqual(missing.stdout, "")

    def test_validation_error_paths(self):
        bad_cases = [
            ("terminal_growth_eq_discount", {"terminal_growth": 0.095}),
            ("terminal_growth_gt_discount", {"terminal_growth": 0.10}),
            ("terminal_growth_le_neg1", {"terminal_growth": -1.0}),
            ("zero_shares", {"diluted_shares": 0}),
            ("negative_shares", {"diluted_shares": -10}),
            ("zero_price", {"share_price": 0}),
            ("negative_price", {"share_price": -5}),
            ("zero_revenue", {"base_revenue": 0}),
            ("negative_revenue", {"base_revenue": -100}),
            ("negative_other_claims", {"other_claims": -1}),
            ("negative_non_op_assets", {"non_operating_assets": -1}),
            ("discount_rate_zero", {"discount_rate": 0.0}),
            ("discount_rate_percent_mistake", {"discount_rate": 9.5}),
            ("forecast_years_zero", {"forecast_years": 0}),
            ("forecast_years_float", {"forecast_years": 5.5}),
            ("forecast_years_bool", {"forecast_years": True}),
            ("margins_length_mismatch", {"fcf_margins": [0.15, 0.16]}),
            ("margins_gt_one", {"fcf_margins": [12.0, 13.5, 15.0, 16.5, 18.0]}),
            ("terminal_margin_zero", {"terminal_fcf_margin": 0.0}),
            ("terminal_margin_negative", {"terminal_fcf_margin": -0.05}),
            ("terminal_margin_gt_one", {"terminal_fcf_margin": 1.2}),
            ("bad_discounting", {"discounting": "continuous"}),
            ("bad_mode", {"mode": "backward"}),
            ("unknown_key", {"wacc": 0.095}),
            ("bool_share_price", {"share_price": True}),
            ("nan_net_debt", {"net_debt": float("nan")}),
            ("inf_revenue", {"base_revenue": float("inf")}),
            ("revenue_growth_in_reverse", {"revenue_growth": 0.10}),
            ("inverted_growth_bounds", {"growth_bounds": [0.5, -0.1]}),
            ("growth_bounds_le_neg1", {"growth_bounds": [-1.0, 0.5]}),
            ("bad_sensitivity_key", {"sensitivity": {"bad": [0.0]}}),
            ("empty_sensitivity_deltas", {"sensitivity": {"discount_rate_deltas": []}}),
        ]
        for label, patch in bad_cases:
            with self.subTest(case=label):
                payload = {**ALDERBROOK_INPUT, **patch}
                with self.assertRaises(ValueError):
                    MOD.run_analysis(payload)

        # Missing required field
        missing_rev = dict(ALDERBROOK_INPUT)
        del missing_rev["base_revenue"]
        with self.assertRaises(ValueError):
            MOD.run_analysis(missing_rev)

        # Forward mode missing revenue_growth or <= -1.0
        with self.assertRaises(ValueError):
            MOD.run_analysis({**ALDERBROOK_INPUT, "mode": "forward"})
        with self.assertRaises(ValueError):
            MOD.run_analysis(
                {**ALDERBROOK_INPUT, "mode": "forward", "revenue_growth": -1.0}
            )

        # CLI exits non-zero with one-line error and empty stdout
        proc = self.run_cli(json.dumps({**ALDERBROOK_INPUT, "terminal_growth": 0.10}))
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")
        self.assertEqual(len(proc.stderr.strip().splitlines()), 1)

    def test_unreachable_price_raises_instead_of_returning_bound(self):
        # Price far too high for max_growth = 1.50
        with self.assertRaises(ValueError) as high_ctx:
            MOD.run_analysis({**ALDERBROOK_INPUT, "share_price": 50000.0})
        self.assertIn("no growth rate", str(high_ctx.exception).lower())

        # Price below net cash per share (net_debt = -5000 => net cash/share = 83.33 > 48)
        with self.assertRaises(ValueError) as low_ctx:
            MOD.run_analysis({**ALDERBROOK_INPUT, "net_debt": -5000.0})
        self.assertIn("no growth rate", str(low_ctx.exception).lower())

        # Negative early margin path with unreachable price
        with self.assertRaises(ValueError) as neg_ctx:
            MOD.run_analysis(
                {
                    **ALDERBROOK_INPUT,
                    "fcf_margins": [-0.20, -0.10, 0.0, 0.05, 0.10],
                    "terminal_fcf_margin": 0.10,
                    "share_price": 50000.0,
                }
            )
        self.assertIn("no growth rate", str(neg_ctx.exception).lower())

    def test_non_monotonic_negative_margins_multiple_roots_rejected(self):
        # Deeply negative early margins + huge net cash can make EquityValue(g)
        # dip below share_price and then rise back above it, creating two roots.
        with self.assertRaises(ValueError) as ctx:
            MOD.solve_implied_growth(
                share_price=8.0,
                base_revenue=100.0,
                fcf_margins=[-0.80, -0.60, -0.40, 0.0, 0.05],
                terminal_fcf_margin=0.05,
                discount_rate=0.12,
                terminal_growth=0.02,
                diluted_shares=10.0,
                net_debt=-100.0,
                growth_bounds=(-0.90, 1.50),
            )
        self.assertIn("multiple growth rates", str(ctx.exception).lower())

    def test_sensitivity_handles_infeasible_corner_cells_gracefully(self):
        # Base r=0.04 > g_term=0.03 is valid, while r - 0.01 = 0.03 == g_term
        # and terminal_fcf_margin=0.015 - 0.02 = -0.005 <= 0 are infeasible cells.
        res = MOD.run_analysis(
            {
                "mode": "forward",
                "revenue_growth": 0.05,
                "diluted_shares": 10.0,
                "net_debt": 0.0,
                "base_revenue": 100.0,
                "fcf_margins": [0.015, 0.015],
                "terminal_fcf_margin": 0.015,
                "discount_rate": 0.04,
                "forecast_years": 2,
                "terminal_growth": 0.03,
            }
        )
        first_row = res["sensitivity"]["rows"][0]
        self.assertEqual(first_row["discount_rate_pct"], 3.0)
        for cell in first_row["cells"]:
            self.assertIsNone(cell["equity_value_per_share"])
            self.assertIn("note", cell)

        base_row = res["sensitivity"]["rows"][1]
        self.assertIsNone(base_row["cells"][0]["equity_value_per_share"])
        self.assertIn("note", base_row["cells"][0])
        self.assertIsNotNone(base_row["cells"][1]["equity_value_per_share"])

    def test_negative_ev_sets_tv_share_to_none(self):
        res = MOD.run_analysis(
            {
                "mode": "forward",
                "revenue_growth": 0.05,
                "diluted_shares": 10.0,
                "net_debt": -200.0,
                "base_revenue": 100.0,
                "fcf_margins": [-0.90, -0.80],
                "terminal_fcf_margin": 0.01,
                "discount_rate": 0.25,
                "forecast_years": 2,
                "terminal_growth": 0.02,
            }
        )
        self.assertLess(res["valuation_bridge"]["enterprise_value"], 0.0)
        self.assertIsNone(res["terminal_value_share_of_ev"])
        self.assertIsNone(res["terminal_value_share_of_ev_pct"])


if __name__ == "__main__":
    unittest.main()
