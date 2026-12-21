# Pair trade construction for Northwind Components vs Copperline Holdings

**Try this prompt**

> Build a long Northwind Components and short Copperline Holdings pair with $100,000 gross capital. The closes are split-adjusted price-only daily closes in USD for the same 120 trading days, with stated dividend yields and a 0.8% annual borrow fee on Copperline. Tell me whether the pair is market-neutral, whether the spread looks mean-reverting, and what carry costs.

## Input JSON

Both legs and the synthetic market index use the same 120 aligned daily closes in USD. Northwind pays a 2.1% annual dividend; Copperline pays 1.4%; Copperline borrowing costs 0.8% a year; the z-score lookback is 60 trading days.

```json
{
  "long": {"name": "Northwind Components", "closes": [151.13, 151.94, 148.7, 155.12, 158.01, 157.69, 158.5, 158.18, 161.43, 162.43, 160.95, 161.71, 156.39, 154.62, 151.38, 148.8, 144.73, 146.63, 147.67, 148.19, 144.36, 144.27, 148.52, 149.25, 149.06, 149.5, 147.48, 150.41, 150.25, 149.48, 148.22, 149.02, 150.83, 146.24, 146.99, 149.24, 148.02, 149.72, 152.94, 152.97, 151.8, 154.78, 152.9, 154.42, 155.94, 157.69, 158.12, 155.37, 153.0, 158.61, 154.88, 153.12, 155.18, 159.03, 162.21, 158.26, 155.03, 152.48, 150.07, 154.51, 156.68, 159.44, 159.41, 157.9, 156.68, 161.79, 160.24, 159.44, 158.79, 160.85, 157.57, 155.45, 154.9, 154.78, 157.67, 156.33, 154.42, 149.66, 152.34, 153.49, 150.79, 151.13, 151.05, 148.49, 148.24, 151.6, 150.65, 154.6, 152.35, 149.28, 148.7, 150.63, 147.78, 147.41, 150.63, 149.56, 149.27, 150.08, 143.95, 141.0, 137.53, 139.46, 142.93, 145.2, 144.2, 145.17, 149.07, 148.62, 144.16, 147.37, 148.02, 147.77, 145.78, 148.16, 150.37, 153.24, 149.84, 149.29, 149.7, 150.04], "dividend_yield_pct": 2.1},
  "short": {"name": "Copperline Holdings", "closes": [40.0, 40.22, 39.98, 41.59, 42.19, 42.07, 42.47, 42.33, 42.09, 42.25, 42.16, 42.75, 42.38, 41.94, 41.39, 40.82, 40.07, 40.2, 40.09, 40.53, 40.14, 39.95, 40.42, 40.5, 40.36, 41.04, 40.75, 41.18, 41.01, 40.86, 40.39, 40.33, 40.8, 40.09, 40.77, 41.15, 40.88, 41.29, 41.59, 41.86, 41.67, 42.08, 41.99, 43.07, 43.45, 43.37, 43.59, 42.93, 42.94, 43.59, 43.27, 42.91, 43.25, 43.24, 43.9, 43.26, 43.02, 42.4, 42.14, 43.21, 43.5, 43.52, 43.87, 42.91, 43.34, 43.65, 43.56, 43.49, 43.47, 43.79, 43.02, 42.62, 42.69, 42.78, 43.31, 43.11, 42.82, 42.1, 42.52, 42.45, 42.09, 41.66, 41.6, 40.93, 41.43, 41.86, 41.13, 41.37, 41.21, 40.61, 40.28, 40.63, 40.31, 40.26, 40.69, 40.36, 40.43, 40.34, 39.59, 38.79, 38.25, 38.81, 39.32, 39.29, 39.04, 39.34, 39.78, 39.62, 39.56, 40.53, 40.9, 41.02, 40.99, 41.17, 41.52, 41.5, 40.89, 40.75, 41.13, 40.83], "dividend_yield_pct": 1.4, "borrow_annual_pct": 0.8},
  "market": {"name": "Broad Industrial Index", "closes": [100.0, 100.57, 100.44, 104.31, 104.92, 105.16, 105.69, 105.11, 104.31, 104.93, 104.44, 105.39, 105.16, 103.14, 101.67, 100.73, 98.57, 98.5, 98.2, 99.23, 98.3, 98.07, 98.71, 99.53, 98.43, 100.11, 99.44, 100.77, 100.46, 100.01, 98.66, 98.54, 101.18, 100.49, 102.22, 103.74, 103.31, 104.61, 106.23, 105.9, 105.3, 106.62, 107.05, 109.61, 110.15, 108.78, 108.74, 107.35, 108.27, 109.13, 108.65, 107.62, 108.7, 108.27, 109.76, 108.6, 108.29, 107.66, 106.46, 109.72, 111.79, 111.04, 112.04, 109.86, 111.41, 112.77, 112.37, 111.95, 112.28, 112.87, 112.45, 111.42, 111.12, 110.62, 111.61, 111.74, 112.06, 110.05, 109.61, 109.16, 108.57, 108.45, 108.12, 106.35, 107.48, 108.61, 108.02, 108.8, 107.72, 106.26, 106.06, 107.93, 107.84, 106.07, 106.39, 105.76, 104.97, 105.42, 103.45, 101.47, 99.89, 101.14, 101.3, 100.67, 99.97, 100.75, 102.2, 101.44, 101.8, 104.54, 105.31, 104.99, 105.45, 105.65, 106.5, 106.99, 106.48, 106.41, 106.92, 106.19]},
  "gross_capital": 100000,
  "lookback": 60
}
```

