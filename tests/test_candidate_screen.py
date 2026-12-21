import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/macroplane-theme-to-trade"
SCRIPT = SKILL / "scripts/candidate_screen.py"
spec = importlib.util.spec_from_file_location("candidate_screen", SCRIPT)
candidate_screen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate_screen)


def company(ticker, rev30, growth, **extra):
    base = {"ticker": ticker, "themes": ["Theme"], "analysts": 10, "eps_rev_30d_pct": rev30,
            "revenue_growth_next_y_pct": growth}
    base.update(extra)
    return base


class CandidateScreenTest(unittest.TestCase):
    def setUp(self):
        self.universe = json.loads((SKILL / "references/universe.json").read_text())

    def test_percentile_ranks(self):
        ranks = candidate_screen.percentile_ranks
        self.assertEqual(ranks({"a": 1, "b": 2, "c": 3}), {"a": 0.0, "b": 50.0, "c": 100.0})
        self.assertEqual(ranks({"a": 1, "b": 1, "c": 3}), {"a": 25.0, "b": 25.0, "c": 100.0})
        self.assertEqual(ranks({"a": 5, "b": 5}), {"a": 50.0, "b": 50.0})
        self.assertEqual(ranks({"a": -4}), {"a": 50.0})
        self.assertEqual(ranks({}), {})

    def test_worked_example(self):
        result = candidate_screen.screen(self.universe)
        self.assertEqual(result["universe"], {"companies": 16, "scored": 15, "themes": 3})
        themes = {t["theme"]: t for t in result["themes"]}
        self.assertEqual([t["theme"] for t in result["themes"]], ["Optical links", "Rack power", "Legacy connectors"])
        self.assertEqual({name: t["stance"] for name, t in themes.items()},
                         {"Optical links": "Overweight", "Rack power": "Neutral", "Legacy connectors": "Underweight"})
        self.assertEqual((themes["Rack power"]["median_positioning"], themes["Rack power"]["raised_pct"],
                          themes["Rack power"]["cut_pct"]), (54.7, 50.0, 33.3))
        self.assertEqual((themes["Optical links"]["scored"], themes["Optical links"]["members"]), (5, 6))
        self.assertEqual([c["ticker"] for c in result["long_candidates"]], ["HLX", "QTZ", "NWC"])
        self.assertEqual([c["ticker"] for c in result["weak_candidates"]], ["PIN", "TRM", "CNX"])
        nwc = result["long_candidates"][2]
        # 13/14, 13/14, 13/14 -> 92.9; (12/14 + 12/13) / 2 -> 89.0; 0.6 * 92.86 + 0.4 * 89.01 -> 91.3
        self.assertEqual((nwc["revisions_score"], nwc["growth_score"], nwc["positioning"]), (92.9, 89.0, 91.3))
        # 60 / 4 = 15.0, tied with PIN among 14 valued: (9 + 0.5) / 13 -> 73.1
        self.assertEqual((nwc["forward_pe"], nwc["valuation_score"]), (15.0, 73.1))
        self.assertEqual(result["weak_candidates"][0]["valuation_score"], 73.1)
        self.assertEqual(result["excluded"], [{"ticker": "TNY", "reason": "fewer than 5 analysts"}])
        self.assertEqual(result["warnings"], [
            "only 15 companies scored: percentile ranks are coarse in a small universe",
            "3 of 3 long candidates depend on cloud capital spending: treat them as one bet",
            "1 scored company has no forward P/E and no valuation score",
        ])

    def test_hand_computed_three_company_universe(self):
        data = {
            "stance": {"min_scored": 3},
            "companies": [
                company("AAA", 4.0, 30, eps_rev_prior_60d_pct=2.0, analysts_up=6, analysts_down=1,
                        eps_growth_next_y_pct=50, eps_this_y=2.0, eps_next_y=3.0, price=30.0,
                        price_currency="USD", eps_currency="USD"),
                company("BBB", 1.0, 10, eps_rev_prior_60d_pct=2.0, analysts_up=3, analysts_down=3,
                        eps_growth_next_y_pct=20, eps_this_y=1.0, eps_next_y=1.2, price=24.0,
                        price_currency="USD", eps_currency="USD"),
                company("CCC", -2.0, 20, eps_rev_prior_60d_pct=-1.0, analysts_up=1, analysts_down=5,
                        eps_growth_next_y_pct=5, eps_this_y=4.0, eps_next_y=4.2, price=42.0,
                        price_currency="USD", eps_currency="USD"),
            ],
        }
        result = candidate_screen.screen(data)
        # AAA: rev30 100, prior60 tie at top (1 + 0.5) / 2 = 75, net 100 -> 91.67; growth 100, 100 -> 100
        # positioning 0.6 * 91.67 + 0.4 * 100 = 95.0. P/E 30 / 3 = 10, tied lowest with CCC -> (1 + 0.5) / 2 = 75.
        aaa, bbb, ccc = result["ranked"]
        self.assertEqual((aaa["revisions_score"], aaa["growth_score"], aaa["positioning"]), (91.7, 100.0, 95.0))
        self.assertEqual((aaa["forward_pe"], aaa["valuation_score"]), (10.0, 75.0))
        # BBB: revisions (50 + 75 + 50) / 3 = 58.33, growth (0 + 50) / 2 = 25 -> 0.6 * 58.33 + 0.4 * 25 = 45.0
        self.assertEqual((bbb["ticker"], bbb["revisions_score"], bbb["growth_score"], bbb["positioning"]),
                         ("BBB", 58.3, 25.0, 45.0))
        # CCC: revisions 0, growth (50 + 0) / 2 = 25 -> 10.0. Multiples 20, 10 and 10: CCC ties AAA at the top.
        self.assertEqual((ccc["ticker"], ccc["positioning"], ccc["forward_pe"]), ("CCC", 10.0, 10.0))
        self.assertEqual((bbb["forward_pe"], bbb["valuation_score"], ccc["valuation_score"]), (20.0, 0.0, 75.0))
        theme = result["themes"][0]
        # raised 2 of 3, cut 1 of 3, gap 33.3. With one theme the median (45.0) is relative to the theme
        # itself, so breadth alone decides: the 33.3 gap clears the 20 threshold.
        self.assertEqual((theme["raised_pct"], theme["cut_pct"], theme["median_positioning"]), (66.7, 33.3, 45.0))
        self.assertEqual(theme["stance"], "Overweight")
        self.assertEqual([c["ticker"] for c in result["long_candidates"]], ["AAA", "BBB"])
        self.assertEqual(result["weak_candidates"], [])

        # The same three beside a second theme: the median counts again, and 45.0 is at the underweight threshold.
        data["companies"].append(company("ZZZ", 1.0, 20, themes=["Other"], eps_rev_prior_60d_pct=2.0,
                                         analysts_up=3, analysts_down=3, eps_growth_next_y_pct=20))
        themes = {t["theme"]: t for t in candidate_screen.screen(data)["themes"]}
        self.assertEqual(themes["Other"]["stance"], "Not rated")
        self.assertLessEqual(themes["Theme"]["median_positioning"], 45.0)
        self.assertEqual((themes["Theme"]["stance"], themes["Theme"]["reason"]),
                         ("Underweight", "median score is at or below the underweight threshold"))

    def test_exclusions_and_flags(self):
        data = {
            "stance": {"min_scored": 1},
            "companies": [
                company("FEW", 5.0, 10, analysts=4),
                company("NOREV", None, 10),
                company("LOSS", 3.0, 20, eps_growth_next_y_pct=300, eps_this_y=-1.0, eps_next_y=2.0, price=20.0,
                        price_currency="USD", eps_currency="USD"),
                company("NEG", 2.0, 15, eps_next_y=-0.5, price=10.0, price_currency="USD", eps_currency="USD"),
                company("FX", 1.0, 12, eps_next_y=2.0, price=30.0, price_currency="JPY", eps_currency="USD"),
                company("NOCCY", 0.5, 11, eps_next_y=2.0, price=30.0),
                company("TWO", 4.0, 25, themes=["Theme", "Other"]),
            ],
        }
        result = candidate_screen.screen(data)
        self.assertEqual(result["excluded"], [
            {"ticker": "FEW", "reason": "fewer than 5 analysts"},
            {"ticker": "NOREV", "reason": "no 30-day estimate revision"},
        ])
        flags = {c["ticker"]: c["flags"] for c in result["ranked"]}
        self.assertEqual(flags["LOSS"], ["EPS growth ignored: current-year EPS is not positive"])
        self.assertEqual(flags["NEG"], ["no forward P/E: next-year EPS is not positive"])
        self.assertEqual(flags["FX"], ["no forward P/E: price in JPY, estimate in USD"])
        self.assertEqual(flags["NOCCY"], ["no forward P/E: currency of price or estimate not stated"])
        self.assertEqual(flags["TWO"], ["in 2 themes: count it once"])
        valued = {c["ticker"]: c["forward_pe"] for c in result["ranked"]}
        self.assertEqual(valued, {"LOSS": 10.0, "NEG": None, "FX": None, "NOCCY": None, "TWO": None})
        self.assertIn("4 scored companies have no forward P/E and no valuation score", result["warnings"])

    def test_revisions_only_when_no_growth(self):
        data = {"stance": {"min_scored": 1}, "companies": [company("A", 2.0, None), company("B", 1.0, None)]}
        result = candidate_screen.screen(data)
        first = result["ranked"][0]
        self.assertEqual((first["ticker"], first["positioning"], first["growth_score"]), ("A", 100.0, None))
        self.assertEqual(first["flags"], ["positioning uses revisions only: no usable growth estimate"])

    def test_stance_rules(self):
        def theme(revisions, **stance):
            # A one-company second theme at the median revision keeps the universe multi-theme, so the
            # median score counts, and leaves the first theme's median percentile at 50.
            middle = sorted(revisions)[len(revisions) // 2]
            companies = [company(f"T{i}", r, 10) for i, r in enumerate(revisions)]
            companies.append(company("OTHER", middle, 10, themes=["Other"]))
            themes = candidate_screen.screen({"stance": stance, "companies": companies})["themes"]
            return next(t for t in themes if t["theme"] == "Theme")
        self.assertEqual(theme([1, 2, 3, 4])["stance"], "Not rated")
        neutral = theme([1, 2, 3, 4, 5])
        self.assertEqual((neutral["median_positioning"], neutral["stance"]), (50.0, "Neutral"))
        self.assertEqual(theme([1, 2, 3, 4, 5], overweight_min_score=50, underweight_max_score=40)["stance"], "Overweight")
        cuts = theme([-1, -2, 3, 4, 0], underweight_max_score=10, overweight_min_score=90)
        self.assertEqual((cuts["stance"], cuts["reason"]), ("Underweight", "cuts match or outnumber raises"))
        flat = theme([0, 0, 0, 0, 0], underweight_max_score=10, overweight_min_score=90)
        self.assertEqual(flat["stance"], "Neutral")

    def test_single_theme_stance_rests_on_breadth(self):
        def screen(revisions, **stance):
            return candidate_screen.screen(
                {"stance": stance, "shortlist_size": 2,
                 "companies": [company(f"T{i}", r, 10) for i, r in enumerate(revisions)]})
        # Median is 50 by construction and below the 55 threshold, but four of six raised and one cut: gap 50.
        result = screen([9, 4, 1, 0, 2, -3])
        theme = result["themes"][0]
        self.assertEqual((theme["median_positioning"], theme["raised_pct"], theme["cut_pct"]), (50.0, 66.7, 16.7))
        self.assertEqual(theme["stance"], "Overweight")
        self.assertIn("median score is not used with one theme", theme["reason"])
        self.assertEqual([c["ticker"] for c in result["long_candidates"]], ["T0", "T1"])
        # The theme is Overweight, so its one cut is not a weak candidate.
        self.assertEqual(result["weak_candidates"], [])
        self.assertTrue(any("one theme covers the whole universe" in w for w in result["warnings"]))
        self.assertFalse(any("no long candidates" in w for w in result["warnings"]))

        # A gap under the threshold is Neutral whatever the score thresholds say.
        thin = screen([1, 0, 0, 0, 0, 0], overweight_min_score=10, underweight_max_score=5)
        self.assertEqual(thin["themes"][0]["stance"], "Neutral")
        self.assertEqual(thin["long_candidates"], [])
        # Cuts matching raises is Underweight, and the cuts are the weak candidates.
        weak = screen([2, 1, 0, -1, -4, 0])
        self.assertEqual(weak["themes"][0]["stance"], "Underweight")
        self.assertEqual([c["ticker"] for c in weak["weak_candidates"]], ["T4", "T3"])
        # Still needs the minimum number of scored members.
        self.assertEqual(screen([1, 2, 3, 4])["themes"][0]["stance"], "Not rated")

        # The worked example has three themes and no such warning.
        warnings = candidate_screen.screen(self.universe)["warnings"]
        self.assertFalse(any("one theme covers" in w for w in warnings))

    def test_no_overweight_theme_gives_no_long_candidates(self):
        data = {"companies": [company(f"T{i}", r, 10) for i, r in enumerate([-3, -2, -1, 1, 2])]}
        result = candidate_screen.screen(data)
        self.assertEqual(result["long_candidates"], [])
        self.assertIn("no long candidates: no theme is Overweight under the stated rule", result["warnings"])

    def test_accepts_get_consensus_field_names(self):
        own = [
            {"ticker": "AAA", "themes": ["One"], "analysts": 20, "analysts_up": 8, "analysts_down": 2,
             "eps_rev_30d_pct": 10.0, "eps_rev_prior_60d_pct": 10.0, "revenue_growth_next_y_pct": 30.0,
             "eps_growth_next_y_pct": 40.0, "eps_this_y": 2.0, "eps_next_y": 2.8, "price": 56.0,
             "price_currency": "USD", "eps_currency": "USD"},
            {"ticker": "BBB", "themes": ["Two"], "analysts": 9, "eps_rev_30d_pct": -5.0,
             "revenue_growth_next_y_pct": 4.0, "price": 10.0, "eps_next_y": 1.0,
             "price_currency": "KRW", "eps_currency": "USD"},
        ]
        tool = [
            # (1 + 0.21) / (1 + 0.10) - 1 = 10.0% over the earlier 60 days.
            {"ticker": "AAA", "themes": ["One"], "analyst_count": 20, "eps_revisions_up_30d": 8,
             "eps_revisions_down_30d": 2, "eps_rev_30d_pct": 10.0, "eps_rev_90d_pct": 21.0,
             "rev_growth_next_y_pct": 30.0, "eps_growth_next_y_pct": 40.0, "eps_est_current_y": 2.0,
             "eps_est_next_y": 2.8, "price": 56.0, "currency": "USD", "financial_currency": "USD",
             "forward_pe": 99.0, "fetched_at": "2026-01-05T00:00:00Z"},
            {"ticker": "BBB", "themes": ["Two"], "analyst_count": 9, "eps_rev_30d_pct": -5.0,
             "rev_growth_next_y_pct": 4.0, "price": 10.0, "eps_est_next_y": 1.0,
             "currency": "KRW", "financial_currency": "USD"},
        ]
        from_own = candidate_screen.screen({"companies": own})
        from_tool = candidate_screen.screen({"companies": tool})
        self.assertEqual(from_tool["ranked"], from_own["ranked"])
        aaa, bbb = from_tool["ranked"]
        # The script computes its own multiple (56 / 2.8) and ignores the tool's forward_pe.
        self.assertEqual(aaa["forward_pe"], 20.0)
        self.assertEqual(bbb["flags"], ["no forward P/E: price in KRW, estimate in USD"])
        # The script's own name wins over the tool's.
        tool[1]["analysts"] = 3
        self.assertEqual(candidate_screen.screen({"companies": tool})["excluded"],
                         [{"ticker": "BBB", "reason": "fewer than 5 analysts"}])
        # A 30-day revision of -100% or worse leaves no base to derive the earlier 60 days from.
        wiped = {"ticker": "CCC", "themes": ["One"], "analyst_count": 9, "eps_rev_30d_pct": -100.0, "eps_rev_90d_pct": -100.0}
        prepared = candidate_screen._prepare(wiped, 0, 5)
        self.assertIsNone(prepared["eps_rev_prior_60d_pct"])

    def test_invalid_input(self):
        good = {"companies": [company("A", 1.0, 5)]}
        cases = {
            "not an object": [],
            "no companies": {"companies": []},
            "duplicate": {"companies": [company("A", 1.0, 5), company("A", 2.0, 6)]},
            "no ticker": {"companies": [{"themes": ["T"], "analysts": 5}]},
            "no themes": {"companies": [{"ticker": "A", "themes": [], "analysts": 5}]},
            "bad number": {"companies": [company("A", "high", 5)]},
            "bool number": {"companies": [company("A", True, 5)]},
            "negative analysts": {"companies": [company("A", 1.0, 5, analysts=-1)]},
            "price": {"companies": [company("A", 1.0, 5, price=0)]},
            "up plus down": {"companies": [company("A", 1.0, 5, analysts_up=8, analysts_down=5)]},
            "weights": dict(good, weights={"revisions": 0, "growth": 0}),
            "thresholds": dict(good, stance={"overweight_min_score": 40, "underweight_max_score": 60}),
            "shortlist": dict(good, shortlist_size=0),
            "drivers": dict(good, drivers=["cloud"]),
        }
        for name, payload in cases.items():
            with self.subTest(name), self.assertRaises(candidate_screen.InputError):
                candidate_screen.screen(copy.deepcopy(payload))

    def test_cli(self):
        ok = subprocess.run([sys.executable, str(SCRIPT), str(SKILL / "references/universe.json")],
                            capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["universe"]["scored"], 15)
        bad = subprocess.run([sys.executable, str(SCRIPT)], input='{"companies": []}', capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(bad.stderr.strip(), "error: companies must be a non-empty list")


if __name__ == "__main__":
    unittest.main()
