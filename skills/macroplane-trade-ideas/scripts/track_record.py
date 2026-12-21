#!/usr/bin/env python3
"""Audit a trade-idea track record offline.

Reads the JSON returned by Macroplane `list_trade_ideas` (an object with
`items`, or a bare list of ideas) and reports what the record does and does not
support. The list returns compact rows: prices, levels, status, dates and
`metrics`, with each leg as `instrument: {ticker}` and `pair: {ticker}`. Those
are the only fields read here, so a saved list response is the whole input and
`get_trade_idea` is not needed. Works on any list with the same fields, so a
hand-kept journal can be checked the same way.

Definitions (they mirror the Macroplane Trade Tracker):

* P&L is a price return in percentage points on the idea's own closes.
  Long: (ref - entry) / entry * 100. Short: (entry - ref) / entry * 100.
  Pair: long-leg return minus short-leg return. `direction` describes the
  primary instrument, so on a short idea the pair instrument is the long leg.
  `ref` is `exit_price` once closed, otherwise `metrics.last_price`.
* A hit is a closed idea with P&L strictly above zero. Losing and expired
  ideas stay in the denominator.
* An idea with `shared: true` belongs to another member. Mixed with other
  ideas it is counted and left out, as Macroplane leaves it out of `summary`.
  A list holding only shared ideas (`scope: shared`) is audited as that
  member's record.
* The hit-rate interval is the Wilson score interval (Wilson, 1927) at 95%.
* Payoff ratio is average win / |average loss|. Profit factor is the sum of
  wins / |sum of losses|.
* Planned reward-to-risk for a single-leg idea uses entry, target and stop:
  long (target - entry) / (entry - stop), short (entry - target) / (stop - entry).
  For a pair it uses the spread levels, which are levels on the pair P&L in
  percentage points: `spread_target_pct` (above zero) / |`spread_stop_pct`|
  (below zero). `target_price` and `stop_price` on a pair are price levels on
  the primary leg alone and are not used. The break-even hit rate for a plan is
  1 / (1 + reward-to-risk). Each plan row names its basis in `levels`: `price`
  or `spread`. An idea without both levels of its kind, or with a level on the
  wrong side (a spread stop at or above zero, a spread target at or below
  zero), gets no plan row.

Dividends, costs, financing and FX are outside these figures.
"""

import json
import math
import sys
from datetime import date
from statistics import mean, median

Z95 = 1.959963984540054
TOLERANCE = 0.01


class InputError(ValueError):
    pass


