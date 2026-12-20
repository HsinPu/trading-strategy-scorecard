"""Layer G. Pure policy on trade evidence and external engine reruns."""
import math
from statistics import median
from target import validate_batch
from adaptive import GRID, describe, validate_plan
from margin import EXPOSURES, check_exposures, margin_screen, validate_margin

LABELS = ("initial_risk_limit", "volatility_adaptation", "reverse_stress",
          "gap_and_execution", "risk_drift")
FIELDS = ("budget_pct", "limit_verified", "p95_pct", "max_pct",
          "early_median_pct", "recent_median_pct", "current_multiple", "scenarios")
COLUMNS = ("kind", "multiple", "drawdown_pct", "net", "trades", "max_risk_pct",
           "capital_shortfall")
DD_LIMITS = (10, 20, 30, 30, 30)
CAPITAL_DD = "drawdown_capital_pct"
COVERAGE_ITEMS = 6 + len(GRID) + 2 + 1 + len(GRID)


def validate_capital_dd(capital):
    if capital is None:
        return
    if not finite(capital) or capital < 0:
        raise ValueError("drawdown_capital_pct must be finite and nonnegative")


def check_drawdowns(peak, capital):
    # Compare the two maxima only for scoreable cases, after the insolvency veto.
    if capital is not None and ((peak == 0) != (capital == 0) or capital + 1e-9 < peak):
        raise ValueError("capital drawdown inconsistent with peak drawdown")


def first_hits(path):
    return {str(d): next((x for x, dd in path if dd is not None and dd >= d), None)
            for d in (10, 20, 30)}


def trade_risk(dates, risks, pnl, capital):
    """Use a fixed denominator. Never infer a programmatic limit from a sample."""
    def pct(x):
        return 100 * x / capital

    def describe(a):
        a = sorted(a)
        return dict(p95_pct=pct(a[math.ceil(.95 * len(a)) - 1]), max_pct=pct(a[-1]))

    n = len(risks) // 3
    data = describe(risks)
    data.update(early_median_pct=pct(median(risks[:n])) if n >= 10 else None,
                recent_median_pct=pct(median(risks[-n:])) if n >= 10 else None)
    years = {}
    for d, risk, profit in zip(dates, risks, pnl):
        a, b = years.setdefault(str(d.year), ([], []))
        a.append(risk)
        b.append(profit)
    annual = {}
    for y, (a, b) in years.items():
        annual[y] = dict(**describe(a), trades=len(a), median_pct=pct(median(a)),
                         net=sum(b), without_best=sum(b) - max(b),
                         without_top3=sum(sorted(b)[:-3]) if len(b) > 3 else None)
    return data, dict(annual=annual, window_trades=n, capital=capital,
                      max_loss_pct=pct(max(0, -min(pnl))),
                      losses_over_risk=sum(-p > r for p, r in zip(pnl, risks)))


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def validate_risk(r):
    if r is None:
        return
    if not isinstance(r, dict) or set(r).difference(FIELDS, (CAPITAL_DD, "margin_stress", "volatility_plan", "target_plan", "target_runs")):
        raise ValueError("risk_control must be an object with supported keys")
    validate_capital_dd(r.get(CAPITAL_DD))
    validate_margin(r.get("margin_stress"), finite)
    for k in FIELDS:
        v = r.get(k)
        if v is None or k == "scenarios":
            continue
        if k == "limit_verified":
            if type(v) is not bool:
                raise ValueError("limit_verified expects boolean or null")
        elif not finite(v) or v <= 0:
            raise ValueError(f"{k} must be positive and finite")
    for k in ("p95_pct", "early_median_pct", "recent_median_pct"):
        if (r.get(k) or 0) > (r.get("max_pct") or math.inf):
            raise ValueError(f"{k} exceeds max_pct")
    scenarios = r.get("scenarios")
    if scenarios is None:
        scenarios = []
    if not isinstance(scenarios, list):
        raise ValueError("scenarios expects a list")
    seen = set()
    for row in scenarios:
        if not isinstance(row, dict) or set(row) - {CAPITAL_DD, *EXPOSURES, "plan_id"} != set(COLUMNS):
            raise ValueError(f"scenario requires {COLUMNS}")
        if row["kind"] not in ("volatility", "gap", "execution"):
            raise ValueError("unknown scenario kind")
        if any(not finite(row[k]) for k in COLUMNS[1:-1]):
            raise ValueError("scenario requires finite numbers")
        validate_capital_dd(row.get(CAPITAL_DD))
        key = row["kind"], row["multiple"]
        if key in seen or row["multiple"] <= 1:
            raise ValueError("use distinct (kind, multiple) with multiple > 1")
        seen.add(key)
        check_result(row)

    validate_plan(r.get("volatility_plan"), scenarios)
    validate_batch(r.get("target_plan"), r.get("target_runs"), r.get("volatility_plan"))
    for row in r.get("target_runs") or []:
        if not all(finite(row[k]) for k in ("drawdown_pct", CAPITAL_DD, "max_risk_pct", "net")):
            raise ValueError("target rerun requires both drawdowns, risk and net")
        validate_capital_dd(row[CAPITAL_DD])
        check_result(row)
        if row["trades"] == 0 and row[CAPITAL_DD]:
            raise ValueError("capital drawdown without target trades")


