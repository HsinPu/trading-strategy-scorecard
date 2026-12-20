"""Construct a deterministic replay manifest from the unmodified market."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from adaptive import GRID, build_plan, describe
from target import schedule, validate_batch
from inputs import CONTEXT, digest, instant, label, normalize, number, require


def ticks(x, tick):
    return float((Decimal(str(x)) / tick).quantize(Decimal(1), rounding=ROUND_HALF_UP) * tick)


def points(asset, frozen):
    tick = Decimal(str(number(asset["tick"], "tick")))
    require(tick > 0 and asset["mode"] in ("points", "percent"), "target mode or tick")
    factor = Decimal(1)
    if asset["mode"] == "percent":
        require(instant(asset["reference_at"]) <= instant(frozen), "future reference_price")
        factor = Decimal(str(number(asset["reference_price"], "reference_price"))) / 100
        require(factor > 0, "reference_price")
    values = asset["targets"]
    require(isinstance(values, list) and len(values) == 5, "five targets required")
    levels = [ticks(factor * Decimal(str(number(t, "target", 0))), tick) for t in values]
    require(levels[0] > 0 and levels == sorted(set(levels)), "target collision after tick conversion")
    return levels


def sessions(bars):
    groups = {}
    for row in bars:
        start = instant(row["start"]).replace(tzinfo=None).isoformat()
        require(instant(row["at"]) >= instant(row["start"]), "bar before session")
        o, h, l, c = [number(row[k], k) for k in ("open", "high", "low", "close")]
        require(0 < l <= min(o, c) <= max(o, c) <= h, "OHLC")
        if groups and start != next(reversed(groups)):
            require(start > next(reversed(groups)) and row["start"] > last, "overlapping sessions")
        g = groups.setdefault(start, dict(start=start, session=label(row["session"], "session"),
                                         high=h, low=l))
        require(g["session"] == row["session"], "split session label")
        g.update(high=max(g["high"], h), low=min(g["low"], l))
        last = row["at"]
    return list(groups.values())


def transform(bars, asset, plan, level, target=False):
    """Chain original differences. Measure only closes after a usable five-session window."""
    mapping = {datetime.fromisoformat(s["start"]): s for s in plan["sessions"]}
    index = (plan["targets"] if target else plan["levels"]).index(level)
    old, new = bars[0]["open"], asset["anchor"] if target else bars[0]["open"]
    tick = Decimal(str(asset["tick"]))
    anchor = None
    path = []
    stats = dict(up=0, down=0, max_up=0, max_down=0, first_up=None, first_down=None)
    for b in bars:
        s = mapping[instant(b["start"]).replace(tzinfo=None)]
        factor = s["factors"][index]
        prices = [ticks(new + (b[k] - old) * factor, tick) for k in ("open", "high", "low", "close")]
        path.append([b["at"], *prices])
        old, new = b["close"], prices[-1]
        if not target or s["status"] != "ready":
            anchor = None
            continue
        if anchor is None:
            anchor = prices[0]
        move = float(Decimal(str(new)) - Decimal(str(anchor)))
        side = "up" if move > 0 else "down"
        stats["max_"+side] = max(stats["max_"+side], abs(move))
        if abs(move) >= level:
            stats[side] += 1
            stats["first_"+side] = stats["first_"+side] or b["at"]
            anchor = new
    return path, stats


def schedule_runs(symbols, extra):
    rows = []
    for k in GRID:
        rows.append(dict(run_id=f"adaptive-{k}", kind="adaptive", level=k, symbols=symbols))
    for i in range(1, 6):
        for j, scope in enumerate([symbols] + ([[s] for s in symbols] if len(symbols) > 1 else [])):
            rows.append(dict(run_id=f"target-{i}-{j}", kind="target", level=i, symbols=scope))
    for kind in ("gap", "execution"):
        rows.append(dict(run_id=kind, kind=kind, level=2, symbols=symbols))
    for row in extra:
        kind, k = row["kind"], row["level"]
        require(row["symbols"] == symbols and
                ((kind in ("gap", "execution") and k >= 2) or
                 (kind == "adaptive" and k > 1 and k not in GRID)), "invalid extra stress")
        rows.append(row)
    require(len(set(r["run_id"] for r in rows)) == len(rows), "reserved run_id")
    return rows


def manifest(settings, export=False):
    m = normalize(settings)
    assets = {a["symbol"]: a for a in m["assets"]}
    symbols = sorted(assets)
    tasks = schedule_runs(symbols, m["extra"])
    levels = sorted({r["level"] for r in tasks if r["kind"] == "adaptive"})
    markets, plans, missing = defaultdict(list), {}, []
    if not assets:
        missing.append("assets")
    for b in m["bars"]:
        require(b["symbol"] in assets, "unknown bar symbol")
        markets[b["symbol"]].append(b)
    for symbol, asset in assets.items():
        bars = markets[symbol]
        required = "market profile tick point_value timezone mode targets anchor".split()
        if asset.get("mode") == "percent":
            required.extend(["reference_price", "reference_at",])
        if not bars or any(k not in asset for k in required) or (
                asset.get("mode") == "percent" and not m.get("frozen_at")):
            missing.append("market/target "+symbol)
            continue
        require(asset["point_value"] > 0, "point_value")
        if m.get("start") and m.get("end") and not (bars[0]["at"][:10] <= m["start"]
                                                     and bars[-1]["at"][:10] >= m["end"]):
            missing.append("market period "+symbol)
        raw = sessions(bars)
        adaptive = build_plan([dict(r, range_points=r["high"]-r["low"]) for r in raw], levels)
        info = describe(adaptive, levels)
        if any(not g["adaptive"] for g in info["groups"].values()):
            missing.append("adaptive coverage "+symbol)
        try:
            target = schedule(raw, points(asset, m.get("frozen_at")), asset["anchor"])
        except ValueError as e:
            if "no usable" not in str(e):
                raise
            missing.append("target coverage "+symbol)
            continue
        validate_batch(target, [], adaptive)
        plans[symbol] = dict(adaptive=adaptive, target=target, coverage=info)
    context = {k: m.get(k) for k in CONTEXT + ["version", "assets", "regimes", "extra", "portfolio"]}
    if m.get("funding_line") is not None:
        context["funding_line"] = m["funding_line"]
    context["budget"] = {k: m.get("risk_control", {}).get(k) for k in ("budget_status", "budget_pct")}
    plan_id = digest([context, m["bars"], tasks])
    transformed = {}
    for task in tasks:
        hashes, directions, prices = {}, {}, {}
        task["plan_id"] = plan_id
        for s in symbols:
            kind, level = task["kind"], task["level"]
            bars = markets[s]
            if s in plans and s in task["symbols"] and kind in ("target", "adaptive"):
                plan = plans[s][kind]
                t = kind == "target"
                value = plan["targets"][level-1] if t else level
                key = (s, kind, value)
                if key not in transformed:
                    transformed[key] = transform(bars, assets[s], plan, value, t)
                path, stats = transformed[key]
                if t:
                    directions[s] = dict(stats, points=value)
            else:
                path = [[b[k] for k in ("at", "open", "high", "low", "close")] for b in bars]
            hashes[s] = digest(path)
            if export:
                prices[s] = path
        task.update(market_id=digest(hashes), directions=directions)
        if export:
            task["prices"] = prices
    summary = {s: dict(p["coverage"], target_id=p["target"]["plan_id"],
                       targets=p["target"]["targets"], anchor=assets[s]["anchor"]) for s, p in plans.items()}
    return dict(plan_id=plan_id, tasks=tasks, coverage=summary, missing=missing,
                schedules=plans if export else None)
