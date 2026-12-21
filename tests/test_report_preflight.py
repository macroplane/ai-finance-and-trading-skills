import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/macroplane-reports"
SCRIPT = SKILL / "scripts/report_preflight.py"
spec = importlib.util.spec_from_file_location("report_preflight", SCRIPT)
report_preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report_preflight)


def clean_document():
    return {
        "version": 1,
        "meta": {"title": "Synthetic report"},
        "layout": {"theme": "editorial", "max_width": "wide"},
        "sections": [
            {"id": "view", "kind": "prose", "title": "The view", "spec": {"markdown": "Orders lead shipments."}},
            {"id": "est", "kind": "cards", "data_source": {"type": "consensus", "tickers": ["NWC"]}},
            {"id": "risks", "kind": "prose", "title": "What would change the view", "spec": {"markdown": "A second customer loss."}},
            {"id": "method", "kind": "callout", "title": "Method, limits and disclaimer", "spec": {"markdown": "Figures are as filed."}},
        ],
    }


def rules(result, severity=None):
    return [f["rule"] for f in result["findings"] if severity is None or f["severity"] == severity]


class ReportPreflightTest(unittest.TestCase):
    def test_worked_example_findings(self):
        document = json.loads((SKILL / "references/document.json").read_text())
        result = report_preflight.check(document, audience="readers")
        self.assertEqual(result["counts"], {"error": 2, "warning": 4, "info": 1})
        self.assertEqual(rules(result, "error"), ["section-id-duplicate", "data-source-range"])
        self.assertEqual(rules(result, "warning"),
                         ["unsourced-figure", "recipe-syntax", "portfolio-private", "closing-section"])
        self.assertEqual(rules(result, "info"), ["relative-date"])
        self.assertEqual((result["sections"]["top_level"], result["sections"]["total"]), (6, 5))
        self.assertEqual(result["refresh_budget"]["recipe_backed_used"], 3)
        self.assertEqual(result["sections"]["portfolio"], ["book"])

    def test_clean_document_has_no_findings(self):
        result = report_preflight.check(clean_document())
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["sections"]["recipe_backed"], ["est"])
        self.assertEqual(result["sections"]["static"], ["view", "risks", "method"])

    def test_cited_figures_and_years_are_not_flagged(self):
        document = clean_document()
        document["sections"][0]["spec"]["markdown"] = (
            "Margin was 41% in fiscal 2025 [[f1]].\n\nThe plant opened in 2024 with 3 lines.\n\n"
            "Revenue was $420 million ([10-K](https://example.com/k)).\n\nSource: company filing. Share was 35%."
        )
        self.assertEqual(report_preflight.check(document)["findings"], [])

    def test_unsourced_figure_names_the_paragraph(self):
        document = clean_document()
        document["sections"][0]["spec"]["markdown"] = "Orders lead shipments.\n\nThe stock trades on 12x earnings."
        result = report_preflight.check(document)
        self.assertEqual(rules(result), ["unsourced-figure"])
        self.assertIn("paragraph 2", result["findings"][0]["message"])

    def test_table_source_line_may_follow_a_blank_line(self):
        table = "| Case | Value |\n| --- | ---: |\n| Base | $52 |\n| Bear | $31 |"
        document = clean_document()
        document["sections"][0]["spec"]["markdown"] = f"{table}\n\nSource: author model."
        self.assertEqual(report_preflight.check(document)["findings"], [])
        document["sections"][0]["spec"]["markdown"] = f"{table}\nSource: author model."
        self.assertEqual(report_preflight.check(document)["findings"], [])
        document["sections"][0]["spec"]["markdown"] = f"{table}\n\n*Sources*: author model."
        self.assertEqual(report_preflight.check(document)["findings"], [])
        # A source line further down, or below plain prose, does not cover the figures.
        document["sections"][0]["spec"]["markdown"] = f"{table}\n\nOrders lead.\n\nSource: author model."
        self.assertEqual(rules(report_preflight.check(document)), ["unsourced-figure"])
        document["sections"][0]["spec"]["markdown"] = "Shares trade on 12x earnings.\n\nSource: author model."
        self.assertEqual(rules(report_preflight.check(document)), ["unsourced-figure"])

    def test_sources_section_is_exempt_from_the_figure_check(self):
        document = clean_document()
        document["sections"][3]["spec"]["markdown"] = "Fiscal 2025 annual report, revenue of $420 million."
        self.assertEqual(rules(report_preflight.check(document)), ["unsourced-figure"])
        document["sections"][3]["title"] = "Sources, method and disclaimer"
        self.assertEqual(report_preflight.check(document)["findings"], [])

    def test_ignored_tickers_and_unknown_metrics(self):
        document = clean_document()
        document["sections"][1] = {"id": "risk", "kind": "table",
                                   "data_source": {"type": "supply_chain_risk", "tickers": ["NWC"]}}
        result = report_preflight.check(document)
        self.assertEqual(rules(result, "warning"), ["tickers-ignored"])
        self.assertIn("basket_id", result["findings"][0]["message"])
        document["sections"][1]["data_source"] = {"type": "macro_series", "tickers": ["NWC"], "metrics": ["DGS10"]}
        result = report_preflight.check(document)
        self.assertEqual(rules(result), ["tickers-ignored"])
        self.assertNotIn("basket_id", result["findings"][0]["message"])

        document["sections"][1]["data_source"] = {
            "type": "company_financials", "tickers": ["NWC"],
            "metrics": ["total_revenue", "Operating_Income", "gross_profit", "eps_diluted", "ebitda", 7],
        }
        result = report_preflight.check(document)
        self.assertEqual(rules(result, "warning"), ["data-source-metric-unknown"])
        self.assertEqual(result["counts"]["error"], 0)
        message = result["findings"][0]["message"]
        self.assertIn("did not accept ebitda, 7 ", message)
        self.assertIn("operating_income", message)
        document["sections"][1]["data_source"] = {"type": "valuation_history", "tickers": ["NWC"], "metrics": ["pe", "p/s"]}
        self.assertEqual(report_preflight.check(document)["findings"], [])

    def test_fields_a_source_ignores(self):
        document = clean_document()

        def findings_for(kind, source):
            document["sections"][1] = {"id": "live", "kind": kind, "data_source": source}
            return report_preflight.check(document)

        # hyperscaler_capex, the default indicator, is market-wide.
        for indicator in (None, "hyperscaler_capex"):
            source = {"type": "leading_indicators", "basket_id": "bsk_1", "tickers": ["NWC"]}
            if indicator:
                source["indicator"] = indicator
            result = findings_for("chart", source)
            self.assertEqual(rules(result, "warning"), ["tickers-ignored", "basket-ignored"])
            self.assertIn("market-wide", result["findings"][0]["message"])
            self.assertIn("same for every basket", result["findings"][1]["message"])
        # The other indicators read the basket.
        for indicator in ("taiwan_monthly", "institutional_flows"):
            result = findings_for("table", {"type": "leading_indicators", "indicator": indicator, "basket_id": "bsk_1"})
            self.assertEqual(result["findings"], [])
            result = findings_for("table", {"type": "leading_indicators", "indicator": indicator, "tickers": ["NWC"]})
            self.assertIn("report's source basket", result["findings"][0]["message"])

        for source_type in ("basket_comps", "supply_chain_risk", "sec_filing_events"):
            self.assertEqual(findings_for("table", {"type": source_type, "basket_id": "bsk_1"})["findings"], [])
        result = findings_for("table", {"type": "consensus", "tickers": ["NWC"], "basket_id": "bsk_1"})
        self.assertEqual(rules(result), ["basket-ignored"])

        # macro_series is a table of latest observations: range does nothing.
        result = findings_for("table", {"type": "macro_series", "metrics": ["DGS10", "sofr"], "range": "1Y"})
        self.assertEqual(rules(result), ["range-ignored"])
        self.assertIn("latest observation", result["findings"][0]["message"])
        result = findings_for("chart", {"type": "macro_series", "metrics": ["DGS10"]})
        self.assertEqual(rules(result, "error"), ["data-source-kind"])
        result = findings_for("table", {"type": "macro_series", "metrics": ["DGS10", "VIXCLS"]})
        self.assertEqual(rules(result), ["data-source-metric-unknown"])
        self.assertIn("VIXCLS", result["findings"][0]["message"])
        for source_type in ("company_financials", "valuation_history"):
            self.assertEqual(
                findings_for("table", {"type": source_type, "tickers": ["NWC"], "range": "1Y"})["findings"], [])
        self.assertEqual(findings_for("table", {"type": "supply_chain_risk", "range": "1Y"})["findings"], [])
        self.assertEqual(rules(findings_for("table", {"type": "basket_comps", "range": "1Y"})), ["range-ignored"])

        result = findings_for("chart", {"type": "valuation_history", "tickers": ["NWC", "ABC"]})
        self.assertEqual(rules(result), ["tickers-ignored"])
        self.assertIn("only the first ticker (NWC)", result["findings"][0]["message"])

        # drawdown_1y_pct is an accepted basket_comps metric.
        self.assertEqual(
            findings_for("table", {"type": "basket_comps", "metrics": ["ttm_pe", "drawdown_1y_pct"]})["findings"], [])

    def test_live_section_needs_no_spec(self):
        document = clean_document()
        self.assertNotIn("spec", document["sections"][1])
        self.assertEqual(report_preflight.check(document)["findings"], [])

    def test_refresh_budget_counts_recipes_and_market_sources_only(self):
        document = clean_document()
        live = [{"id": f"r{i}", "kind": "table", "query_recipe": "return {rows: []};"} for i in range(12)]
        manual = {"id": "manual", "kind": "table", "data_source": {"type": "manual_table"}}
        holdings = {"id": "book", "kind": "table", "data_source": {"type": "portfolio_holdings"}}
        document["sections"][1:1] = live + [manual, holdings]
        result = report_preflight.check(document)
        self.assertEqual(result["refresh_budget"]["recipe_backed_used"], 13)
        self.assertEqual(result["refresh_budget"]["portfolio_used"], 1)
        self.assertIn("manual", result["sections"]["static"])
        self.assertEqual(rules(result, "error"), ["refresh-recipes"])
        self.assertIn("est", result["findings"][-1]["message"])
        self.assertEqual(rules(result, "warning"), [])

    def test_structure_errors(self):
        document = clean_document()
        document["meta"]["title"] = " "
        document["layout"] = {"theme": "neon", "max_width": "huge"}
        document["sections"][1] = {
            "id": "row", "kind": "layout_row",
            "children": [{"id": f"c{i}", "kind": "cards"} for i in range(5)],
        }
        document["sections"].insert(1, {"id": "bad id", "kind": "poster"})
        document["sections"].insert(1, {"id": "big", "kind": "table", "query_recipe": "x" * (32 * 1024 + 1)})
        document["sections"].insert(1, {
            "id": "src", "kind": "table",
            "data_source": {"type": "consensus", "tickers": ["T"] * 26, "metrics": ["m"] * 21, "periodicity": "daily"},
        })
        document["sections"].insert(1, {"id": "odd", "kind": "table", "data_source": {"type": "prices"}})
        document["sections"].insert(1, {"id": "str", "kind": "table", "data_source": "consensus"})
        found = set(rules(report_preflight.check(document), "error"))
        self.assertEqual(found, {
            "meta-title", "layout-theme", "layout-width", "layout-row", "section-id", "section-kind",
            "recipe-size", "data-source-tickers", "data-source-metrics", "data-source-periodicity",
            "data-source-type", "data-source",
        })

    def test_section_count_limit_is_top_level(self):
        document = clean_document()
        extra = [{"id": f"s{i}", "kind": "prose"} for i in range(77)]
        document["sections"][1:1] = extra
        self.assertEqual(len(document["sections"]), 81)
        self.assertIn("section-count", rules(report_preflight.check(document), "error"))
        del document["sections"][1]
        self.assertNotIn("section-count", rules(report_preflight.check(document)))

    def test_portfolio_warning_only_for_readers(self):
        document = clean_document()
        document["sections"].insert(1, {"id": "book", "kind": "table", "data_source": {"type": "portfolio_risk"}})
        self.assertEqual(report_preflight.check(document, "owner")["findings"], [])
        self.assertEqual(rules(report_preflight.check(document, "readers")), ["portfolio-private"])

    def test_missing_closing_and_change_sections(self):
        document = clean_document()
        document["sections"] = document["sections"][:2]
        self.assertEqual(rules(report_preflight.check(document), "warning"), ["closing-section", "change-view"])

    def test_invalid_input(self):
        for payload in ([], {"sections": {}}, {"sections": ["x"]}):
            with self.assertRaises(report_preflight.InputError):
                report_preflight.check(payload)
        with self.assertRaises(report_preflight.InputError):
            report_preflight.check(clean_document(), audience="public")

    def test_cli_exit_codes_and_wrapped_document(self):
        wrapped = json.dumps({"document": clean_document()})
        ok = subprocess.run([sys.executable, str(SCRIPT)], input=wrapped, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["counts"]["error"], 0)
        bad = subprocess.run([sys.executable, str(SCRIPT), str(SKILL / "references/document.json"), "--readers"],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        broken = subprocess.run([sys.executable, str(SCRIPT)], input="{", capture_output=True, text=True)
        self.assertEqual(broken.returncode, 2)
        self.assertTrue(broken.stderr.startswith("error: "))


if __name__ == "__main__":
    unittest.main()
