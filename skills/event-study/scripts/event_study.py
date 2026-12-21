"""Measure abnormal returns around dated events with the market model or market-adjusted model.

Reads JSON from a file path argument or stdin and writes JSON to stdout. Standard
library only, no network I/O. Rounds only at output.

Sources and formulas:
- MacKinlay, A. C. (1997), "Event Studies in Economics and Finance", Journal of
  Economic Literature, 35(1), 13-39. Estimation-window market model, abnormal
  returns, and the variance correction for estimation error in alpha and beta.
- Brown, S. J. and Warner, J. B. (1985), "Using Daily Stock Returns: The Case of
  Event Studies", Journal of Financial Economics, 14(1), 3-31. Daily-return
  properties, thin trading, and the standard market-model benchmark.

Let t=0 be the event day, estimation window offsets [e0, e1] with L1 observations,
and event window offsets [w0, w1] with L2 distinct trading days.

Market model (ordinary least squares over the estimation window):
    R_it = alpha_i + beta_i * R_mt + eps_it
    beta_i  = sum_t (R_mt - mean_m)(R_it - mean_i) / sum_t (R_mt - mean_m)^2
    alpha_i = mean_i - beta_i * mean_m
    s_i     = sqrt( sum_t (R_it - alpha_i - beta_i * R_mt)^2 / (L1 - 2) )
    AR_it   = R_it - alpha_i - beta_i * R_mt          for t in the event window
    CAR_i   = sum_t AR_it

Market-adjusted model (no estimated coefficients; alpha=0, beta=1):
    AR_it = R_it - R_mt
    s_i   = sample standard deviation (n-1 denominator) of (R_it - R_mt) over the
            estimation window.

Standard errors for CAR:
    Simple form (ignores estimation error in alpha_i and beta_i, and serial
    correlation):  se_simple = s_i * sqrt(L2)
    MacKinlay (1997) correction for estimation error, conditional on the market
    returns in the event window (OLS prediction-error variance):
        Var(CAR_i) = s_i^2 * [ L2 + L2^2/L1
                               + (sum_{t in event window}(R_mt - mean_m))^2
                                 / sum_{t in estimation}(R_mt - mean_m)^2 ]
        se_corrected = sqrt(Var(CAR_i))
    This corrected form still assumes serially uncorrelated residuals and no
    other event inside the estimation or event window. For the market-adjusted
    model no coefficients are estimated, so se_corrected equals se_simple.

Test statistics:
    t = CAR_i / se, with |t| > 1.96 flagged as significant at the 5% level
    (two-sided normal critical value).
Across events (cross-sectional test, N > 1):
    mean_CAR = (1/N) sum_i CAR_i
    s_cross  = sqrt( sum_i (CAR_i - mean_CAR)^2 / (N - 1) )
    se_cross = s_cross / sqrt(N)
    t_cross  = mean_CAR / se_cross
This test assumes the event-window abnormal returns are independent across
events. Overlapping calendar event windows (and common shocks) violate that
assumption; overlapping windows are detected when per-event ISO dates are given.
"""

import json
import math
import sys
from datetime import date, datetime, timedelta

DEFAULT_ESTIMATION_WINDOW = (-250, -31)
DEFAULT_EVENT_WINDOW = (-1, 1)
MODELS = {"market_model", "market_adjusted"}
TOP_KEYS = {"events"}
EVENT_KEYS = {
    "label",
    "stock_returns",
    "market_returns",
    "event_index",
    "estimation_window",
    "event_window",
    "model",
    "date",
}
REQUIRED_EVENT_KEYS = {"label", "stock_returns", "market_returns", "event_index"}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _round6(value):
    if value is None:
        return None
    rounded = round(value, 6)
    return 0.0 if rounded == 0 else rounded


def _window(value, name):
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(_is_int(item) for item in value)
    ):
        raise ValueError(f"{name} must be a two-element list of integer offsets")
    start, end = value
    if start > end:
        raise ValueError(f"{name} start offset must not exceed end offset")
    return start, end


def _return_series(value, name):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{name} must be a non-empty list of simple returns")
    series = []
    for item in value:
        if not _is_number(item):
            raise ValueError(f"{name} must contain only numbers")
        number = float(item)
        if not math.isfinite(number):
            raise ValueError(f"{name} must contain only finite numbers")
        if number < -1.0:
            raise ValueError(f"{name} contains a simple return below -100%")
        series.append(number)
    return series


def _parse_date(value, label):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{label}: date must be an ISO date string YYYY-MM-DD")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{label}: date must be YYYY-MM-DD") from exc


def _shift_business_days(day, offset):
    step = 1 if offset >= 0 else -1
    remaining = abs(offset)
    current = day
    while remaining:
        current += timedelta(days=step)
        if current.weekday() < 5:
            remaining -= 1
    return current


def _sample_std(values):
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    return mean, math.sqrt(variance)


