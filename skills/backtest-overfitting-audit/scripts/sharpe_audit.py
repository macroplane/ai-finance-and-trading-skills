"""Audit a strategy backtest for overfitting, non-normality, and serial correlation.

All statistical tests operate in PER-PERIOD units first; annualized figures are
derived via explicit scaling factors and never substituted into higher-moment
variance terms. Kurtosis throughout is RAW Pearson kurtosis (normal = 3.0),
NOT excess kurtosis (normal = 0.0).

Formulas and published sources
------------------------------
1. Per-period and annualized Sharpe ratio (Lo 2002, "The Statistics of Sharpe
   Ratios", Financial Analysts Journal 58(4), 36-52):
       SR_per = mean(r_t - r_f) / s_r
   where s_r uses the sample denominator (T - 1).
   Under i.i.d. returns with q periods per year:
       SR_ann_iid = SR_per * sqrt(q)
   Under stationary AR(1) returns with lag-1 autocorrelation rho_1 (Lo 2002,
   Eqs. 21-24, where rho_k = rho_1^k):
       eta_AR1(q) = q / sqrt(q + 2 * sum_{k=1}^{q-1} (q - k) * rho_1^k)
       SR_ann_lo_ar1 = SR_per * eta_AR1(q)
   Positive autocorrelation makes eta(q) < sqrt(q), so naive sqrt(q) scaling
   overstates the annualized Sharpe ratio (by up to ~65% for smoothed returns).

2. Non-normal standard error of the per-period Sharpe ratio (Mertens 2002;
   Opdyke 2007; Bailey & Lopez de Prado 2012, "The Sharpe Ratio Efficient
   Frontier", Journal of Risk 15(2), 3-44, Eq. 5):
       V_factor = 1 - gamma_3 * SR_per + ((gamma_4 - 1) / 4) * SR_per^2
       sigma(SR_per) = sqrt(V_factor / (T - 1))
   where gamma_3 is sample skewness (m_3 / m_2^(3/2)) and gamma_4 is sample
   RAW kurtosis (m_4 / m_2^2, with normal = 3.0). Plug-in central moments
   m_k = (1/T) * sum((r_t - mean)^k) satisfy Pearson's inequality
   gamma_4 >= gamma_3^2 + 1 for every non-constant finite sample, guaranteeing
   V_factor >= 0.

3. Probabilistic Sharpe Ratio (PSR) and Minimum Track Record Length (MinTRL)
   (Bailey & Lopez de Prado 2012, Eqs. 6 and 9):
       PSR(SR*) = Phi((SR_per - SR*_per) * sqrt(T - 1) / sqrt(V_factor))
       MinTRL(alpha) = 1 + V_factor * (Phi^-1(alpha) / (SR_per - SR*_per))^2
   evaluated in per-period units. MinTRL is undefined (null) when
   SR_per <= SR*_per because no finite sample at that observed Sharpe can
   achieve confidence alpha > 0.5 of exceeding SR*.

4. Expected Maximum Sharpe Ratio under the null and Deflated Sharpe Ratio (DSR)
   (Bailey & Lopez de Prado 2014, "The Deflated Sharpe Ratio: Correcting for
   Selection Bias, Backtest Overfitting, and Non-Normality", Journal of
   Portfolio Management 40(5), 94-107, Eqs. 8 and 10):
   For N = 1 trial, SR0_per = 0 and DSR = PSR(0).
   For N >= 2 independent zero-edge trials with per-period cross-sectional
   Sharpe variance V_per (where V_ann = q * V_per):
       SR0_per = sqrt(V_per) * [
           (1 - gamma_EM) * Phi^-1(1 - 1 / N)
           + gamma_EM * Phi^-1(1 - 1 / (N * e))
       ]
       DSR = PSR(SR0_per)
   where gamma_EM = 0.5772156649015329 is the Euler-Mascheroni constant and
   e = exp(1). When cross-sectional trial variance is not supplied, the script
   uses the i.i.d. zero-edge null lower bound V_per = 1 / (T - 1) and flags it
   as a lower bound (actual grid searches often have larger dispersion).

5. Standard normal CDF and inverse CDF (standard library only):
   - normal_cdf(x) uses math.erf for x >= 0 and math.erfc for x < 0 to prevent
     left-tail cancellation; accurate to IEEE 754 double precision (~1e-15
     relative error).
   - normal_inv_cdf(p) uses statistics.NormalDist(0.0, 1.0).inv_cdf(p), which
     implements Wichura's (1988) Algorithm AS 241 in CPython 3.8+; accurate to
     full IEEE 754 double precision (~1e-15 relative error for 0 < p < 1).
"""

