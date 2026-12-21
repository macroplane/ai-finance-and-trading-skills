import copy
import importlib.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "comparable-company-analysis"
SCRIPT_PATH = SKILL_DIR / "scripts" / "comps.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("comps", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


COMPS = _load_module()

CINDER_CASE = {
    "currency": "USD",
    "unit": "millions",
    "target_calendar_month": 12,
    "as_of_date": "2026-03-15",
    "subject": {
        "name": "Cinder Motion Systems",
        "price": 40,
        "basic_shares": 45,
        "dilutive_securities": {
            "options": [{"count": 4, "strike": 20}, {"count": 2, "strike": 50}],
            "rsus": 1,
            "convertibles": [{"face_value": 100, "conversion_price": 25, "treat_as": "equity"}],
        },
        "cash_and_investments": 160,
        "total_debt": 320,
        "preferred_equity": 40,
        "noncontrolling_interest": 20,
        "lease_liabilities": 60,
        "ebitda_before_lease_expense": False,
        "fiscal_year_end_month": 12,
        "fy1": {"revenue": 550, "ebitda": 110, "ebit": 88, "net_income": 65},
        "fy2": {"revenue": 594, "ebitda": 121, "ebit": 96, "net_income": 72},
        "revenue_growth": 0.08,
        "ebitda_margin": 0.20,
        "estimate_date": "2026-03-01",
    },
    "peers": [
        {
            "name": "Alden Robotics",
            "price": 50,
            "basic_shares": 40,
            "cash_and_investments": 200,
            "total_debt": 300,
            "preferred_equity": 0,
            "noncontrolling_interest": 0,
            "lease_liabilities": 50,
            "ebitda_before_lease_expense": False,
            "fiscal_year_end_month": 12,
            "fy1": {"revenue": 600, "ebitda": 105, "ebit": 84, "net_income": 80},
            "fy2": {"revenue": 636, "ebitda": 114, "ebit": 92, "net_income": 88},
            "revenue_growth": 0.06,
            "ebitda_margin": 0.175,
            "estimate_date": "2026-03-05",
        },
        {
            "name": "Bramwell Controls",
            "price": 60,
            "basic_shares": 58,
            "dilutive_securities": {"rsus": 2},
            "cash_and_investments": 200,
            "total_debt": 700,
            "preferred_equity": 0,
            "noncontrolling_interest": 0,
            "lease_liabilities": 80,
            "ebitda_before_lease_expense": False,
            "fiscal_year_end_month": 9,
            "fy1": {"revenue": 800, "ebitda": 195, "ebit": 122, "net_income": 117},
            "fy2": {"revenue": 880, "ebitda": 215, "ebit": 134, "net_income": 129},
            "revenue_growth": 0.10,
            "ebitda_margin": 0.2439,
            "estimate_date": "2026-03-02",
        },
        {
            "name": "Crestline Automation",
            "price": 80,
            "basic_shares": 68,
            "dilutive_securities": {"warrants": [{"count": 4, "strike": 40}]},
            "cash_and_investments": 200,
            "total_debt": 271,
            "preferred_equity": 0,
            "noncontrolling_interest": 0,
            "lease_liabilities": 60,
            "ebitda_before_lease_expense": False,
            "fiscal_year_end_month": 6,
            "fy1": {"revenue": 1000, "ebitda": 240, "ebit": 160, "net_income": 130},
            "fy2": {"revenue": 1140, "ebitda": 295, "ebit": 180, "net_income": 150},
            "revenue_growth": 0.14,
            "ebitda_margin": 0.25,
            "estimate_date": "2026-02-28",
        },
        {
            "name": "Denholm Sensors",
            "price": 100,
            "basic_shares": 70,
            "cash_and_investments": 200,
            "total_debt": 237,
            "preferred_equity": 0,
            "noncontrolling_interest": 0,
            "lease_liabilities": 45,
            "ebitda_before_lease_expense": False,
            "fiscal_year_end_month": 3,
            "fy1": {"revenue": 1000, "ebitda": 200, "ebit": 160, "net_income": 136},
            "fy2": {"revenue": 1180, "ebitda": 236, "ebit": 188, "net_income": 168},
            "revenue_growth": 0.18,
            "ebitda_margin": 0.20,
            "estimate_date": "2026-03-10",
        },
        {
            "name": "Eldridge Vision",
            "price": 30,
            "basic_shares": 95,
            "dilutive_securities": {"options": [{"count": 10, "strike": 15}]},
            "cash_and_investments": 150,
            "total_debt": 150,
            "preferred_equity": 0,
            "noncontrolling_interest": 0,
            "lease_liabilities": 30,
            "ebitda_before_lease_expense": False,
            "fiscal_year_end_month": 12,
            "fy1": {"revenue": 400, "ebitda": 40, "ebit": -10, "net_income": -25},
            "fy2": {"revenue": 488, "ebitda": 60, "ebit": 5, "net_income": -8},
            "revenue_growth": 0.22,
            "ebitda_margin": 0.10,
            "estimate_date": "2026-03-08",
        },
    ],
}


