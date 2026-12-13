import json
import subprocess
import sys
import unittest
from pathlib import Path


HELPER = (Path(__file__).resolve().parents[1] / "skills" /
          "macroplane-portfolio-rebalance" / "scripts" / "cash_mix.py")
CASE = dict(broker_nav=70000, broker_cash=1000, funds=27000, outside_cash=50000,
            yield_balance=36000, annual_pct=5, reserve=25000, purchases=[30000])


class CashMixTest(unittest.TestCase):
    def calculate(self, **changes):
        return subprocess.run([sys.executable, str(HELPER)], text=True, capture_output=True,
                              input=json.dumps({**CASE, **changes}))

    def test_transfer_preserves_combined_value_and_direct_share(self):
        before, after = json.loads(self.calculate().stdout)
        for row in (before, after):
            self.assertEqual(row["combined_assets"], 120000)
            self.assertEqual(row["combined_other_pct"], 35)
        self.assertEqual(after["broker_nav"], 100000)
        self.assertEqual(after["combined_funds_pct"], 47.5)
        self.assertEqual(after["combined_cash_pct"], 17.5)
        self.assertEqual(after["reserve_shortfall"], 4000)
        self.assertEqual(after["annual_interest_forgone"], 800)

    def test_boundaries_and_duplicate_baseline(self):
        rows = json.loads(self.calculate(purchases=[26000, 14000, 0, 26000, 50000]).stdout)
        self.assertEqual([r["annual_gross_interest"] for r in rows], [1800, 1800, 1200, 0])
        self.assertEqual([r["reserve_shortfall"] for r in rows], [0, 0, 0, 24000])

    def test_decimal_rate_and_rounding(self):
        rows = json.loads(self.calculate(annual_pct=4.5, yield_balance=50000,
                                         purchases=[1]).stdout)
        self.assertEqual(rows[1]["annual_interest_forgone"], 0.05)

    def test_invalid_inputs(self):
        for patch in [dict(purchases=[50001]), dict(purchases=[-1]), dict(broker_cash=44000),
                      dict(yield_balance=50001), dict(reserve=True), dict(annual_pct=float("nan")),
                      dict(broker_nav=0, broker_cash=0, funds=0, outside_cash=0, yield_balance=0)]:
            with self.subTest(patch=patch):
                outcome = self.calculate(**patch)
                self.assertNotEqual(outcome.returncode, 0)
                self.assertIn("Invalid scenario", outcome.stderr)
                self.assertEqual(outcome.stdout, "")
