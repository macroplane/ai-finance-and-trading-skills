import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / "skills" / "research-report-writing"
SCRIPT_PATH = SKILL_DIR / "scripts" / "report_lint.py"
DRAFT_PATH = SKILL_DIR / "references" / "draft_report.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("report_lint", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


RL = _load_module()

CLEAN_INITIATION = """\
# Meridian Robotics (MRBT): Company Initiation

Published: March 15, 2026 | Close: $48.00 (2026-03-14) [^1]

## Summary

We initiate with a Neutral view and a 12-month fair value estimate of $52.00 (+8.3% by March 15, 2027) based on 10.0x FY2026E EBITDA [FY2025 10-K](https://sec.example/mrbt-10k). Reported FY2025 revenue reached $1,050.0M (reported fact), while our FY2026E EBITDA of $140.0M (author assumption) sits below consensus of $152.0M as of 2026-03-14 [^2]. We would upgrade if Q2 2026 gross margin exceeds 42.0% with positive free cash flow [^1].

## Thesis Evidence

In 2024 and 2025, Meridian expanded three factories under 5-year leases disclosed in Section 3.2, Item 1B and Note 14 of Form 10-K, while Rule 10b-5 compliance filings showed no restatements. Current assets and current liabilities shifted cleanly as ROE reached 18.0% (Source: FY2025 Form 10-K, p. 38).

| Division | FY2025 Revenue ($M) | Share of Total | Operating Margin | EV/EBITDA Multiple |
| --- | ---: | ---: | ---: | ---: |
| Industrial Arms | $1,250.50 | 83.4% | 19.0% | 11.5x |
| Vision Software | $400.00 | 26.7% | 34.0% | 16.0x |
| Subtotal Core | $1,650.50 | 110.1% | 22.6% | 12.8x |
| Eliminations | ($150.50) | (10.1%) | - | - |
| **Total** | **$1,500.00** | **100.0%** | **20.5%** | **12.0x** |

Source: Meridian Robotics FY2025 Form 10-K, Note 14.

```markdown
# Code block example ignored by linter:
Recently revenue hit $500M and the stock is guaranteed to double.
```

## Valuation: $52.00 Base Case

Our 10-year DCF uses a 4.2% risk-free rate (10-year Treasury yield as of 2026-03-14) and parent-guaranteed senior notes at 5.6% cost of debt, yielding a 9.1% WACC and $52.00 intrinsic value per diluted share over a 12-month horizon (Source: Author DCF model and FY2025 10-K). Future equity returns are not guaranteed and this setup is far from a sure thing.

## Risks

- Backlog cancellations above $75.0M in Q1 2026 Form 10-Q would cut FY2026E EBITDA below $120.0M [^1].

## What Would Change the View

- Upgrade if Q1-Q2 2026 gross margin exceeds 42.0% with operating cash flow above $60.0M [^1].

## Sources and Disclaimer

[^1]: Meridian Robotics FY2025 Form 10-K, filed 2026-02-24; exchange close as of 2026-03-14.
[^2]: Consensus snapshot as of 2026-03-14 (6 analysts).

Disclosure: The author holds no position in Meridian Robotics as of 2026-03-15.

This report is for informational purposes only and is not investment advice.
"""


