# Tracking a mid-diligence ledger for Redwood Precision Systems

**Try this prompt**

> I started due diligence on Redwood Precision Systems as of 2026-08-15. I checked filing timeliness, restatements, period alignment, revenue model, cash conversion, goodwill, FY2025 going concern, a broker note on debt covenants, Q2 internal controls, and FY2025 customer concentration. Build the diligence ledger against the 52-item checklist and tell me what still blocks a decision.

## Input JSON

Save the synthetic findings fixture as [sample_findings.json](sample_findings.json) (fictional industrial sensor manufacturer Redwood Precision Systems; evaluated against [the 52-item diligence catalogue](checklist.json) with a 120-day evidence-freshness limit).

```json
{
  "company": "Redwood Precision Systems",
  "as_of": "2026-08-15",
  "max_evidence_age_days": 120,
  "findings": [
    {
      "item_id": "fin_filing_timeliness",
      "status": "clear",
      "evidence": "SEC EDGAR submissions index and Form 10-Q Q2 2026",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "FY2025 10-K and Q1-Q2 2026 10-Qs filed on time; no Form 12b-25 or Item 3.01 notices."
    },
    {
      "item_id": "fin_restatements_non_reliance",
      "status": "clear",
      "evidence": "Form 10-K FY2025 cover page and 3-year Form 8-K index",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "No Form 8-K Item 4.02, 10-K/A restatements, or clawback triggers in past three years."
    },
    {
      "item_id": "fin_period_alignment_calendar",
      "status": "clear",
      "evidence": "Form 10-K FY2025 and Form 10-Q Q2 2026 face statements",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "December 31 fiscal year-end, USD millions, Q1-Q2 periods aligned with no stub periods."
    },
    {
      "item_id": "bue_revenue_model",
      "status": "clear",
      "evidence": "Form 10-K FY2025 Item 1 and Form 10-Q Q2 2026 Note 3",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "72% precision sensor hardware and 28% multi-year calibration service contracts; KPIs reconcile to GAAP."
    },
    {
      "item_id": "acc_cash_conversion_accruals",
      "status": "concern",
      "evidence": "Form 10-Q Q2 2026 Statement of Cash Flows",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "TTM operating cash flow $26M trails GAAP net income $44M; receivables rose 34% YoY vs 14% sales growth."
    },
    {
      "item_id": "acc_revenue_recognition_receivables",
      "status": "not_checked",
      "evidence": "",
      "source_type": "none",
      "evidence_date": null,
      "note": "Need FY2025 10-K Note 4 contract assets and Q2 2026 receivables aging schedule to explain receivables jump."
    },
    {
      "item_id": "acc_goodwill_intangibles_impairment",
      "status": "not_applicable",
      "evidence": "Form 10-Q Q2 2026 Balance Sheet",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "Organic history only; balance sheet carries zero goodwill and zero acquired intangibles."
    },
    {
      "item_id": "cap_going_concern_runway",
      "status": "clear",
      "evidence": "Form 10-K FY2025 Auditor Report and Note 1",
      "source_type": "primary",
      "evidence_date": "2026-02-28",
      "note": "Unqualified opinion with no going-concern paragraph as of FY2025; needs refresh against Q2 2026 10-Q liquidity note."
    },
    {
      "item_id": "cap_debt_maturity_covenants",
      "status": "clear",
      "evidence": "Sell-side broker credit summary dated 2026-08-10",
      "source_type": "secondary",
      "evidence_date": "2026-08-10",
      "note": "Summary cites $180M term loan due 2029 and 2.1x net leverage; not yet verified in Q2 2026 10-Q Debt footnote."
    },
    {
      "item_id": "gov_internal_controls_icfr",
      "status": "red_flag",
      "evidence": "Form 10-Q Q2 2026 Part I Item 4 and Form 10-K FY2025 Item 9A",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "note": "Material weakness in revenue-cutoff IT general controls first disclosed in FY2025 10-K remains unremediated."
    },
    {
      "item_id": "csc_customer_concentration",
      "status": "concern",
      "evidence": "Form 10-K FY2025 Note 16 (ASC 280 major customers)",
      "source_type": "primary",
      "evidence_date": "2026-02-28",
      "note": "Customer A represented 28% of FY2025 revenue on annual purchase orders; no interim update in Q2 2026 10-Q."
    },
    {
      "item_id": "mkt_borrow_availability_cost",
      "status": "not_checked",
      "evidence": "",
      "source_type": "none",
      "evidence_date": null,
      "note": "No prime-broker stock-loan quote obtained; long-only review."
    }
  ]
}
```

## Command

Run [the diligence ledger script](../scripts/diligence_ledger.py) from the `due-diligence-checklist` skill folder:

```sh
python3 scripts/diligence_ledger.py references/sample_findings.json
```

## Script output

