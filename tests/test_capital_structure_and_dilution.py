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
SKILL_DIR = REPO / "skills" / "capital-structure-and-dilution"
SCRIPT_PATH = SKILL_DIR / "scripts" / "capital_structure.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("capital_structure", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


CS = _load_module()

REDWOOD = {
    "as_of_year": 2026,
    "price": 20,
    "basic_shares": 100,
    "rsus": 5,
    "options": [
        {"name": "Employee options ($12 strike)", "count": 10, "strike": 12},
        {"name": "Executive options ($25 strike)", "count": 6, "strike": 25},
    ],
    "warrants": [
        {"name": "Financing warrants ($16 strike)", "count": 5, "strike": 16},
    ],
    "convertibles": [
        {
            "name": "2.50% Convertible Notes due 2029",
            "face": 180,
            "conversion_price": 24,
            "coupon_pct": 2.5,
        }
    ],
    "debt": [
        {
            "name": "Senior Unsecured Notes",
            "amount": 100,
            "maturity_year": 2027,
            "rate_pct": 7.0,
            "rate_type": "fixed",
            "secured": False,
        },
        {
            "name": "Senior Secured Term Loan B",
            "amount": 220,
            "maturity_year": 2028,
            "rate_pct": 8.5,
            "rate_type": "floating",
            "secured": True,
        },
        {
            "name": "2.50% Convertible Notes due 2029",
            "amount": 180,
            "maturity_year": 2029,
            "rate_pct": 2.5,
            "rate_type": "fixed",
            "secured": False,
        },
    ],
    "cash": 150,
    "restricted_cash": 30,
    "undrawn_revolver": 100,
    "revolver_maturity_year": 2028,
    "lease_liabilities": 40,
    "ebitda": 80,
    "ebit": 36,
    "interest_expense": 30,
    "target_runway_months": 24,
    "revenue": 400,
    "sbc": 36,
    "buybacks": 12,
    "quarterly_cash_flows": [
        {"period": "2025-Q1", "operating_cash_flow": 4, "capex": 10},
        {"period": "2025-Q2", "operating_cash_flow": -8, "capex": 10},
        {"period": "2025-Q3", "operating_cash_flow": -20, "capex": 10},
        {"period": "2025-Q4", "operating_cash_flow": -32, "capex": 10},
    ],
    "share_count_history": {
        "start_date": "2021-12-31",
        "start_shares": 85,
        "end_date": "2025-12-31",
        "end_shares": 100,
    },
}


class CapitalStructureTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        res = CS.analyze(copy.deepcopy(REDWOOD))

        # Dilution at current price ($20): 100 + 5 + 4 + 1 + 0 = 110.0
        curr = res["dilution"]["current"]
        self.assertEqual(curr["fully_diluted_shares"], 110.0)
        self.assertEqual(curr["option_net_shares"], 4.0)
        self.assertEqual(curr["warrant_net_shares"], 1.0)
        self.assertEqual(curr["convertible_shares"], 0.0)
        self.assertEqual(curr["dilution_pct"], 10.0)
        self.assertEqual(curr["ownership_dilution_pct"], 9.09)
        self.assertEqual(curr["basic_market_cap"], 2000.0)
        self.assertEqual(curr["diluted_market_cap"], 2200.0)

        # Ladder at 1.5x ($30): 100 + 5 + (6+1) + 7/3 + 7.5 = 121.8333
        step_150 = res["dilution"]["ladder"][3]
        self.assertEqual(step_150["price"], 30.0)
        self.assertEqual(step_150["option_net_shares"], 7.0)
        self.assertEqual(step_150["warrant_net_shares"], 2.3333)
        self.assertEqual(step_150["convertible_shares"], 7.5)
        self.assertEqual(step_150["fully_diluted_shares"], 121.8333)
        self.assertEqual(step_150["dilution_pct"], 21.83)
        self.assertEqual(step_150["converted_interest_saved"], 4.5)

        # Ladder at 2.0x ($40): 100 + 5 + (7+2.25) + 3 + 7.5 = 124.75
        step_200 = res["dilution"]["ladder"][4]
        self.assertEqual(step_200["fully_diluted_shares"], 124.75)
        self.assertEqual(step_200["dilution_pct"], 24.75)

        # Leverage & debt profile
        lev = res["leverage"]
        self.assertEqual(lev["funded_debt"], 500.0)
        self.assertEqual(lev["total_debt"], 540.0)
        self.assertEqual(lev["net_debt"], 390.0)
        self.assertEqual(lev["funded_net_debt"], 350.0)
        self.assertEqual(lev["total_debt_to_ebitda"], 6.75)
        self.assertEqual(lev["net_debt_to_ebitda"], 4.88)
        self.assertEqual(lev["ebit_to_interest"], 1.2)
        self.assertEqual(lev["ebitda_to_interest"], 2.67)

        dp = res["debt_profile"]
        self.assertEqual(dp["weighted_avg_rate_pct"], 6.04)
        self.assertEqual(dp["floating_share_pct"], 44.0)
        self.assertEqual(dp["secured_share_pct"], 44.0)
        self.assertEqual(dp["annual_run_rate_interest"], 30.2)
        self.assertEqual(dp["floating_rate_shock_100bps"], 2.2)

        # Maturity wall: 2027 (+150), 2028 (-170), 2029 (-350)
        wall = res["maturity_wall"]
        self.assertEqual([w["year"] for w in wall], [2027, 2028, 2029])
        self.assertEqual([w["cumulative_maturing"] for w in wall], [100.0, 320.0, 500.0])
        self.assertEqual([w["revolver_available"] for w in wall], [100.0, 0.0, 0.0])
        self.assertEqual([w["headroom_or_shortfall"] for w in wall], [150.0, -170.0, -350.0])

        # Cash flow, dispersion, runway, and equity raise
        cf = res["cash_flow_and_runway"]
        self.assertEqual([q["fcf"] for q in cf["quarterly_fcf"]], [-6.0, -18.0, -30.0, -42.0])
        self.assertEqual(cf["trailing_fcf"], -96.0)
        self.assertEqual(cf["avg_monthly_burn"], 8.0)
        self.assertEqual(cf["runway_months"], 18.75)
        self.assertEqual(cf["worst_quarter_runway_months"], 10.71)
        self.assertEqual(cf["quarterly_fcf_cv"], 0.6455)
        self.assertTrue(cf["high_burn_dispersion"])

        eq = res["equity_raise"]
        self.assertEqual(eq["funding_needed"], 42.0)
        self.assertEqual(eq["raise_pct_of_basic_market_cap"], 2.1)
        self.assertEqual(eq["raise_pct_of_diluted_market_cap"], 1.91)
        self.assertEqual(eq["new_shares_issued"], 2.1)
        self.assertEqual(eq["post_raise_dilution_pct"], 1.87)

        # Historical dilution and SBC
        hist = res["historical_dilution_and_sbc"]
        self.assertEqual(hist["share_count_history"]["years"], 4.0)
        self.assertEqual(hist["share_count_history"]["annualized_net_dilution_pct"], 4.15)
        self.assertEqual(hist["sbc_pct_of_revenue"], 9.0)
        self.assertEqual(hist["sbc_offset_by_buybacks_pct"], 33.33)
        self.assertEqual(hist["fcf_less_sbc"], -132.0)
        self.assertEqual(len(res["warnings"]), 4)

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

    def test_hand_computed_cash_generative_compounder_no_warnings(self):
        # Granite Industrial: FCF-positive, accretive buybacks, positive cumulative FCF
        # covering all maturities, zero warnings.
        case = {
            "as_of_year": 2026,
            "price": 50,
            "basic_shares": 40,
            "rsus": 1,
            "options": [{"name": "Staff options", "count": 4, "strike": 25}],
            "debt": [
                {
                    "name": "2028 Senior Notes",
                    "amount": 100,
                    "maturity_year": 2028,
                    "rate_pct": 5.0,
                    "rate_type": "fixed",
                    "secured": False,
                },
                {
                    "name": "2030 Senior Notes",
                    "amount": 100,
                    "maturity_year": 2030,
                    "rate_pct": 6.0,
                    "rate_type": "fixed",
                    "secured": False,
                },
            ],
            "cash": 60,
            "undrawn_revolver": 50,
            "revolver_maturity_year": 2029,
            "ebitda": 100,
            "ebit": 80,
            "interest_expense": 11,
            "quarterly_cash_flows": [
                {"period": f"2025-Q{q}", "operating_cash_flow": 25, "capex": 10}
                for q in range(1, 5)
            ],
            "share_count_history": {
                "start_date": "2021-12-31",
                "start_shares": 50,
                "end_date": "2025-12-31",
                "end_shares": 40,
            },
            "revenue": 500,
            "sbc": 10,
            "buybacks": 50,
        }
        res = CS.analyze(case)

        # Warnings empty for clean issuer
        self.assertEqual(res["warnings"], [])

        # Dilution: 40 + 1 + 4*(1 - 25/50) = 43.0 (+7.50%)
        self.assertEqual(res["dilution"]["current"]["fully_diluted_shares"], 43.0)
        self.assertEqual(res["dilution"]["current"]["dilution_pct"], 7.5)
        self.assertEqual(res["dilution"]["current"]["ownership_dilution_pct"], 6.98)

        # Leverage: total_debt 200, net_debt 140, EBITDA 100 -> 2.00x / 1.40x
        self.assertEqual(res["leverage"]["total_debt_to_ebitda"], 2.0)
        self.assertEqual(res["leverage"]["net_debt_to_ebitda"], 1.4)
        self.assertEqual(res["leverage"]["ebit_to_interest"], 7.27)
        self.assertEqual(res["leverage"]["ebitda_to_interest"], 9.09)
        self.assertEqual(res["debt_profile"]["weighted_avg_rate_pct"], 5.5)
        self.assertEqual(res["debt_profile"]["floating_share_pct"], 0.0)

        # Maturity wall with positive annualized FCF = +60/yr
        # 2028 (2 yrs): 60 cash + 50 rev + 120 FCF = 230 vs 100 -> +130
        # 2030 (4 yrs): 60 cash + 0 rev + 240 FCF = 300 vs 200 -> +100
        w28, w30 = res["maturity_wall"]
        self.assertEqual(w28["liquidity_available"], 230.0)
        self.assertEqual(w28["headroom_or_shortfall"], 130.0)
        self.assertFalse(w28["has_shortfall"])
        self.assertEqual(w30["revolver_available"], 0.0)
        self.assertEqual(w30["cumulative_fcf_contribution"], 240.0)
        self.assertEqual(w30["liquidity_available"], 300.0)
        self.assertEqual(w30["headroom_or_shortfall"], 100.0)

        # Cash flow & raise: FCF positive -> no burn, no raise needed
        self.assertFalse(res["cash_flow_and_runway"]["is_burning"])
        self.assertIsNone(res["cash_flow_and_runway"]["runway_months"])
        self.assertIsNone(res["cash_flow_and_runway"]["worst_quarter_runway_months"])
        self.assertEqual(res["equity_raise"]["funding_needed"], 0.0)
        self.assertEqual(res["equity_raise"]["raise_pct_of_basic_market_cap"], 0.0)

        # Negative net dilution (share shrinkage): (40/50)^(1/4) - 1 = -5.4258% -> -5.43%
        hist = res["historical_dilution_and_sbc"]
        self.assertEqual(hist["share_count_history"]["annualized_net_dilution_pct"], -5.43)
        self.assertEqual(hist["sbc_pct_of_revenue"], 2.0)
        self.assertEqual(hist["net_buybacks_after_sbc"], 40.0)
        self.assertEqual(hist["sbc_offset_by_buybacks_pct"], 500.0)
        self.assertEqual(hist["fcf_less_sbc"], 50.0)

    def test_hand_computed_distressed_pre_revenue_itm_convert_discounted_raise(self):
        # Helios Biotech: negative EBITDA (null leverage), ITM convertible, zero-strike
        # penny warrants, past-due debt, <12m runway, 20% discounted equity raise, 0 revenue.
        case = {
            "as_of_year": 2026,
            "price": 10,
            "basic_shares": 50,
            "warrants": [{"name": "Penny warrants", "count": 2, "strike": 0}],
            "convertibles": [
                {"name": "4% Converts", "face": 40, "conversion_price": 8, "coupon_pct": 4.0}
            ],
            "debt": [
                {
                    "name": "4% Converts",
                    "amount": 40,
                    "maturity_year": 2025,
                    "rate_pct": 4.0,
                    "rate_type": "fixed",
                    "secured": False,
                }
            ],
            "cash": 45,
            "ebitda": -40,
            "ebit": -45,
            "interest_expense": 1.6,
            "quarterly_cash_flows": [
                {"period": f"2025-Q{q}", "operating_cash_flow": -14, "capex": 1}
                for q in range(1, 5)
            ],
            "target_runway_months": 18,
            "raise_discount_pct": 20,
            "sbc": 12,
            "revenue": 0,
        }
        res = CS.analyze(case)

        # Dilution: 50 + 2 (penny warrants) + 40/8=5 (ITM converts) = 57.0 (+14.00%)
        curr = res["dilution"]["current"]
        self.assertEqual(curr["warrant_net_shares"], 2.0)
        self.assertEqual(curr["convertible_shares"], 5.0)
        self.assertEqual(curr["fully_diluted_shares"], 57.0)
        self.assertEqual(curr["dilution_pct"], 14.0)
        self.assertEqual(curr["ownership_dilution_pct"], 12.28)
        self.assertEqual(curr["converted_face"], 40.0)
        self.assertEqual(curr["converted_interest_saved"], 1.6)

        # Negative EBITDA -> null leverage multiples; negative interest coverage shown
        self.assertIsNone(res["leverage"]["total_debt_to_ebitda"])
        self.assertIsNone(res["leverage"]["net_debt_to_ebitda"])
        self.assertEqual(res["leverage"]["ebit_to_interest"], -28.13)
        self.assertEqual(res["leverage"]["ebitda_to_interest"], -25.0)

        # Runway: 45 / 5 = 9.0 months (<12m warning)
        self.assertEqual(res["cash_flow_and_runway"]["avg_monthly_burn"], 5.0)
        self.assertEqual(res["cash_flow_and_runway"]["runway_months"], 9.0)
        self.assertFalse(res["cash_flow_and_runway"]["high_burn_dispersion"])

        # Discounted raise (20% discount -> $8 issue price): need 5*18 - 45 = 45
        # 45/500 = 9.00%, 45/570 = 7.89%, new shares = 45/8 = 5.625, post-raise = 5.625/62.625 = 8.98%
        eq = res["equity_raise"]
        self.assertEqual(eq["issue_price"], 8.0)
        self.assertEqual(eq["funding_needed"], 45.0)
        self.assertEqual(eq["raise_pct_of_basic_market_cap"], 9.0)
        self.assertEqual(eq["raise_pct_of_diluted_market_cap"], 7.89)
        self.assertEqual(eq["new_shares_issued"], 5.625)
        self.assertEqual(eq["post_raise_dilution_pct"], 8.98)

        # Zero revenue -> null SBC % of revenue
        self.assertIsNone(res["historical_dilution_and_sbc"]["sbc_pct_of_revenue"])

        # Confirm key warnings fire
        joined = " ".join(res["warnings"])
        for needle in ("In-the-money convertible", "non-positive", "EBIT does not cover", "under 12 months", "past-due", "revenue is 0"):
            self.assertIn(needle, joined)

    def test_edge_cases_single_quarter_zero_debt_boundary_strikes_and_mixed_signs(self):
        # Single quarter, zero debt, zero interest, exact at-the-money strike/conversion,
        # short share-count history window (<180 days), custom ladder.
        case = {
            "price": 20,
            "basic_shares": 100,
            "options": [{"count": 10, "strike": 20}],
            "convertibles": [{"face": 100, "conversion_price": 20, "coupon_pct": 3.0}],
            "debt": [],
            "cash": 50,
            "ebitda": 0,
            "ebit": 0,
            "interest_expense": 0,
            "quarterly_cash_flows": [{"operating_cash_flow": -10, "capex": 2}],
            "price_ladder_multipliers": [1.0, 1.25],
            "share_count_history": {
                "start_date": "2025-10-01",
                "start_shares": 98,
                "end_date": "2025-12-31",
                "end_shares": 100,
            },
        }
        res = CS.analyze(case)
        self.assertEqual(res["dilution"]["current"]["option_net_shares"], 0.0)
        self.assertEqual(res["dilution"]["current"]["convertible_shares"], 0.0)
        self.assertEqual(len(res["dilution"]["ladder"]), 2)
        self.assertEqual(res["dilution"]["ladder"][1]["convertible_shares"], 5.0)
        self.assertIsNone(res["debt_profile"]["weighted_avg_rate_pct"])
        self.assertIsNone(res["debt_profile"]["floating_share_pct"])
        self.assertIsNone(res["debt_profile"]["secured_share_pct"])
        self.assertIsNone(res["leverage"]["ebit_to_interest"])
        self.assertIsNone(res["leverage"]["ebitda_to_interest"])
        self.assertIsNone(res["leverage"]["total_debt_to_ebitda"])
        self.assertEqual(res["maturity_wall"], [])
        self.assertEqual(res["cash_flow_and_runway"]["quarters_count"], 1)
        self.assertIsNone(res["cash_flow_and_runway"]["quarterly_fcf_cv"])
        self.assertFalse(res["cash_flow_and_runway"]["high_burn_dispersion"])
        self.assertEqual(res["cash_flow_and_runway"]["annualized_fcf"], -48.0)
        self.assertEqual(res["cash_flow_and_runway"]["runway_months"], 12.5)
        joined = " ".join(res["warnings"])
        self.assertIn("Only 1 quarter", joined)
        self.assertIn("spans only 91 days", joined)

        # Mixed-sign quarters summing to exactly zero -> high_burn_dispersion=True, cv=None
        mixed = copy.deepcopy(case)
        mixed["quarterly_cash_flows"] = [
            {"operating_cash_flow": 12, "capex": 2},
            {"operating_cash_flow": -8, "capex": 2},
        ]
        res_mixed = CS.analyze(mixed)
        self.assertEqual(res_mixed["cash_flow_and_runway"]["avg_quarterly_fcf"], 0.0)
        self.assertIsNone(res_mixed["cash_flow_and_runway"]["quarterly_fcf_cv"])
        self.assertTrue(res_mixed["cash_flow_and_runway"]["high_burn_dispersion"])
        self.assertFalse(res_mixed["cash_flow_and_runway"]["is_burning"])

        # Widely varying quarters that are all positive: the spread is reported, but not as a burn problem.
        positive = copy.deepcopy(case)
        positive["quarterly_cash_flows"] = [
            {"operating_cash_flow": 12, "capex": 2},
            {"operating_cash_flow": 22, "capex": 2},
            {"operating_cash_flow": 60, "capex": 2},
            {"operating_cash_flow": 110, "capex": 2},
        ]
        res_positive = CS.analyze(positive)
        cf_positive = res_positive["cash_flow_and_runway"]
        self.assertFalse(cf_positive["is_burning"])
        self.assertIsNone(cf_positive["runway_months"])
        self.assertGreater(cf_positive["quarterly_fcf_cv"], 0.5)
        self.assertFalse(cf_positive["high_burn_dispersion"])
        joined_positive = " ".join(res_positive["warnings"])
        self.assertIn("all of them positive: no cash burn is implied", joined_positive)
        self.assertNotIn("accelerating cash burn", joined_positive)
        # The mixed-sign case above keeps the burn wording.
        self.assertIn("accelerating cash burn", " ".join(res_mixed["warnings"]))

        # Funded debt with interest_expense == 0 and run-rate interest divergence (>35%)
        zero_int_debt = copy.deepcopy(REDWOOD)
        zero_int_debt["interest_expense"] = 0
        self.assertIn("despite funded debt", " ".join(CS.analyze(zero_int_debt)["warnings"]))

        div_int = copy.deepcopy(REDWOOD)
        div_int["interest_expense"] = 10
        self.assertIn("differs by more than 35%", " ".join(CS.analyze(div_int)["warnings"]))

    def test_validation_errors(self):
        with self.assertRaisesRegex(ValueError, "must be an object"):
            CS.analyze([])

        mutations = [
            ("unknown_top", lambda d: d.update({"bogus": 1}), "Unknown field"),
            ("missing_price", lambda d: d.pop("price"), "Missing required"),
            ("zero_price", lambda d: d.update({"price": 0}), "must be positive"),
            ("neg_basic", lambda d: d.update({"basic_shares": -5}), "must be positive"),
            ("bool_price", lambda d: d.update({"price": True}), "finite number"),
            ("nan_cash", lambda d: d.update({"cash": math.nan}), "finite"),
            ("inf_ebitda", lambda d: d.update({"ebitda": math.inf}), "finite"),
            ("huge_cash", lambda d: d.update({"cash": 1e19}), "magnitude"),
            ("neg_cash", lambda d: d.update({"cash": -1}), "nonnegative"),
            ("neg_restricted", lambda d: d.update({"restricted_cash": -1}), "nonnegative"),
            ("neg_interest", lambda d: d.update({"interest_expense": -5}), "nonnegative"),
            ("neg_leases", lambda d: d.update({"lease_liabilities": -1}), "nonnegative"),
            ("missing_rev_yr", lambda d: d.pop("revolver_maturity_year"), "revolver_maturity_year"),
            ("bad_rev_yr_type", lambda d: d.update({"revolver_maturity_year": 2028.5}), "integer"),
            ("bad_as_of_range", lambda d: d.update({"as_of_year": 1800}), "between 1900 and 2200"),
            ("missing_as_of_debt", lambda d: d.pop("as_of_year"), "as_of_year is required"),
            ("bad_discount", lambda d: d.update({"raise_discount_pct": 100}), "cannot exceed"),
            ("zero_target_months", lambda d: d.update({"target_runway_months": 0}), "must be positive"),
            ("empty_ladder", lambda d: d.update({"price_ladder_multipliers": []}), "non-empty list"),
            ("neg_ladder", lambda d: d.update({"price_ladder_multipliers": [-0.5]}), "must be positive"),
            ("bad_options_type", lambda d: d.update({"options": {}}), "must be a list"),
            ("bad_opt_missing", lambda d: d.update({"options": [{"count": 5}]}), "Missing required"),
            ("bad_opt_name", lambda d: d.update({"options": [{"name": "  ", "count": 5, "strike": 10}]}), "non-empty string"),
            ("bad_conv_zero_px", lambda d: d.update({"convertibles": [{"face": 10, "conversion_price": 0}]}), "must be positive"),
            ("bad_conv_coupon", lambda d: d.update({"convertibles": [{"face": 10, "conversion_price": 5, "coupon_pct": 120}]}), "cannot exceed"),
            ("bad_debt_rate_type", lambda d: d["debt"][0].update({"rate_type": "variable"}), "fixed"),
            ("bad_debt_secured", lambda d: d["debt"][0].update({"secured": "yes"}), "boolean"),
            ("bad_debt_missing", lambda d: d["debt"][0].pop("secured"), "Missing required"),
            ("empty_quarters", lambda d: d.update({"quarterly_cash_flows": []}), "non-empty list"),
            ("neg_capex", lambda d: d["quarterly_cash_flows"][0].update({"capex": -5}), "nonnegative"),
            ("bad_hist_date_fmt", lambda d: d["share_count_history"].update({"start_date": "12/31/2021"}), "YYYY-MM-DD"),
            ("bad_hist_order", lambda d: d["share_count_history"].update({"end_date": "2021-12-31"}), "after start_date"),
            ("bad_hist_type", lambda d: d.update({"share_count_history": []}), "must be an object"),
            ("bad_hist_date_type", lambda d: d["share_count_history"].update({"start_date": 20211231}), "ISO date"),
        ]
        for label, mutate, pattern in mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(REDWOOD)
                mutate(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    CS.analyze(data)

    def test_cli_file_argument_and_error_handling(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(REDWOOD, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(tmp_path)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["dilution"]["current"]["fully_diluted_shares"], 110.0)
        finally:
            tmp_path.unlink(missing_ok=True)

        bad_json = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            input="{broken",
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

        extra = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "a.json", "b.json"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(extra.returncode, 0)
        self.assertEqual(extra.stdout, "")


if __name__ == "__main__":
    unittest.main()
