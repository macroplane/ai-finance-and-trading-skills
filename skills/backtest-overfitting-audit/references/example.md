# Auditing a 24-month mid-cap earnings drift backtest

**User prompt**

> Alder Ridge Research pitched a monthly Mid-Cap Earnings Drift strategy with a 1.39 annualized Sharpe over 24 months. They say they tried 40 lookback and threshold variants (cross-sectional annualized Sharpe variance 0.36 across the grid), benchmarked against a 0.50 annualized Sharpe hurdle, used current mid-cap index constituents, assumed 5 bps flat trading costs, and scored earnings calls with a frontier LLM across 2022–2023. Does the evidence justify funding a live sleeve?

## JSON input

```json
{"returns":[0.020,0.024,0.018,0.016,0.022,0.014,-0.058,-0.044,0.010,0.022,0.026,0.019,0.015,0.021,0.017,0.013,0.018,-0.012,-0.036,0.009,0.023,0.025,0.020,0.018],"periods_per_year":12,"num_trials":40,"trial_annualized_sharpe_variance":0.36,"benchmark_annualized_sharpe":0.5}
```

## Command

Run [sharpe_audit.py](../scripts/sharpe_audit.py) from the `backtest-overfitting-audit` skill directory:

```sh
python3 scripts/sharpe_audit.py <<'JSON'
{"returns":[0.020,0.024,0.018,0.016,0.022,0.014,-0.058,-0.044,0.010,0.022,0.026,0.019,0.015,0.021,0.017,0.013,0.018,-0.012,-0.036,0.009,0.023,0.025,0.020,0.018],"periods_per_year":12,"num_trials":40,"trial_annualized_sharpe_variance":0.36,"benchmark_annualized_sharpe":0.5}
JSON
```

## Script output

```json
{
  "input_mode": "returns",
  "observations": 24,
  "periods_per_year": 12,
  "num_trials": 40,
  "confidence_level": 0.95,
  "kurtosis_convention": "raw_pearson (normal = 3.0)",
  "sharpe_per_period": 0.401526,
  "annualized_sharpe_iid": 1.390928,
  "skewness": -1.96959,
  "kurtosis_raw": 5.523334,
  "sharpe_variance_factor": 1.973159,
  "sharpe_std_error_per_period": 0.292898,
  "benchmark_sharpe_per_period": 0.144338,
  "benchmark_annualized_sharpe": 0.5,
  "psr": 0.81005,
  "psr_vs_zero": 0.914793,
  "min_trl_periods": 81.71,
  "min_trl_years": 6.81,
  "trial_sharpe_variance_per_period": 0.03,
  "trial_annualized_sharpe_variance": 0.36,
  "trial_sharpe_variance_source": "user_supplied",
  "expected_max_sharpe_per_period": 0.379229,
  "expected_max_sharpe_annualized": 1.313688,
  "dsr": 0.530341,
  "lag1_autocorrelation": 0.470467,
  "lo_ar1_scaling_factor": 2.192071,
  "lo_ar1_annualized_sharpe": 0.880174,
  "autocorrelation_warning": "Naive sqrt(q) annualization and PSR/DSR assume i.i.d. returns (Lo 2002). Observed lag-1 autocorrelation is +0.4705 (95% white-noise bound +/-0.4082). Statistically notable serial correlation inflates naive annualized Sharpe (1.3909 i.i.d. vs 0.8802 Lo AR(1)); higher-order lags and volatility clustering can shift both annualization and PSR/DSR further.",
  "drawdown": {
    "max_drawdown": -0.099448,
    "max_drawdown_peak_to_trough_periods": 2,
    "max_drawdown_duration_periods": 8,
    "max_drawdown_recovered": true,
    "longest_underwater_periods": 7
  }
}
```

## Sample answer

**Verdict: The current evidence does not support funding a live sleeve or rejecting selection bias.** After accounting for 40 tried variants, negative skew, fat tails, and positive serial correlation, the backtest is statistically indistinguishable from multiple-testing noise and also fails three structural leak checks.

### Statistical audit (computed from reported monthly returns)