```json
{
  "company": "Redwood Precision Systems",
  "as_of": "2026-08-15",
  "max_evidence_age_days": 120,
  "catalogue_version": "1.0",
  "overall_coverage": {
    "total_items": 52,
    "not_applicable_items": 1,
    "applicable_items": 51,
    "checked_items": 9,
    "unchecked_items": 42,
    "coverage_ratio": 0.1765,
    "coverage_pct": 17.65,
    "status_counts": {
      "clear": 6,
      "concern": 2,
      "red_flag": 1,
      "not_checked": 2,
      "not_applicable": 1,
      "omitted": 40
    }
  },
  "coverage_by_area": [
    {
      "area": "business_and_unit_economics",
      "label": "Business and unit economics",
      "total_items": 5,
      "not_applicable_items": 0,
      "applicable_items": 5,
      "checked_items": 1,
      "unchecked_items": 4,
      "coverage_ratio": 0.2,
      "coverage_pct": 20.0,
      "clear": 1,
      "concern": 0,
      "red_flag": 0
    },
    {
      "area": "financial_statements_and_period_integrity",
      "label": "Financial statements and period integrity",
      "total_items": 6,
      "not_applicable_items": 0,
      "applicable_items": 6,
      "checked_items": 3,
      "unchecked_items": 3,
      "coverage_ratio": 0.5,
      "coverage_pct": 50.0,
      "clear": 3,
      "concern": 0,
      "red_flag": 0
    },
    {
      "area": "accounting_quality",
      "label": "Accounting quality",
      "total_items": 6,
      "not_applicable_items": 1,
      "applicable_items": 5,
      "checked_items": 1,
      "unchecked_items": 4,
      "coverage_ratio": 0.2,
      "coverage_pct": 20.0,
      "clear": 0,
      "concern": 1,
      "red_flag": 0
    },
    {
      "area": "capital_structure_liquidity_and_dilution",
      "label": "Capital structure, liquidity and dilution",
      "total_items": 6,
      "not_applicable_items": 0,
      "applicable_items": 6,
      "checked_items": 2,
      "unchecked_items": 4,
      "coverage_ratio": 0.3333,
      "coverage_pct": 33.33,
      "clear": 2,
      "concern": 0,
      "red_flag": 0
    },
    {
      "area": "governance_auditor_and_controls",
      "label": "Governance, auditor and controls",
      "total_items": 6,
      "not_applicable_items": 0,
      "applicable_items": 6,
      "checked_items": 1,
      "unchecked_items": 5,
      "coverage_ratio": 0.1667,
      "coverage_pct": 16.67,
      "clear": 0,
      "concern": 0,
      "red_flag": 1
    },
    {
      "area": "ownership_and_insider_activity",
      "label": "Ownership and insider activity",
      "total_items": 5,
      "not_applicable_items": 0,
      "applicable_items": 5,
      "checked_items": 0,
      "unchecked_items": 5,
      "coverage_ratio": 0.0,
      "coverage_pct": 0.0,
      "clear": 0,
      "concern": 0,
      "red_flag": 0
    },
    {
      "area": "legal_regulatory_and_contingent_liabilities",
      "label": "Legal, regulatory and contingent liabilities",
      "total_items": 5,
      "not_applicable_items": 0,
      "applicable_items": 5,
      "checked_items": 0,
      "unchecked_items": 5,
      "coverage_ratio": 0.0,
      "coverage_pct": 0.0,
      "clear": 0,
      "concern": 0,
      "red_flag": 0
    },
    {
      "area": "customers_suppliers_and_concentration",
      "label": "Customers, suppliers and concentration",
      "total_items": 5,
      "not_applicable_items": 0,
      "applicable_items": 5,
      "checked_items": 1,
      "unchecked_items": 4,
      "coverage_ratio": 0.2,
      "coverage_pct": 20.0,
      "clear": 0,
      "concern": 1,
      "red_flag": 0
    },
    {
      "area": "valuation_and_expectations",
      "label": "Valuation and expectations",
      "total_items": 4,
      "not_applicable_items": 0,
      "applicable_items": 4,
      "checked_items": 0,
      "unchecked_items": 4,
      "coverage_ratio": 0.0,
      "coverage_pct": 0.0,
      "clear": 0,
      "concern": 0,
      "red_flag": 0
    },
    {
      "area": "market_structure",
      "label": "Market structure (liquidity, short interest, borrow)",
      "total_items": 4,
      "not_applicable_items": 0,
      "applicable_items": 4,
      "checked_items": 0,
      "unchecked_items": 4,
      "coverage_ratio": 0.0,
      "coverage_pct": 0.0,
      "clear": 0,
      "concern": 0,
      "red_flag": 0
    }
  ],
  "blockers": [
    {
      "blocker_type": "red_flag",
      "item_id": "gov_internal_controls_icfr",
      "area": "governance_auditor_and_controls",
      "criticality": "critical",
      "status": "red_flag",
      "question": "Are disclosure controls and internal control over financial reporting (ICFR) effective, or are material weaknesses present or persistently unremediated?",
      "evidence": "Form 10-Q Q2 2026 Part I Item 4 and Form 10-K FY2025 Item 9A",
      "source_type": "primary",
      "where_to_find": "Form 10-K Item 9A (Controls and Procedures, including auditor ICFR attestation where applicable) and Form 10-Q Part I Item 4",
      "sibling_skill": "sec-filing-due-diligence",
      "note": "Material weakness in revenue-cutoff IT general controls first disclosed in FY2025 10-K remains unremediated."
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "acc_revenue_recognition_receivables",
      "area": "accounting_quality",
      "criticality": "critical",
      "status": "not_checked",
      "question": "Are revenue recognition policies conservative (timing, bill-and-hold, percentage-of-completion, variable consideration), and do receivables, unbilled contract assets, and deferred revenue track sales?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "Form 10-K Item 8 Revenue Recognition footnote (ASC 606 / IFRS 15), Accounts Receivable and Credit-Loss Allowance footnote (ASC 326), and Item 7 Critical Accounting Estimates",
      "sibling_skill": "earnings-quality-forensics",
      "note": "Need FY2025 10-K Note 4 contract assets and Q2 2026 receivables aging schedule to explain receivables jump."
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "cap_diluted_share_count_overhang",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "critical",
      "status": "omitted",
      "question": "What is the true fully diluted share count across all share classes, RSUs, options, warrants, and convertibles (including anti-dilutive securities excluded from GAAP diluted EPS)?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "Form 10-K/10-Q cover page, Item 8 EPS footnote (ASC 260-10-45), Stock-Based Compensation footnote (ASC 718), and Convertible Debt/Warrant footnotes",
      "sibling_skill": "capital-structure-and-dilution",
      "note": ""
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "gov_auditor_change_cams",
      "area": "governance_auditor_and_controls",
      "criticality": "critical",
      "status": "omitted",
      "question": "Has the company changed auditors, disclosed disagreements or reportable events, received high-risk Critical Audit Matters (CAMs), or paid unusually high non-audit fees?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "Form 8-K Item 4.01 (Changes in Registrant's Certifying Accountant), Form 10-K Item 8 Auditor's Report (CAMs), Item 9 (Disagreements), and Item 14 / DEF 14A (Principal Accountant Fees)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "gov_related_party_transactions",
      "area": "governance_auditor_and_controls",
      "criticality": "critical",
      "status": "omitted",
      "question": "Are there material transactions, leases, loans, revenue contracts, or shared services with executives, directors, founders, or controlling shareholders?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "DEF 14A Proxy Statement (Related-Party Transactions under Regulation S-K Item 404), Form 10-K Item 13, and Item 8 Related Party footnote (ASC 850)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "leg_litigation_contingencies",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "critical",
      "status": "omitted",
      "question": "What material lawsuits, class actions, IP disputes, or arbitrations are pending, and what are the accrued reserves versus disclosed reasonably possible loss ranges?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "Form 10-K Item 3 (Legal Proceedings), Form 10-Q Part II Item 1, and Item 8 Commitments and Contingencies footnote (ASC 450-20)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "leg_regulatory_investigations",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "critical",
      "status": "omitted",
      "question": "Is the company facing active SEC, DOJ, FTC, FDA, CFPB, or foreign antitrust/regulatory investigations, subpoenas, Wells notices, or consent decrees?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "Form 10-K Item 3, Item 1A Risk Factors, Item 8 Contingencies footnote, Form 10-Q Part II Item 1, and Form 8-K filings",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "blocker_type": "unchecked_critical",
      "item_id": "val_ev_bridge_integrity",
      "area": "valuation_and_expectations",
      "criticality": "critical",
      "status": "omitted",
      "question": "Is the enterprise-value bridge reconciled from primary balance-sheet footnotes (all share classes, diluted shares, unrestricted cash, debt, leases, preferreds, NCI, unconsolidated stakes) in consistent currency and scale?",
      "evidence": "",
      "source_type": "none",
      "where_to_find": "Latest Form 10-K/10-Q Balance Sheet and Debt, Lease, Equity, and EPS footnotes, plus valuation-date exchange share quote and spot FX rate",
      "sibling_skill": "reverse-dcf-valuation",
      "note": ""
    }
  ],
  "red_flags": [
    {
      "item_id": "gov_internal_controls_icfr",
      "area": "governance_auditor_and_controls",
      "criticality": "critical",
      "question": "Are disclosure controls and internal control over financial reporting (ICFR) effective, or are material weaknesses present or persistently unremediated?",
      "evidence": "Form 10-Q Q2 2026 Part I Item 4 and Form 10-K FY2025 Item 9A",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "evidence_age_days": 10,
      "note": "Material weakness in revenue-cutoff IT general controls first disclosed in FY2025 10-K remains unremediated.",
      "sibling_skill": "sec-filing-due-diligence"
    }
  ],
  "concerns": [
    {
      "item_id": "acc_cash_conversion_accruals",
      "area": "accounting_quality",
      "criticality": "critical",
      "question": "Does operating cash flow consistently convert GAAP net income (Sloan accruals ratio and Beneish TATA), and what working-capital or non-cash items explain any divergence?",
      "evidence": "Form 10-Q Q2 2026 Statement of Cash Flows",
      "source_type": "primary",
      "evidence_date": "2026-08-05",
      "evidence_age_days": 10,
      "note": "TTM operating cash flow $26M trails GAAP net income $44M; receivables rose 34% YoY vs 14% sales growth.",
      "sibling_skill": "earnings-quality-forensics"
    },
    {
      "item_id": "csc_customer_concentration",
      "area": "customers_suppliers_and_concentration",
      "criticality": "critical",
      "question": "Does any single customer or distributor account for >=10% of revenue or trade receivables, and what is the operating-income impact of a 20-30% order cut?",
      "evidence": "Form 10-K FY2025 Note 16 (ASC 280 major customers)",
      "source_type": "primary",
      "evidence_date": "2026-02-28",
      "evidence_age_days": 168,
      "note": "Customer A represented 28% of FY2025 revenue on annual purchase orders; no interim update in Q2 2026 10-Q.",
      "sibling_skill": "macroplane-supply-chain"
    }
  ],
  "non_primary_findings": [
    {
      "item_id": "cap_debt_maturity_covenants",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "critical",
      "status": "clear",
      "source_type": "secondary",
      "evidence": "Sell-side broker credit summary dated 2026-08-10",
      "evidence_date": "2026-08-10",
      "where_to_find": "Form 10-K/10-Q Item 8 Debt footnote, Item 7 Liquidity and Contractual Obligations, Item 7A Market Risk, and Form 8-K Item 1.01/2.04 (credit amendments, waivers, acceleration events)",
      "note": "Summary cites $180M term loan due 2029 and 2.1x net leverage; not yet verified in Q2 2026 10-Q Debt footnote."
    }
  ],
  "stale_findings": [
    {
      "item_id": "cap_going_concern_runway",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "critical",
      "status": "clear",
      "evidence": "Form 10-K FY2025 Auditor Report and Note 1",
      "source_type": "primary",
      "evidence_date": "2026-02-28",
      "evidence_age_days": 168,
      "max_evidence_age_days": 120
    },
    {
      "item_id": "csc_customer_concentration",
      "area": "customers_suppliers_and_concentration",
      "criticality": "critical",
      "status": "concern",
      "evidence": "Form 10-K FY2025 Note 16 (ASC 280 major customers)",
      "source_type": "primary",
      "evidence_date": "2026-02-28",
      "evidence_age_days": 168,
      "max_evidence_age_days": 120
    }
  ],
  "unknown_item_ids": [],
  "unchecked_items": [
    {
      "item_id": "acc_revenue_recognition_receivables",
      "area": "accounting_quality",
      "criticality": "critical",
      "recorded": true,
      "question": "Are revenue recognition policies conservative (timing, bill-and-hold, percentage-of-completion, variable consideration), and do receivables, unbilled contract assets, and deferred revenue track sales?",
      "where_to_find": "Form 10-K Item 8 Revenue Recognition footnote (ASC 606 / IFRS 15), Accounts Receivable and Credit-Loss Allowance footnote (ASC 326), and Item 7 Critical Accounting Estimates",
      "sibling_skill": "earnings-quality-forensics",
      "note": "Need FY2025 10-K Note 4 contract assets and Q2 2026 receivables aging schedule to explain receivables jump."
    },
    {
      "item_id": "cap_diluted_share_count_overhang",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "critical",
      "recorded": false,
      "question": "What is the true fully diluted share count across all share classes, RSUs, options, warrants, and convertibles (including anti-dilutive securities excluded from GAAP diluted EPS)?",
      "where_to_find": "Form 10-K/10-Q cover page, Item 8 EPS footnote (ASC 260-10-45), Stock-Based Compensation footnote (ASC 718), and Convertible Debt/Warrant footnotes",
      "sibling_skill": "capital-structure-and-dilution",
      "note": ""
    },
    {
      "item_id": "gov_auditor_change_cams",
      "area": "governance_auditor_and_controls",
      "criticality": "critical",
      "recorded": false,
      "question": "Has the company changed auditors, disclosed disagreements or reportable events, received high-risk Critical Audit Matters (CAMs), or paid unusually high non-audit fees?",
      "where_to_find": "Form 8-K Item 4.01 (Changes in Registrant's Certifying Accountant), Form 10-K Item 8 Auditor's Report (CAMs), Item 9 (Disagreements), and Item 14 / DEF 14A (Principal Accountant Fees)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "gov_related_party_transactions",
      "area": "governance_auditor_and_controls",
      "criticality": "critical",
      "recorded": false,
      "question": "Are there material transactions, leases, loans, revenue contracts, or shared services with executives, directors, founders, or controlling shareholders?",
      "where_to_find": "DEF 14A Proxy Statement (Related-Party Transactions under Regulation S-K Item 404), Form 10-K Item 13, and Item 8 Related Party footnote (ASC 850)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "leg_litigation_contingencies",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "critical",
      "recorded": false,
      "question": "What material lawsuits, class actions, IP disputes, or arbitrations are pending, and what are the accrued reserves versus disclosed reasonably possible loss ranges?",
      "where_to_find": "Form 10-K Item 3 (Legal Proceedings), Form 10-Q Part II Item 1, and Item 8 Commitments and Contingencies footnote (ASC 450-20)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "leg_regulatory_investigations",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "critical",
      "recorded": false,
      "question": "Is the company facing active SEC, DOJ, FTC, FDA, CFPB, or foreign antitrust/regulatory investigations, subpoenas, Wells notices, or consent decrees?",
      "where_to_find": "Form 10-K Item 3, Item 1A Risk Factors, Item 8 Contingencies footnote, Form 10-Q Part II Item 1, and Form 8-K filings",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "val_ev_bridge_integrity",
      "area": "valuation_and_expectations",
      "criticality": "critical",
      "recorded": false,
      "question": "Is the enterprise-value bridge reconciled from primary balance-sheet footnotes (all share classes, diluted shares, unrestricted cash, debt, leases, preferreds, NCI, unconsolidated stakes) in consistent currency and scale?",
      "where_to_find": "Latest Form 10-K/10-Q Balance Sheet and Debt, Lease, Equity, and EPS footnotes, plus valuation-date exchange share quote and spot FX rate",
      "sibling_skill": "reverse-dcf-valuation",
      "note": ""
    },
    {
      "item_id": "bue_unit_economics_margins",
      "area": "business_and_unit_economics",
      "criticality": "high",
      "recorded": false,
      "question": "What are gross margin, segment operating margin, customer acquisition payback, and incremental return on invested capital trends over the past 3-5 years?",
      "where_to_find": "Form 10-K Item 7 (MD&A margin bridge) and Item 8 Segment footnote (ASC 280 / IFRS 8); investor presentations reconciled to GAAP",
      "sibling_skill": null,
      "note": ""
    },
    {
      "item_id": "fin_nongaap_reconciliation",
      "area": "financial_statements_and_period_integrity",
      "criticality": "high",
      "recorded": false,
      "question": "How large and recurring is the gap between GAAP net income/cash flow and management's non-GAAP metrics (Adjusted EBITDA, Adjusted EPS, Adjusted FCF)?",
      "where_to_find": "Form 8-K Item 2.02 (earnings release non-GAAP reconciliations under Regulation G and Regulation S-K Item 10(e)) and Form 10-K/10-Q Item 7 MD&A",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "fin_sec_comment_letters",
      "area": "financial_statements_and_period_integrity",
      "criticality": "high",
      "recorded": false,
      "question": "Are there unresolved SEC staff comments or recent SEC comment-letter exchanges questioning revenue recognition, segments, controls, or non-GAAP disclosures?",
      "where_to_find": "Form 10-K Item 1B (Unresolved Staff Comments) and SEC EDGAR UPLOAD / CORRESP correspondence filings",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "acc_inventory_cost_capitalization",
      "area": "accounting_quality",
      "criticality": "high",
      "recorded": false,
      "question": "Are inventory obsolescence reserves, PP&E depreciation lives, and capitalized costs (software, R&D, deferred commissions) consistent with prior periods and peers?",
      "where_to_find": "Form 10-K Item 8 Inventory, PP&E (useful lives), Intangibles, and Deferred Contract Costs footnotes, plus Item 7 Critical Accounting Estimates",
      "sibling_skill": "earnings-quality-forensics",
      "note": ""
    },
    {
      "item_id": "acc_supplier_finance_factoring",
      "area": "accounting_quality",
      "criticality": "high",
      "recorded": false,
      "question": "Does the company rely on supplier finance programs (reverse factoring) or receivables factoring/securitization that boost operating cash flow or disguise short-term debt?",
      "where_to_find": "Form 10-K Item 8 Supplier Finance Programs footnote (ASC 405-50), Transfers of Financial Assets / Factoring footnote, and Cash Flow Statement supplemental disclosures",
      "sibling_skill": "earnings-quality-forensics",
      "note": ""
    },
    {
      "item_id": "cap_leases_off_balance_claims",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "high",
      "recorded": false,
      "question": "What debt-like claims sit outside headline debt (operating/finance leases, preferred stock, non-controlling interest, underfunded pensions, purchase commitments, earnouts)?",
      "where_to_find": "Form 10-K Item 8 Leases (ASC 842 / IFRS 16), Preferred/Mezzanine Equity, Pensions, and Commitments and Contingencies footnotes",
      "sibling_skill": "capital-structure-and-dilution",
      "note": ""
    },
    {
      "item_id": "cap_equity_issuance_shelf_atm",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "high",
      "recorded": false,
      "question": "Are active shelf registrations, ATM equity programs, equity lines of credit, or variable-rate convertibles in place that can rapidly dilute common holders?",
      "where_to_find": "SEC EDGAR Form S-3 (shelf registrations), Form 424B5 (ATM/offering prospectus supplements), Form 8-K Item 3.02 (unregistered equity sales), and Subsequent Events footnote",
      "sibling_skill": "capital-structure-and-dilution",
      "note": ""
    },
    {
      "item_id": "gov_executive_turnover",
      "area": "governance_auditor_and_controls",
      "criticality": "high",
      "recorded": false,
      "question": "Have the CEO, CFO, Chief Accounting Officer, General Counsel, or Audit Committee chair departed abruptly or rotated frequently over the past 24 months?",
      "where_to_find": "Form 8-K Item 5.02 (Departure or Appointment of Directors or Certain Officers) and DEF 14A executive/director biographies",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "gov_compensation_alignment",
      "area": "governance_auditor_and_controls",
      "criticality": "high",
      "recorded": false,
      "question": "Are executive bonuses and equity awards aligned with per-share value creation (ROIC, FCF/share, TSR), or tied to easily adjusted revenue/EBITDA targets?",
      "where_to_find": "DEF 14A Compensation Discussion and Analysis (CD&A), Summary Compensation Table, Pay Versus Performance table, and Form 8-K Item 5.07 (Say-on-Pay results)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "own_insider_buying_selling",
      "area": "ownership_and_insider_activity",
      "criticality": "high",
      "recorded": false,
      "question": "Have senior officers and directors bought or sold shares on the open market over the past 12 months, and are sales discretionary or under pre-scheduled Rule 10b5-1 plans?",
      "where_to_find": "SEC EDGAR Form 4 filings (codes P purchase vs S sale; Rule 10b5-1 checkbox) and Form 10-K Item 9B / Form 10-Q Part II Item 5 (Rule 10b5-1 trading arrangements)",
      "sibling_skill": "insider-and-institutional-ownership",
      "note": ""
    },
    {
      "item_id": "own_insider_pledging_margin",
      "area": "ownership_and_insider_activity",
      "criticality": "high",
      "recorded": false,
      "question": "Have founders, executives, or controlling holders pledged shares as loan collateral, creating forced-margin-call selling risk?",
      "where_to_find": "DEF 14A Beneficial Ownership table footnotes, DEF 14A anti-pledging/hedging policy disclosure, and Schedule 13D Item 6",
      "sibling_skill": "insider-and-institutional-ownership",
      "note": ""
    },
    {
      "item_id": "leg_product_cyber_environmental",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "high",
      "recorded": false,
      "question": "Are there material product-liability, recall, environmental remediation, or cybersecurity incident exposures that could halt operations or create tail liabilities?",
      "where_to_find": "Form 10-K Item 1C (Cybersecurity), Item 3, Item 8 Warranty/Environmental/Contingencies footnotes, and Form 8-K Item 1.05 (Material Cybersecurity Incidents)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "csc_supplier_sole_source",
      "area": "customers_suppliers_and_concentration",
      "criticality": "high",
      "recorded": false,
      "question": "Does the company rely on sole-source or geopolitically concentrated suppliers (foundry, specialty materials, platform gatekeeper) without qualified backups?",
      "where_to_find": "Form 10-K Item 1 (Manufacturing / Raw Materials), Item 1A Risk Factors, and Item 8 Purchase Commitments footnote",
      "sibling_skill": "macroplane-supply-chain",
      "note": ""
    },
    {
      "item_id": "csc_contract_terms_backlog",
      "area": "customers_suppliers_and_concentration",
      "criticality": "high",
      "recorded": false,
      "question": "How binding are customer contracts and backlog (take-or-pay vs cancellable POs, remaining performance obligations, cost pass-through clauses)?",
      "where_to_find": "Form 10-K Item 1 (Backlog), Item 7 MD&A, and Item 8 Revenue footnote (Remaining Performance Obligations under ASC 606)",
      "sibling_skill": "macroplane-supply-chain",
      "note": ""
    },
    {
      "item_id": "val_implied_expectations_rdcf",
      "area": "valuation_and_expectations",
      "criticality": "high",
      "recorded": false,
      "question": "What explicit revenue growth rate and steady-state unlevered FCF margin (net of SBC) does the current share price imply, and how sensitive is it to terminal value?",
      "where_to_find": "Current share price, reconciled EV bridge, Form 10-K/10-Q financials, and FRED risk-free Treasury yields",
      "sibling_skill": "reverse-dcf-valuation",
      "note": ""
    },
    {
      "item_id": "mkt_trading_liquidity_float",
      "area": "market_structure",
      "criticality": "high",
      "recorded": false,
      "question": "What are public free float, 30-90 day average daily dollar volume (ADV), and typical bid-ask spread relative to intended position size?",
      "where_to_find": "Exchange trading data (ADV, dollar volume, bid-ask spread), Form 10-K cover page (public float of non-affiliates), and DEF 14A beneficial ownership table",
      "sibling_skill": null,
      "note": ""
    },
    {
      "item_id": "mkt_short_interest_days_to_cover",
      "area": "market_structure",
      "criticality": "high",
      "recorded": false,
      "question": "What are short interest as a percentage of float, days to cover (short interest / ADV), and recent trend, and what is the identifiable short thesis?",
      "where_to_find": "FINRA / exchange bi-monthly short-interest reports (published twice monthly with a 1-2 week settlement lag) and SEC fails-to-deliver / Reg SHO threshold security lists",
      "sibling_skill": null,
      "note": ""
    },
    {
      "item_id": "bue_reinvestment_capex",
      "area": "business_and_unit_economics",
      "criticality": "standard",
      "recorded": false,
      "question": "How capital-intensive is growth across maintenance CapEx, growth CapEx, capitalized software, and working capital, and does free cash flow scale with earnings?",
      "where_to_find": "Form 10-K Item 7 (Liquidity and Capital Resources) and Item 8 Statement of Cash Flows, PP&E, and Software/Intangibles footnotes",
      "sibling_skill": null,
      "note": ""
    },
    {
      "item_id": "bue_competitive_position",
      "area": "business_and_unit_economics",
      "criticality": "standard",
      "recorded": false,
      "question": "What verifiable switching cost, scale, network, or IP advantage protects pricing power and share, and what recent evidence shows it strengthening or eroding?",
      "where_to_find": "Form 10-K Item 1 (Competition), Item 1A (Risk Factors YoY comparison), Item 7 (price/volume/mix commentary), and peer filings",
      "sibling_skill": null,
      "note": ""
    },
    {
      "item_id": "bue_guidance_track_record",
      "area": "business_and_unit_economics",
      "criticality": "standard",
      "recorded": false,
      "question": "Has management met or beaten its own revenue, margin, and cash-flow guidance over the past 4-8 quarters without moving goalposts?",
      "where_to_find": "Form 8-K Item 2.02 (quarterly earnings releases across 4-8 quarters) and Form 10-K/10-Q Item 7 MD&A actuals",
      "sibling_skill": "earnings-review",
      "note": ""
    },
    {
      "item_id": "fin_ma_discontinued_ops",
      "area": "financial_statements_and_period_integrity",
      "criticality": "standard",
      "recorded": false,
      "question": "Do acquisitions, divestitures, or discontinued operations obscure organic revenue growth, underlying margins, or cash-flow comparability?",
      "where_to_find": "Form 10-K Item 8 Business Combinations and Discontinued Operations footnotes, Item 7 organic-growth disclosures, and Form 8-K Item 2.01 pro forma financials",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "acc_tax_rate_deferred_taxes",
      "area": "accounting_quality",
      "criticality": "standard",
      "recorded": false,
      "question": "What drives differences between effective and statutory tax rates, and are deferred tax assets, valuation allowances, or uncertain tax positions material?",
      "where_to_find": "Form 10-K Item 8 Income Taxes footnote (ASC 740) \u2014 rate reconciliation, DTA valuation allowance, and unrecognized tax benefits rollforward",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "cap_capital_allocation_payouts",
      "area": "capital_structure_liquidity_and_dilution",
      "criticality": "standard",
      "recorded": false,
      "question": "Are dividends and share repurchases funded by free cash flow after SBC, or debt-funded while diluted share count fails to decline?",
      "where_to_find": "Form 10-K Item 5 (Issuer Purchases of Equity Securities), Form 10-Q Part II Item 2, and Item 8 Cash Flow and Stockholders' Equity statements",
      "sibling_skill": "capital-structure-and-dilution",
      "note": ""
    },
    {
      "item_id": "gov_voting_control_board",
      "area": "governance_auditor_and_controls",
      "criticality": "standard",
      "recorded": false,
      "question": "Do multi-class voting shares, a controlling shareholder, classified board, or charter provisions entrench management against minority investors?",
      "where_to_find": "DEF 14A (Corporate Governance, Board Independence, Voting Rights) and Form 10-K Description of Securities exhibit (Exhibit 4)",
      "sibling_skill": "insider-and-institutional-ownership",
      "note": ""
    },
    {
      "item_id": "own_major_holders_activists",
      "area": "ownership_and_insider_activity",
      "criticality": "standard",
      "recorded": false,
      "question": "Who holds >5% stakes (activists, private-equity sponsors, strategic partners, index funds), and do recent amendments signal an exit, proxy contest, or control shift?",
      "where_to_find": "SEC EDGAR Schedule 13D (including Item 4 Purpose of Transaction), Schedule 13G, and DEF 14A Beneficial Ownership table",
      "sibling_skill": "insider-and-institutional-ownership",
      "note": ""
    },
    {
      "item_id": "own_institutional_flows_crowding",
      "area": "ownership_and_insider_activity",
      "criticality": "standard",
      "recorded": false,
      "question": "How concentrated is the institutional shareholder register (accounting for Form 13F's 45-day lag and long-only US scope), and is there crowding or de-grossing risk?",
      "where_to_find": "SEC EDGAR Form 13F-HR filings (quarterly institutional holdings, filed up to 45 days after quarter-end; omits shorts and non-US listings)",
      "sibling_skill": "insider-and-institutional-ownership",
      "note": ""
    },
    {
      "item_id": "own_lockups_sponsor_overhang",
      "area": "ownership_and_insider_activity",
      "criticality": "standard",
      "recorded": false,
      "question": "Are IPO, SPAC, or M&A lock-up expirations, secondary resale registrations, or earnout share releases scheduled within the next 12 months?",
      "where_to_find": "Form S-1/S-3 resale registration statements, Form 10-K Item 5 / Item 8 Equity footnote, and Form 8-K Item 1.01 lock-up and registration-rights agreements",
      "sibling_skill": "capital-structure-and-dilution",
      "note": ""
    },
    {
      "item_id": "leg_licensing_regulatory_moat",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "standard",
      "recorded": false,
      "question": "Does the business depend on expiring patents, government licenses, reimbursement schedules, subsidies, tariffs, or export controls under active review?",
      "where_to_find": "Form 10-K Item 1 (Government Regulation and Intellectual Property) and Item 1A (Risk Factors YoY comparison)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "leg_risk_factor_changes",
      "area": "legal_regulatory_and_contingent_liabilities",
      "criticality": "standard",
      "recorded": false,
      "question": "What new, expanded, or tense-shifted risks appeared in the latest 10-K/10-Q Risk Factors compared with the prior year?",
      "where_to_find": "Year-over-year diff of Form 10-K Item 1A and Form 10-Q Part II Item 1A (Risk Factors)",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    },
    {
      "item_id": "csc_channel_distributor_passthrough",
      "area": "customers_suppliers_and_concentration",
      "criticality": "standard",
      "recorded": false,
      "question": "Does revenue pass through distributors, resellers, or contract manufacturers where channel inventory buildup can disguise end-user demand?",
      "where_to_find": "Form 10-K Item 1 (Distribution Channels), Item 7 MD&A (sell-in vs sell-through commentary), and Item 8 Revenue Recognition (returns, rebates, price protection)",
      "sibling_skill": "macroplane-supply-chain",
      "note": ""
    },
    {
      "item_id": "csc_geographic_geopolitical_exposure",
      "area": "customers_suppliers_and_concentration",
      "criticality": "standard",
      "recorded": false,
      "question": "What share of revenue, manufacturing footprint, and net assets sits in jurisdictions exposed to tariffs, export controls, sanctions, or FX repatriation limits?",
      "where_to_find": "Form 10-K Item 8 Geographic Information footnote (ASC 280 / IFRS 8), Item 2 (Properties), and Item 1A Risk Factors",
      "sibling_skill": "macroplane-supply-chain",
      "note": ""
    },
    {
      "item_id": "val_peer_multiples_normalization",
      "area": "valuation_and_expectations",
      "criticality": "standard",
      "recorded": false,
      "question": "How do EV/EBIT, EV/EBITDA, EV/Revenue, and P/E compare to true peers on an accounting-consistent and mid-cycle basis, and what justifies any spread?",
      "where_to_find": "Primary issuer and peer Form 10-K/10-Q filings (aligned fiscal periods, lease, SBC, and R&D capitalization adjustments)",
      "sibling_skill": "comparable-company-analysis",
      "note": ""
    },
    {
      "item_id": "val_consensus_revisions_catalysts",
      "area": "valuation_and_expectations",
      "criticality": "standard",
      "recorded": false,
      "question": "Are forward revenue and earnings expectations revising up or down, and what dated catalysts (earnings, refinancing, regulatory/legal milestones) will test the thesis?",
      "where_to_find": "Form 8-K Item 2.02 management guidance, issuer investor-relations event calendar, and sell-side consensus revision history where available",
      "sibling_skill": "earnings-review",
      "note": ""
    },
    {
      "item_id": "mkt_borrow_availability_cost",
      "area": "market_structure",
      "criticality": "standard",
      "recorded": true,
      "question": "Is the security general collateral or hard-to-borrow (special), what is the indicative annual borrow fee, and is recall or buy-in risk elevated (critical for short or pair trades)?",
      "where_to_find": "Broker or prime-broker stock-loan desk borrow quotes, exchange Reg SHO threshold security list, and SEC fails-to-deliver files (not disclosed in issuer SEC filings)",
      "sibling_skill": null,
      "note": "No prime-broker stock-loan quote obtained; long-only review."
    },
    {
      "item_id": "mkt_listing_index_corporate_actions",
      "area": "market_structure",
      "criticality": "standard",
      "recorded": false,
      "question": "Are there ADR/cross-listing mechanics, impending index additions/deletions, reverse splits, or listing-compliance notices affecting trading flows?",
      "where_to_find": "Form 10-K/20-F cover page, Form F-6 (ADR depositary terms), Form 8-K Item 3.01 (minimum bid-price / delisting notices), and exchange/index announcements",
      "sibling_skill": "sec-filing-due-diligence",
      "note": ""
    }
  ],
  "warnings": [
    "1 checked finding(s) rely on non-primary sources and must be verified against primary filings.",
    "2 finding(s) have evidence older than 120 days relative to 2026-08-15."
  ]
}
```

