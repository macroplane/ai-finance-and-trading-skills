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
        # raised 2 of 3, cut 1 of 3, gap 33.3; median 45.0 is at the underweight threshold
        self.assertEqual((theme["raised_pct"], theme["cut_pct"], theme["median_positioning"]), (66.7, 33.3, 45.0))
        self.assertEqual(theme["stance"], "Underweight")
        self.assertEqual(result["long_candidates"], [])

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
            data = {"stance": stance, "companies": [company(f"T{i}", r, 10) for i, r in enumerate(revisions)]}
            return candidate_screen.screen(data)["themes"][0]
        self.assertEqual(theme([1, 2, 3, 4])["stance"], "Not rated")
        self.assertEqual(theme([1, 2, 3, 4, 5])["stance"], "Neutral")
        self.assertEqual(theme([1, 2, 3, 4, 5], overweight_min_score=50, underweight_max_score=40)["stance"], "Overweight")
        cuts = theme([-1, -2, 3, 4, 0], underweight_max_score=10, overweight_min_score=90)
        self.assertEqual((cuts["stance"], cuts["reason"]), ("Underweight", "cuts match or outnumber raises"))
        flat = theme([0, 0, 0, 0, 0], underweight_max_score=10, overweight_min_score=90)
        self.assertEqual(flat["stance"], "Neutral")

    def test_no_overweight_theme_gives_no_long_candidates(self):
        data = {"companies": [company(f"T{i}", r, 10) for i, r in enumerate([-3, -2, -1, 1, 2])]}
        result = candidate_screen.screen(data)
        self.assertEqual(result["long_candidates"], [])
        self.assertIn("no long candidates: no theme is Overweight under the stated rule", result["warnings"])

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