## Command

Run [the pair statistics script](../scripts/pair_stats.py) from the skill folder:

```sh
python3 scripts/pair_stats.py <<'JSON'
{"long":{"name":"Northwind Components","closes":[151.13,151.94,148.7,155.12,158.01,157.69,158.5,158.18,161.43,162.43,160.95,161.71,156.39,154.62,151.38,148.8,144.73,146.63,147.67,148.19,144.36,144.27,148.52,149.25,149.06,149.5,147.48,150.41,150.25,149.48,148.22,149.02,150.83,146.24,146.99,149.24,148.02,149.72,152.94,152.97,151.8,154.78,152.9,154.42,155.94,157.69,158.12,155.37,153.0,158.61,154.88,153.12,155.18,159.03,162.21,158.26,155.03,152.48,150.07,154.51,156.68,159.44,159.41,157.9,156.68,161.79,160.24,159.44,158.79,160.85,157.57,155.45,154.9,154.78,157.67,156.33,154.42,149.66,152.34,153.49,150.79,151.13,151.05,148.49,148.24,151.6,150.65,154.6,152.35,149.28,148.7,150.63,147.78,147.41,150.63,149.56,149.27,150.08,143.95,141.0,137.53,139.46,142.93,145.2,144.2,145.17,149.07,148.62,144.16,147.37,148.02,147.77,145.78,148.16,150.37,153.24,149.84,149.29,149.7,150.04],"dividend_yield_pct":2.1},"short":{"name":"Copperline Holdings","closes":[40.0,40.22,39.98,41.59,42.19,42.07,42.47,42.33,42.09,42.25,42.16,42.75,42.38,41.94,41.39,40.82,40.07,40.2,40.09,40.53,40.14,39.95,40.42,40.5,40.36,41.04,40.75,41.18,41.01,40.86,40.39,40.33,40.8,40.09,40.77,41.15,40.88,41.29,41.59,41.86,41.67,42.08,41.99,43.07,43.45,43.37,43.59,42.93,42.94,43.59,43.27,42.91,43.25,43.24,43.9,43.26,43.02,42.4,42.14,43.21,43.5,43.52,43.87,42.91,43.34,43.65,43.56,43.49,43.47,43.79,43.02,42.62,42.69,42.78,43.31,43.11,42.82,42.1,42.52,42.45,42.09,41.66,41.6,40.93,41.43,41.86,41.13,41.37,41.21,40.61,40.28,40.63,40.31,40.26,40.69,40.36,40.43,40.34,39.59,38.79,38.25,38.81,39.32,39.29,39.04,39.34,39.78,39.62,39.56,40.53,40.9,41.02,40.99,41.17,41.52,41.5,40.89,40.75,41.13,40.83],"dividend_yield_pct":1.4,"borrow_annual_pct":0.8},"market":{"name":"Broad Industrial Index","closes":[100.0,100.57,100.44,104.31,104.92,105.16,105.69,105.11,104.31,104.93,104.44,105.39,105.16,103.14,101.67,100.73,98.57,98.5,98.2,99.23,98.3,98.07,98.71,99.53,98.43,100.11,99.44,100.77,100.46,100.01,98.66,98.54,101.18,100.49,102.22,103.74,103.31,104.61,106.23,105.9,105.3,106.62,107.05,109.61,110.15,108.78,108.74,107.35,108.27,109.13,108.65,107.62,108.7,108.27,109.76,108.6,108.29,107.66,106.46,109.72,111.79,111.04,112.04,109.86,111.41,112.77,112.37,111.95,112.28,112.87,112.45,111.42,111.12,110.62,111.61,111.74,112.06,110.05,109.61,109.16,108.57,108.45,108.12,106.35,107.48,108.61,108.02,108.8,107.72,106.26,106.06,107.93,107.84,106.07,106.39,105.76,104.97,105.42,103.45,101.47,99.89,101.14,101.3,100.67,99.97,100.75,102.2,101.44,101.8,104.54,105.31,104.99,105.45,105.65,106.5,106.99,106.48,106.41,106.92,106.19]},"gross_capital":100000,"lookback":60}
JSON
```