## Model answer

**Decision status as of 2026-08-15: Blocked — 8 blockers remain open (1 confirmed red flag and 7 unchecked critical items) with 17.65% overall coverage (`9 / 51` applicable items checked).** Do not move to valuation or sizing until the unremediated control weakness and missing critical checks are resolved.

### Coverage by area (`as_of: 2026-08-15`, `max_evidence_age_days: 120`)

| Area | Checked / Applicable | Coverage | Clear | Concern | Red flag | N/A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Business and unit economics | 1 / 5 | 20.00% | 1 | 0 | 0 | 0 |
| Financial statements and period integrity | 3 / 6 | 50.00% | 3 | 0 | 0 | 0 |
| Accounting quality | 1 / 5 | 20.00% | 0 | 1 | 0 | 1 |
| Capital structure, liquidity and dilution | 2 / 6 | 33.33% | 2 | 0 | 0 | 0 |
| Governance, auditor and controls | 1 / 6 | 16.67% | 0 | 0 | 1 | 0 |
| Ownership and insider activity | 0 / 5 | 0.00% | 0 | 0 | 0 | 0 |
| Legal, regulatory and contingent liabilities | 0 / 5 | 0.00% | 0 | 0 | 0 | 0 |
| Customers, suppliers and concentration | 1 / 5 | 20.00% | 0 | 1 | 0 | 0 |
| Valuation and expectations | 0 / 4 | 0.00% | 0 | 0 | 0 | 0 |
| Market structure (liquidity, short interest, borrow) | 0 / 4 | 0.00% | 0 | 0 | 0 | 0 |
| **Overall** | **9 / 51** | **17.65%** | **6** | **2** | **1** | **1** |