def check_result(row):
    if type(row["capital_shortfall"]) is not bool:
        raise ValueError("capital_shortfall must be boolean")
    n = row["trades"]
    if type(n) is not int or n < 0 or min(row["drawdown_pct"], row["max_risk_pct"]) < 0:
        raise ValueError("invalid scenario count, drawdown or risk")
    if (n == 0 and (row["net"] or row["max_risk_pct"] or row["drawdown_pct"])) or (
            n > 0 and row["max_risk_pct"] == 0):
        raise ValueError("scenario inconsistent with trade count")
    check_exposures(row, finite, active=n > 0)
    if row["net"] < 0 and not row["drawdown_pct"]:
        raise ValueError("loss with zero drawdown")


def shortfalls(m):
    rows = (m.get("risk_control") or {}).get("scenarios") or []
    failures = [f"{s['kind']}@{s['multiple']:g}x" for s in rows
            if s["capital_shortfall"] or s["drawdown_pct"] >= 100]
    for s in (m.get("risk_control") or {}).get("target_runs") or []:
        if s["capital_shortfall"] or s["drawdown_pct"] >= 100:
            failures.append(f"target@{s['target_points']:g}pt")
    return failures


def target_assessment(m, r, limit, margin, caps, notes, missing):
    plan = r.get("target_plan")
    if plan is None:
        return None
    levels = plan["targets"]
    grid = {s["target_points"]: s for s in r["target_runs"]}
    active = [t for t in levels if t in grid and grid[t]["trades"]]
    # Zero labels the baseline here. Levels are absolute points, never multipliers.
    peak = [(0, m["max_drawdown_pct"])] + [(t, grid[t]["drawdown_pct"]) for t in active]
    cash = [(0, r.get(CAPITAL_DD))] + [(t, grid[t].get(CAPITAL_DD)) for t in active]
    first = first_hits(peak)
    first_cash = first_hits(cash)
    risk_pass, dd_pass, observations, over_limit = [], [], [], []
    complete = r.get(CAPITAL_DD) is not None
    ready = [item for item in plan["sessions"] if item["status"] == "ready"]
    projected, no_leverage = [], []
    for i, (t, threshold) in enumerate(zip(levels, DD_LIMITS)):
        s = grid.get(t)
        factors = [item["factors"][i] for item in ready]
        item = dict(target_points=t, minimum=min(factors), median=median(factors),
                    maximum=max(factors), threshold_pct=threshold)
        observations.append(item)
        issues = item["issues"] = []
        if not s:
            missing.append(f"target@{t:g}pt")
            issues.append("missing")
            complete = False
            if margin:
                no_leverage.append(t)
            continue
        item.update({k: v for k, v in s.items() if k != "plan_id"})
        if not s["up_moves"]:
            issues.append("up_unreached")
        if not s["down_moves"]:
            issues.append("down_unreached")
        if not s["trades"]:
            issues.append("inactive")
        elif 5 * s["trades"] < m["trades"]:
            issues.append("low_participation")
        observed = not issues
        complete = complete and observed
        if s["net"] <= 0:
            issues.append("nonpositive_net")
        if s["max_risk_pct"] > limit:
            issues.append("risk_limit")
            over_limit.append(t)
        if observed and s["net"] > 0 and s["max_risk_pct"] <= limit:
            risk_pass.append(t)
        if max(s["drawdown_pct"], s[CAPITAL_DD]) >= threshold:
            issues.append("drawdown_limit")
        if complete and all(h[str(threshold)] is None or h[str(threshold)] > t
                            for h in (first, first_cash)):
            dd_pass.append(t)
        for bound, grade in ((25, "B"), (40, "C"), (60, "D")):
            if max(s["drawdown_pct"], s[CAPITAL_DD]) > bound:
                caps[f"target drawdown > {bound}%"] = grade
        if margin:
            if not s["trades"] or s.get("entry_leverage") is None:
                no_leverage.append(t)
            elif margin["initial_rate_pct"] is not None:
                entry = s["entry_leverage"] * margin["initial_rate_pct"]
                held = s["holding_leverage"] * margin["maintenance_rate_pct"]
                if not all(map(finite, (entry, held))):
                    raise ValueError("target margin utilization overflow")
                item.update(initial_pct=entry, maintenance_pct=held)
                if max(entry, held) > 100 + 1e-9:
                    projected.append(t)
                    issues.append("projected_margin")
    if margin:
        margin["target_over_capacity"] = projected
        margin["target_missing"] = no_leverage
        if projected:
            margin["passed"] = False
            caps["projected target margin exceeds equity"] = "C"
            notes.append(f"Projected margin above equity at point targets {projected}.")
        if no_leverage:
            caps["target margin stress incomplete"] = "B+"
            notes.append(f"Missing target margin evidence at {no_leverage}.")
            if margin["passed"] is True:
                margin["passed"] = None
    if not complete:
        caps["target evidence incomplete"] = "B+"
        notes.append("Target evidence incomplete. Check both directions and participation.")
    if len(risk_pass) < len(levels) or len(dd_pass) < len(levels):
        notes.append("Target stress checkpoints failed. Review the point targets separately.")
    return dict(plan_id=plan["plan_id"], anchor=plan["anchor"], method=plan["method"],
                targets=levels, warmup=sum(x["status"] == "warmup" for x in plan["sessions"]),
                flat=sum(x["status"] == "flat" for x in plan["sessions"]),
                calibrated=len(ready), observations=observations,
                g2_pass=risk_pass, g3_pass=dd_pass, over_limit=over_limit,
                first_hit_points=first, first_capital_hit_points=first_cash)


