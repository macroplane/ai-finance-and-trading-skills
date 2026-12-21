import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/macroplane-trade-ideas"
SCRIPT = SKILL / "scripts/track_record.py"
spec = importlib.util.spec_from_file_location("track_record", SCRIPT)
track_record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(track_record)


def closed(pnl, **extra):
    return {"direction": "long", "status": "closed", "metrics": {"pnl_pct": pnl}, **extra}


class TrackRecordTest(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((SKILL / "references/ideas.json").read_text())

    def test_worked_example_matches_the_documented_record(self):
        result = track_record.audit(self.payload)
        record = result["closed"]
        self.assertEqual(
            {k: record[k] for k in ("count", "wins", "hit_rate_pct", "avg_pnl_pct", "median_pnl_pct", "avg_days_held")},
            {"count": 4, "wins": 2, "hit_rate_pct": 50.0, "avg_pnl_pct": 4.0, "median_pnl_pct": 3.0, "avg_days_held": 15.0},
        )
        self.assertEqual((record["hit_rate_95_low_pct"], record["hit_rate_95_high_pct"]), (15.0, 85.0))
        self.assertEqual((record["avg_win_pct"], record["avg_loss_pct"]), (15.0, -7.0))
        self.assertEqual((record["payoff_ratio"], record["profit_factor"]), (2.14, 2.14))
        self.assertEqual(record["by_close_reason"]["expired"], {"count": 1, "hit_rate_pct": 0.0, "avg_pnl_pct": -4.0})
        self.assertEqual(record["by_kind"]["pair"]["count"], 1)
        self.assertEqual(result["open"], {"count": 2, "avg_mark_pnl_pct": 12.5, "median_mark_pnl_pct": 12.5})
        self.assertEqual(result["excluded"], {"locked": 1, "shared": 0, "open_without_price": 0})
        self.assertEqual(result["pnl_mismatches"], [])
        self.assertEqual(
            result["planned_reward_to_risk"],
            [
                {"idea": "tri_example_1", "levels": "price", "reward_to_risk": 2.0, "break_even_hit_rate_pct": 33.33},
                {"idea": "tri_example_3", "levels": "price", "reward_to_risk": 1.5, "break_even_hit_rate_pct": 40.0},
                {"idea": "tri_example_5", "levels": "price", "reward_to_risk": 3.0, "break_even_hit_rate_pct": 25.0},
                {"idea": "tri_example_6", "levels": "spread", "reward_to_risk": 2.5, "break_even_hit_rate_pct": 28.57},
            ],
        )

    def test_saved_list_response_has_the_compact_row_shape(self):
        # list_trade_ideas returns compact rows: no rationale, no timeline, and each leg reduced to its ticker.
        self.assertEqual(set(self.payload), {"items", "summary", "restricted", "restricted_reason", "locked_count"})
        for item in self.payload["items"]:
            with self.subTest(idea=item["id"]):
                self.assertEqual(set(item) & {"rationale", "updates", "price_series", "thesis_context", "created_at"}, set())
                self.assertEqual(item["instrument"], {"ticker": item["instrument"]["ticker"]})
                self.assertEqual(set(item.get("pair", {"ticker": ""})), {"ticker"})
        summary = self.payload["summary"]
        record = track_record.audit(self.payload)
        self.assertEqual((summary["closed_count"], summary["hit_rate_pct"], summary["avg_realised_pnl_pct"]),
                         (record["closed"]["count"], record["closed"]["hit_rate_pct"], record["closed"]["avg_pnl_pct"]))
        self.assertEqual((summary["open_count"], summary["open_avg_pnl_pct"]),
                         (record["open"]["count"], record["open"]["avg_mark_pnl_pct"]))
        self.assertEqual(self.payload["locked_count"], record["excluded"]["locked"])

    def test_compact_pair_row_is_a_pair_even_without_leg_prices(self):
        row = {"id": "tri_example_8", "global": False, "title": "Long A / short B", "direction": "long",
               "instrument": {"ticker": "AAAA"}, "pair": {"ticker": "BBBB"}, "entry_date": "2026-01-05",
               "entry_price": 100, "currency": "USD", "target_price": 130, "stop_price": 90, "status": "closed",
               "close_reason": "manual", "exit_date": "2026-01-25", "exit_price": 110, "metrics": {"pnl_pct": 6}}
        result = track_record.audit({"items": [row]})
        # Without the pair leg's prices the primary-leg return (+10) is not the pair P&L: the reported figure stands.
        self.assertEqual(result["closed"]["avg_pnl_pct"], 6.0)
        self.assertEqual(result["closed"]["by_kind"], {"pair": {"count": 1, "hit_rate_pct": 100.0, "avg_pnl_pct": 6.0}})
        # Price levels on a pair sit on the primary leg alone, so they are not the pair's plan.
        self.assertEqual(result["planned_reward_to_risk"], [])

    def test_pair_plan_uses_the_spread_target_and_stop(self):
        pair = {"direction": "short", "status": "open", "entry_price": 200, "pair_entry_price": 30,
                "pair": {"ticker": "ELMF"}, "spread_target_pct": 25, "spread_stop_pct": -10,
                "metrics": {"last_price": 190, "pair_last_price": 31.5}}
        self.assertEqual(track_record.planned_levels(pair), (2.5, "spread"))
        self.assertAlmostEqual(track_record.planned_reward_to_risk(dict(pair, spread_target_pct=24, spread_stop_pct=-16)), 1.5)
        plan = track_record.audit([dict(pair, id="tri_example_6")])["planned_reward_to_risk"]
        # 25 / |-10| = 2.5 and 1 / (1 + 2.5) = 28.57%.
        self.assertEqual(plan, [{"idea": "tri_example_6", "levels": "spread", "reward_to_risk": 2.5, "break_even_hit_rate_pct": 28.57}])

    def test_pair_without_both_usable_spread_levels_has_no_plan(self):
        pair = {"direction": "long", "status": "open", "entry_price": 100, "pair_entry_price": 50,
                "metrics": {"last_price": 110, "pair_last_price": 48}}
        cases = {
            "no spread levels": {},
            "target only": {"spread_target_pct": 25},
            "stop only": {"spread_stop_pct": -15},
            "price levels are not spread levels": {"target_price": 130, "stop_price": 90},
            "positive stop": {"spread_target_pct": 25, "spread_stop_pct": 15},
            "zero stop": {"spread_target_pct": 25, "spread_stop_pct": 0},
            "negative target": {"spread_target_pct": -5, "spread_stop_pct": -15},
            "zero target": {"spread_target_pct": 0, "spread_stop_pct": -15},
        }
        for name, levels in cases.items():
            with self.subTest(case=name):
                idea = dict(pair, **levels)
                self.assertIsNone(track_record.planned_reward_to_risk(idea))
                result = track_record.audit([idea])
                self.assertEqual(result["planned_reward_to_risk"], [])
                self.assertEqual(result["open"]["avg_mark_pnl_pct"], 14.0)

    def test_single_leg_idea_ignores_spread_levels_and_wrong_side_price_levels(self):
        long_idea = {"direction": "long", "status": "open", "entry_price": 50, "target_price": 60, "stop_price": 45,
                     "spread_target_pct": 25, "spread_stop_pct": -5, "metrics": {"last_price": 52}}
        self.assertEqual(track_record.planned_levels(long_idea), (2.0, "price"))
        self.assertEqual(track_record.planned_levels(dict(long_idea, stop_price=55)), (None, None))
        self.assertEqual(track_record.planned_levels(dict(long_idea, target_price=None)), (None, None))

    def test_example_document_quotes_the_real_output(self):
        output = subprocess.run(
            [sys.executable, str(SCRIPT), str(SKILL / "references/ideas.json")], capture_output=True, text=True, check=True
        ).stdout
        printed = json.loads(output)["closed"]
        example = (SKILL / "references/example.md").read_text()
        block = example.split('"closed": {', 1)[1].split("}", 1)[0]
        quoted = json.loads("{" + block + "}")
        self.assertEqual(quoted, {k: printed[k] for k in quoted})

    def test_pair_pnl_is_long_leg_minus_short_leg_for_either_primary_side(self):
        # Pinned to the Macroplane Trade Tracker fixture: A 100 -> 110, B 50 -> 48.
        long_primary = {"direction": "long", "status": "open", "entry_price": 100, "pair_entry_price": 50,
                        "metrics": {"last_price": 110, "pair_last_price": 48}}
        self.assertAlmostEqual(track_record.idea_pnl(long_primary)[0], 14.0)
        short_primary = dict(long_primary, direction="short")
        self.assertAlmostEqual(track_record.idea_pnl(short_primary)[0], -14.0)

    def test_short_pnl_and_plan_use_the_short_side(self):
        idea = {"direction": "short", "status": "open", "entry_price": 200, "target_price": 160, "stop_price": 220,
                "metrics": {"last_price": 165}}
        self.assertAlmostEqual(track_record.idea_pnl(idea)[0], 17.5)
        self.assertAlmostEqual(track_record.planned_reward_to_risk(idea), 2.0)

    def test_wilson_interval_matches_hand_calculation(self):
        low, high = track_record.wilson_interval(8, 10)
        # centre (0.8 + 0.19208) / 1.38416 = 0.71673, half 1.96 * sqrt(0.016 + 0.009604) / 1.38416 = 0.22658
        self.assertAlmostEqual(low, 0.4902, places=3)
        self.assertAlmostEqual(high, 0.9433, places=3)
        self.assertEqual(track_record.wilson_interval(0, 5)[0], 0.0)
        self.assertEqual(track_record.wilson_interval(5, 5)[1], 1.0)

    def test_flat_close_is_not_a_hit_and_losers_stay_in_the_denominator(self):
        record = track_record.audit([closed(0), closed(5), closed(-5, close_reason="expired")])["closed"]
        self.assertEqual((record["wins"], record["hit_rate_pct"]), (1, 33.33))
        self.assertEqual(record["avg_loss_pct"], -5.0)

    def test_reported_pnl_that_disagrees_with_prices_is_listed(self):
        payload = copy.deepcopy(self.payload)
        payload["items"][0]["metrics"]["pnl_pct"] = 25
        result = track_record.audit(payload)
        self.assertEqual(result["pnl_mismatches"], [{"idea": "tri_example_1", "reported_pnl_pct": 25, "recomputed_pnl_pct": 20.0}])
        self.assertEqual(result["closed"]["avg_pnl_pct"], 4.0)

    def test_ideas_shared_by_other_members_stay_out_of_the_callers_record(self):
        mixed = track_record.audit([closed(10), closed(-5), closed(40, shared=True), closed(30, shared=True)])
        self.assertEqual((mixed["closed"]["count"], mixed["closed"]["hit_rate_pct"], mixed["closed"]["avg_pnl_pct"]), (2, 50.0, 2.5))
        self.assertEqual(mixed["excluded"]["shared"], 2)
        self.assertTrue(any(w.startswith("ideas shared by other members: 2.") for w in mixed["warnings"]))

    def test_a_list_of_only_shared_ideas_is_audited_as_the_other_members_record(self):
        payload = [closed(40, shared=True), closed(-10, shared=True), {"locked": True}]
        result = track_record.audit(payload)
        self.assertEqual((result["closed"]["count"], result["closed"]["avg_pnl_pct"]), (2, 15.0))
        self.assertEqual(result["excluded"], {"locked": 1, "shared": 0, "open_without_price": 0})
        self.assertIn("every idea here was shared by another member: this is their record, not the caller's", result["warnings"])

    def test_record_without_wins_or_without_closes_reports_gaps(self):
        only_losses = track_record.audit([closed(-3), closed(-1)])
        self.assertIsNone(only_losses["closed"]["payoff_ratio"])
        self.assertIsNone(only_losses["closed"]["avg_win_pct"])
        open_only = track_record.audit([{"direction": "long", "status": "open", "entry_price": 10, "metrics": {"last_price": 11}}])
        self.assertIsNone(open_only["closed"])
        self.assertIn("no closed ideas: there is no realised record yet", open_only["warnings"])
        unpriced = track_record.audit([{"direction": "long", "status": "open", "entry_price": 10}])
        self.assertEqual(unpriced["excluded"]["open_without_price"], 1)

    def test_invalid_input_is_rejected(self):
        cases = {
            "direction must be long or short": [{"direction": "flat", "status": "closed"}],
            "status must be open or closed": [{"direction": "long", "status": "paused"}],
            "entry_price must be positive": [{"direction": "long", "status": "closed", "entry_price": 0, "exit_price": 5}],
            "exit_price must be a finite number": [{"direction": "long", "status": "closed", "entry_price": 5, "exit_price": "6"}],
            "closed idea needs exit prices or metrics.pnl_pct": [{"direction": "long", "status": "closed", "entry_price": 5}],
            "exit_date is before entry_date": [closed(1, entry_date="2026-02-01", exit_date="2026-01-01")],
            "spread_stop_pct must be a finite number": [closed(1, pair={"ticker": "BBBB"}, spread_target_pct=25, spread_stop_pct="-15")],
            "spread_target_pct must be a finite number": [closed(1, pair={"ticker": "BBBB"}, spread_target_pct=float("inf"), spread_stop_pct=-15)],
            "target_price must be a finite number": [closed(1, entry_price=50, target_price="60", stop_price=45)],
            "expected a list of ideas": {"ideas": []},
        }
        for message, payload in cases.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(track_record.InputError, message):
                    track_record.audit(payload)

    def test_command_line_reports_errors_without_a_traceback(self):
        run = subprocess.run([sys.executable, str(SCRIPT)], input="not json", capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertTrue(run.stderr.startswith("error: "))
        self.assertNotIn("Traceback", run.stderr)


if __name__ == "__main__":
    unittest.main()
