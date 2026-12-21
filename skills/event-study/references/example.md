# Event study for Northwind Components

**Try this prompt**

> Northwind Components announced a Q2 contract award after the close on 11 March 2025 and cut guidance after the close on 16 September 2025. I pasted aligned daily simple returns in decimals for the stock and the broad market index, with each event's first trading day at index 36 (12 March and 17 September). Using the 35 trading days from offset -36 to -2 as the estimation window and -1 to +1 as the event window, did the stock react beyond its normal market co-movement? Can I treat the two reactions as independent evidence?

All company names and figures are fictional and synthetic.

## Input JSON

```json
{
  "events": [
    {
      "label": "Northwind Components Q2 contract award",
      "date": "2025-03-12",
      "event_index": 36,
      "estimation_window": [-36, -2],
      "event_window": [-1, 1],
      "model": "market_model",
      "stock_returns": [0.018, -0.0059, -0.0022, -0.016, 0.0206, 0.0031, -0.0021, -0.0045, -0.0122, 0.0028, 0.0111, -0.0082, 0.0087, 0.007, 0.0034, -0.0019, -0.0351, -0.0071, -0.0158, 0.0115, 0.0053, 0.0355, -0.0044, 0.0112, -0.0104, 0.0216, -0.0051, 0.013, 0.015, -0.0122, -0.0003, -0.0137, 0.0069, -0.0087, 0.0193, -0.021, 0.0829, 0.0092],
      "market_returns": [0.0043, 0.0113, -0.008, -0.0103, 0.0039, -0.0057, -0.0158, -0.0041, -0.0057, 0.0134, 0.0022, -0.0121, 0.0019, 0.0126, -0.0007, -0.0082, -0.0075, -0.0057, -0.0025, -0.005, 0.0048, 0.0159, -0.0047, 0.003, -0.008, 0.0127, -0.0044, 0.0024, 0.0084, -0.0143, 0.0074, -0.009, 0.004, -0.0026, 0.0148, 0.0006, 0.0032, 0.0005]
    },
    {
      "label": "Northwind Components guidance cut",
      "date": "2025-09-17",
      "event_index": 36,
      "estimation_window": [-36, -2],
      "event_window": [-1, 1],
      "model": "market_model",
      "stock_returns": [0.0161, 0.011, -0.0249, 0.001, -0.0029, -0.009, 0.0031, 0.0133, -0.01, 0.0015, -0.0391, -0.0365, 0.0228, -0.0031, 0.0118, -0.0085, -0.0053, -0.0024, -0.0081, 0.0069, -0.0351, 0.0122, 0.0228, -0.0012, -0.0064, 0.0126, -0.0067, -0.0054, -0.0061, -0.0233, 0.0045, -0.0333, -0.021, 0.027, 0.0009, -0.0054, -0.0494, -0.0136],
      "market_returns": [0.0068, 0.0025, -0.0174, -0.0103, 0.0027, 0.0093, 0.0192, 0.0006, 0.0092, 0.001, -0.0233, -0.0104, 0.0048, -0.0013, -0.0056, 0.0029, -0.0096, -0.0083, 0.0114, -0.0074, -0.003, -0.001, 0.0051, 0.0018, -0.0125, 0.0016, 0.0085, -0.0062, -0.0069, -0.0226, 0.0058, -0.0138, -0.0118, -0.001, -0.0013, 0.0028, -0.0116, 0.0018]
    }
  ]
}
```

## Command

Run [the event-study script](../scripts/event_study.py) from the skill folder:

```sh
python3 scripts/event_study.py <<'JSON'
{
  "events": [
    {
      "label": "Northwind Components Q2 contract award",
      "date": "2025-03-12",
      "event_index": 36,
      "estimation_window": [-36, -2],
      "event_window": [-1, 1],
      "model": "market_model",
      "stock_returns": [0.018, -0.0059, -0.0022, -0.016, 0.0206, 0.0031, -0.0021, -0.0045, -0.0122, 0.0028, 0.0111, -0.0082, 0.0087, 0.007, 0.0034, -0.0019, -0.0351, -0.0071, -0.0158, 0.0115, 0.0053, 0.0355, -0.0044, 0.0112, -0.0104, 0.0216, -0.0051, 0.013, 0.015, -0.0122, -0.0003, -0.0137, 0.0069, -0.0087, 0.0193, -0.021, 0.0829, 0.0092],
      "market_returns": [0.0043, 0.0113, -0.008, -0.0103, 0.0039, -0.0057, -0.0158, -0.0041, -0.0057, 0.0134, 0.0022, -0.0121, 0.0019, 0.0126, -0.0007, -0.0082, -0.0075, -0.0057, -0.0025, -0.005, 0.0048, 0.0159, -0.0047, 0.003, -0.008, 0.0127, -0.0044, 0.0024, 0.0084, -0.0143, 0.0074, -0.009, 0.004, -0.0026, 0.0148, 0.0006, 0.0032, 0.0005]
    },
    {
      "label": "Northwind Components guidance cut",
      "date": "2025-09-17",
      "event_index": 36,
      "estimation_window": [-36, -2],
      "event_window": [-1, 1],
      "model": "market_model",
      "stock_returns": [0.0161, 0.011, -0.0249, 0.001, -0.0029, -0.009, 0.0031, 0.0133, -0.01, 0.0015, -0.0391, -0.0365, 0.0228, -0.0031, 0.0118, -0.0085, -0.0053, -0.0024, -0.0081, 0.0069, -0.0351, 0.0122, 0.0228, -0.0012, -0.0064, 0.0126, -0.0067, -0.0054, -0.0061, -0.0233, 0.0045, -0.0333, -0.021, 0.027, 0.0009, -0.0054, -0.0494, -0.0136],
      "market_returns": [0.0068, 0.0025, -0.0174, -0.0103, 0.0027, 0.0093, 0.0192, 0.0006, 0.0092, 0.001, -0.0233, -0.0104, 0.0048, -0.0013, -0.0056, 0.0029, -0.0096, -0.0083, 0.0114, -0.0074, -0.003, -0.001, 0.0051, 0.0018, -0.0125, 0.0016, 0.0085, -0.0062, -0.0069, -0.0226, 0.0058, -0.0138, -0.0118, -0.001, -0.0013, 0.0028, -0.0116, 0.0018]
    }
  ]
}
JSON
```