### Blockers (8)

- **Red flag — `gov_internal_controls_icfr` (verified primary fact, Form 10-Q Q2 2026 Part I Item 4 and Form 10-K FY2025 Item 9A, dated 2026-08-05):** Material weakness in revenue-cutoff IT general controls first disclosed in FY2025 remains unremediated. Paired with the Q2 receivables divergence, this directly challenges reported revenue timing.
- **Unchecked critical (`not_checked`, recorded) — `acc_revenue_recognition_receivables`:** Contract assets (FY2025 10-K Note 4) and Q2 2026 receivables aging schedule have not been inspected to explain receivables rising 34% YoY against 14% revenue growth.
- **Unchecked critical (`omitted`) — 6 items:** `cap_diluted_share_count_overhang`, `gov_auditor_change_cams` (Form 8-K Item 4.01 / CAMs), `gov_related_party_transactions` (DEF 14A Regulation S-K Item 404), `leg_litigation_contingencies` (Form 10-K Item 3 / ASC 450-20), `leg_regulatory_investigations`, and `val_ev_bridge_integrity`.

### Concerns, verification queue, and staleness warnings

- **Concerns (2, primary facts):** `acc_cash_conversion_accruals` (Q2 2026 10-Q Cash Flow Statement, 2026-08-05: TTM CFO `$26M` vs GAAP net income `$44M`, receivables `+34%` YoY vs `+14%` sales); `csc_customer_concentration` (FY2025 10-K Note 16 under ASC 280, 2026-02-28: Customer A = `28%` of revenue on annual purchase orders).
- **Non-primary finding to verify against a primary filing (1):** `cap_debt_maturity_covenants` was marked `clear` from a secondary broker credit summary (`2026-08-10`); treat the `$180M` 2029 term loan and `2.1x` leverage claim as provisional until verified in the Q2 2026 10-Q Debt footnote and credit agreement exhibits.
- **Stale findings (> 120 days as of 2026-08-15, 2 items):** `cap_going_concern_runway` (`2026-02-28`, `168` days old) needs a refresh against the Q2 2026 10-Q liquidity disclosure; `csc_customer_concentration` (`2026-02-28`, `168` days old) comes from annual-only ASC 280 reporting and stays flagged until confirmed against interim 8-K/10-Q updates.
- **Explicitly unverified non-critical item:** `mkt_borrow_availability_cost` (`not_checked`, no prime-broker borrow quote; non-blocking for a long-only review, mandatory if ever evaluated as a short).
- **Primary vs. secondary vs. open summary:** Verified primary filing facts cover 8 checked items and 1 `not_applicable` item (`acc_goodwill_intangibles_impairment`, zero goodwill/acquired intangibles on Q2 2026 balance sheet). One checked item (`cap_debt_maturity_covenants`) rests solely on a secondary broker summary. Forty-two applicable items remain unchecked (2 recorded `not_checked`, 40 omitted), with 0% coverage across ownership, legal/regulatory, valuation, and market structure.