import json
import math
from pathlib import Path
from statistics import NormalDist
import sys
from typing import Any, Dict, List, Optional, Tuple

EULER_MASCHERONI = 0.5772156649015329
_STD_NORMAL = NormalDist(0.0, 1.0)
_SQRT_2 = math.sqrt(2.0)

_RETURNS_ONLY_FIELDS = {"returns", "risk_free_rate_per_period"}
_SUMMARY_ONLY_FIELDS = {"sharpe_per_period", "observations", "skewness", "kurtosis"}
_COMMON_REQUIRED_FIELDS = {"periods_per_year", "num_trials"}
_COMMON_OPTIONAL_FIELDS = {
    "benchmark_sharpe_per_period",
    "benchmark_annualized_sharpe",
    "trial_sharpe_variance_per_period",
    "trial_annualized_sharpe_variance",
    "confidence_level",
}
_ALLOWED_FIELDS = (
    _RETURNS_ONLY_FIELDS
    | _SUMMARY_ONLY_FIELDS
    | _COMMON_REQUIRED_FIELDS
    | _COMMON_OPTIONAL_FIELDS
)


def normal_cdf(x: float) -> float:
    """Standard normal CDF Phi(x) via math.erf / math.erfc (~1e-15 precision)."""
    if not math.isfinite(x):
        raise ValueError("normal_cdf input must be finite")
    if x >= 0.0:
        return 0.5 * (1.0 + math.erf(x / _SQRT_2))
    return 0.5 * math.erfc(-x / _SQRT_2)


def normal_inv_cdf(p: float) -> float:
    """Standard normal quantile Phi^-1(p) via Wichura AS 241 (~1e-15 precision)."""
    if not math.isfinite(p) or p <= 0.0 or p >= 1.0:
        raise ValueError("normal_inv_cdf probability must be strictly between 0 and 1")
    return _STD_NORMAL.inv_cdf(p)


def _require_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{name} must be a finite number")
    return num


def _require_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def sharpe_variance_factor(
    sr_per_period: float,
    skewness: float,
    kurtosis: float,
) -> float:
    """Return 1 - gamma_3 * SR + ((gamma_4 - 1) / 4) * SR^2 (raw kurtosis)."""
    if kurtosis < 1.0:
        raise ValueError(
            "kurtosis must be >= 1.0 (use raw Pearson kurtosis where normal = 3.0, not excess kurtosis)"
        )
    factor = 1.0 - skewness * sr_per_period + ((kurtosis - 1.0) / 4.0) * (sr_per_period ** 2)
    if factor <= 0.0:
        raise ValueError(
            "Non-positive Sharpe variance factor; check that raw kurtosis and skewness are mutually consistent"
        )
    return factor


def probabilistic_sharpe_ratio(
    sr_per_period: float,
    benchmark_sr_per_period: float,
    observations: int,
    skewness: float,
    kurtosis: float,
) -> float:
    """Compute PSR(SR*) in per-period units (Bailey & Lopez de Prado 2012, Eq. 6)."""
    if observations < 2:
        raise ValueError("observations must be >= 2")
    vf = sharpe_variance_factor(sr_per_period, skewness, kurtosis)
    z = (sr_per_period - benchmark_sr_per_period) * math.sqrt(observations - 1) / math.sqrt(vf)
    return normal_cdf(z)


def minimum_track_record_length(
    sr_per_period: float,
    benchmark_sr_per_period: float,
    skewness: float,
    kurtosis: float,
    confidence_level: float = 0.95,
) -> Optional[float]:
    """Compute MinTRL in periods (Bailey & Lopez de Prado 2012, Eq. 9).

    Returns None when sr_per_period <= benchmark_sr_per_period.
    """
    if not math.isfinite(confidence_level) or confidence_level <= 0.5 or confidence_level >= 1.0:
        raise ValueError("confidence_level must be strictly between 0.5 and 1.0")
    vf = sharpe_variance_factor(sr_per_period, skewness, kurtosis)
    diff = sr_per_period - benchmark_sr_per_period
    if diff <= 0.0:
        return None
    z_alpha = normal_inv_cdf(confidence_level)
    try:
        trl = 1.0 + vf * ((z_alpha / diff) ** 2)
    except OverflowError as exc:
        raise ValueError("MinTRL overflowed because observed Sharpe is indistinguishable from benchmark") from exc
    if not math.isfinite(trl):
        raise ValueError("MinTRL overflowed because observed Sharpe is indistinguishable from benchmark")
    return trl