def analyze_event(raw, index):
    if not isinstance(raw, dict):
        raise ValueError(f"event {index} must be an object")
    unknown = set(raw) - EVENT_KEYS
    if unknown:
        raise ValueError(f"event {index} has unknown fields: {', '.join(sorted(unknown))}")
    missing = [key for key in sorted(REQUIRED_EVENT_KEYS) if key not in raw]
    if missing:
        raise ValueError(f"event {index} is missing fields: {', '.join(missing)}")

    label = raw["label"]
    if not isinstance(label, str) or not label.strip():
        raise ValueError(f"event {index}: label must be a non-empty string")
    label = label.strip()

    stock = _return_series(raw["stock_returns"], f"{label}: stock_returns")
    market = _return_series(raw["market_returns"], f"{label}: market_returns")
    if len(stock) != len(market):
        raise ValueError(
            f"{label}: stock_returns and market_returns must have equal length "
            f"({len(stock)} vs {len(market)})"
        )

    event_index = raw["event_index"]
    if not _is_int(event_index):
        raise ValueError(f"{label}: event_index must be an integer")
    if event_index < 0 or event_index >= len(stock):
        raise ValueError(f"{label}: event_index is outside the return arrays")

    est = _window(
        raw.get("estimation_window", list(DEFAULT_ESTIMATION_WINDOW)),
        f"{label}: estimation_window",
    )
    evt = _window(
        raw.get("event_window", list(DEFAULT_EVENT_WINDOW)),
        f"{label}: event_window",
    )
    model = raw.get("model", "market_model")
    if not isinstance(model, str) or model not in MODELS:
        raise ValueError(f"{label}: model must be 'market_model' or 'market_adjusted'")
    event_date = _parse_date(raw.get("date"), label)

    est_start_idx = event_index + est[0]
    est_end_idx = event_index + est[1]
    evt_start_idx = event_index + evt[0]
    evt_end_idx = event_index + evt[1]
    n_obs = len(stock)

    if est[1] >= 0:
        raise ValueError(f"{label}: estimation window must end before the event day (offset <= -1)")
    if est[1] >= evt[0]:
        raise ValueError(f"{label}: estimation window overlaps the event window")
    if est_start_idx < 0 or est_end_idx >= n_obs:
        raise ValueError(f"{label}: estimation window reaches outside the return arrays")
    if evt_start_idx < 0 or evt_end_idx >= n_obs:
        raise ValueError(f"{label}: event window reaches outside the return arrays")

    est_len = est_end_idx - est_start_idx + 1
    if est_len < 30:
        raise ValueError(f"{label}: estimation window has {est_len} observations; minimum is 30")

    warnings = []
    if est_len < 100:
        warnings.append(
            f"{label}: estimation window has {est_len} observations (fewer than 100)"
        )

    x_est = market[est_start_idx : est_end_idx + 1]
    y_est = stock[est_start_idx : est_end_idx + 1]
    x_evt = market[evt_start_idx : evt_end_idx + 1]
    y_evt = stock[evt_start_idx : evt_end_idx + 1]
    evt_len = len(y_evt)

    sum_dev_sq = 0.0
    sum_dev = 0.0
    alpha = None
    beta = None
    if model == "market_model":
        mean_x, mean_y = sum(x_est) / est_len, sum(y_est) / est_len
        sxx = sum((x - mean_x) ** 2 for x in x_est)
        if sxx <= 0.0:
            raise ValueError(
                f"{label}: market returns have zero variance in the estimation window; "
                f"beta is undefined"
            )
        sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_est, y_est))
        beta = sxy / sxx
        alpha = mean_y - beta * mean_x
        sse = sum((y - alpha - beta * x) ** 2 for x, y in zip(x_est, y_est))
        residual_std = math.sqrt(sse / (est_len - 2))
        sum_dev = sum(x - mean_x for x in x_evt)
        sum_dev_sq = sxx
        if beta < -1.0 or beta > 3.0:
            warnings.append(
                f"{label}: estimated beta {_round6(beta)} is outside the range -1 to 3"
            )
        abnormal = [
            y - alpha - beta * x for x, y in zip(x_evt, y_evt)
        ]
        simple_var = residual_std ** 2 * evt_len
        corrected_var = residual_std ** 2 * (
            evt_len + (evt_len ** 2) / est_len + (sum_dev ** 2) / sum_dev_sq
        )
    else:
        est_diff = [y - x for x, y in zip(y_est, x_est)]
        _, residual_std = _sample_std(est_diff)
        abnormal = [y - x for x, y in zip(x_evt, y_evt)]
        simple_var = residual_std ** 2 * evt_len
        corrected_var = simple_var

    car_value = sum(abnormal)
    if residual_std == 0.0:
        warnings.append(
            f"{label}: residual standard deviation is zero; t-statistic is undefined"
        )
        se_simple = 0.0
        se_corrected = 0.0
        t_stat = None
        t_corrected = None
    else:
        se_simple = math.sqrt(simple_var)
        se_corrected = math.sqrt(corrected_var)
        t_stat = car_value / se_simple
        t_corrected = car_value / se_corrected

    raw_car = sum(y_evt)
    significant = None if t_stat is None else abs(t_stat) > 1.96
    significant_corrected = None if t_corrected is None else abs(t_corrected) > 1.96

    abnormal_returns = []
    for offset, x, y, ar in zip(
        range(evt[0], evt[1] + 1), x_evt, y_evt, abnormal
    ):
        abnormal_returns.append(
            {
                "offset": offset,
                "raw_return": _round6(y),
                "market_return": _round6(x),
                "abnormal_return": _round6(ar),
            }
        )

    result = {
        "label": label,
        "date": event_date.isoformat() if event_date else None,
        "model": model,
        "event_index": event_index,
        "estimation_window": [est[0], est[1]],
        "event_window": [evt[0], evt[1]],
        "estimation_observations": est_len,
        "alpha": _round6(alpha),
        "beta": _round6(beta),
        "residual_std": _round6(residual_std),
        "abnormal_returns": abnormal_returns,
        "car": _round6(car_value),
        "raw_car": _round6(raw_car),
        "car_std_error_simple": _round6(se_simple),
        "car_std_error_corrected": _round6(se_corrected),
        "t_stat": _round6(t_stat),
        "significant_5pct": significant,
        "t_stat_corrected": _round6(t_corrected),
        "significant_5pct_corrected": significant_corrected,
    }
    return result, warnings, event_date, evt, car_value


