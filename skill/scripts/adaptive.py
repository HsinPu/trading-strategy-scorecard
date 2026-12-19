"""Build a causal schedule from the original market, before running the backtester."""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path
from statistics import median

GRID = (1.5, 2, 3, 5, 10)
RECENT, REFERENCE = 5, 60
WINDOW = RECENT + REFERENCE
METHOD = "range_median_5_60_v1"


def numeric(x):
    return type(x) in (int, float) and math.isfinite(x)


def build_plan(sessions, levels=GRID):
    if (not isinstance(levels, (tuple, list)) or not levels or
            any(not numeric(k) or k <= 1 for k in levels) or
            list(levels) != sorted(set(levels))):
        raise ValueError("levels must be increasing, unique and above 1")
    history = defaultdict(lambda: deque(maxlen=WINDOW))
    rows = []
    previous = None
    for source in sessions:
        if not isinstance(source, dict):
            raise ValueError("session record required")
        start, group, points = (source.get(k) for k in ("start", "session", "range_points"))
        if not isinstance(start, str) or not isinstance(group, str) or not group.strip():
            raise ValueError("start and session required")
        when = datetime.fromisoformat(start)
        if when.tzinfo is not None or (previous is not None and when <= previous):
            raise ValueError("use one clock and strictly increasing timezone-free timestamps")
        if not numeric(points) or points < 0:
            raise ValueError("range_points must be finite and nonnegative")
        previous = when
        past = history[group]
        recent = reference = None
        scale, status = 1.0, "warmup"
        if len(past) == WINDOW:
            values = list(past)
            recent = median(values[-RECENT:])
            reference = median(values[:REFERENCE])
            if recent > 0 and reference > 0:
                scale = min(2.0, max(0.25, reference / recent))
                status = "adaptive"
            else:
                status = "zero_range"
        factors = [1 + (k - 1) * scale for k in levels]
        if any(not numeric(x) or x <= 1 for x in factors):
            raise ValueError("unrepresentable factor")
        rows.append(dict(start=start, session=group, range_points=points, recent=recent,
                         reference=reference, scale=scale, status=status, factors=factors))
        # Today's high and low become history only AFTER fixing every factor.
        past.append(points)
    if not rows:
        raise ValueError("at least one session is required")
    plan = dict(method=METHOD, levels=list(levels), sessions=rows)
    payload = json.dumps(plan, sort_keys=True, allow_nan=False, separators=(",", ":"))
    plan["plan_id"] = hashlib.sha256(payload.encode()).hexdigest()
    return plan


def validate_plan(plan, scenarios):
    if plan is None:
        if any("plan_id" in s for s in scenarios):
            raise ValueError("tagged scenarios require --volatility-plan or embedded volatility_plan")
        return
    if (not isinstance(plan, dict) or not isinstance(plan.get("sessions"), list)
            or not isinstance(plan.get("levels"), list)):
        raise ValueError("invalid volatility_plan")
    expected = build_plan(plan["sessions"], plan["levels"])
    if plan != expected or json.dumps(plan, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("inconsistent volatility plan or plan_id")
    for row in scenarios:
        if row.get("plan_id") != plan["plan_id"]:
            raise ValueError("all scenario rows must match the volatility plan_id")
        if row["kind"] == "volatility" and row["multiple"] not in plan["levels"]:
            raise ValueError("volatility level missing from plan")


def describe(plan, active):
    if plan is None:
        return dict(mode="fixed", range_limit=max(active, default=1))
    rows = plan["sessions"]
    observations = []
    for i, level in enumerate(plan["levels"]):
        vals = [row["factors"][i] for row in rows]
        observations.append(dict(level=level, minimum=min(vals), median=median(vals), maximum=max(vals)))
    # A current reading is an actual multiple, not a scenario label. Use the
    # weakest upper bound across sessions for the highest traded level.
    limit = max((a["minimum"] for a in observations if a["level"] in active), default=1)
    groups = {}
    for row in rows:
        counts = groups.setdefault(row["session"], dict(adaptive=0, warmup=0, zero_range=0))
        counts[row["status"]] += 1
    return dict(mode="adaptive", method=METHOD, plan_id=plan["plan_id"],
                groups=groups, levels=observations, range_limit=limit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ranges", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--extra", type=float, nargs="*", default=[])
    args = parser.parse_args()
    try:
        if args.ranges.resolve() == args.output.resolve():
            raise ValueError("use a separate output file")
        with args.ranges.open(encoding="utf-8-sig", newline="") as f:
            source = csv.DictReader(f)
            if source.fieldnames != ["start", "session", "range_points"]:
                raise ValueError("expected start,session,range_points")
            rows = []
            for row in source:
                if None in row or not row["range_points"]:
                    raise ValueError("ragged or incomplete row")
                row["range_points"] = float(row["range_points"])
                rows.append(row)
        plan = build_plan(rows, sorted([*GRID, *args.extra]))
        args.output.write_text(json.dumps(plan, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8")
        print(plan["plan_id"])
    except (ValueError, OSError, csv.Error, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