## Script output

```json
{
  "events": [
    {
      "label": "Northwind Components Q2 contract award",
      "date": "2025-03-12",
      "model": "market_model",
      "event_index": 36,
      "estimation_window": [
        -36,
        -2
      ],
      "event_window": [
        -1,
        1
      ],
      "estimation_observations": 35,
      "alpha": 0.001728,
      "beta": 1.086251,
      "residual_std": 0.010172,
      "abnormal_returns": [
        {
          "offset": -1,
          "raw_return": -0.021,
          "market_return": 0.0006,
          "abnormal_return": -0.02338
        },
        {
          "offset": 0,
          "raw_return": 0.0829,
          "market_return": 0.0032,
          "abnormal_return": 0.077696
        },
        {
          "offset": 1,
          "raw_return": 0.0092,
          "market_return": 0.0005,
          "abnormal_return": 0.006929
        }
      ],
      "car": 0.061246,
      "raw_car": 0.0711,
      "car_std_error_simple": 0.017618,
      "car_std_error_corrected": 0.018389,
      "t_stat": 3.476228,
      "significant_5pct": true,
      "t_stat_corrected": 3.330627,
      "significant_5pct_corrected": true
    },
    {
      "label": "Northwind Components guidance cut",
      "date": "2025-09-17",
      "model": "market_model",
      "event_index": 36,
      "estimation_window": [
        -36,
        -2
      ],
      "event_window": [
        -1,
        1
      ],
      "estimation_observations": 35,
      "alpha": -0.001264,
      "beta": 0.950988,
      "residual_std": 0.014509,
      "abnormal_returns": [
        {
          "offset": -1,
          "raw_return": -0.0054,
          "market_return": 0.0028,
          "abnormal_return": -0.006799
        },
        {
          "offset": 0,
          "raw_return": -0.0494,
          "market_return": -0.0116,
          "abnormal_return": -0.037104
        },
        {
          "offset": 1,
          "raw_return": -0.0136,
          "market_return": 0.0018,
          "abnormal_return": -0.014048
        }
      ],
      "car": -0.057951,
      "raw_car": -0.0684,
      "car_std_error_simple": 0.02513,
      "car_std_error_corrected": 0.026185,
      "t_stat": -2.306038,
      "significant_5pct": true,
      "t_stat_corrected": -2.213138,
      "significant_5pct_corrected": true
    }
  ],
  "cross_sectional": {
    "n_events": 2,
    "mean_car": 0.001647,
    "std_dev_car": 0.084284,
    "std_error": 0.059598,
    "t_stat": 0.027643,
    "significant_5pct": false,
    "share_positive": 0.5,
    "assumption": "independent event windows; fails when windows overlap in calendar time"
  },
  "warnings": [
    "Northwind Components Q2 contract award: estimation window has 35 observations (fewer than 100)",
    "Northwind Components guidance cut: estimation window has 35 observations (fewer than 100)",
    "only 2 events: a cross-sectional test with fewer than 10 events is unreliable",
    "cross-sectional t-statistic assumes event windows are independent; overlapping calendar windows or common shocks violate this assumption"
  ]
}
```

## Model answer

Both events show large abnormal returns relative to the market model over the three-day window, but this is a two-event illustration with a 35-day estimation window and cannot support a cross-sectional conclusion.