def expected_max_sharpe(
    num_trials: int,
    trial_sharpe_variance_per_period: float,
) -> float:
    """Compute expected maximum per-period Sharpe under the null (Bailey & Lopez de Prado 2014, Eq. 8)."""
    if num_trials < 1:
        raise ValueError("num_trials must be >= 1")
    if num_trials == 1:
        return 0.0
    if not math.isfinite(trial_sharpe_variance_per_period) or trial_sharpe_variance_per_period <= 0.0:
        raise ValueError("trial_sharpe_variance_per_period must be > 0")
    z_max = (
        (1.0 - EULER_MASCHERONI) * normal_inv_cdf(1.0 - 1.0 / num_trials)
        + EULER_MASCHERONI * normal_inv_cdf(1.0 - 1.0 / (num_trials * math.e))
    )
    return math.sqrt(trial_sharpe_variance_per_period) * z_max


def deflated_sharpe_ratio(
    sr_per_period: float,
    observations: int,
    skewness: float,
    kurtosis: float,
    num_trials: int,
    trial_sharpe_variance_per_period: float,
) -> Tuple[float, float]:
    """Return (expected_max_sr_per_period, dsr) (Bailey & Lopez de Prado 2014, Eq. 10)."""
    sr0 = expected_max_sharpe(num_trials, trial_sharpe_variance_per_period)
    dsr = probabilistic_sharpe_ratio(sr_per_period, sr0, observations, skewness, kurtosis)
    return sr0, dsr


def lo_ar1_scaling_factor(lag1_autocorr: float, periods_per_year: int) -> float:
    """Compute Lo (2002) AR(1) annualization factor eta_AR1(q) for integer q >= 2."""
    if periods_per_year < 2:
        raise ValueError("periods_per_year must be >= 2 for Lo AR(1) scaling")
    if not math.isfinite(lag1_autocorr) or abs(lag1_autocorr) >= 1.0:
        raise ValueError("lag1_autocorrelation must lie strictly in (-1, 1)")
    q = periods_per_year
    denom = q + 2.0 * sum((q - k) * (lag1_autocorr ** k) for k in range(1, q))
    if denom <= 0.0:
        raise ValueError("Non-positive Lo (2002) multi-period variance denominator")
    return q / math.sqrt(denom)


def max_drawdown_metrics(returns: List[float]) -> Dict[str, Any]:
    """Compute maximum drawdown (non-positive decimal) and duration metrics."""
    if not returns:
        raise ValueError("returns must be non-empty")
    equity = [1.0]
    peak = 1.0
    peak_idx = 0
    max_dd = 0.0
    dd_peak_idx = 0
    dd_trough_idx = 0
    underwater = 0
    longest_underwater = 0

    for idx, r in enumerate(returns, start=1):
        if r < -1.0:
            raise ValueError("Each periodic simple return must be >= -1.0 (-100%)")
        w = equity[-1] * (1.0 + r)
        equity.append(w)
        if w >= peak:
            peak = w
            peak_idx = idx
            underwater = 0
        else:
            underwater += 1
            if underwater > longest_underwater:
                longest_underwater = underwater
            dd = (w - peak) / peak if peak > 0.0 else 0.0
            if dd < max_dd:
                max_dd = dd
                dd_peak_idx = peak_idx
                dd_trough_idx = idx

    if max_dd == 0.0:
        return {
            "max_drawdown": 0.0,
            "max_drawdown_peak_to_trough_periods": 0,
            "max_drawdown_duration_periods": 0,
            "max_drawdown_recovered": True,
            "longest_underwater_periods": 0,
        }

    dd_peak_val = equity[dd_peak_idx]
    recovery_idx = next(
        (i for i in range(dd_trough_idx + 1, len(equity)) if equity[i] >= dd_peak_val),
        None,
    )
    recovered = recovery_idx is not None
    duration = (recovery_idx - dd_peak_idx) if recovered else (len(returns) - dd_peak_idx)
    return {
        "max_drawdown": max_dd,
        "max_drawdown_peak_to_trough_periods": dd_trough_idx - dd_peak_idx,
        "max_drawdown_duration_periods": duration,
        "max_drawdown_recovered": recovered,
        "longest_underwater_periods": longest_underwater,
    }


