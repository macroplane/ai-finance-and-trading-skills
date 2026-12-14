import json
from pathlib import Path
import subprocess
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "macroplane-accounts"


class NetWorthTest(unittest.TestCase):
    def setUp(self):
        example = (SKILL / "references/example.md").read_text()
        self.data = json.loads(example.split("```json")[1].split("```")[0])

    def run_checker(self):
        return subprocess.run([sys.executable, str(SKILL / "scripts/net_worth.py")],
                              text=True, capture_output=True, input=json.dumps(self.data))

    def test_payment(self):
        result = json.loads(self.run_checker().stdout)
        self.assertEqual(result["change"], -200)
        self.assertEqual(result["change_pct"], -0.09)

    def test_missing_closes(self):
        self.data["points"][0]["net_worth"] = None
        result = json.loads(self.run_checker().stdout)
        self.assertIsNone(result["change"])
        self.assertEqual(result["gaps"], ["2026-06-01"])

    def test_negative_start(self):
        self.data["points"][0].update(assets=1, liabilities=11, net_worth=-10)
        result = json.loads(self.run_checker().stdout)
        self.assertEqual(result["change"], 217810)
        self.assertIsNone(result["change_pct"])

    def test_debt_sign_and_sort_order(self):
        self.data["points"].reverse()
        self.assertNotEqual(self.run_checker().returncode, 0)
        self.data["points"].reverse()
        self.data["points"][0]["liabilities"] *= -1
        self.assertNotEqual(self.run_checker().returncode, 0)