- **Contract award (event day 2025-03-12):** alpha 0.001728, beta 1.086251, residual standard deviation 0.010172 over 35 observations. Daily abnormal returns are -0.023380, +0.077696 and +0.006929, giving CAR +0.061246 (6.12%) versus raw cumulative return +0.0711 (7.11%). Simple standard error 0.017618 gives t = 3.476228; the MacKinlay-corrected standard error 0.018389 gives t = 3.330627. Both exceed 1.96 at 5%, so the stock's move was unusual relative to its normal market co-movement. It does not by itself prove the contract award caused the move; check for confounding news and verify the after-close timestamp.
- **Guidance cut (event day 2025-09-17):** alpha -0.001264, beta 0.950988, residual standard deviation 0.014509 over 35 observations. Daily abnormal returns are -0.006799, -0.037104 and -0.014048, giving CAR -0.057951 (-5.80%) versus raw cumulative return -0.0684 (-6.84%). Simple standard error 0.025130 gives t = -2.306038; corrected standard error 0.026185 gives t = -2.213138. Both exceed 1.96 in absolute value. An insignificant result would not have meant the guidance was unimportant, since expectations and leaks before the window can absorb the news.
- **Cross-section:** with two events the mean CAR is +0.001647, cross-sectional standard deviation 0.084284, standard error 0.059598, t = 0.027643 and share positive 0.5. Two events are far fewer than the 10-event comfort threshold for a cross-sectional test, and the opposite signs cancel; do not read the near-zero mean as evidence of no effect.
- **Warnings:** both estimation windows have 35 observations (fewer than 100), the cross-sectional test has fewer than 10 events, and its independence assumption is always noted (these dates do not overlap). Use a longer, clean estimation window and more events before generalizing.

## Check the arithmetic

All inputs are simple daily returns in decimals; no percentages were mixed in.

**Contract award, market model.** With 35 estimation observations, the OLS formulas give mean market return -0.000322857, mean stock return 0.001377143, `Sxx = sum((R_m - mean_m)^2) = 0.002550122`, and `Sxy = 0.002770072`. Therefore `beta = Sxy / Sxx = 1.086251` and `alpha = mean_i - beta * mean_m = 0.001728`. The residual sum of squares is 0.003414489; dividing by `L1 - 2 = 33` gives residual variance 0.000103469 and `s = sqrt(0.000103469) = 0.010172`. Day-by-day:
- offset -1: `AR = -0.021 - 0.001728 - 1.086251 * 0.0006 = -0.023380`
- offset 0: `AR = 0.0829 - 0.001728 - 1.086251 * 0.0032 = 0.077696`
- offset +1: `AR = 0.0092 - 0.001728 - 1.086251 * 0.0005 = 0.006929`
- `CAR = -0.023380 + 0.077696 + 0.006929 = 0.061245` (unrounded 0.06124558, printed 0.061246)
- `raw_car = -0.021 + 0.0829 + 0.0092 = 0.0711`
- simple SE: `0.010172 * sqrt(3) = 0.017618`; `t = 0.06124558 / 0.01761840 = 3.476228`
- corrected variance: `s^2 * (3 + 3^2/35 + (0.005268571)^2 / 0.002550122) = 0.000103469 * 3.268028 = 0.00033813`; `se_corrected = 0.018389`; `t_corrected = 0.06124558 / 0.01838860 = 3.330627`.

**Guidance cut, market model.** OLS over the 35 estimation days gives `alpha = -0.001264`, `beta = 0.950988`, residual sum of squares 0.006946655, residual variance `0.006946655 / 33 = 0.000210505`, and `s = 0.014509`. Abnormal returns:
- offset -1: `AR = -0.0054 - (-0.001264) - 0.950988 * 0.0028 = -0.006799`
- offset 0: `AR = -0.0494 - (-0.001264) - 0.950988 * (-0.0116) = -0.037104`
- offset +1: `AR = -0.0136 - (-0.001264) - 0.950988 * 0.0018 = -0.014048`
- `CAR = -0.006799 - 0.037104 - 0.014048 = -0.057951` (unrounded -0.05795062)
- `raw_car = -0.0054 - 0.0494 - 0.0136 = -0.0684`
- simple SE: `0.014509 * sqrt(3) = 0.025130`; `t = -0.05795062 / 0.02512994 = -2.306038`
- corrected variance: `0.000210505 * (3 + 9/35 + (-0.0001)^2 / 0.00311906) = 0.000210505 * 3.257143 = 0.00068565`; `se_corrected = 0.026185`; `t_corrected = -0.05795062 / 0.02618482 = -2.213138`.

**Cross-section.** The two CARs are +0.06124558 and -0.05795062. Mean `= (0.06124558 - 0.05795062) / 2 = 0.00164748`. Deviations from the mean are +0.0595981 and -0.0595981; sample variance `= (0.0595981^2 + (-0.0595981)^2) / (2 - 1) = 0.00710382`, sample standard deviation `= 0.084284`. Standard error `= 0.084284 / sqrt(2) = 0.059598`; `t = 0.00164748 / 0.059598 = 0.027643`. One of two CARs is positive, so share positive `= 0.5`.