def _number(value, field, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{label}: {field} must be a finite number")
    return float(value)


def _price(idea, field, label, container=None):
    source = idea if container is None else (idea.get(container) or {})
    value = source.get(field)
    if value is None:
        return None
    value = _number(value, field, label)
    if value <= 0:
        raise InputError(f"{label}: {field} must be positive")
    return value


def _leg_return(entry, ref):
    return (ref - entry) / entry * 100.0


def idea_pnl(idea, label="idea"):
    """Return (pnl_pct, source, reported): source is 'prices' or 'reported', all None when unpriced."""
    direction = idea.get("direction")
    if direction not in ("long", "short"):
        raise InputError(f"{label}: direction must be long or short")
    closed = idea.get("status") == "closed"
    entry = _price(idea, "entry_price", label)
    ref = _price(idea, "exit_price", label) if closed else _price(idea, "last_price", label, "metrics")
    pair_entry = _price(idea, "pair_entry_price", label)
    pair_ref = _price(idea, "pair_exit_price", label) if closed else _price(idea, "pair_last_price", label, "metrics")
    is_pair = _is_pair(idea)
    reported = (idea.get("metrics") or {}).get("pnl_pct")
    if reported is not None:
        reported = _number(reported, "metrics.pnl_pct", label)

    computed = None
    if entry is not None and ref is not None:
        primary = _leg_return(entry, ref)
        if not is_pair:
            computed = primary if direction == "long" else -primary
        elif pair_entry is not None and pair_ref is not None:
            other = _leg_return(pair_entry, pair_ref)
            computed = primary - other if direction == "long" else other - primary
    if computed is not None:
        return computed, "prices", reported
    if reported is not None:
        return reported, "reported", reported
    return None, None, None


def _is_pair(idea):
    return idea.get("pair_entry_price") is not None or bool(idea.get("pair") or idea.get("pair_company_id"))


def _level(idea, field, label):
    value = idea.get(field)
    return None if value is None else _number(value, field, label)


def planned_levels(idea, label="idea"):
    """Return (reward_to_risk, basis) at entry, or (None, None) without a usable plan.

    A single-leg idea uses its price levels (basis 'price'). A pair uses its
    spread levels, in points of pair P&L (basis 'spread').
    """
    if _is_pair(idea):
        target, stop = _level(idea, "spread_target_pct", label), _level(idea, "spread_stop_pct", label)
        if target is None or stop is None or target <= 0 or stop >= 0:
            return None, None
        return target / -stop, "spread"
    entry, target, stop = (_level(idea, f, label) for f in ("entry_price", "target_price", "stop_price"))
    if None in (entry, target, stop):
        return None, None
    if idea.get("direction") == "long":
        reward, risk = target - entry, entry - stop
    else:
        reward, risk = entry - target, stop - entry
    if reward <= 0 or risk <= 0:
        return None, None
    return reward / risk, "price"


def planned_reward_to_risk(idea, label="idea"):
    """Reward-to-risk at entry: price levels on a single leg, spread levels on a pair, else None."""
    return planned_levels(idea, label)[0]


def wilson_interval(wins, total, z=Z95):
    """Wilson score interval for a proportion, as fractions."""
    if total <= 0:
        raise InputError("Wilson interval needs at least one closed idea")
    p = wins / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def _days(idea, label):
    if idea.get("status") == "closed" and idea.get("entry_date") and idea.get("exit_date"):
        try:
            held = (date.fromisoformat(idea["exit_date"][:10]) - date.fromisoformat(idea["entry_date"][:10])).days
        except ValueError as exc:
            raise InputError(f"{label}: dates must be YYYY-MM-DD") from exc
        if held < 0:
            raise InputError(f"{label}: exit_date is before entry_date")
        return held
    return (idea.get("metrics") or {}).get("days_open")


def _kind(idea):
    return "pair" if _is_pair(idea) else idea["direction"]


def _r(value, digits=2):
    return None if value is None else round(value, digits)


def _group(rows):
    pnls = [r["pnl"] for r in rows]
    wins = [p for p in pnls if p > 0]
    return {"count": len(pnls), "hit_rate_pct": _r(len(wins) / len(pnls) * 100), "avg_pnl_pct": _r(mean(pnls))}


def audit(payload):
    items = payload.get("items") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        raise InputError("expected a list of ideas or an object with items")

    closed, opened, mismatches, plans = [], [], [], []
    locked = unpriced = shared = 0
    readable = [i for i in items if isinstance(i, dict) and not i.get("locked")]
    shared_only = bool(readable) and all(i.get("shared") for i in readable)
    for index, idea in enumerate(items):
        if not isinstance(idea, dict):
            raise InputError(f"idea {index + 1}: must be an object")
        label = str(idea.get("id") or idea.get("title") or f"idea {index + 1}")
        if idea.get("locked"):
            locked += 1
            continue
        if idea.get("shared") and not shared_only:
            shared += 1
            continue
        status = idea.get("status")
        if status not in ("open", "closed"):
            raise InputError(f"{label}: status must be open or closed")
        pnl, source, reported = idea_pnl(idea, label)
        if pnl is None:
            if status == "closed":
                raise InputError(f"{label}: closed idea needs exit prices or metrics.pnl_pct")
            unpriced += 1
            continue
        if source == "prices" and reported is not None and abs(reported - pnl) > TOLERANCE:
            mismatches.append({"idea": label, "reported_pnl_pct": _r(reported), "recomputed_pnl_pct": _r(pnl)})
        row = {"label": label, "pnl": pnl, "days": _days(idea, label), "kind": _kind(idea),
               "reason": idea.get("close_reason") or "unspecified"}
        (closed if status == "closed" else opened).append(row)
        ratio, basis = planned_levels(idea, label)
        if ratio is not None:
            plans.append({"idea": label, "levels": basis, "reward_to_risk": _r(ratio),
                          "break_even_hit_rate_pct": _r(100 / (1 + ratio))})

    result = {"closed": None, "open": None, "planned_reward_to_risk": plans, "pnl_mismatches": mismatches,
              "excluded": {"locked": locked, "shared": shared, "open_without_price": unpriced}, "warnings": []}

    if closed:
        pnls = [r["pnl"] for r in closed]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        low, high = wilson_interval(len(wins), len(pnls))
        days = [r["days"] for r in closed if r["days"] is not None]
        result["closed"] = {
            "count": len(pnls),
            "wins": len(wins),
            "hit_rate_pct": _r(len(wins) / len(pnls) * 100),
            "hit_rate_95_low_pct": _r(low * 100),
            "hit_rate_95_high_pct": _r(high * 100),
            "avg_pnl_pct": _r(mean(pnls)),
            "median_pnl_pct": _r(median(pnls)),
            "avg_win_pct": _r(mean(wins)) if wins else None,
            "avg_loss_pct": _r(mean(losses)) if losses else None,
            "payoff_ratio": _r(mean(wins) / abs(mean(losses))) if wins and losses else None,
            "profit_factor": _r(sum(wins) / abs(sum(losses))) if wins and losses else None,
            "best_pnl_pct": _r(max(pnls)),
            "worst_pnl_pct": _r(min(pnls)),
            "avg_days_held": _r(float(mean(days)), 1) if days else None,
            "by_close_reason": {k: _group([r for r in closed if r["reason"] == k]) for k in sorted({r["reason"] for r in closed})},
            "by_kind": {k: _group([r for r in closed if r["kind"] == k]) for k in sorted({r["kind"] for r in closed})},
        }
        if len(pnls) < 30:
            result["warnings"].append(f"closed ideas: {len(pnls)}. The hit-rate interval is wide, so do not rank this record against others")
        if not losses or not wins:
            result["warnings"].append("payoff ratio and profit factor need at least one win and one loss")
    else:
        result["warnings"].append("no closed ideas: there is no realised record yet")

    if opened:
        marks = [r["pnl"] for r in opened]
        result["open"] = {"count": len(marks), "avg_mark_pnl_pct": _r(mean(marks)), "median_mark_pnl_pct": _r(median(marks))}
        result["warnings"].append("open marks are unrealised and move with the next close: report them apart from the closed record")
    if shared:
        result["warnings"].append(f"ideas shared by other members: {shared}. They are another member's record and are outside every figure: audit them alone with scope shared")
    if shared_only:
        result["warnings"].append("every idea here was shared by another member: this is their record, not the caller's")
    if locked:
        result["warnings"].append(f"locked ideas: {locked}. Their prices are withheld and they are outside every figure")
    if mismatches:
        result["warnings"].append("reported P&L differs from the P&L recomputed from prices: check for a pair leg, a corporate action or a stale mark")
    return result


def main(argv):
    try:
        raw = open(argv[1], encoding="utf-8").read() if len(argv) > 1 else sys.stdin.read()
        print(json.dumps(audit(json.loads(raw)), indent=2))
    except (InputError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