def return_series_stats(
    returns: List[float],
    risk_free_rate_per_period: float = 0.0,
) -> Dict[str, Any]:
    """Compute per-period Sharpe, moments, lag-1 autocorrelation, and drawdowns."""
    n = len(returns)
    if n < 2:
        raise ValueError("returns must contain at least 2 observations")
    for r in returns:
        if r < -1.0:
            raise ValueError("Each periodic simple return must be >= -1.0 (-100%)")

    mean_ret = sum(returns) / n
    excess_mean = mean_ret - risk_free_rate_per_period
    diffs = [r - mean_ret for r in returns]
    ss = sum(d * d for d in diffs)
    if ss <= 0.0:
        raise ValueError("returns have zero variance; Sharpe ratio is undefined")

    sample_std = math.sqrt(ss / (n - 1))
    sr_per = excess_mean / sample_std
    m2 = ss / n
    try:
        m3 = sum(d ** 3 for d in diffs) / n
        m4 = sum(d ** 4 for d in diffs) / n
        skew = m3 / (m2 ** 1.5)
        # Raw kurtosis >= 1 by Jensen's inequality; clamp tiny IEEE 754 underflow on 2-point samples.
        kurt = max(1.0, m4 / (m2 ** 2))
    except OverflowError as exc:
        raise ValueError("Return magnitudes overflowed higher-moment calculation") from exc
    if not (math.isfinite(sr_per) and math.isfinite(skew) and math.isfinite(kurt)):
        raise ValueError("Return magnitudes produced non-finite sample moments")

    lag1_ac: Optional[float] = None
    if n >= 3:
        lag1_ac = sum(diffs[t] * diffs[t - 1] for t in range(1, n)) / ss

    return {
        "observations": n,
        "mean_return_per_period": mean_ret,
        "mean_excess_return_per_period": excess_mean,
        "sample_std_per_period": sample_std,
        "sharpe_per_period": sr_per,
        "skewness": skew,
        "kurtosis": kurt,
        "lag1_autocorrelation": lag1_ac,
        "drawdown": max_drawdown_metrics(returns),
    }


def _build_autocorr_warning(
    input_mode: str,
    observations: int,
    lag1_ac: Optional[float],
    sr_ann_iid: float,
    sr_ann_lo: Optional[float],
) -> str:
    if input_mode == "summary":
        return (
            "Naive sqrt(q) annualization and PSR/DSR assume i.i.d. returns (Lo 2002). "
            "Summary statistics hide serial correlation; positive autocorrelation (return smoothing, "
            "stale pricing, or trend persistence) can overstate annualized Sharpe by >60% and "
            "understate standard errors."
        )
    if lag1_ac is None:
        return (
            "Naive sqrt(q) annualization and PSR/DSR assume i.i.d. returns (Lo 2002). "
            "Fewer than 3 observations: lag-1 autocorrelation cannot be estimated."
        )
    bartlett_bound = 2.0 / math.sqrt(observations)
    base = (
        f"Naive sqrt(q) annualization and PSR/DSR assume i.i.d. returns (Lo 2002). "
        f"Observed lag-1 autocorrelation is {lag1_ac:+.4f} (95% white-noise bound +/-{bartlett_bound:.4f})."
    )
    if sr_ann_lo is not None and abs(lag1_ac) > bartlett_bound:
        direction = "inflates" if lag1_ac > 0 else "deflates"
        return (
            f"{base} Statistically notable serial correlation {direction} naive annualized Sharpe "
            f"({sr_ann_iid:.4f} i.i.d. vs {sr_ann_lo:.4f} Lo AR(1)); higher-order lags and "
            f"volatility clustering can shift both annualization and PSR/DSR further."
        )
    return (
        f"{base} Even when lag-1 is inside the white-noise bound, higher-order serial correlation "
        f"or regime clustering can distort sqrt(q) scaling and invalidate i.i.d. PSR/DSR standard errors."
    )


def _round_opt(value: Optional[float], digits: int) -> Optional[float]:
    if value is None:
        return None
    return round(value, digits)