def assess(m):
    r = m.get("risk_control") or {}
    scenarios = r.get("scenarios") or []
    check_drawdowns(m["max_drawdown_pct"], r.get(CAPITAL_DD))
    targets = r.get("target_runs") or []
    for s in scenarios + targets:
        check_drawdowns(s["drawdown_pct"], s.get(CAPITAL_DD))
    grid = {s["multiple"]: s for s in scenarios if s["kind"] == "volatility"}
    missing, notes, caps = [], [], {}
    for k in FIELDS[:6]:
        if r.get(k) is None:
            missing.append("risk_control." + k)
    for x in GRID:
        if x not in grid:
            missing.append(f"volatility@{x}x")
    # A zero-trade run shows no exposure but cannot establish resilience.
    active = sorted(x for x, s in grid.items() if s["trades"])
    inactive = [f"{s['kind']}@{s['multiple']:g}x" for s in scenarios if not s["trades"]]
    if inactive:
        notes.append("No trades in stress tests: " + ", ".join(inactive))
    thin = [f"{s['kind']}@{s['multiple']:g}x" for s in scenarios
            if 0 < 5 * s["trades"] < m["trades"]]
    if thin:
        notes.append("Below 20% of baseline trade count: " + ", ".join(thin))
    adverse = [f"{s['kind']}@{s['multiple']:g}x" for s in scenarios if s["trades"] and
               (s["net"] <= 0 or (max(s["drawdown_pct"], s.get(CAPITAL_DD) or 0) > 30
                if s["kind"] == "volatility" else s["drawdown_pct"] > 25))]
    if adverse:
        notes.append("Nonpositive net or excessive stress drawdown: " + ", ".join(adverse))
    budget = r.get("budget_pct")
    peak = max([r.get("max_pct") or 0] + [s["max_risk_pct"] for s in scenarios + targets])
    breach = bool(budget and peak > budget)
    if not r.get("limit_verified"):
        caps["risk limit unverified"] = "B+"
    if peak > 3:
        caps["peak risk > 3%"] = "B+"
    if peak > 5 or breach:
        caps["risk over budget or 5%"] = "B"
    if peak > 10:
        caps["peak risk > 10%"] = "C"
    if peak > 20:
        caps["peak risk > 20%"] = "D"
    if breach:
        notes.append("Observed initial risk exceeds the declared budget. Recheck the limit.")
    g1 = 0
    if budget and r.get("max_pct") and r.get("p95_pct") and not breach:
        g1 = (int(r.get("limit_verified") is True) + int(r["p95_pct"] <= 2)
              + int(peak <= 3) + int(budget <= 3)) / 4

    def profitable(s):
        return int(5 * s["trades"] >= m["trades"] and s["net"] > 0)

    # G2 scores each core rerun independently. A larger user budget never relaxes 3%.
    limit = min(3, budget) if budget is not None else 3
    over = sorted(x for x in active if grid[x]["max_risk_pct"] > limit)
    if over:
        notes.append(f"Initial risk above {limit:g}% at " + ", ".join(f"{x:g}x" for x in over))
    g2_pass = [x for x in GRID if x in grid and x not in over and profitable(grid[x])]
    g2 = len(g2_pass) / len(GRID)

    # G3 requires both drawdown series. Preserve the original high-water diagnostics.
    path = [(1, m["max_drawdown_pct"])] + [(x, grid[x]["drawdown_pct"]) for x in active]
    cash_path = [(1, r.get(CAPITAL_DD))] + [(x, grid[x].get(CAPITAL_DD)) for x in active]
    first, cash_first = first_hits(path), first_hits(cash_path)
    if r.get(CAPITAL_DD) is None:
        missing.append("risk_control." + CAPITAL_DD)
    for x in GRID:
        if grid.get(x, {}).get(CAPITAL_DD) is None:
            missing.append(f"volatility@{x}x.{CAPITAL_DD}")
    unknown = [x for x, dd in cash_path if dd is None]
    if any(x != 1 and x not in GRID for x in unknown):
        notes.append("Additional volatility observations lack capital drawdown.")
    g3_pass = []
    for threshold, stop in zip(DD_LIMITS, GRID):
        d = str(threshold)
        complete = all(x in active and 5 * grid[x]["trades"] >= m["trades"]
                       for x in GRID if x <= stop)
        below = all(hits[d] is None or hits[d] > stop for hits in (first, cash_first))
        if complete and below and not any(x <= stop for x in unknown):
            g3_pass.append(stop)
    g3 = len(g3_pass) / len(GRID)
    for x, s in grid.items():
        worst = max(s["drawdown_pct"], s.get(CAPITAL_DD) or 0)
        for threshold, grade in ((25, "B"), (40, "C"), (60, "D")):
            if worst > threshold:
                caps[f"volatility drawdown > {threshold}%"] = grade
    margin = margin_screen(m["profile"], r, grid, GRID)
    if margin:
        if margin["missing"]:
            caps["margin stress incomplete"] = "B+"
            notes.append("Missing margin evidence: " + ", ".join(margin["missing"]))
        if margin["over_capacity"]:
            caps["projected margin exceeds equity"] = "C"
            notes.append("Projected margin above equity at " +
                         ", ".join(f"{x:g}x" for x in margin["over_capacity"]))
    point_test = target_assessment(m, r, limit, margin, caps, notes, missing)
    if point_test is not None:
        # Each of the two grids receives half of G2 and G3.
        g2 = (g2 + len(point_test["g2_pass"]) / len(GRID)) / 2
        g3 = (g3 + len(point_test["g3_pass"]) / len(GRID)) / 2
    for k in ("gap", "execution"):
        if not any(s["kind"] == k and s["multiple"] >= 2 for s in scenarios):
            missing.append(k + "@>=2x")

    def survived(kind):
        tests = [s for s in scenarios if s["kind"] == kind]
        return bool(any(s["multiple"] >= 2 for s in tests)
                    and all(profitable(s) and s["drawdown_pct"] <= 25 for s in tests))

    g4 = (survived("gap") + survived("execution")) / 2
    early, recent = r.get("early_median_pct"), r.get("recent_median_pct")
    drift = recent / early if early and recent else None
    if drift is not None and not math.isfinite(drift):
        raise ValueError("risk drift overflow")
    g5 = 0 if drift is None or drift > 2 else .5 if drift > 1.5 else 1
    if drift is not None and drift > 2:
        notes.append("Recent median risk exceeds twice the early median. Revalidate exposure.")
    current = r.get("current_multiple")
    schedule = describe(r.get("volatility_plan"), active)
    if any(not group["adaptive"] for group in schedule.get("groups", {}).values()):
        notes.append("No adaptive observations for at least one session type. Extend the history.")
    beyond = bool(current and current > schedule["range_limit"])
    if beyond:
        notes.append("Current volatility exceeds the active test range. Revalidate.")
        caps["volatility outside test range"] = "B"
    if missing:
        caps["stress evidence incomplete"] = "B+"
    ratios = dict(G1=g1, G2=g2, G3=g3, G4=g4, G5=g5)
    report = dict(target_stress=point_test, volatility_schedule=schedule, required_multiples=list(GRID), g2_pass=g2_pass, g3_pass=g3_pass,
                  margin_stress=margin, first_hit_multiple=first, first_capital_hit_multiple=cash_first,
                  missing_capital_multiples=unknown, volatility_risk_limit_pct=limit,
                  volatility_over_limit=over, tested_multiples=sorted(grid),
                  active_multiples=active, inactive=inactive, low_participation=thin,
                  adverse=adverse, risk_drift=drift, peak_risk_pct=peak or None,
                  budget_breached=breach if budget and (r.get("max_pct") or breach) else None,
                  current_multiple=current, outside_range=beyond if current else None,
                  revalidation_required=bool(missing or notes or caps), missing=missing)
    return ratios, report, caps, notes
