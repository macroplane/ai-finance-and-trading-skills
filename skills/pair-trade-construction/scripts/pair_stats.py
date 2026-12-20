"""Statistics and sizing for a long-short equity pair trade.

Reads one JSON object from a file path argument or stdin, writes JSON to stdout.
Python 3.9+ standard library only; no network access; rounds only at output.

Input shape:
  {
    "long":  {"name": "...", "closes": [positive numbers], "dividend_yield_pct": 0},
    "short": {"name": "...", "closes": [positive numbers],
              "dividend_yield_pct": 0, "borrow_annual_pct": 0},
    "market": {"name": "...", "closes": [positive numbers]},   # optional
    "gross_capital": 100000,                                    # required, > 0
    "lookback": 60                                              # optional, 2..n
  }
Arrays must be aligned on the same dates, same length, in one currency, and on
the same split/dividend-adjustment basis. Price levels only enter the log-price
spread; return statistics use daily log returns.

Formulas and sources:
- Daily log return r_t = ln(P_t / P_{t-1}); sample standard deviation uses n-1
  in the denominator; annualised volatility = stdev(r) * sqrt(252) * 100 (%).
- Pearson correlation of the two daily log-return series.
- OLS beta of long returns on short returns (y = long, x = short):
  beta = sum((x-xbar)(y-ybar)) / sum((x-xbar)^2);
  SE = sqrt((SSE/(n-2)) / sum((x-xbar)^2)); R^2 = 1 - SSE/SST.
- Log-price spread: OLS regression ln(P_long) = a + b*ln(P_short) + e
  (Engle, R.F. & Granger, C.W.J. (1987), "Co-integration and Error Correction:
  Representation, Estimation, and Testing", Econometrica 55(2), 251-276).
  The reported hedge ratio is b, intercept a, and spread is the residual e.
  Mean/std and z-score use the last `lookback` spread observations (default all):
  z = (e_last - mean_lookback) / std_lookback (sample std, n-1).
- AR(1): e_t = c + phi*e_{t-1} + v_t by OLS on the full sample. If 0 < phi < 1,
  half-life = -ln(2)/ln(phi) in observations (trading days); otherwise null.
- Engle-Granger auxiliary regression (no constant):
  delta_e_t = gamma * e_{t-1} + u_t; t = gamma_hat / SE(gamma_hat), where
  SE = sqrt((SSE/(m-1)) / sum(e_{t-1}^2)), m = number of differences = n-1.
  Asymptotic critical values for two variables with a constant in the
  cointegrating regression (no trend), from MacKinnon, J.G. (2010), "Critical
  Values for Cointegration Tests", Queen's University Department of Economics
  Working Paper No. 1227: 1% -3.896, 5% -3.336, 10% -3.046. Failing to reject
  the unit-root null means there is no evidence of mean reversion.
- Sizing for stated gross capital G:
  dollar neutral: long = G/2, short = G/2.
  beta neutral to each other (beta from long returns on short returns):
    short = long * beta, long + short = G.
  market-beta neutral (betas of each leg's returns to market returns):
    short = long * beta_long_market / beta_short_market, long + short = G.
  shares = notional / last close. Residual net market beta in dollars =
    long_notional*beta_long_market - short_notional*beta_short_market.
- Annual carry as percent of gross:
  (long_notional*long_dividend_yield_pct/100
   - short_notional*short_dividend_yield_pct/100
   - short_notional*borrow_annual_pct/100) / G * 100.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import math
from pathlib import Path
import sys

CRITICAL_VALUES = {"1pct": -3.896, "5pct": -3.336, "10pct": -3.046}
Q4 = Decimal("0.0001")
MAX_ABS = 1e18


def _r4(value):
    if value is None:
        return None
    if not math.isfinite(value):
        raise ValueError("non-finite computed result")
    dec = Decimal(str(value)).quantize(Q4, rounding=ROUND_HALF_UP)
    result = float(dec)
    return 0.0 if result == 0 else result


def _number(value, label, positive=False, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"{label} must be a finite number")
    try:
        num = float(value)
    except (TypeError, ValueError, InvalidOperation) as exc:
        raise ValueError(f"{label} must be a finite number") from exc
    if not math.isfinite(num) or abs(num) > MAX_ABS:
        raise ValueError(f"{label} must be finite")
    if positive and num <= 0:
        raise ValueError(f"{label} must be positive")
    if nonnegative and num < 0:
        raise ValueError(f"{label} must be nonnegative")
    return num


def _closes(raw, label, expected_len=None):
    if not isinstance(raw, list):
        raise ValueError(f"{label} must be a list of closes")
    if expected_len is not None and len(raw) != expected_len:
        raise ValueError(f"{label} length must match long/short closes ({expected_len})")
    if len(raw) < 3:
        raise ValueError(f"{label} needs at least 3 aligned price observations")
    return [_number(v, f"{label}[{i}]", positive=True) for i, v in enumerate(raw)]


def _mean(values):
    return sum(values) / len(values)


def _var(values):
    n = len(values)
    if n < 2:
        return None
    if max(values) == min(values):
        return 0.0
    m = _mean(values)
    return sum((v - m) ** 2 for v in values) / (n - 1)


def _std(values):
    v = _var(values)
    return None if v is None else math.sqrt(v)


def _ols(x, y):
    """OLS y = intercept + slope*x. Returns slope, intercept, se_slope, r2."""
    n = len(x)
    if max(x) == min(x):
        return None, None, None, None
    mx, my = _mean(x), _mean(y)
    sxx = sum((v - mx) ** 2 for v in x)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    syy = sum((v - my) ** 2 for v in y)
    if sxx <= 0:
        return None, None, None, None
    slope = sxy / sxx
    intercept = my - slope * mx
    sse = sum((b - (intercept + slope * a)) ** 2 for a, b in zip(x, y))
    r2 = None if syy == 0 else 1 - sse / syy
    se = None
    if n > 2:
        se = math.sqrt((sse / (n - 2)) / sxx)
    return slope, intercept, se, r2


def _log_returns(closes):
    return [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]


def _log_series(closes):
    return [math.log(p) for p in closes]


def analyse(inputs):
    if not isinstance(inputs, dict):
        raise ValueError("Input must be a JSON object")
    allowed_top = {"long", "short", "market", "gross_capital", "lookback"}
    unknown = sorted(set(inputs) - allowed_top)
    if unknown:
        raise ValueError("Unknown field(s): " + ", ".join(unknown))
    for required in ("long", "short", "gross_capital"):
        if required not in inputs:
            raise ValueError(f"Missing required field: {required}")

    def leg(raw, label, is_short):
        if not isinstance(raw, dict):
            raise ValueError(f"{label} must be an object")
        allowed = {"name", "closes", "dividend_yield_pct"}
        if is_short:
            allowed.add("borrow_annual_pct")
        extra = sorted(set(raw) - allowed)
        if extra:
            raise ValueError(f"Unknown field(s) in {label}: " + ", ".join(extra))
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{label}.name must be a non-empty string")
        if "closes" not in raw:
            raise ValueError(f"Missing required field: {label}.closes")
        closes = _closes(raw["closes"], f"{label}.closes")
        div = _number(raw.get("dividend_yield_pct", 0), f"{label}.dividend_yield_pct",
                      nonnegative=True)
        borrow = 0.0
        if is_short:
            borrow = _number(raw.get("borrow_annual_pct", 0),
                             "short.borrow_annual_pct", nonnegative=True)
        return {"name": name.strip(), "closes": closes, "div": div, "borrow": borrow}

    long_leg = leg(inputs["long"], "long", False)
    short_leg = leg(inputs["short"], "short", True)
    n = len(long_leg["closes"])
    if len(short_leg["closes"]) != n:
        raise ValueError("long and short closes must have equal length")

    gross = _number(inputs["gross_capital"], "gross_capital", positive=True)

    lookback = inputs.get("lookback", n)
    if isinstance(lookback, bool) or not isinstance(lookback, int):
        raise ValueError("lookback must be an integer")
    if lookback < 2:
        raise ValueError("lookback must be at least 2")
    if lookback > n:
        raise ValueError("lookback cannot exceed the number of observations")

    market_closes = None
    if "market" in inputs and inputs["market"] is not None:
        raw_market = inputs["market"]
        if not isinstance(raw_market, dict):
            raise ValueError("market must be an object")
        extra = sorted(set(raw_market) - {"name", "closes"})
        if extra:
            raise ValueError("Unknown field(s) in market: " + ", ".join(extra))
        if "closes" not in raw_market:
            raise ValueError("Missing required field: market.closes")
        if "name" in raw_market and (
            not isinstance(raw_market["name"], str) or not raw_market["name"].strip()
        ):
            raise ValueError("market.name must be a non-empty string")
        market_closes = _closes(raw_market["closes"], "market.closes", expected_len=n)

    warnings = []
    if n < 120:
        warnings.append(f"Fewer than 120 price observations ({n}); estimates are unstable.")

    r_long = _log_returns(long_leg["closes"])
    r_short = _log_returns(short_leg["closes"])
    m = len(r_long)
    if m < 3:
        warnings.append("Fewer than 3 daily returns; standard errors may be undefined.")

    sd_long = _std(r_long)
    sd_short = _std(r_short)
    vol_long = sd_long * math.sqrt(252) * 100
    vol_short = sd_short * math.sqrt(252) * 100

    corr = None
    if sd_long and sd_short and sd_long > 0 and sd_short > 0:
        ml, ms = _mean(r_long), _mean(r_short)
        cov = sum((a - ml) * (b - ms) for a, b in zip(r_long, r_short)) / (m - 1)
        corr = cov / (sd_long * sd_short)
        if corr < 0.5:
            warnings.append(
                f"Daily log-return correlation is {corr:.4f}, below 0.5; "
                "the two legs share little common variation."
            )
    else:
        warnings.append("Return correlation undefined because a leg has zero return variance.")

    beta_ls, _, se_ls, r2_ls = _ols(r_short, r_long)
    if beta_ls is None:
        warnings.append("Beta of long on short is undefined (short return variance is zero).")
    elif se_ls is None:
        warnings.append("Beta standard error undefined (too few returns).")

    b_lm = b_sm = None
    if market_closes is not None:
        r_market = _log_returns(market_closes)
        b_lm, _, _, _ = _ols(r_market, r_long)
        b_sm, _, _, _ = _ols(r_market, r_short)
        if b_lm is None or b_sm is None:
            warnings.append("Market beta undefined (market return variance is zero).")
    market_betas = (
        None
        if market_closes is None
        else {"long": _r4(b_lm), "short": _r4(b_sm)}
    )

    # Sizing
    last_long = long_leg["closes"][-1]
    last_short = short_leg["closes"][-1]
    b_use = beta_ls if beta_ls is not None else None

    def sizing_row(long_notional, short_notional):
        row = {
            "long_notional": _r4(long_notional),
            "short_notional": _r4(short_notional),
            "long_shares": _r4(long_notional / last_long),
            "short_shares": _r4(short_notional / last_short),
            "residual_net_market_beta_dollars": None,
        }
        if b_lm is not None and b_sm is not None:
            row["residual_net_market_beta_dollars"] = _r4(
                long_notional * b_lm - short_notional * b_sm
            )
        return row

    sizing = {
        "gross_capital": _r4(gross),
        "dollar_neutral": sizing_row(gross / 2, gross / 2),
        "beta_neutral": None,
        "market_beta_neutral": None,
    }
    if b_use is not None and b_use > 0:
        long_n = gross / (1 + b_use)
        sizing["beta_neutral"] = sizing_row(long_n, long_n * b_use)
    else:
        warnings.append("Beta-neutral sizing undefined because beta_long_on_short <= 0.")

    if market_closes is not None:
        if b_lm is not None and b_sm is not None and b_lm > 0 and b_sm > 0:
            long_n = gross * b_sm / (b_lm + b_sm)
            short_n = long_n * b_lm / b_sm
            sizing["market_beta_neutral"] = sizing_row(long_n, short_n)
        elif b_lm is not None and b_sm is not None:
            warnings.append(
                "Market-beta-neutral sizing undefined because a market beta is <= 0."
            )

    # Log-price spread
    log_long = _log_series(long_leg["closes"])
    log_short = _log_series(short_leg["closes"])
    hedge, intercept, _, _ = _ols(log_short, log_long)
    if hedge is None:
        raise ValueError("Hedge ratio undefined because short log prices have zero variance.")
    spreads = [
        y - (intercept + hedge * x) for x, y in zip(log_short, log_long)
    ]
    if hedge <= 0:
        warnings.append(
            f"Hedge ratio is {hedge:.4f} (not positive): the fitted spread adds the two "
            "legs instead of offsetting them, so it is not a long-short pair. Ignore the "
            "z-score, half-life and Engle-Granger result."
        )

    window = spreads[-lookback:]
    spread_mean = _mean(window)
    spread_sd = _std(window)
    if spread_sd and spread_sd > 0:
        latest_z = (spreads[-1] - spread_mean) / spread_sd
    else:
        latest_z = None
        warnings.append("Latest z-score undefined because spread standard deviation is zero.")

    phi = None
    half_life = None
    lagged = spreads[:-1]
    current = spreads[1:]
    var_lag = _var(lagged)
    if var_lag and var_lag > 0:
        m_lag = _mean(lagged)
        m_cur = _mean(current)
        cov = sum((a - m_lag) * (b - m_cur) for a, b in zip(lagged, current)) / (
            len(lagged) - 1
        )
        phi = cov / var_lag
        if 0 < phi < 1:
            half_life = -math.log(2) / math.log(phi)
            if half_life > lookback:
                warnings.append(
                    f"Half-life ({half_life:.4f} days) is longer than the lookback ({lookback})."
                )
        else:
            warnings.append(
                f"AR(1) coefficient {phi:.4f} is outside (0, 1); half-life undefined."
            )
    else:
        warnings.append("AR(1) coefficient undefined (spread variance is zero).")

    # Engle-Granger auxiliary regression: delta_e_t = gamma * e_{t-1} + u_t
    eg_t = None
    eg_reject10 = None
    x_eg = spreads[:-1]
    y_eg = [spreads[i] - spreads[i - 1] for i in range(1, len(spreads))]
    m_eg = len(y_eg)
    sxx_eg = sum(v * v for v in x_eg)
    if sxx_eg > 0 and m_eg > 1:
        gamma = sum(x * y for x, y in zip(x_eg, y_eg)) / sxx_eg
        sse = sum((y - gamma * x) ** 2 for x, y in zip(x_eg, y_eg))
        se_gamma = math.sqrt((sse / (m_eg - 1)) / sxx_eg)
        if se_gamma > 0:
            eg_t = gamma / se_gamma
            eg_reject10 = eg_t < CRITICAL_VALUES["10pct"]
        else:
            warnings.append("Engle-Granger t-statistic undefined (zero standard error).")
    else:
        warnings.append("Engle-Granger statistic undefined (lagged spread variance is zero).")

    if hedge <= 0:
        eg_conclusion = (
            "Not applicable: the hedge ratio is not positive, so the fitted spread is "
            "not a long-short pair."
        )
    elif eg_t is None:
        eg_conclusion = "Engle-Granger statistic undefined; no evidence of mean reversion."
    elif eg_reject10:
        eg_conclusion = (
            "Rejects the unit-root null at 10%; this is evidence of mean reversion "
            "(an asymptotic test, not proof)."
        )
    else:
        eg_conclusion = (
            "Fails to reject the unit-root null at 10%: there is no evidence of mean reversion."
        )

    # Annual carry by sizing
    def carry_pct(row):
        if row is None:
            return None
        long_n = row["long_notional"]
        short_n = row["short_notional"]
        net = (
            long_n * long_leg["div"] / 100
            - short_n * short_leg["div"] / 100
            - short_n * short_leg["borrow"] / 100
        )
        return _r4(net / gross * 100)

    carry = {
        "dollar_neutral": carry_pct(sizing["dollar_neutral"]),
        "beta_neutral": carry_pct(sizing["beta_neutral"]),
        "market_beta_neutral": carry_pct(sizing["market_beta_neutral"]),
    }

    return {
        "observations": n,
        "return_observations": m,
        "long": {
            "name": long_leg["name"],
            "last_close": _r4(last_long),
            "annualised_volatility_pct": _r4(vol_long),
        },
        "short": {
            "name": short_leg["name"],
            "last_close": _r4(last_short),
            "annualised_volatility_pct": _r4(vol_short),
        },
        "daily_log_return_correlation": _r4(corr),
        "beta_long_on_short": {
            "beta": _r4(beta_ls),
            "standard_error": _r4(se_ls),
            "r_squared": _r4(r2_ls),
        },
        "market_betas": market_betas,
        "sizing": sizing,
        "spread": {
            "hedge_ratio": _r4(hedge),
            "intercept": _r4(intercept),
            "lookback": lookback,
            "mean": _r4(spread_mean),
            "std": _r4(spread_sd),
            "latest": _r4(spreads[-1]),
            "latest_zscore": _r4(latest_z),
            "ar1_phi": _r4(phi),
            "half_life_days": _r4(half_life),
        },
        "engle_granger": {
            "t_statistic": _r4(eg_t),
            "critical_values": dict(CRITICAL_VALUES),
            "reject_at_10pct": eg_reject10,
            "conclusion": eg_conclusion,
        },
        "annual_carry_pct_of_gross": carry,
        "warnings": warnings,
    }


def main():
    try:
        if len(sys.argv) > 2:
            raise ValueError("Usage: pair_stats.py [input.json]")
        if len(sys.argv) == 2:
            raw = Path(sys.argv[1]).read_text(encoding="utf-8")
            inputs = json.loads(raw)
        else:
            inputs = json.load(sys.stdin, parse_float=Decimal)
        result = analyse(inputs)
    except (ValueError, InvalidOperation, json.JSONDecodeError, OSError) as exc:
        sys.exit(f"Invalid input: {exc}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