def _simple_company(name, price=20, basic=50, debt=100, cash=50, leases=20, before_lease=False,
                    fye=12, rev1=200, ebitda1=40, ebit1=30, ni1=20, eps1=None,
                    rev2=220, ebitda2=44, ebit2=33, ni2=22, eps2=None, **extra):
    fy1 = {"revenue": rev1, "ebitda": ebitda1, "ebit": ebit1}
    fy2 = {"revenue": rev2, "ebitda": ebitda2, "ebit": ebit2}
    if eps1 is not None:
        fy1["eps"], fy2["eps"] = eps1, eps2
    else:
        fy1["net_income"], fy2["net_income"] = ni1, ni2
    return {
        "name": name,
        "price": price,
        "basic_shares": basic,
        "cash_and_investments": cash,
        "total_debt": debt,
        "preferred_equity": 0,
        "noncontrolling_interest": 0,
        "lease_liabilities": leases,
        "ebitda_before_lease_expense": before_lease,
        "fiscal_year_end_month": fye,
        "fy1": fy1,
        "fy2": fy2,
        **extra,
    }


class ComparableCompanyAnalysisTest(unittest.TestCase):
    def test_worked_example_exact_numbers_and_doc_reproducibility(self):
        res = COMPS.analyze(copy.deepcopy(CINDER_CASE))

        # Subject dilution & EV (hand-computed)
        subj = res["subject"]
        self.assertEqual(subj["shares"], {
            "basic_shares": 45.0,
            "option_net_shares": 2.0,
            "warrant_net_shares": 0.0,
            "rsu_shares": 1.0,
            "convertible_shares": 4.0,
            "diluted_shares": 52.0,
        })
        self.assertEqual(subj["valuation"]["equity_value"], 2080.0)
        self.assertEqual(subj["valuation"]["adjusted_debt"], 220.0)
        self.assertEqual(subj["valuation"]["converted_debt_removed"], 100.0)
        self.assertEqual(subj["valuation"]["lease_in_ev"], 0.0)
        self.assertEqual(subj["valuation"]["ev_bridge"], 120.0)
        self.assertEqual(subj["valuation"]["enterprise_value"], 2200.0)
        self.assertEqual(subj["multiples"]["ev_sales"]["value"], 4.0)
        self.assertEqual(subj["multiples"]["ev_ebitda"]["value"], 20.0)
        self.assertEqual(subj["multiples"]["ev_ebit"]["value"], 25.0)
        self.assertEqual(subj["multiples"]["pe"]["value"], 32.0)

        # Calendarisation weights & metrics for non-December peers
        bramwell, crestline, denholm, eldridge = res["peers"][1], res["peers"][2], res["peers"][3], res["peers"][4]
        self.assertEqual((bramwell["calendarised"]["weight_fy1"], bramwell["calendarised"]["weight_fy2"]), (0.75, 0.25))
        self.assertEqual(bramwell["calendarised"]["revenue"], 820.0)
        self.assertEqual(bramwell["multiples"]["ev_sales"]["value"], 5.0)
        self.assertEqual(bramwell["multiples"]["ev_ebitda"]["value"], 20.5)

        self.assertEqual((crestline["calendarised"]["weight_fy1"], crestline["calendarised"]["weight_fy2"]), (0.5, 0.5))
        self.assertEqual(crestline["shares"]["warrant_net_shares"], 2.0)
        self.assertEqual(crestline["calendarised"]["revenue"], 1070.0)
        self.assertEqual(crestline["multiples"]["ev_ebitda"]["value"], 21.2)

        self.assertEqual((denholm["calendarised"]["weight_fy1"], denholm["calendarised"]["weight_fy2"]), (0.25, 0.75))
        self.assertEqual(denholm["calendarised"]["revenue"], 1135.0)
        self.assertEqual(denholm["multiples"]["pe"]["value"], 43.75)

        self.assertIsNone(eldridge["multiples"]["ev_ebit"]["value"])
        self.assertIn("zero or negative", eldridge["multiples"]["ev_ebit"]["reason"])
        self.assertIsNone(eldridge["multiples"]["pe"]["value"])
        self.assertIn("zero or negative", eldridge["multiples"]["pe"]["reason"])

        # Peer statistics (Hyndman & Fan Type 7 linear interpolation)
        self.assertEqual(res["quartile_method"], "linear_interpolation_hyndman_fan_type_7")
        ps = res["peer_statistics"]["multiples"]
        self.assertEqual(ps["ev_sales"], {
            "count_used": 5, "excluded_count": 0, "min": 3.5, "q1": 5.0, "median": 5.3, "q3": 6.2, "max": 7.5
        })
        self.assertEqual(ps["ev_ebitda"], {
            "count_used": 5, "excluded_count": 0, "min": 20.0, "q1": 20.5, "median": 21.2, "q3": 31.0, "max": 75.0
        })
        self.assertEqual(ps["pe"], {
            "count_used": 4, "excluded_count": 1, "min": 25.0, "q1": 28.75, "median": 35.0, "q3": 40.9375, "max": 43.75
        })

        # Implied subject valuation bridge
        imp = res["implied_subject_valuation"]
        self.assertEqual(imp["ev_sales"]["median"]["implied_price_per_share"], 53.75)
        self.assertEqual(imp["ev_ebitda"]["median"]["implied_enterprise_value"], 2332.0)
        self.assertEqual(imp["ev_ebitda"]["median"]["implied_equity_value"], 2212.0)
        self.assertEqual(imp["ev_ebitda"]["median"]["implied_price_per_share"], 42.5385)
        self.assertEqual(imp["pe"]["median"]["implied_price_per_share"], 43.75)

        # Growth regression (5 peers -> warning < 6; slope=23, intercept=2.28, R^2=0.964, fitted=4.12)
        reg = res["growth_regression"]
        self.assertTrue(reg["available"])
        self.assertEqual(reg["peer_count"], 5)
        self.assertEqual(reg["slope"], 23.0)
        self.assertEqual(reg["intercept"], 2.28)
        self.assertEqual(reg["r_squared"], 0.964)
        self.assertEqual(reg["subject_fitted_ev_sales"], 4.12)
        self.assertEqual(reg["subject_residual_ev_sales"], -0.12)
        self.assertEqual(reg["subject_implied_price_per_share"], 41.2692)
        self.assertTrue(any("(< 6)" in w for w in res["warnings"]))

        # Verify SKILL.md command reproduces references/example.md output byte for byte
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        example_md = (SKILL_DIR / "references" / "example.md").read_text(encoding="utf-8")
        self.assertIn("(references/example.md)", skill_md)
        for link in re.findall(r"\]\(([^)]+)\)", example_md):
            target = (SKILL_DIR / "references" / link).resolve()
            self.assertIn(SKILL_DIR, target.parents)
            self.assertTrue(target.is_file(), link)

        cmd = skill_md.split("```sh\n")[1].split("\n```")[0]
        expected_output = example_md.split("## Script output\n\n```json\n")[1].split("\n```")[0] + "\n"
        proc = subprocess.run(cmd, shell=True, cwd=SKILL_DIR, text=True, capture_output=True, check=True)
        self.assertEqual(proc.stdout, expected_output)

    def test_hand_computed_ifrs16_eps_six_peers_june_target_and_convertibles(self):
        # Vesper Logistics (IFRS 16, EPS basis, target_calendar_month=6, 6 peers -> no <6 warning,
        # OTM equity-flagged convertible + ITM debt-flagged convertible both left in debt,
        # auto-derived revenue_growth and ebitda_margin on subject).
        case = {
            "currency": "EUR",
            "unit": "millions",
            "target_calendar_month": 6,
            "subject": {
                "name": "Vesper Logistics",
                "price": 20,
                "basic_shares": 40,
                "dilutive_securities": {
                    "options": [{"count": 5, "strike": 10}, {"count": 4, "strike": 20}],
                    "warrants": [{"count": 2, "strike": 16}],
                    "rsus": 2.1,
                    "convertibles": [
                        {"face_value": 50, "conversion_price": 25, "treat_as": "equity"},
                        {"face_value": 30, "conversion_price": 15, "treat_as": "debt"},
                    ],
                },
                "cash_and_investments": 50,
                "total_debt": 200,
                "preferred_equity": 20,
                "noncontrolling_interest": 10,
                "lease_liabilities": 120,
                "ebitda_before_lease_expense": True,
                "fiscal_year_end_month": 12,
                "fy1": {"revenue": 380, "ebitda": 90, "ebit": 55, "eps": 1.4},
                "fy2": {"revenue": 420, "ebitda": 110, "ebit": 65, "eps": 1.8},
            },
            "peers": [
                _simple_company("P1", price=25, basic=40, debt=100, cash=0, leases=100, before_lease=True,
                                fye=6, rev1=600, ebitda1=120, ebit1=80, eps1=2.5,
                                rev2=630, ebitda2=126, ebit2=84, eps2=2.625, revenue_growth=0.05),
                _simple_company("P2", price=25, basic=40, debt=275, cash=0, leases=100, before_lease=True,
                                fye=9, rev1=520, ebitda1=110, ebit1=65, eps1=1.7,
                                rev2=560, ebitda2=130, ebit2=85, eps2=2.1, revenue_growth=0.08),
                _simple_company("P3", price=36, basic=50, debt=100, cash=200, leases=100, before_lease=True,
                                fye=3, rev1=590, ebitda1=145, ebit1=95, eps1=2.3,
                                rev2=630, ebitda2=165, ebit2=115, eps2=2.7, revenue_growth=0.10),
                _simple_company("P4", price=40, basic=40, debt=300, cash=100, leases=200, before_lease=True,
                                fye=6, rev1=500, ebitda1=125, ebit1=100, eps1=2.5,
                                rev2=565, ebitda2=140, ebit2=112, eps2=2.8, revenue_growth=0.13),
                _simple_company("P5", price=45, basic=40, debt=400, cash=100, leases=150, before_lease=True,
                                fye=6, rev1=500, ebitda1=125, ebit1=100, eps1=2.25,
                                rev2=580, ebitda2=145, ebit2=116, eps2=2.6, revenue_growth=0.16),
                _simple_company("P6", price=50, basic=40, debt=350, cash=0, leases=150, before_lease=True,
                                fye=6, rev1=500, ebitda1=125, ebit1=100, eps1=2.0,
                                rev2=600, ebitda2=150, ebit2=120, eps2=2.4, revenue_growth=0.20),
            ],
        }
        res = COMPS.analyze(case)

        # Subject dilution: 40 + 2.5 + 0.4 + 2.1 + 0 = 45.0; Equity = 900; EV bridge = 200+20+10+120-50 = 300; EV = 1200
        subj = res["subject"]
        self.assertEqual(subj["shares"]["diluted_shares"], 45.0)
        self.assertEqual(subj["shares"]["convertible_shares"], 0.0)
        self.assertEqual(subj["valuation"]["converted_debt_removed"], 0.0)
        self.assertEqual(subj["valuation"]["lease_in_ev"], 120.0)
        self.assertEqual(subj["valuation"]["enterprise_value"], 1200.0)
        self.assertEqual((subj["calendarised"]["months_fy1"], subj["calendarised"]["months_fy2"]), (6, 6))
        self.assertEqual(subj["calendarised"]["eps"], 1.6)
        self.assertEqual(subj["operating_metrics"]["revenue_growth"], 0.1053)  # 40/380
        self.assertEqual(subj["operating_metrics"]["ebitda_margin"], 0.25)
        self.assertEqual(subj["multiples"]["ev_sales"]["value"], 3.0)
        self.assertEqual(subj["multiples"]["ev_ebitda"]["value"], 12.0)
        self.assertEqual(subj["multiples"]["ev_ebit"]["value"], 20.0)
        self.assertEqual(subj["multiples"]["pe"]["value"], 12.5)

        # Non-June peer calendarisation to T=6: m=9 -> 3/9, m=3 -> 9/3
        self.assertEqual((res["peers"][1]["calendarised"]["months_fy1"], res["peers"][1]["calendarised"]["months_fy2"]), (3, 9))
        self.assertEqual((res["peers"][2]["calendarised"]["months_fy1"], res["peers"][2]["calendarised"]["months_fy2"]), (9, 3))
        self.assertEqual(res["peers"][1]["multiples"]["ev_ebitda"]["value"], 11.0)
        self.assertEqual(res["peers"][2]["multiples"]["pe"]["value"], 15.0)

        # 6-peer quartiles & EPS-based implied price
        self.assertEqual(res["peer_statistics"]["multiples"]["ev_sales"]["q1"], 2.625)
        self.assertEqual(res["peer_statistics"]["multiples"]["ev_sales"]["median"], 3.5)
        self.assertEqual(res["peer_statistics"]["multiples"]["ev_sales"]["q3"], 4.375)
        self.assertEqual(res["implied_subject_valuation"]["pe"]["q1"]["implied_price_per_share"], 21.0)
        self.assertEqual(res["implied_subject_valuation"]["pe"]["median"]["implied_price_per_share"], 24.8)
        self.assertEqual(res["implied_subject_valuation"]["pe"]["q3"]["implied_price_per_share"], 30.4)

        # 6-peer OLS: slope=64/3=21.3333, intercept=0.94, R^2=1024/1050=0.9752, fitted=0.94+(64/3)*(2/19)=3.1856
        reg = res["growth_regression"]
        self.assertEqual(reg["peer_count"], 6)
        self.assertEqual(reg["slope"], 21.3333)
        self.assertEqual(reg["intercept"], 0.94)
        self.assertEqual(reg["r_squared"], 0.9752)
        self.assertEqual(reg["subject_fitted_ev_sales"], 3.1856)

        # Warnings: convertible OTM/ITM notices present, NO <6 peers warning, NO mixed-lease warning
        self.assertTrue(any("out-of-the-money" in w for w in res["warnings"]))
        self.assertTrue(any("in-the-money" in w and "flagged debt" in w for w in res["warnings"]))
        self.assertFalse(any("(< 6)" in w for w in res["warnings"]))
        self.assertFalse(any("Mixed lease" in w for w in res["warnings"]))

    def test_hand_computed_single_peer_negative_ev_and_edge_warnings(self):
        # Single peer (edge case n=1), mixed lease flags, stale estimate_date,
        # GAAP/adjusted margin mismatch, extreme multiple >100x, non-positive implied equity.
        case = {
            "currency": "USD",
            "unit": "millions",
            "as_of_date": "2026-06-01",
            "subject": _simple_company(
                "Levered Co", price=10, basic=10, debt=500, cash=20, leases=30, before_lease=False,
                rev1=100, ebitda1=10, ebit1=5, ni1=-5, rev2=105, ebitda2=11, ebit2=6, ni2=-2,
                ebitda_margin=0.25, estimate_date="2026-01-01",
            ),
            "peers": [
                _simple_company(
                    "TinyEarn Peer", price=50, basic=10, debt=10, cash=10, leases=50, before_lease=True,
                    rev1=200, ebitda1=4, ebit1=3, ni1=2, rev2=240, ebitda2=5, ebit2=4, ni2=3,
                    estimate_date="2026-05-20",
                ),
            ],
        }
        res = COMPS.analyze(case)
        # Peer EV = 500 + 10 + 50 - 10 = 550; EV/Sales = 2.75, EV/EBITDA = 137.5 (>100x), P/E = 250 (>100x)
        peer = res["peers"][0]
        self.assertEqual(peer["valuation"]["enterprise_value"], 550.0)
        self.assertEqual(peer["multiples"]["ev_sales"]["value"], 2.75)
        self.assertEqual(peer["multiples"]["ev_ebitda"]["value"], 137.5)
        # Single peer quartiles collapse to the single value
        self.assertEqual(res["peer_statistics"]["multiples"]["ev_sales"]["q1"], 2.75)
        self.assertEqual(res["peer_statistics"]["multiples"]["ev_sales"]["median"], 2.75)
        self.assertEqual(res["peer_statistics"]["multiples"]["ev_sales"]["q3"], 2.75)
        # Subject implied EV via EV/Sales = 2.75 * 100 = 275; ev_bridge = 480 -> implied_equity = -205
        self.assertEqual(res["implied_subject_valuation"]["ev_sales"]["median"]["implied_equity_value"], -205.0)
        self.assertEqual(res["implied_subject_valuation"]["ev_sales"]["median"]["implied_price_per_share"], -20.5)
        # Subject negative net_income -> P/E null & implied P/E unavailable
        self.assertIsNone(res["subject"]["multiples"]["pe"]["value"])
        self.assertFalse(res["implied_subject_valuation"]["pe"]["available"])
        # OLS unavailable with 1 peer
        self.assertFalse(res["growth_regression"]["available"])

        joined = "\n".join(res["warnings"])
        self.assertIn("Mixed lease accounting", joined)
        self.assertIn("may be stale", joined)
        self.assertIn(">500 bps", joined)
        self.assertIn("extreme (137.5x)", joined)
        self.assertIn("zero floor under limited liability", joined)
        self.assertIn("(< 6)", joined)

        # Negative EV peer (net-net cash > market cap + debt) & run_growth_regression=False
        net_net = {
            "currency": "USD",
            "unit": "millions",
            "run_growth_regression": False,
            "subject": _simple_company("Subj", rev1=100, ebitda1=20, ebit1=10, ni1=5, rev2=110, ebitda2=22, ebit2=11, ni2=6),
            "peers": [
                _simple_company("NetNet Peer", price=5, basic=10, debt=0, cash=200, rev1=100, ebitda1=20, ebit1=10, ni1=5,
                                rev2=110, ebitda2=22, ebit2=11, ni2=6),
            ],
        }
        res_nn = COMPS.analyze(net_net)
        self.assertIsNone(res_nn["growth_regression"])
        self.assertEqual(res_nn["peers"][0]["valuation"]["enterprise_value"], -150.0)
        self.assertIsNone(res_nn["peers"][0]["multiples"]["ev_sales"]["value"])
        self.assertEqual(res_nn["peers"][0]["multiples"]["ev_sales"]["reason"], "Enterprise value is zero or negative")
        self.assertEqual(res_nn["peers"][0]["multiples"]["pe"]["value"], 10.0)
        self.assertFalse(res_nn["implied_subject_valuation"]["ev_sales"]["available"])

    def test_ols_degenerate_cases(self):
        # Identical peer growth -> zero S_xx -> OLS unavailable
        same_g = {
            "currency": "USD",
            "unit": "millions",
            "subject": _simple_company("S", revenue_growth=0.10),
            "peers": [
                _simple_company("A", price=10, revenue_growth=0.10),
                _simple_company("B", price=20, revenue_growth=0.10),
            ],
        }
        res_g = COMPS.analyze(same_g)
        self.assertFalse(res_g["growth_regression"]["available"])
        self.assertIn("Zero variance in peer revenue_growth", res_g["growth_regression"]["reason"])

        # Identical peer EV/Sales -> zero S_yy -> slope=0, R^2=null
        same_y = {
            "currency": "USD",
            "unit": "millions",
            "subject": _simple_company("S", revenue_growth=0.30),
            "peers": [
                _simple_company("A", price=10, basic=50, debt=100, cash=100, rev1=250, rev2=275, revenue_growth=0.10),
                _simple_company("B", price=20, basic=50, debt=100, cash=100, rev1=500, rev2=600, revenue_growth=0.20),
            ],
        }
        res_y = COMPS.analyze(same_y)
        self.assertTrue(res_y["growth_regression"]["available"])
        self.assertEqual(res_y["growth_regression"]["slope"], 0.0)
        self.assertEqual(res_y["growth_regression"]["intercept"], 2.0)
        self.assertIsNone(res_y["growth_regression"]["r_squared"])
        self.assertTrue(any("extrapolation" in w for w in res_y["warnings"]))

    def test_forward_ebitda_and_ebit_are_optional(self):
        base = COMPS.analyze(copy.deepcopy(CINDER_CASE))

        # Subject with no forward EBITDA or EBIT: null in one year, absent in the other.
        data = copy.deepcopy(CINDER_CASE)
        data["subject"].pop("ebitda_margin")
        data["subject"]["fy1"].update({"ebitda": None, "ebit": None})
        del data["subject"]["fy2"]["ebitda"], data["subject"]["fy2"]["ebit"]
        res = COMPS.analyze(data)
        subject = res["subject"]
        self.assertIsNone(subject["calendarised"]["ebitda"])
        self.assertIsNone(subject["calendarised"]["ebit"])
        self.assertIsNone(subject["operating_metrics"]["ebitda_margin"])
        for key, label in (("ev_ebitda", "EBITDA"), ("ev_ebit", "EBIT")):
            self.assertEqual(subject["multiples"][key],
                             {"value": None, "reason": f"Forward {label} not supplied for both fiscal years"})
            self.assertEqual(res["implied_subject_valuation"][key],
                             {"available": False, "reason": f"Subject forward {label} not supplied for both fiscal years"})
        # Everything that does not need them is unchanged.
        self.assertEqual(subject["multiples"]["ev_sales"], base["subject"]["multiples"]["ev_sales"])
        self.assertEqual(subject["multiples"]["pe"], base["subject"]["multiples"]["pe"])
        self.assertEqual(subject["valuation"], base["subject"]["valuation"])
        self.assertEqual(res["implied_subject_valuation"]["ev_sales"], base["implied_subject_valuation"]["ev_sales"])
        self.assertEqual(res["implied_subject_valuation"]["pe"], base["implied_subject_valuation"]["pe"])
        self.assertEqual(res["peer_statistics"], base["peer_statistics"])
        self.assertIn("Cinder Motion Systems: EV/EBITDA is null (Forward EBITDA not supplied for both fiscal years).",
                      res["warnings"])

        # A figure in one year only cannot be calendarised either.
        data = copy.deepcopy(CINDER_CASE)
        data["subject"].pop("ebitda_margin")
        data["subject"]["fy2"]["ebitda"] = None
        res = COMPS.analyze(data)
        self.assertIsNone(res["subject"]["multiples"]["ev_ebitda"]["value"])
        self.assertEqual(res["subject"]["multiples"]["ev_ebit"], base["subject"]["multiples"]["ev_ebit"])

        # A peer without them drops out of those two peer statistics only.
        data = copy.deepcopy(CINDER_CASE)
        peer = data["peers"][0]
        peer.pop("ebitda_margin", None)
        for year in ("fy1", "fy2"):
            peer[year]["ebitda"] = None
            peer[year]["ebit"] = None
        res = COMPS.analyze(data)
        base_stats, stats = base["peer_statistics"]["multiples"], res["peer_statistics"]["multiples"]
        for key in ("ev_ebitda", "ev_ebit"):
            self.assertEqual(stats[key]["count_used"], base_stats[key]["count_used"] - 1)
            self.assertEqual(stats[key]["excluded_count"], base_stats[key]["excluded_count"] + 1)
        self.assertEqual(stats["ev_sales"], base_stats["ev_sales"])
        self.assertEqual(stats["pe"], base_stats["pe"])
        self.assertIsNone(res["peers"][0]["multiples"]["ev_ebitda"]["value"])

        # Still a number when given: a string is rejected, not read as missing.
        data = copy.deepcopy(CINDER_CASE)
        data["subject"]["fy1"]["ebitda"] = "n/a"
        with self.assertRaisesRegex(ValueError, "finite number"):
            COMPS.analyze(data)

    def test_validation_errors(self):
        mutations = [
            ("non_dict", lambda _: [1, 2], "must be an object"),
            ("unknown_top", lambda d: d.update({"extra": 1}), "Unknown field"),
            ("missing_currency", lambda d: d.pop("currency"), "Missing required"),
            ("empty_unit", lambda d: d.update({"unit": "  "}), "unit must be"),
            ("bad_month_high", lambda d: d.update({"target_calendar_month": 13}), "between 1 and 12"),
            ("bad_month_bool", lambda d: d.update({"target_calendar_month": True}), "between 1 and 12"),
            ("bad_run_reg", lambda d: d.update({"run_growth_regression": "yes"}), "boolean"),
            ("bad_date", lambda d: d.update({"as_of_date": "2026-99-01"}), "ISO date"),
            ("empty_peers", lambda d: d.update({"peers": []}), "non-empty list"),
            ("unknown_co_key", lambda d: d["subject"].update({"bogus": 1}), "Unknown field"),
            ("missing_co_key", lambda d: d["subject"].pop("price"), "Missing required"),
            ("blank_name", lambda d: d["subject"].update({"name": ""}), "non-empty string"),
            ("non_bool_lease", lambda d: d["subject"].update({"ebitda_before_lease_expense": 1}), "boolean"),
            ("zero_price", lambda d: d["subject"].update({"price": 0}), "must be positive"),
            ("neg_shares", lambda d: d["subject"].update({"basic_shares": -5}), "must be positive"),
            ("neg_cash", lambda d: d["subject"].update({"cash_and_investments": -1}), "nonnegative"),
            ("neg_debt", lambda d: d["subject"].update({"total_debt": -1}), "nonnegative"),
            ("neg_leases", lambda d: d["subject"].update({"lease_liabilities": -1}), "nonnegative"),
            ("bool_num", lambda d: d["subject"].update({"price": True}), "finite number"),
            ("nan_num", lambda d: d["subject"].update({"price": math.nan}), "finite"),
            ("inf_num", lambda d: d["subject"].update({"price": math.inf}), "finite"),
            ("huge_num", lambda d: d["subject"].update({"cash_and_investments": 1e19}), "magnitude"),
            ("bad_fye", lambda d: d["subject"].update({"fiscal_year_end_month": 0}), "between 1 and 12"),
            ("bad_est_date", lambda d: d["subject"].update({"estimate_date": 20260101}), "ISO date"),
            ("neg_rev", lambda d: d["subject"]["fy1"].update({"revenue": -1}), "nonnegative"),
            ("both_ni_eps", lambda d: d["subject"]["fy1"].update({"eps": 1.0}), "exactly one"),
            ("neither_ni_eps", lambda d: d["subject"]["fy1"].pop("net_income"), "exactly one"),
            ("mixed_fy_basis", lambda d: (d["subject"]["fy2"].pop("net_income"), d["subject"]["fy2"].update({"eps": 1.5})), "same earnings field"),
            ("unknown_fy_key", lambda d: d["subject"]["fy1"].update({"fcf": 10}), "Unknown field"),
            ("unknown_dil_key", lambda d: d["subject"]["dilutive_securities"].update({"psus": 1}), "Unknown field"),
            ("bad_opt_keys", lambda d: d["subject"]["dilutive_securities"].update({"options": [{"count": 1}]}), "count' and 'strike"),
            ("neg_opt_strike", lambda d: d["subject"]["dilutive_securities"].update({"options": [{"count": 1, "strike": -5}]}), "nonnegative"),
            ("neg_rsus", lambda d: d["subject"]["dilutive_securities"].update({"rsus": -1}), "nonnegative"),
            ("bad_conv_treat", lambda d: d["subject"]["dilutive_securities"]["convertibles"][0].update({"treat_as": "hybrid"}), "'equity' or 'debt'"),
            ("zero_conv_px", lambda d: d["subject"]["dilutive_securities"]["convertibles"][0].update({"conversion_price": 0}), "must be positive"),
            ("conv_gt_debt", lambda d: d["subject"].update({"total_debt": 50}), "exceeds total_debt"),
        ]
        for label, mutate, pattern in mutations:
            with self.subTest(case=label):
                data = copy.deepcopy(CINDER_CASE)
                res_mut = mutate(data)
                payload = res_mut if label == "non_dict" else data
                with self.assertRaisesRegex(ValueError, pattern):
                    COMPS.analyze(payload)

    def test_cli_file_stdin_and_errors(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
            json.dump(CINDER_CASE, tmp)
            tmp_path = Path(tmp.name)
        try:
            ok = subprocess.run([sys.executable, str(SCRIPT_PATH), str(tmp_path)], text=True, capture_output=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            parsed = json.loads(ok.stdout)
            self.assertEqual(parsed["subject"]["multiples"]["ev_sales"]["value"], 4.0)
        finally:
            tmp_path.unlink(missing_ok=True)

        for label, args, stdin_txt, err_fragment in [
            ("bad_json", [], "{bad", "Invalid input:"),
            ("empty_stdin", [], "   ", "Empty input"),
            ("extra_args", ["a.json", "b.json"], "", "at most one"),
            ("missing_file", ["/nonexistent/path/comps_missing.json"], "", "Invalid input:"),
        ]:
            with self.subTest(case=label):
                proc = subprocess.run(
                    [sys.executable, str(SCRIPT_PATH), *args],
                    input=stdin_txt,
                    text=True,
                    capture_output=True,
                )
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(proc.stdout, "")
                self.assertEqual(len(proc.stderr.strip().splitlines()), 1)
                self.assertIn(err_fragment, proc.stderr)


if __name__ == "__main__":
    unittest.main()