def analyze(inputs):
    if isinstance(inputs, list):
        events = inputs
    elif isinstance(inputs, dict):
        if "events" not in inputs:
            raise ValueError("Expected an object with an 'events' list")
        if set(inputs) != TOP_KEYS:
            raise ValueError("Expected exactly one top-level field: events")
        events = inputs["events"]
    else:
        raise ValueError("Expected an object with an 'events' list")
    if not isinstance(events, list) or not events:
        raise ValueError("events must be a non-empty list")

    results = []
    warnings = []
    windows = []
    raw_cars = []
    for index, raw in enumerate(events):
        result, event_warnings, event_date, evt, car_value = analyze_event(raw, index)
        results.append(result)
        warnings.extend(event_warnings)
        windows.append((result["label"], event_date, evt))
        raw_cars.append(car_value)

    if len(results) > 1:
        if len(results) < 10:
            warnings.append(
                f"only {len(results)} events: a cross-sectional test with fewer than "
                f"10 events is unreliable"
            )
        warnings.append(
            "cross-sectional t-statistic assumes event windows are independent; "
            "overlapping calendar windows or common shocks violate this assumption"
        )
        dated = []
        missing_dates = []
        for label, event_date, evt in windows:
            if event_date is None:
                missing_dates.append(label)
            else:
                start = _shift_business_days(event_date, evt[0])
                end = _shift_business_days(event_date, evt[1])
                dated.append((label, event_date, start, end))
        for label in missing_dates:
            warnings.append(
                f"{label}: no date supplied; calendar overlap with other events was not checked"
            )
        for i in range(len(dated)):
            label_a, date_a, start_a, end_a = dated[i]
            for j in range(i + 1, len(dated)):
                label_b, date_b, start_b, end_b = dated[j]
                if start_a <= end_b and start_b <= end_a:
                    warnings.append(
                        f"event windows overlap in calendar time: {label_a} ({date_a}) "
                        f"and {label_b} ({date_b}); their abnormal returns are not "
                        f"independent"
                    )

        cars = raw_cars
        n_events = len(cars)
        mean_car = sum(cars) / n_events
        _, cross_sd = _sample_std(cars)
        cross_se = cross_sd / math.sqrt(n_events)
        if cross_se == 0.0:
            warnings.append(
                "cross-sectional standard error is zero; cross-sectional t-statistic is undefined"
            )
            cross_t = None
            cross_sig = None
        else:
            cross_t = mean_car / cross_se
            cross_sig = abs(cross_t) > 1.96
        share_positive = sum(1 for car in cars if car > 0) / n_events
        cross = {
            "n_events": n_events,
            "mean_car": _round6(mean_car),
            "std_dev_car": _round6(cross_sd),
            "std_error": _round6(cross_se),
            "t_stat": _round6(cross_t),
            "significant_5pct": cross_sig,
            "share_positive": _round6(share_positive),
            "assumption": (
                "independent event windows; fails when windows overlap in calendar time"
            ),
        }
    else:
        cross = None

    return {
        "events": results,
        "cross_sectional": cross,
        "warnings": warnings,
    }


def main():
    try:
        if len(sys.argv) > 2:
            raise ValueError("usage: event_study.py [input.json]")
        if len(sys.argv) == 2:
            with open(sys.argv[1], encoding="utf-8") as handle:
                payload = json.load(handle)
        else:
            payload = json.load(sys.stdin)
        output = analyze(payload)
        print(json.dumps(output, indent=2))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        message = " ".join(str(exc).split())
        print(f"Invalid event study input: {message}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