## Script output

```json
{
  "observations": 120,
  "return_observations": 119,
  "long": {
    "name": "Northwind Components",
    "last_close": 150.04,
    "annualised_volatility_pct": 26.635
  },
  "short": {
    "name": "Copperline Holdings",
    "last_close": 40.83,
    "annualised_volatility_pct": 17.4297
  },
  "daily_log_return_correlation": 0.7873,
  "beta_long_on_short": {
    "beta": 1.2031,
    "standard_error": 0.0871,
    "r_squared": 0.6199
  },
  "market_betas": {
    "long": 0.9939,
    "short": 0.8611
  },
  "sizing": {
    "gross_capital": 100000.0,
    "dollar_neutral": {
      "long_notional": 50000.0,
      "short_notional": 50000.0,
      "long_shares": 333.2445,
      "short_shares": 1224.5898,
      "residual_net_market_beta_dollars": 6639.5238
    },
    "beta_neutral": {
      "long_notional": 45389.9073,
      "short_notional": 54610.0927,
      "long_shares": 302.5187,
      "short_shares": 1337.4992,
      "residual_net_market_beta_dollars": -1912.5325
    },
    "market_beta_neutral": {
      "long_notional": 46420.8818,
      "short_notional": 53579.1182,
      "long_shares": 309.39,
      "short_shares": 1312.2488,
      "residual_net_market_beta_dollars": 0.0
    }
  },
  "spread": {
    "hedge_ratio": 0.9302,
    "intercept": 1.5568,
    "lookback": 60,
    "mean": -0.0022,
    "std": 0.0121,
    "latest": 0.0037,
    "latest_zscore": 0.4809,
    "ar1_phi": 0.7394,
    "half_life_days": 2.2962
  },
  "engle_granger": {
    "t_statistic": -4.3593,
    "critical_values": {
      "1pct": -3.896,
      "5pct": -3.336,
      "10pct": -3.046
    },
    "reject_at_10pct": true,
    "conclusion": "Rejects the unit-root null at 10%; this is evidence of mean reversion (an asymptotic test, not proof)."
  },
  "annual_carry_pct_of_gross": {
    "dollar_neutral": -0.05,
    "beta_neutral": -0.2482,
    "market_beta_neutral": -0.2039
  },
  "warnings": []
}
```

