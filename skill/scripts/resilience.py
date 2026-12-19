"""Layer G. Pure policy on trade evidence and external engine reruns."""
import math
from statistics import median

LABELS = ("initial_risk_limit", "volatility_adaptation", "reverse_stress",
          "gap_and_execution", "risk_drift")
FIELDS = ("budget_pct", "limit_verified", "p95_pct", "max_pct",
          "early_median_pct", "recent_median_pct", "current_multiple", "scenarios")
COLUMNS = ("kind", "multiple", "drawdown_pct", "net", "trades", "max_risk_pct",
           "capital_shortfall")
GRID = (1.5, 2, 3)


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
    if not isinstance(r, dict) or set(r).difference(FIELDS):
        raise ValueError("risk_control must be an object with supported keys")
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
        return
    if not isinstance(scenarios, list):
        raise ValueError("scenarios expects a list")
    seen = set()
    for row in scenarios:
        if not isinstance(row, dict) or set(row) != set(COLUMNS):
            raise ValueError(f"scenario requires {COLUMNS}")
        if row["kind"] not in ("volatility", "gap", "execution"):
            raise ValueError("unknown scenario kind")
        if any(not finite(row[k]) for k in COLUMNS[1:-1]):
            raise ValueError("scenario requires finite numbers")
        key = row["kind"], row["multiple"]
        if key in seen or row["multiple"] <= 1:
            raise ValueError("use distinct (kind, multiple) with multiple > 1")
        seen.add(key)
        if type(row["capital_shortfall"]) is not bool:
            raise ValueError("capital_shortfall must be boolean")
        n = row["trades"]
        if type(n) is not int or n < 0 or min(row["drawdown_pct"], row["max_risk_pct"]) < 0:
            raise ValueError("invalid scenario count, drawdown or risk")
        if (n == 0 and (row["net"] or row["max_risk_pct"] or row["drawdown_pct"])) or (
                n > 0 and row["max_risk_pct"] == 0):
            raise ValueError("scenario inconsistent with trade count")
        if row["net"] < 0 and not row["drawdown_pct"]:
            raise ValueError("loss with zero drawdown")


def shortfalls(m):
    rows = (m.get("risk_control") or {}).get("scenarios") or []
    return [f"{s['kind']}@{s['multiple']:g}x" for s in rows
            if s["capital_shortfall"] or s["drawdown_pct"] >= 100]


def assess(m):
    r = m.get("risk_control") or {}
    scenarios = r.get("scenarios") or []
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
               (s["net"] <= 0 or s["drawdown_pct"] > (30 if s["kind"] == "volatility" else 25))]
    if adverse:
        notes.append("Nonpositive net or excessive stress drawdown: " + ", ".join(adverse))
    budget = r.get("budget_pct")
    peak = max([r.get("max_pct") or 0] + [s["max_risk_pct"] for s in scenarios])
    breach = bool(budget and peak > budget)
    if not r.get("limit_verified"):
        caps["risk limit unverified"] = "B+"
    if peak > 3:
        caps["peak risk > 3%"] = "B+"
    if peak > 5 or breach:
        caps["risk over budget or 5%"] = "B"
    if breach:
        notes.append("Observed initial risk exceeds the declared budget. Recheck the limit.")
    g1 = 0
    if budget and r.get("max_pct") and r.get("p95_pct") and not breach:
        g1 = (int(r.get("limit_verified") is True) + int(r["p95_pct"] <= 2)
              + int(peak <= 3) + int(budget <= 3)) / 4

    def profitable(s):
        return int(5 * s["trades"] >= m["trades"] and s["net"] > 0)

    g2 = sum(profitable(grid[x]) for x in GRID if x in grid) / len(GRID)
    # Keep the first observed crossing. No interpolation or monotonicity assumption.
    path = [(1, m["max_drawdown_pct"])] + [(x, grid[x]["drawdown_pct"]) for x in active]
    first = {str(d): next((x for x, dd in path if dd >= d), None) for d in (10, 20, 30)}
    g3 = sum(all(x in active and 5 * grid[x]["trades"] >= m["trades"]
                 for x in GRID if x <= stop)
             and (first[str(d)] is None or first[str(d)] > stop)
             for d, stop in zip((10, 20, 30), GRID)) / 3
    for x, s in grid.items():
        if x <= 2 and s["drawdown_pct"] > 25:
            caps["volatility <= 2x drawdown > 25%"] = "B"
        if x <= 2 and s["drawdown_pct"] > 40:
            caps["volatility <= 2x drawdown > 40%"] = "C"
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
    beyond = bool(current and current > max(active, default=1))
    if beyond:
        notes.append("Current volatility exceeds the active test range. Revalidate.")
        caps["volatility outside test range"] = "B+"
    if missing:
        caps["stress evidence incomplete"] = "B+"
    ratios = dict(G1=g1, G2=g2, G3=g3, G4=g4, G5=g5)
    report = dict(first_hit_multiple=first, tested_multiples=sorted(grid),
                  active_multiples=active, inactive=inactive, low_participation=thin,
                  adverse=adverse, risk_drift=drift, peak_risk_pct=peak or None,
                  budget_breached=breach if budget and (r.get("max_pct") or breach) else None,
                  current_multiple=current, outside_range=beyond if current else None,
                  revalidation_required=bool(missing or notes or caps), missing=missing)
    return ratios, report, caps, notes