### Conclusion stated as conditions

- **What must be true to advance:** (1) Q2 2026 receivables aging and FY2025 Note 4 contract assets must show the 34% receivables jump reflects normal billing timing rather than premature revenue recognition tied to the unremediated ITGC weakness; (2) management must provide a concrete remediation timeline for `gov_internal_controls_icfr` with no auditor disagreement (`gov_auditor_change_cams`); (3) Q2 2026 10-Q Debt and Liquidity footnotes must confirm the broker's debt/covenant figures and going-concern runway; and (4) the remaining 6 omitted critical checks (diluted share count, auditor/CAMs, Item 404 related parties, Item 3 litigation, regulatory probes, and EV bridge) must clear on primary filings.
- **Next filings to pull:** Q2 2026 Form 10-Q (Debt, Liquidity, EPS, Contingencies, and Receivables notes), FY2025 Form 10-K (Item 3, Item 8 Auditor Report/CAMs, Note 4), latest DEF 14A (Regulation S-K Item 404), and recent Form 8-K filings.

## Check the arithmetic

- **Overall coverage:**
  - Total catalogue items $= 52$. Marked `not_applicable` $= 1$ (`acc_goodwill_intangibles_impairment`), so `applicable_items` $= 52 - 1 = 51$.
  - Checked items $= 6\text{ (clear)} + 2\text{ (concern)} + 1\text{ (red\_flag)} = 9$.
  - Unchecked items $= 2\text{ (not\_checked)} + 40\text{ (omitted)} = 42$; check $9 + 42 = 51$.
  - `coverage_ratio` $= 9 / 51 = 3 / 17 = 0.17647058\ldots \to 0.1765$; `coverage_pct` $= 900 / 51 = 17.647058\ldots \to 17.65\%$.