| Metric | Per-period (monthly) | Annualized | Audit reading |
| --- | ---: | ---: | --- |
| Observed Sharpe (i.i.d. `sqrt(12)`) | 0.4015 | 1.3909 | Headline figure assumes i.i.d. returns |
| Lo (2002) AR(1) Sharpe (`rho_1 = +0.4705`) | 0.4015 | 0.8802 | `rho_1` exceeds +/-0.4082 white-noise bound; naive scaling overstates Sharpe by 58% |
| Higher moments & variance factor | skew `-1.9696`, raw kurt `5.5233` | `V_factor = 1.9732` | Nearly doubles Sharpe estimator variance (`SE = 0.2929` per month) |
| PSR vs `0.50` benchmark (and vs `0.00`) | — | `0.8101` (`0.9148` vs 0) | Fails 95% confidence even before trial-count deflation |
| MinTRL at 95% confidence vs `0.50` | `81.71` months | `6.81` years | Needs 3.4x more history than the 24-month sample |
| Expected max Sharpe under null (`N = 40`, `V_ann = 0.36`) | 0.3792 | 1.3137 | Noise hurdle alone nearly matches the observed 1.3909 Sharpe |
| Deflated Sharpe Ratio (DSR) | — | **0.5303** | Coin-flip probability (53.0%) of beating the multiple-testing hurdle |
| Max drawdown (monthly close-to-close) | `-9.94%` | 2m down / 8m to recover | Monthly bars hide deeper intra-month drawdowns; 7 consecutive months underwater |

### Qualitative audit (reported facts vs unverified items)

| Check | Status | Evidence from submission |
| --- | --- | --- |
| Look-ahead bias (index & fundamentals) | **Fail** | Uses current mid-cap index constituents rather than point-in-time membership; filing timestamps unverified |
| Survivorship & delisting returns | **Fail** | Current-constituent universe omits delisted, bankrupt, and acquired mid-caps |
| Transaction costs, borrow & capacity | **Unverified** | Flat 5 bps assumption is aggressive for mid-cap turnover; short borrow, spread, and ADV capacity not shown |
| Trial count & OOS discipline | **Unverified** | 40 grid variants disclosed; prior informal ideas and whether 2022–2023 was peeked at are undisclosed |
| Regime dependence & anomaly snooping | **Unverified** | Post-earnings announcement drift is a well-known published anomaly; 24-month span covers a single rate regime |
| LLM memorization leak | **Fail** | Frontier LLM scoring 2022–2023 earnings calls operates inside pretraining memory of subsequent prices and surprises |

**Labels:** Reported facts are the 24 monthly return observations, 40 trials, `V_ann = 0.36`, current-constituent universe, 5 bps cost assumption, and 2022–2023 LLM scoring window. Computed outputs are the script metrics above. Assumptions behind the statistical tests include i.i.d. returns for PSR/DSR (already violated by `rho_1 = +0.4705`) and independent trials across the 40 variants.

**Single test that could overturn this verdict:** Freeze the prompt, parameters, and universe rules today, rebuild the historical benchmark with point-in-time constituents and realistic mid-cap spread/impact/borrow costs, and run a strictly out-of-sample, post-training-cutoff live paper trade (zero parameter changes) long enough to test net excess returns without memorization or survivorship leaks.

## Check the arithmetic

1. **Mean, sample standard deviation, and per-period Sharpe:**
   Sum of the 24 returns $= 0.2200$, so $\bar{r} = 0.2200 / 24 = 0.009167$.
   Sum of squared deviations $SS = \sum (r_t - \bar{r})^2 = 0.01198733$.
   Sample variance $= 0.01198733 / 23 = 0.00052119$, sample std $s = \sqrt{0.00052119} = 0.022830$.
   Per-period Sharpe $\widehat{SR}_{\text{per}} = 0.009167 / 0.022830 = 0.401526$.
   Naive i.i.d. annualized Sharpe $= 0.401526 \times \sqrt{12} = 0.401526 \times 3.464102 = 1.390928$.

