"""Build a point-target schedule from trailing, unmodified session highs and lows."""
import argparse
import csv
import hashlib
import json
from collections import deque
from datetime import datetime
from pathlib import Path

from adaptive import numeric

WINDOW = 5
METHOD = "trailing_range_5_points_v1"
COLUMNS = ("start", "session", "high", "low")
RECORD = ("target_points", "up_moves", "down_moves", "max_up_points", "max_down_points",
          "drawdown_pct", "drawdown_capital_pct", "net", "trades", "max_risk_pct",
          "capital_shortfall", "entry_leverage", "holding_leverage", "plan_id")


def schedule(rows, targets, anchor):
    if (not isinstance(targets, (list, tuple)) or len(targets) != 5 or
            not all(numeric(t) and t > 0 for t in targets) or list(targets) != sorted(set(targets))):
        raise ValueError("supply five positive, strictly increasing point targets")
    if not numeric(anchor) or anchor <= 0:
        raise ValueError("anchor must be a positive price")
    history = deque(maxlen=WINDOW)
    last = None
    sessions = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid session record")
        start, session, high, low = (row.get(k) for k in COLUMNS)
        if not isinstance(session, str) or not session.strip() or not isinstance(start, str):
            raise ValueError("session and start are required")
        when = datetime.fromisoformat(start)
        if when.tzinfo is not None or (last is not None and when <= last):
            raise ValueError("expected increasing local timestamps")
        last = when
        if not numeric(high) or not numeric(low) or not 0 < low <= high:
            raise ValueError("invalid high/low")
        # Current highs and lows are unavailable until the factors have been frozen.
        width = None
        if len(history) == WINDOW:
            width = max(h for h, _ in history) - min(l for _, l in history)
        status = "warmup" if width is None else "flat" if not width else "ready"
        factors = [max(1.0, t / width) if width else 1.0 for t in targets]
        if not all(numeric(v) for v in factors):
            raise ValueError("nonfinite scale")
        sessions.append(dict(start=start, session=session, high=high, low=low,
                             width=width, status=status, factors=factors))
        history.append((high, low))
    if not any(x["status"] == "ready" for x in sessions):
        raise ValueError("no usable trailing range")
    plan = dict(method=METHOD, anchor=anchor, targets=list(targets), sessions=sessions)
    plan["plan_id"] = hashlib.sha256(canonical(plan).encode()).hexdigest()
    return plan


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))


def validate_batch(plan, runs, volatility_plan=None):
    if plan is None and runs is None:
        return
    if not isinstance(plan, dict) or not isinstance(plan.get("sessions"), list) or not isinstance(runs, list):
        raise ValueError("supply both target_plan and target_runs")
    expected = schedule(plan["sessions"], plan.get("targets"), plan.get("anchor"))
    if canonical(expected) != canonical(plan):
        raise ValueError("target plan or plan_id mismatch")
    if volatility_plan is not None:
        original = volatility_plan["sessions"]
        if len(original) != len(plan["sessions"]) or any(
                (a["start"], a["session"], a["range_points"]) !=
                (t["start"], t["session"], t["high"] - t["low"])
                for a, t in zip(original, plan["sessions"])):
            raise ValueError("target and adaptive sessions do not match")
    seen = set()
    for row in runs:
        if not isinstance(row, dict) or set(row) != set(RECORD):
            raise ValueError(f"target run requires {RECORD}")
        t = row["target_points"]
        if not numeric(t) or t not in plan["targets"] or t in seen or row["plan_id"] != plan["plan_id"]:
            raise ValueError("invalid or duplicate target or mismatched plan_id")
        seen.add(t)
        for side in ("up", "down"):
            count, maximum = row[side + "_moves"], row["max_" + side + "_points"]
            if (type(count) is not int or count < 0 or not numeric(maximum) or maximum < 0
                    or (maximum >= t) != bool(count)):
                raise ValueError("target hit count contradicts observed displacement")


def read_ranges(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError(f"expected {COLUMNS}")
        for row in reader:
            if None in row or not all(row.values()):
                raise ValueError("incomplete or ragged CSV")
            row.update(high=float(row["high"]), low=float(row["low"]))
            yield row


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sessions", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--anchor", type=float, required=True, help="synthetic first open")
    cli.add_argument("--targets", nargs=5, type=float, required=True, help="increasing point amounts")
    args = cli.parse_args()
    try:
        if args.sessions.resolve() == args.output.resolve():
            raise ValueError("choose a separate output path")
        plan = schedule(read_ranges(args.sessions), args.targets, args.anchor)
        args.output.write_text(json.dumps(plan, allow_nan=False, ensure_ascii=False) + "\n", encoding="utf8")
        print(plan["plan_id"])
    except (ValueError, OSError, csv.Error, ArithmeticError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