- **Per-area coverage spot checks:**
  - `financial_statements_and_period_integrity`: $3 / 6 = 0.5000$ ($50.0\%$).
  - `accounting_quality`: $6 - 1\text{ N/A} = 5$ applicable; $1 / 5 = 0.2000$ ($20.0\%$).
  - `capital_structure_liquidity_and_dilution`: $2 / 6 = 0.333333\ldots \to 0.3333$ ($33.33\%$).
  - `governance_auditor_and_controls`: $1 / 6 = 0.166666\ldots \to 0.1667$ ($16.67\%$).
- **Evidence age relative to `as_of = 2026-08-15` (non-leap year 2026):**
  - `2026-08-05` to `2026-08-15`: $15 - 5 = 10$ days ($\le 120$, fresh).
  - `2026-08-10` to `2026-08-15`: $15 - 10 = 5$ days ($\le 120$, fresh, but flagged in `non_primary_findings` because `source_type = "secondary"`).
  - `2026-02-28` to `2026-08-15`: March ($31$) $+$ April ($30$) $+$ May ($31$) $+$ June ($30$) $+$ July ($31$) $+$ August ($15$) $= 168$ days ($> 120$, stale).
- **Blocker count:**
  - Catalogue contains $15$ `critical` items. Eight were checked (`fin_filing_timeliness`, `fin_restatements_non_reliance`, `fin_period_alignment_calendar`, `acc_cash_conversion_accruals`, `cap_going_concern_runway`, `cap_debt_maturity_covenants`, `gov_internal_controls_icfr`, `csc_customer_concentration`), leaving $15 - 8 = 7$ `unchecked_critical` blockers ($1$ recorded `not_checked` $+$ $6$ `omitted`).
  - Adding the $1$ `red_flag` (`gov_internal_controls_icfr`) gives $1 + 7 = 8$ total blockers (with no double counting because checked red flags are excluded from `unchecked_items`).