## Model answer

**For $100,000 gross, equal dollars is not market-neutral.** Dollar-neutral sizing puts $50,000 in each leg and leaves about +$6,640 of net market beta: Northwind's market beta (0.9939) is higher than Copperline's (0.8611). Beta-neutral sizing to each other sets short notional to 1.2031 times long notional (a short/long ratio of 1.2031), putting $45,389.91 long and $54,610.09 short, and still leaves about -$1,913 of net market beta. Market-beta-neutral sizing uses $46,420.88 long and $53,579.12 short and zero residual market beta (subject to input and rounding error).

The two legs are strongly correlated (0.7873) and the long leg is more volatile (26.64% vs 17.43% annualised), but correlation alone does not establish cointegration. The log-price hedge ratio is 0.9302 with intercept 1.5568. The 60-day spread z-score is 0.48, not stretched; the AR(1) coefficient is 0.7394, implying a 2.30-trading-day half-life. The Engle-Granger t-statistic is -4.3593, below the 1% critical value of -3.896, so the test rejects the unit-root null at 1% and provides evidence of mean reversion. This is a 120-day asymptotic test on synthetic data, not proof of a tradable relationship.

Annual carry is about -0.05% of gross at dollar-neutral sizing, -0.2482% at beta-neutral sizing and -0.2039% at market-beta-neutral sizing: the 2.1% long dividend offsets most, but not all, of Copperline's 1.4% dividend plus 0.8% borrow fee. Before trading, check that the closes are on the same currency and dividend basis, test the hedge ratio on a later out-of-sample period, and set a spread stop and a thesis stop. A short squeeze, borrow recall or higher borrow fee would invalidate the carry estimate.

## Check the arithmetic

- **Dollar-neutral sizing:** long notional = 0.5 × $100,000 = $50,000; short notional = $50,000. Long shares = $50,000 / $150.04 = 333.2445; short shares = $50,000 / $40.83 = 1224.5898. Residual net market beta = $50,000 × 0.9939 - $50,000 × 0.8611 ≈ +$6,640 (script uses unrounded betas and prints $6,639.5238).
- **Beta-neutral sizing:** beta of long returns on short returns = 1.2031, so short notional = long notional × 1.2031 and long + short = $100,000, giving long = $100,000 / 2.2031 ≈ $45,390 (script uses the unrounded beta and prints $45,389.9073), short ≈ $54,610.0927. Residual market beta = $45,389.91 × 0.9939 - $54,610.09 × 0.8611 ≈ -$1,913.
- **Market-beta-neutral sizing:** long = $100,000 × 0.8611 / (0.9939 + 0.8611) ≈ $46,421 (script prints $46,420.8818), short ≈ $53,579.12. Residual market beta = long × 0.9939 - short × 0.8611 ≈ 0.
- **Carry, dollar-neutral:** long dividends = $50,000 × 2.1% = $1,050; short dividends owed = $50,000 × 1.4% = $700; borrow = $50,000 × 0.8% = $400; net = $1,050 - $700 - $400 = -$50; -$50 / $100,000 × 100 = -0.0500% of gross.
- **Spread z-score and half-life:** with 60 lookback observations, mean residual = -0.0022 and sample standard deviation = 0.0121; latest residual 0.0037 gives z = (0.0037 - (-0.0022)) / 0.0121 ≈ 0.49 (script prints 0.4809 from unrounded values). Half-life = -ln(2) / ln(0.7394) ≈ 2.30 trading days (script prints 2.2962).
- **Engle-Granger:** the auxiliary regression of the change in the residual on its lagged level has t = -4.3593, compared with MacKinnon asymptotic critical values -3.896 (1%), -3.336 (5%) and -3.046 (10%); reject at all three levels.