def audit_backtest(payload: Any) -> Dict[str, Any]:
    """Validate input payload and compute full backtest overfitting audit metrics."""
    if not isinstance(payload, dict):
        raise ValueError("Input must be a JSON object")

    unknown = set(payload) - _ALLOWED_FIELDS
    if unknown:
        raise ValueError("Unknown input fields: " + ", ".join(sorted(unknown)))

    for req in _COMMON_REQUIRED_FIELDS:
        if req not in payload:
            raise ValueError(f"Missing required field: {req}")

    periods_per_year = _require_number(payload["periods_per_year"], "periods_per_year")
    if periods_per_year <= 0.0:
        raise ValueError("periods_per_year must be > 0")

    num_trials = _require_int(payload["num_trials"], "num_trials")
    if num_trials < 1:
        raise ValueError("num_trials must be >= 1")

    confidence_level = 0.95
    if "confidence_level" in payload:
        confidence_level = _require_number(payload["confidence_level"], "confidence_level")
        if confidence_level <= 0.5 or confidence_level >= 1.0:
            raise ValueError("confidence_level must be strictly between 0.5 and 1.0")

    has_returns = "returns" in payload
    has_summary = bool(set(payload) & _SUMMARY_ONLY_FIELDS)
    if has_returns and has_summary:
        raise ValueError(
            "Provide either 'returns' or summary statistics ('sharpe_per_period', 'observations', "
            "'skewness', 'kurtosis'), not both"
        )
    if not has_returns and not has_summary:
        raise ValueError(
            "Provide either 'returns' or summary statistics ('sharpe_per_period', 'observations', "
            "'skewness', 'kurtosis')"
        )
    if not has_returns and "risk_free_rate_per_period" in payload:
        raise ValueError("risk_free_rate_per_period is only valid when 'returns' is supplied")

    if "benchmark_sharpe_per_period" in payload and "benchmark_annualized_sharpe" in payload:
        raise ValueError(
            "Provide at most one of 'benchmark_sharpe_per_period' or 'benchmark_annualized_sharpe'"
        )
    sqrt_q = math.sqrt(periods_per_year)
    if "benchmark_annualized_sharpe" in payload:
        benchmark_ann = _require_number(
            payload["benchmark_annualized_sharpe"], "benchmark_annualized_sharpe"
        )
        benchmark_per = benchmark_ann / sqrt_q
    elif "benchmark_sharpe_per_period" in payload:
        benchmark_per = _require_number(
            payload["benchmark_sharpe_per_period"], "benchmark_sharpe_per_period"
        )
        benchmark_ann = benchmark_per * sqrt_q
    else:
        benchmark_per = 0.0
        benchmark_ann = 0.0

    if (
        "trial_sharpe_variance_per_period" in payload
        and "trial_annualized_sharpe_variance" in payload
    ):
        raise ValueError(
            "Provide at most one of 'trial_sharpe_variance_per_period' or "
            "'trial_annualized_sharpe_variance'"
        )

    lag1_ac: Optional[float] = None
    lo_eta: Optional[float] = None
    sr_ann_lo: Optional[float] = None
    drawdown_out: Optional[Dict[str, Any]] = None

    if has_returns:
        input_mode = "returns"
        raw_returns = payload["returns"]
        if not isinstance(raw_returns, list):
            raise ValueError("returns must be a list of numbers")
        returns = [_require_number(x, f"returns[{i}]") for i, x in enumerate(raw_returns)]
        rf_per = (
            _require_number(payload["risk_free_rate_per_period"], "risk_free_rate_per_period")
            if "risk_free_rate_per_period" in payload
            else 0.0
        )
        stats = return_series_stats(returns, rf_per)
        observations = stats["observations"]
        sr_per = stats["sharpe_per_period"]
        skewness = stats["skewness"]
        kurtosis = stats["kurtosis"]
        lag1_ac = stats["lag1_autocorrelation"]
        dd = stats["drawdown"]
        drawdown_out = {
            "max_drawdown": round(dd["max_drawdown"], 6),
            "max_drawdown_peak_to_trough_periods": dd["max_drawdown_peak_to_trough_periods"],
            "max_drawdown_duration_periods": dd["max_drawdown_duration_periods"],
            "max_drawdown_recovered": dd["max_drawdown_recovered"],
            "longest_underwater_periods": dd["longest_underwater_periods"],
        }
        if lag1_ac is not None and periods_per_year >= 2.0 and periods_per_year.is_integer():
            if abs(lag1_ac) < 1.0:
                lo_eta = lo_ar1_scaling_factor(lag1_ac, int(periods_per_year))
                sr_ann_lo = sr_per * lo_eta
    else:
        input_mode = "summary"
        missing_summary = sorted(_SUMMARY_ONLY_FIELDS - set(payload))
        if missing_summary:
            raise ValueError("Missing summary fields: " + ", ".join(missing_summary))
        sr_per = _require_number(payload["sharpe_per_period"], "sharpe_per_period")
        observations = _require_int(payload["observations"], "observations")
        if observations < 2:
            raise ValueError("observations must be >= 2")
        skewness = _require_number(payload["skewness"], "skewness")
        kurtosis = _require_number(payload["kurtosis"], "kurtosis")

    vf = sharpe_variance_factor(sr_per, skewness, kurtosis)
    sr_se_per = math.sqrt(vf / (observations - 1))
    sr_ann_iid = sr_per * sqrt_q

    psr = probabilistic_sharpe_ratio(sr_per, benchmark_per, observations, skewness, kurtosis)
    psr_zero = probabilistic_sharpe_ratio(sr_per, 0.0, observations, skewness, kurtosis)
    min_trl_periods = minimum_track_record_length(
        sr_per, benchmark_per, skewness, kurtosis, confidence_level
    )
    min_trl_years = (
        (min_trl_periods / periods_per_year) if min_trl_periods is not None else None
    )

    if "trial_annualized_sharpe_variance" in payload:
        v_ann = _require_number(
            payload["trial_annualized_sharpe_variance"], "trial_annualized_sharpe_variance"
        )
        if v_ann <= 0.0:
            raise ValueError("trial_annualized_sharpe_variance must be > 0")
        v_per = v_ann / periods_per_year
        v_source = "user_supplied"
    elif "trial_sharpe_variance_per_period" in payload:
        v_per = _require_number(
            payload["trial_sharpe_variance_per_period"], "trial_sharpe_variance_per_period"
        )
        if v_per <= 0.0:
            raise ValueError("trial_sharpe_variance_per_period must be > 0")
        v_ann = v_per * periods_per_year
        v_source = "user_supplied"
    else:
        v_per = 1.0 / (observations - 1)
        v_ann = v_per * periods_per_year
        v_source = "null_iid_lower_bound"

    sr0_per, dsr = deflated_sharpe_ratio(
        sr_per, observations, skewness, kurtosis, num_trials, v_per
    )
    sr0_ann = sr0_per * sqrt_q

    warning = _build_autocorr_warning(
        input_mode, observations, lag1_ac, sr_ann_iid, sr_ann_lo
    )

    q_display: Any = int(periods_per_year) if periods_per_year.is_integer() else round(periods_per_year, 6)

    return {
        "input_mode": input_mode,
        "observations": observations,
        "periods_per_year": q_display,
        "num_trials": num_trials,
        "confidence_level": round(confidence_level, 6),
        "kurtosis_convention": "raw_pearson (normal = 3.0)",
        "sharpe_per_period": round(sr_per, 6),
        "annualized_sharpe_iid": round(sr_ann_iid, 6),
        "skewness": round(skewness, 6),
        "kurtosis_raw": round(kurtosis, 6),
        "sharpe_variance_factor": round(vf, 6),
        "sharpe_std_error_per_period": round(sr_se_per, 6),
        "benchmark_sharpe_per_period": round(benchmark_per, 6),
        "benchmark_annualized_sharpe": round(benchmark_ann, 6),
        "psr": round(psr, 6),
        "psr_vs_zero": round(psr_zero, 6),
        "min_trl_periods": _round_opt(min_trl_periods, 2),
        "min_trl_years": _round_opt(min_trl_years, 2),
        "trial_sharpe_variance_per_period": round(v_per, 6),
        "trial_annualized_sharpe_variance": round(v_ann, 6),
        "trial_sharpe_variance_source": v_source,
        "expected_max_sharpe_per_period": round(sr0_per, 6),
        "expected_max_sharpe_annualized": round(sr0_ann, 6),
        "dsr": round(dsr, 6),
        "lag1_autocorrelation": _round_opt(lag1_ac, 6),
        "lo_ar1_scaling_factor": _round_opt(lo_eta, 6),
        "lo_ar1_annualized_sharpe": _round_opt(sr_ann_lo, 6),
        "autocorrelation_warning": warning,
        "drawdown": drawdown_out,
    }


def main(argv: Optional[List[str]] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        if len(args) > 1:
            raise ValueError("Pass at most one JSON file path argument, or pipe JSON on stdin")
        if len(args) == 1:
            raw = Path(args[0]).read_text(encoding="utf-8")
        else:
            raw = sys.stdin.read()
        if not raw.strip():
            raise ValueError("Empty JSON input")
        payload = json.loads(raw)
        result = audit_backtest(payload)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, OverflowError, json.JSONDecodeError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