2. **Skewness, raw kurtosis, and Sharpe variance factor:**
   Plug-in central moments: $m_2 = SS / 24 = 0.00049947$, $m_3 = -0.0000219858$, $m_4 = 0.0000013779$.
   $\gamma_3 = m_3 / m_2^{3/2} = -1.969590$, and raw kurtosis $\gamma_4 = m_4 / m_2^2 = 5.523334$ (normal $= 3.0$).
   $V_{\text{factor}} = 1 - (-1.969590)(0.401526) + \frac{5.523334 - 1}{4}(0.401526)^2 = 1 + 0.790842 + 0.182317 = 1.973159$.
   Per-period standard error $\hat{\sigma}(\widehat{SR}) = \sqrt{1.973159 / 23} = 0.292898$.

3. **PSR and MinTRL against `0.50` annualized benchmark:**
   Per-period benchmark $\widehat{SR}^* = 0.50 / \sqrt{12} = 0.144338$.
   $z_{\text{PSR}} = (0.401526 - 0.144338) / 0.292898 = 0.878082 \implies \text{PSR} = \Phi(0.878082) = 0.810050$.
   Against zero: $z_0 = 0.401526 / 0.292898 = 1.370872 \implies \text{PSR}(0) = \Phi(1.370872) = 0.914793$.
   For 95% confidence ($Z_{0.95} = 1.644854$):
   $\text{MinTRL} = 1 + 1.973159 \times \left(\frac{1.644854}{0.401526 - 0.144338}\right)^2 = 1 + 1.973159 \times 40.9039 = 81.71$ months ($81.71 / 12 = 6.81$ years).

4. **Expected max Sharpe and DSR across `N = 40` trials:**
   Per-period trial variance $V_{\text{per}} = 0.36 / 12 = 0.03$, so $\sqrt{V_{\text{per}}} = 0.173205$.
   With $\gamma = 0.577216$:
   $z_1 = \Phi^{-1}(1 - 1/40) = \Phi^{-1}(0.975) = 1.959964$,
   $z_2 = \Phi^{-1}(1 - 1/(40 e)) = \Phi^{-1}(0.990803) = 2.357590$.
   $z_{\max} = (1 - 0.577216)(1.959964) + 0.577216(2.357590) = 0.828642 + 1.360838 = 2.189480$.
   $\widehat{SR}_{0,\text{per}} = 0.173205 \times 2.189480 = 0.379229$ ($\widehat{SR}_{0,\text{ann}} = 0.379229 \times \sqrt{12} = 1.313688$).
   $z_{\text{DSR}} = (0.401526 - 0.379229) / 0.292898 = 0.076126 \implies \text{DSR} = \Phi(0.076126) = 0.530341$.

5. **Lo (2002) AR(1) autocorrelation adjustment:**
   Lag-1 cross-product $\sum_{t=2}^{24}(r_t - \bar{r})(r_{t-1} - \bar{r}) = 0.00563964$, so $\hat{\rho}_1 = 0.00563964 / 0.01198733 = 0.470467$.
   $\sum_{k=1}^{11}(12 - k)\hat{\rho}_1^k = 8.983847 \implies \eta_{\text{AR(1)}}(12) = 12 / \sqrt{12 + 2(8.983847)} = 12 / \sqrt{29.967694} = 2.192071$.
   Lo AR(1) annualized Sharpe $= 0.401526 \times 2.192071 = 0.880174$.

6. **Maximum drawdown and duration:**
   Equity starts at $W_0 = 1.000000$, peaks at month 6 at $W_6 = 1.119516$, drops in month 7 (`-5.8%`) to $1.054584$ and month 8 (`-4.4%`) to trough $W_8 = 1.008183$.
   Max drawdown $= (1.008183 - 1.119516) / 1.119516 = -0.099448$ (`-9.94%`), peak-to-trough $= 8 - 6 = 2$ months.
   Equity remains below $1.119516$ through month 13 ($W_{13} = 1.104331$, 7 consecutive underwater months) and recovers in month 14 ($W_{14} = 1.127522$), giving peak-to-recovery duration $14 - 6 = 8$ months.