class ReportLintTest(unittest.TestCase):
    def test_worked_example_exact_findings_and_doc_reproducibility(self):
        draft_text = DRAFT_PATH.read_text(encoding="utf-8")
        result = RL.lint_report(draft_text)

        self.assertEqual(result["rules_run"], RL.ALL_RULES)
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["counts"], {"error": 9, "warning": 2, "info": 0})

        summary = [(f["line"], f["rule_id"], f["severity"]) for f in result["findings"]]
        self.assertEqual(
            summary,
            [
                (1, "as_of_date", "error"),
                (1, "required_sections", "error"),
                (5, "unsourced_figures", "error"),
                (5, "relative_dates", "warning"),
                (5, "promissory_language", "error"),
                (5, "disclaimer_placement", "error"),
                (9, "relative_dates", "warning"),
                (15, "table_arithmetic", "error"),
                (15, "table_arithmetic", "error"),
                (21, "unsourced_figures", "error"),
                (21, "price_target_horizon", "error"),
            ],
        )

        # Verify table arithmetic numbers in messages (485.0 vs 500.0; 97.0% vs 100.0%)
        table_msgs = [f["message"] for f in result["findings"] if f["rule_id"] == "table_arithmetic"]
        self.assertIn("485.0", table_msgs[0])
        self.assertIn("500.0", table_msgs[0])
        self.assertIn("97.0%", table_msgs[1])
        self.assertIn("100.0%", table_msgs[1])

        # Verify SKILL.md command reproduces references/example.md output byte for byte
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        example_md = (SKILL_DIR / "references" / "example.md").read_text(encoding="utf-8")
        cmd = skill_md.split("```sh\n")[1].split("\n```")[0]
        expected_output = (
            example_md.split("## Script output\n\n```json\n")[1].split("\n```")[0] + "\n"
        )
        proc = subprocess.run(cmd, shell=True, cwd=SKILL_DIR, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, expected_output)

        # Verify corrected report in references/example.md passes with 0 errors and 0 warnings
        corrected = example_md.split("## Corrected report")[1].split("```markdown\n")[1].split("\n```")[0]
        clean_res = RL.lint_report(corrected)
        self.assertEqual(clean_res["findings"], [])
        self.assertEqual(clean_res["counts"], {"error": 0, "warning": 0, "info": 0})
        self.assertEqual(clean_res["warnings"], [])

    def test_hand_computed_clean_initiation_report_zero_false_positives(self):
        res = RL.lint_report(CLEAN_INITIATION)
        self.assertEqual(res["findings"], [], msg=json.dumps(res["findings"], indent=2))
        self.assertEqual(res["counts"], {"error": 0, "warning": 0, "info": 0})
        self.assertEqual(res["warnings"], [])

    def test_hand_computed_faulty_thematic_report_all_rules(self):
        # Put date on line 18 (after 15-line header window) so as_of_date fails.
        # Omit summary_or_view, valuation, risks, sources; include What Would Change the View
        # to prove "What Would Change the View" does NOT satisfy summary_or_view.
        filler = "\n".join(f"Background note line {k}." for k in range(1, 13))
        report = (
            "# Industrial Automation Theme\n\n"
            f"{filler}\n\n"
            "## Thesis\n\n"
            "Date: 2026-03-15\n\n"
            "- Sector capex reached 2.4 bn this year without a link.\n"
            "- Peer multiples sit at 14.5x today.\n\n"
            "The stock is not cheap, yet returns are guaranteed and it is a can't lose trade that will double next month.\n"
            "It offers risk-free upside and is certain to beat estimates two quarters ago.\n\n"
            "PT $85 implies 40% upside and expected return of 22% (Source: Author estimate).\n\n"
            "| Bucket | Amount ($M) | Weight |\n"
            "| --- | ---: | ---: |\n"
            "| Hardware | $1,200.50 | 80.0% |\n"
            "| Rebates | ($200.50) | (10.0%) |\n"
            "| Services | $50.00 | 30.0% |\n"
            "| **Total** | **$1,000.00** | **100.0%** |\n\n"
            "## What Would Change the View\n\n"
            "Order books contracting.\n"
        )
        res = RL.lint_report(report)
        by_rule = {}
        for f in res["findings"]:
            by_rule.setdefault(f["rule_id"], []).append(f)

        # 1. as_of_date failed because date is on line 18 (> 15)
        self.assertEqual(len(by_rule["as_of_date"]), 1)

        # 2. required_sections missing: summary_or_view, valuation, risks, sources (4 missing)
        missing_secs = [f["excerpt"] for f in by_rule["required_sections"]]
        self.assertEqual(
            missing_secs,
            [
                "Missing section: summary_or_view",
                "Missing section: valuation",
                "Missing section: risks",
                "Missing section: sources",
            ],
        )

        # 3. unsourced_figures: 2 bullet items (2.4 bn, 14.5x) + 1 table without Source: below
        self.assertEqual(len(by_rule["unsourced_figures"]), 3)

        # 4. relative_dates: 'this year', 'today', 'next month', 'two quarters ago' (4 lines)
        self.assertEqual(len(by_rule["relative_dates"]), 4)

        # 5. promissory_language: guaranteed, can't lose, will double, risk-free, certain to (5 findings)
        self.assertEqual(len(by_rule["promissory_language"]), 5)

        # 6. price_target_horizon: PT $85 / 40% upside block has no horizon
        self.assertEqual(len(by_rule["price_target_horizon"]), 1)

        # 7. disclaimer_placement: 0 disclaimers -> error
        self.assertEqual(len(by_rule["disclaimer_placement"]), 1)
        self.assertEqual(by_rule["disclaimer_placement"][0]["severity"], "error")

        # 8. table_arithmetic: Amount sums to 1200.50 - 200.50 + 50.00 = 1050.00 vs 1000.00 (diff 50 > 5.00 -> error);
        #    Weight sums to 80.0 - 10.0 + 30.0 = 100.0% -> passes!
        self.assertEqual(len(by_rule["table_arithmetic"]), 1)
        self.assertIn("1050.00", by_rule["table_arithmetic"][0]["message"])

    def test_table_tolerance_boundaries_and_zero_total_warning(self):
        # Within 0.5%: 100.00 + 100.40 = 200.40 vs 200.00 (diff 0.40 <= 1.00) -> pass
        # Outside 0.5%: 100.00 + 101.50 = 201.50 vs 200.00 (diff 1.50 > 1.00) -> fail
        # Zero total exact: 50.00 + (50.00) = 0.00 vs 0.00 -> pass + warning
        # Zero total mismatch: 50.00 + (49.95) = 0.05 vs 0.00 (diff 0.05 > 0.01) -> fail + warning
        md = """\
# Tolerance Test
As of 2026-03-15

## Summary
Clean view over 12 months [^1].

## Evidence
Table checks below.

| Item | Within Tol | Over Tol | Zero Exact | Zero Fail |
| --- | ---: | ---: | ---: | ---: |
| A | $100.00 | $100.00 | $50.00 | $50.00 |
| B | $100.40 | $101.50 | ($50.00) | ($49.95) |
| **Total** | **$200.00** | **$200.00** | **$0.00** | **$0.00** |

Source: Synthetic accounting fixture.

## Valuation
Method stated for 12-month horizon [^1].

## Risks
Specific observable trigger [^1].

## What Would Change the View
Observable invalidation condition [^1].

## Sources
[^1]: Synthetic source, 2026-03-15.

This document is not investment advice.
"""
        res = RL.lint_report(md)
        ta = [f for f in res["findings"] if f["rule_id"] == "table_arithmetic"]
        self.assertEqual(len(ta), 2)
        self.assertIn("Over Tol", ta[0]["message"])
        self.assertIn("Zero Fail", ta[1]["message"])
        self.assertEqual(len(res["warnings"]), 2)
        self.assertTrue(all("applied absolute tolerance" in w for w in res["warnings"]))

    def test_disclaimer_misplaced_warning_exits_zero(self):
        md = """\
# Misplaced Disclaimer Report
As of 2026-03-15

## Summary
Neutral view over a 12-month horizon. This note is not investment advice.

## Thesis Evidence
Qualitative evidence only.

## Valuation
Method described without numeric claims.

## Risks
Named customer risk.

## What Would Change the View
Contract cancellation.

## Sources
No extra disclaimer here.
"""
        res = RL.lint_report(md)
        self.assertEqual(res["counts"], {"error": 0, "warning": 1, "info": 0})
        self.assertEqual(res["findings"][0]["rule_id"], "disclaimer_placement")
        self.assertEqual(res["findings"][0]["severity"], "warning")

        # Verify CLI exits 0 when only warnings exist
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "-"],
            input=md,
            text=True,
            capture_output=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["counts"]["warning"], 1)

    def _report(self, summary, closing="This note is not investment advice."):
        return f"""\
# Code Span And Disclaimer Fixture
As of 2026-03-15

## Summary
{summary}

## Thesis Evidence
Qualitative evidence only.

## Valuation
Method described without numeric claims.

## Risks
Named customer risk.

## What Would Change the View
Contract cancellation.

## Sources
{closing}
"""

    def test_disclaimer_accepts_common_wordings(self):
        for wording in (
            "This note is not investment advice.",
            "This note does not constitute investment advice, a recommendation or an offer to buy any security.",
            "This note should not be construed as financial advice.",
            "It is not intended as investment advice.",
            "Readers should not\nrely on it; it is not to be relied upon as investment advice.",
        ):
            res = RL.lint_report(self._report("Neutral view.", wording))
            self.assertEqual(res["findings"], [], msg=wording)
        missing = RL.lint_report(self._report("Neutral view.", "We give great investment advice."))
        self.assertEqual([f["rule_id"] for f in missing["findings"]], ["disclaimer_placement"])
        self.assertEqual(missing["findings"][0]["severity"], "error")

    def test_figures_and_dates_inside_code_spans_are_read(self):
        # A date in backticks still gives the price target its horizon.
        dated = "The price target is `$1,090` by `2027-05-05` (Source: author model)."
        self.assertEqual(RL.lint_report(self._report(dated))["findings"], [])
        # A figure in backticks is still a figure and needs a citation.
        res = RL.lint_report(self._report("The shares closed at `$817.66`."))
        self.assertEqual([(f["rule_id"], f["line"]) for f in res["findings"]], [("unsourced_figures", 5)])
        # A price target hidden in backticks with no horizon is still flagged.
        res = RL.lint_report(self._report("We set a `price target` of `$1,090` (Source: author model)."))
        self.assertEqual([f["rule_id"] for f in res["findings"]], ["price_target_horizon"])
        # Identifiers in backticks are not report wording.
        names = "The `today` field and the `guaranteed` flag come from the feed, and `limit: 50` caps the page."
        self.assertEqual(RL.lint_report(self._report(names))["findings"], [])

    def test_false_positive_resistance_paragraphs(self):
        # Every paragraph below must trigger ZERO findings across all 8 rules.
        md = """\
# False Positive Regression Fixture
Date: 15 March 2026

## Summary
In 2024 and 2025, Harbor Logistics operated four regional depots under 3-year leases described in Item 1A, Item 1B, Section 4.2 and Note 9 of Form 10-K.

## Thesis Evidence
The balance sheet shows current assets rising faster than current liabilities, while net present value calculations and shareholder returns via buybacks remain disciplined.

## Valuation
Using a 4.1% risk-free rate and government-guaranteed bonds as the credit benchmark, the model notes that equity returns are not guaranteed and this trade is not a sure thing (Source: Treasury.gov, 2026-03-14).

## Risks
Rule 10b-5 litigation disclosures in Form 10-Q and ROE of 14.2% [10-Q](https://sec.example/10q) must be monitored.

## What Would Change the View
If two consecutive quarters show unit declines in Europe, revisit the view.

## Sources
- FY2025 Form 10-K ($400M revenue filing)
- Not investment advice.
"""
        res = RL.lint_report(md)
        self.assertEqual(res["findings"], [], msg=json.dumps(res["findings"], indent=2))
        self.assertEqual(res["counts"], {"error": 0, "warning": 0, "info": 0})

    def test_checklist_tables_contract_terms_and_captions(self):
        clean = """\
# Diligence Memo
Date: 15 March 2026

## Summary
The memo covers 51 checklist items [ledger](https://example.test/ledger).

## Due Diligence Findings
The supplier pays a guaranteed margin to its packaging partner and takes a guaranteed minimum volume under Note 29 [6-K](https://example.test/6k).

**Table 1: Checklist coverage, 78.43% of 51 items verified**

| Area | Items | Verified | Coverage % |
| --- | --- | --- | --- |
| Financial | 20 | 18 | 90.00% |
| Legal | 31 | 22 | 70.97% |
| Total | 51 | 40 | 78.43% |

Source: diligence ledger, 2026-03-14.

## Valuation
Table 2: Scenario weights, base case 70%
| Scenario | Probability | Value |
| --- | --- | --- |
| Bear | 30% | 30 |
| Base | 70% | 70 |
| Total | 100% | 100 |
Source: author scenarios, 2026-03-14.

## Risks
Customer concentration is the main risk.

## What Would Change the View
A second consecutive quarterly decline in verified items.

## Sources
- Diligence ledger. Not investment advice.
"""
        res = RL.lint_report(clean)
        self.assertEqual(res["findings"], [], msg=json.dumps(res["findings"], indent=2))

        def rules(md):
            return sorted({f["rule_id"] for f in RL.lint_report(md)["findings"]})

        # A share-of-total column is still summed, and a wrong total still fails.
        broken = clean.replace("| Total | 51 | 40 | 78.43% |", "| Total | 51 | 45 | 78.43% |")
        self.assertEqual(rules(broken), ["table_arithmetic"])
        # A promise about returns is still an error.
        self.assertEqual(rules(clean.replace("guaranteed margin to its", "guaranteed return to its")), ["promissory_language"])
        self.assertEqual(rules(clean.replace("guaranteed minimum volume", "guaranteed profit")), ["promissory_language"])
        # A caption is covered only by a sourced table directly below it.
        self.assertEqual(rules(clean.replace("Source: diligence ledger, 2026-03-14.\n", "")), ["unsourced_figures"])
        unsourced = RL.lint_report(clean.replace("Source: diligence ledger, 2026-03-14.\n", ""))["findings"]
        self.assertEqual(len(unsourced), 2)  # the caption and the table
        # Ordinary prose with a figure above a sourced table is not a caption.
        prose = clean.replace("**Table 1: Checklist coverage, 78.43% of 51 items verified**",
                              "Coverage rose to 78% across 51 items after the second pass.")
        self.assertEqual(rules(prose), ["unsourced_figures"])
        # A bold caption two blank lines away, or with other prose in between, is not covered.
        far = clean.replace("**Table 1: Checklist coverage, 78.43% of 51 items verified**\n",
                            "**Table 1: Checklist coverage, 78.43% of 51 items verified**\n\nSee below.\n")
        self.assertEqual(rules(far), ["unsourced_figures"])

        # Headings used by a basket or event report satisfy the evidence section.
        for heading in ("Performance Drivers", "Diagnosis", "Return Attribution", "Event Study"):
            with self.subTest(heading=heading):
                self.assertEqual(rules(clean.replace("## Due Diligence Findings", f"## {heading}")), [])
        self.assertEqual(rules(clean.replace("## Due Diligence Findings", "## Company Background")), ["required_sections"])

    def test_custom_config_file_and_disabled_rules(self):
        md = """\
# Short Trade Memo
As of 2026-03-15

## Trade Idea
Buy on catalyst over 6 months; this setup is a lock [^1].

| Leg | Allocation |
| --- | ---: |
| Core | $100.00 |
| Hedge | $100.30 |
| **Total** | **$200.00** |

Source: Internal desk sheet.

## Appendix
[^1]: Desk memo, 2026-03-15.

For institutional readers only; no personalized recommendation.
"""
        config = {
            "required_sections": [
                {"name": "trade_idea", "pattern": r"\btrade idea\b"},
                {"name": "appendix", "pattern": r"\bappendix\b"},
            ],
            "extra_promissory_patterns": [r"\bis a lock\b"],
            "disclaimer_pattern": r"no personalized recommendation",
            "table_tolerance_pct": 0.1,
            "disabled_rules": ["relative_dates"],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            rep = Path(tmpdir) / "memo.md"
            cfg = Path(tmpdir) / "config.json"
            rep.write_text(md, encoding="utf-8")
            cfg.write_text(json.dumps(config), encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(rep), "--config", str(cfg)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 1)
            out = json.loads(proc.stdout)
            self.assertNotIn("relative_dates", out["rules_run"])
            rules_hit = [f["rule_id"] for f in out["findings"]]
            # 'is a lock' caught by extra_promissory_patterns; 0.30 > 0.1% * 200 (0.20) caught by tightened tolerance
            self.assertEqual(rules_hit, ["promissory_language", "table_arithmetic"])

    def test_parser_warnings_and_validation_errors_exit_2(self):
        # Unclosed code fence + short doc warnings
        short_unclosed = "# Tiny\nAs of 2026-03-15\n```python\nx = 1\n"
        res = RL.lint_report(short_unclosed)
        self.assertTrue(any("Unclosed fenced code block" in w for w in res["warnings"]))
        self.assertTrue(any("Short document" in w for w in res["warnings"]))

        # Programmatic config validation errors
        bad_configs = [
            (["not", "a", "dict"], "JSON object"),
            ({"bogus_key": 1}, "Unknown config key"),
            ({"required_sections": "bad"}, "required_sections must be a list"),
            ({"required_sections": [{"name": "x"}]}, "string 'name' and 'pattern'"),
            ({"promissory_patterns": ["[unclosed"]}, None),
            ({"disclaimer_pattern": ""}, "non-empty regex"),
            ({"table_tolerance_pct": -0.5}, "nonnegative"),
            ({"table_tolerance_abs": True}, "nonnegative"),
            ({"as_of_date_max_lines": 0}, "positive integer"),
            ({"disabled_rules": ["made_up_rule"]}, "Unknown rule id"),
        ]
        for cfg, err_pat in bad_configs:
            with self.subTest(cfg=cfg):
                with self.assertRaises((ValueError, Exception)) as ctx:
                    RL.merge_config(cfg)
                if err_pat:
                    self.assertRegex(str(ctx.exception), err_pat)

        # CLI exit code 2 cases (unreadable file, empty input, bad config JSON, bad CLI args)
        with tempfile.TemporaryDirectory() as tmpdir:
            empty_file = Path(tmpdir) / "empty.md"
            empty_file.write_text("   \n\t\n", encoding="utf-8")
            bad_cfg = Path(tmpdir) / "bad.json"
            bad_cfg.write_text("{not json", encoding="utf-8")

            cases = [
                [str(Path(tmpdir) / "missing.md")],
                [str(empty_file)],
                [str(DRAFT_PATH), "--config", str(bad_cfg)],
                [str(DRAFT_PATH), "--config"],
                [str(DRAFT_PATH), "--unknown-flag"],
                [str(DRAFT_PATH), str(DRAFT_PATH)],
                [],
            ]
            for args in cases:
                with self.subTest(args=args):
                    proc = subprocess.run(
                        [sys.executable, str(SCRIPT_PATH), *args],
                        text=True,
                        capture_output=True,
                    )
                    self.assertEqual(proc.returncode, 2)
                    self.assertEqual(proc.stdout, "")
                    self.assertEqual(len(proc.stderr.strip().splitlines()), 1)
                    self.assertTrue(proc.stderr.startswith("Invalid input:"))


if __name__ == "__main__":
    unittest.main()
