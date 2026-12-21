# Earnings-quality screen for Northwind Components

**Try this prompt**

> Northwind Components just reported FY2025 revenue up 25% and net income up 20% to $48M. Screen its FY2024–FY2025 statements for earnings-quality or distress red flags before I build a valuation model.

## Input JSON

All dollar figures for fictional industrial manufacturer Northwind Components are in USD millions, on a consistent US GAAP as-reported basis for consecutive fiscal years FY2024 (`prior`) and FY2025 (`current`), with shares in millions. Because Northwind is a publicly traded manufacturer, `model` is set to `z_1968` and `accruals_method` to `cash_flow`.

```json
{
  "model": "z_1968",
  "accruals_method": "cash_flow",
  "prior": {
    "revenue": 400, "cogs": 240, "sga": 80, "depreciation": 20, "net_income": 40,
    "receivables": 50, "current_assets": 160, "ppe": 180, "total_assets": 400,
    "current_liabilities": 80, "long_term_debt": 100, "shares_outstanding": 50
  },
  "current": {
    "revenue": 500, "cogs": 320, "sga": 95, "depreciation": 20, "ebit": 65,
    "net_income": 48, "operating_cash_flow": -12, "receivables": 100,
    "current_assets": 210, "ppe": 230, "total_assets": 550,
    "current_liabilities": 140, "long_term_debt": 157, "total_liabilities": 330,
    "retained_earnings": 110, "market_value_of_equity": 330, "shares_outstanding": 54
  }
}
```

## Command

Run [the forensic scorer](../scripts/forensic_scores.py) from the skill folder:

```sh
python3 scripts/forensic_scores.py <<'JSON'
{
  "model": "z_1968",
  "accruals_method": "cash_flow",
  "prior": {
    "revenue": 400, "cogs": 240, "sga": 80, "depreciation": 20, "net_income": 40,
    "receivables": 50, "current_assets": 160, "ppe": 180, "total_assets": 400,
    "current_liabilities": 80, "long_term_debt": 100, "shares_outstanding": 50
  },
  "current": {
    "revenue": 500, "cogs": 320, "sga": 95, "depreciation": 20, "ebit": 65,
    "net_income": 48, "operating_cash_flow": -12, "receivables": 100,
    "current_assets": 210, "ppe": 230, "total_assets": 550,
    "current_liabilities": 140, "long_term_debt": 157, "total_liabilities": 330,
    "retained_earnings": 110, "market_value_of_equity": 330, "shares_outstanding": 54
  }
}
JSON
```

## Script output

```json
{
  "beneish": {
    "m_score": -1.0293,
    "threshold": -1.78,
    "flagged": true,
    "classification": "elevated_manipulation_risk",
    "components": {
      "DSRI": 1.6,
      "GMI": 1.1111,
      "AQI": 1.3333,
      "SGI": 1.25,
      "DEPI": 1.25,
      "SGAI": 0.95,
      "LVGI": 1.2,
      "TATA": 0.1091
    }
  },
  "altman": {
    "model": "z_1968",
    "score": 2.3318,
    "zone": "grey",
    "thresholds": {
      "safe_above": 2.99,
      "distress_below": 1.81
    },
    "components": {
      "X1": 0.1273,
      "X2": 0.2,
      "X3": 0.1182,
      "X4": 1.0,
      "X5": 0.9091
    }
  },
  "piotroski": {
    "f_score": 1,
    "max_score": 9,
    "classification": "weak",
    "asset_scaling": "ending_total_assets",
    "signals": {
      "roa": {
        "pass": true,
        "points": 1,
        "metric": 0.0873
      },
      "cfo": {
        "pass": false,
        "points": 0,
        "metric": -0.0218
      },
      "delta_roa": {
        "pass": false,
        "points": 0,
        "metric": -0.0127
      },
      "accrual": {
        "pass": false,
        "points": 0,
        "metric": -0.1091
      },
      "delta_lever": {
        "pass": false,
        "points": 0,
        "metric": 0.0355
      },
      "delta_liquid": {
        "pass": false,
        "points": 0,
        "metric": -0.5
      },
      "eq_offer": {
        "pass": false,
        "points": 0,
        "metric": "shares_outstanding_comparison"
      },
      "delta_margin": {
        "pass": false,
        "points": 0,
        "metric": -0.04
      },
      "delta_turn": {
        "pass": false,
        "points": 0,
        "metric": -0.0909
      }
    }
  },
  "sloan": {
    "method": "cash_flow",
    "accruals": 60.0,
    "average_total_assets": 475.0,
    "ratio": 0.1263,
    "thresholds": {
      "high_accruals_above": 0.1,
      "low_accruals_below": -0.1
    },
    "classification": "high_accruals_flag"
  }
}
```

## Model answer

**Do not rely on Northwind Components' FY2025 headline earnings growth (+20% net income, +25% revenue) until four accounting footnotes are audited.** Every screen flashes a warning, though none proves fraud on its own:

- **Beneish M-score = `-1.0293` (flagged, above `-1.78`):** Driven by receivables doubling while revenue rose 25% (`DSRI = 1.6000`), soft non-PP&E non-current assets climbing from 15% to 20% of assets (`AQI = 1.3333`), slower depreciation (`DEPI = 1.2500`), gross margin compression from 40% to 36% (`GMI = 1.1111`), and high accruals (`TATA = 0.1091`).
- **Sloan accruals ratio (cash-flow approach) = `+0.1263` (`+12.63%`, flagged above `+10%`):** Reported net income was `+$48M` while operating cash flow was `-$12M`, leaving `$60M` of cash-flow accruals against `$475M` of average assets.
- **Altman Z-score (`z_1968`, public manufacturer) = `2.3318` (grey zone, `1.81–2.99`):** Working capital fell from `$80M` to `$70M` while total liabilities rose to `$330M` and asset turnover dropped to `0.9091`.
- **Piotroski F-score = `1 / 9` (weak, ending-asset scaling):** Only positive ROA (`8.73%`) passed; cash flow, ROA trend, accruals, leverage, current ratio (`2.00` to `1.50`), share dilution (`50M` to `54M`), gross margin, and asset turnover all deteriorated.

**Footnotes to read before modelling:** (1) Revenue recognition and accounts receivable aging/credit-loss allowance (explaining `DSRI = 1.60`: extended terms, bill-and-hold, or late-quarter channel stuffing vs a new large enterprise contract); (2) Intangible assets, capitalized development costs, and M&A disclosures (explaining `AQI = 1.3333` and the `$150M` asset jump); (3) PP&E useful-life or method changes (explaining `DEPI = 1.25`); (4) Operating cash-flow working-capital bridge and debt covenant headroom (explaining `CFO = -$12M` and the grey-zone Z-score). **What would clear the screen:** Verified cash collection of the FY2025 receivables bulge in Q1–Q2 FY2026, a disclosed bolt-on acquisition explaining the soft-asset and share-count increases, and unchanged depreciation policies.

## Check the arithmetic

- **Beneish M-score:**
  - `DSRI = (100 / 500) / (50 / 400) = 0.20 / 0.125 = 1.6000`
  - `GMI = ((400 - 240) / 400) / ((500 - 320) / 500) = 0.40 / 0.36 = 1.1111`
  - `AQI = (1 - (210 + 230) / 550) / (1 - (160 + 180) / 400) = 0.20 / 0.15 = 1.3333`
  - `SGI = 500 / 400 = 1.2500`
  - `DEPI = (20 / (180 + 20)) / (20 / (230 + 20)) = 0.10 / 0.08 = 1.2500`
  - `SGAI = (95 / 500) / (80 / 400) = 0.19 / 0.20 = 0.9500`
  - `LVGI = ((140 + 157) / 550) / ((80 + 100) / 400) = 0.54 / 0.45 = 1.2000`
  - `TATA = (48 - (-12)) / 550 = 60 / 550 = 0.1091`
  - `M = -4.84 + 0.920(1.6) + 0.528(10/9) + 0.404(4/3) + 0.892(1.25) + 0.115(1.25) - 0.172(0.95) + 4.679(6/55) - 0.327(1.2) = -1.02928... -> -1.0293`
- **Altman Z-score (`z_1968`):**
  - `X1 = (210 - 140) / 550 = 70 / 550 = 0.1273`, `X2 = 110 / 550 = 0.2000`, `X3 = 65 / 550 = 0.1182`, `X4 = 330 / 330 = 1.0000`, `X5 = 500 / 550 = 0.9091`
  - `Z = 1.2(7/55) + 1.4(0.20) + 3.3(13/110) + 0.6(1.0) + 1.0(10/11) = 0.152727 + 0.28 + 0.39 + 0.60 + 0.909091 = 2.331818... -> 2.3318`
- **Piotroski F-score (ending total assets):**
  - `ROA_t = 48 / 550 = 0.0873 > 0` (pass = 1); `CFO_t / TA_t = -12 / 550 = -0.0218` (fail); `delta_roa = 0.0873 - 0.1000 = -0.0127` (fail); `accrual = -12 > 48` (fail); `delta_lever = 157/550 - 100/400 = 0.2855 - 0.2500 = +0.0355` (fail); `delta_liquid = 210/140 - 160/80 = 1.50 - 2.00 = -0.50` (fail); `eq_offer`: `54 > 50` (fail); `delta_margin = 0.36 - 0.40 = -0.04` (fail); `delta_turn = 500/550 - 400/400 = -0.0909` (fail). Sum = `1`.
- **Sloan accruals ratio (cash-flow approach):**
  - `Accruals = 48 - (-12) = 60.0`; `Average Total Assets = (400 + 550) / 2 = 475.0`; `Ratio = 60 / 475 = 0.126315... -> 0.1263`.
