"""Per-run evidence, independent trade gates and fixed-capital risk."""
import math
from statistics import median

from adaptive import GRID
from paths import ALTERNATIVES
from inputs import instant, require, number, label, boolean, unique, utc
from challenges import apply_challenges, check_frictions, clip, realized
from replays import _manifest

LABELS = ("planned_and_realized_risk", "volatility_adaptation", "reverse_stress",
          "gap_execution_and_compound", "risk_drift")
DD_LIMITS = (10, 15, 20, 25, 30)
CAPITAL_DD = "drawdown_capital_pct"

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


def path_stats(path, capital):
    peak = capital
    dd = cash = 0
    first = None
    hits = {k: {} for k in ("peak", "capital")}
    for at, value in path:
        peak = max(peak, value)
        a, b = (peak-value)*100/peak, (peak-value)*100/capital
        dd, cash = max(dd, a), max(cash, b)
        for key, observed in (("peak", a), ("capital", b)):
            for d in (10, 20, 30):
                if observed >= d:
                    hits[key].setdefault(str(d), at)
        if value <= 0 and first is None:
            first = at
    return dict(drawdown_pct=dd, drawdown_capital_pct=cash, worst=max(dd, cash),
                first_hits=hits, insolvency=first)


def funding_event(path, line, reported=None):
    for when, equity in path:
        if equity <= 0 or (line is not None and equity < line) or when == reported:
            return dict(at=when, equity=equity, line=line,
                        deficit=max(0,line-equity) if line is not None else None)
    if reported:
        return dict(at=reported, equity=None, line=line, deficit=None)
    return None


def replay(row, task, m, missing, veto):
    rid = task["run_id"]
    issues = []
    identity = ("plan_id", "market_id", "symbols", "level", "kind")
    if "parent_id" in task:
        identity += ("parent_id", "cost_multiple", "delay_bars")
        if "variant" in task:
            identity += ("variant",)
        else:
            require("variant" not in row, rid+" unexpected variant")
    for field in identity:
        if field not in row:
            issues.append(field)
        else:
            require(row[field] == task[field], f"{rid}: mismatched {field}")
    if "source" not in row:
        issues.append("source")
    for s, d in task["directions"].items():
        if not d.get("usable",True):
            issues.append(s+" invalid target path")
        for side in ("up", "down"):
            if not d[side]:
                issues.append(s+" "+side)
    if task["kind"] in ("gap", "execution") and row.get("shock", 0) <= 0:
        issues.append("no effective shock")
    if "shortfall" not in row:
        issues.append("funding")
    if row.get("shortfall"):
        veto.append("capital shortfall "+rid)
        if not row.get("first_shortfall_at"):
            issues.append("first_shortfall_at")
    if row.get("first_shortfall_at"):
        require(row.get("shortfall") is True, rid+" contradictory shortfall")
        require(m["start"] <= row["first_shortfall_at"][:10] <= m["end"], rid+" funding time")
    out = dict(task, source=row.get("source"), issues=issues, shortfall=row.get("shortfall"),
               first_shortfall_at=row.get("first_shortfall_at"), shock=row.get("shock"))
    path = row.get("path", [])
    require(isinstance(path, list), rid+" path")
    capital = m["capital"]
    if path:
        path = [(utc(at), number(e, rid+" equity")) for at, e in path]
        require(all(a[0] < b[0] for a, b in zip(path, path[1:])), rid+" path order")
        require(m["start"] <= path[0][0][:10] and path[-1][0][:10] <= m["end"], rid+" period")
        out.update(path_stats(path, capital), net=path[-1][1]-capital)
        out["funding_event"] = funding_event(path, m.get("funding_line"), out["first_shortfall_at"])
        if out["funding_event"]:
            out["shortfall"] = True
            out["first_shortfall_at"] = out["funding_event"]["at"]
            veto.append("capital shortfall "+rid)
        if out["insolvency"]:
            veto.append("equity depleted "+rid)
        if path[-1][0][:10] != m["end"] or path[0][0][:10] != m["start"]:
            issues.append("path coverage")
    else:
        issues.append("drawdown path")
    if "fills" in row:
        require(isinstance(row["fills"], list), rid+" fills")
        fills = unique([[label(i, "fill id"), utc(t), number(p, "fill net"), number(r, "risk", 0),
                         number(f, "fees", 0)] for i,t,p,r,f in row["fills"]], lambda x: x[0])
        require(all(m["start"] <= x[1][:10] <= m["end"] and x[3] > 0 for x in fills), rid+" fill")
        net = math.fsum(x[2] for x in fills)
        out.update(trades=len(fills), max_risk_pct=100*max((x[3] for x in fills), default=0)/capital,
                   closed_net=net, fees=math.fsum(x[4] for x in fills))
        budget = m.get("risk_control", {}).get("budget_pct")
        out["realized"] = realized(fills, capital, budget)
        loss = -math.fsum(min(0, x[2]) for x in fills)
        out["pf"] = math.fsum(max(0, x[2]) for x in fills)/loss if loss else None
        check_frictions(row, task, fills, out, issues)
        if "open_change" not in row:
            issues.append("open_change")
        elif path:
            out["difference"] = out["net"]-net-row["open_change"]
            if abs(out["difference"]) > m["unit"]:
                issues.append("reconciliation")
    else:
        issues.append("fills")
    missing.extend(rid+" "+i for i in issues)
    if out.get("insolvency") or out.get("shortfall"):
        issues.append("capital stop")
    return out


def stage_points(run, baseline, minimum, limit, history, threshold):
    thin = run["trades"] < minimum
    over = run["max_risk_pct"] > limit if limit is not None else None
    retention = clip(run["net"]/baseline) if baseline is not None and baseline > 0 else None
    invalid = run.get("invalid_prices",False)
    g2 = None if retention is None or over is None else 0 if thin or over or invalid else 5*retention
    g3 = None if history is None else (0 if thin or invalid else
          4*clip(1-run["worst"]/threshold)+2*clip(1-history/threshold))
    return dict(thin=thin, over_limit=over, retention=retention, along_path=history, threshold=threshold,
                G2=g2, G3=g3, combined=g2+g3 if None not in (g2,g3) else None)


def aggregate(rows, n, baseline, dd, risk, budget, verified, compounds=()):
    """Single-shock components before the mandatory realized-risk and compound pass."""
    minimum = max(30, (n+4)//5)
    limit = min(3, budget) if budget is not None else None
    risk_rows = [*rows, *compounds]
    peak = max([risk.get("max_pct", 0)] + [r.get("max_risk_pct", 0) for r in risk_rows])
    breach = budget is not None and 0 < budget < peak
    g1 = None
    if breach or budget == 0:
        g1 = 0
    elif budget and risk.get("p95_pct") is not None and all("max_risk_pct" in r for r in risk_rows):
        g1 = (15*(verified is True)+10*(risk["p95_pct"] <= 2)+10*(peak <= 3)+5*(budget <= 3))
    if budget == 0:
        limit = 3
    early, recent = risk.get("early_median_pct"), risk.get("recent_median_pct")
    drift = recent/early if early and recent is not None else None
    g5 = 20*clip(2*(2-drift)) if drift is not None else None
    histories, levels, chosen, crossings = {}, {}, [], {}
    g4 = {"gap": [], "execution": []}
    for row in sorted(rows, key=lambda r: (r["kind"], r["level"], r["run_id"])):
        kind, level = row["kind"], row["level"]
        if kind in ALTERNATIVES:
            row["thin"] = row.get("trades",0)<minimum
            continue
        if kind in g4:
            if not row["issues"] and baseline is not None and baseline > 0:
                row["thin"] = row["trades"] < minimum
                row["G4"] = (0 if row["thin"] else
                             15*clip(row["net"]/baseline)*clip(1-row["drawdown_pct"]/25))
                g4[kind].append(row)
            else:
                g4[kind].append(None)
            continue
        key = (kind, tuple(row["symbols"]))
        past = histories.get(key, dd)
        worst = row.get("worst")
        history = None if None in (past, worst) else max(past, worst)
        histories[key] = history
        crossing = crossings.setdefault(str(key), {"peak": [], "capital": []})
        for name, field in (("peak", "drawdown_pct"), ("capital", CAPITAL_DD)):
            crossing[name].append((row["run_id"], row.get(field)))
        if kind == "adaptive" and level not in GRID:
            continue
        i = GRID.index(level) if kind == "adaptive" else level-1
        bucket = levels.setdefault((kind, i), [])
        if not row["issues"]:
            row.update(stage_points(row, baseline, minimum, limit, history, DD_LIMITS[i]))
        bucket.append(row)
    for (kind, i), group in sorted(levels.items()):
        if any(r.get("combined") is None for r in group):
            continue
        winner = min(group, key=lambda r: (r["combined"], r["run_id"]))
        chosen.append(dict(kind=kind, index=i+1, run_id=winner["run_id"], G2=winner["G2"], G3=winner["G3"],
                           ties=[r["run_id"] for r in group if r["combined"] == winner["combined"]]))
    for values in crossings.values():
        for k, v in values.items():
            values[k] = first_hits(v)
    worst_g4 = {k: min(v, key=lambda r: (r["G4"], r["run_id"]))["run_id"]
                for k, v in g4.items() if v and all(v)}
    scores = dict(G1=g1, G2=None, G3=None, G4=None, G5=g5)
    if len(chosen) == 10:
        for k in ("G2", "G3"):
            scores[k] = math.fsum(r[k] for r in chosen)
    elif len(levels)==10 and all(len(v)==1 and v[0].get("G3") is not None for v in levels.values()):
        scores["G3"] = math.fsum(v[0]["G3"] for v in levels.values())
    if len(worst_g4) == 2:
        scores["G4"] = math.fsum(min(r["G4"] for r in v) for v in g4.values())
    return dict(scores=scores, runs=rows, selected=chosen, worst_g4=worst_g4, minimum=minimum,
                max_risk_pct=peak, max_stress_dd=max(
                    (r.get("drawdown_pct" if r["kind"] in ("gap","execution") else "worst", 0)
                     for r in rows), default=0),
                drift=drift, breach=breach, budget_pct=budget, limit_pct=limit, limit_verified=verified,
                first_crossings=crossings, baseline_risk=risk)


def assess(m, base, missing, veto, plan=None):
    config = m.get("risk_control", {})
    status = config.get("budget_status")
    require(status in (None, "declared", "none"), "budget_status")
    budget = config.get("budget_pct")
    if budget is not None:
        require(number(budget, "budget_pct") > 0 and status == "declared", "budget declaration")
    if status == "none":
        budget = 0
    if budget is None:
        missing.append("budget evidence")
    verified = config.get("limit_verified")
    if verified is not None:
        boolean(verified, "limit_verified")
        if not config.get("limit_source"):
            verified = None
        else:
            label(config["limit_source"], "limit_source")
    current = config.get("current_multiple")
    if current is None:
        missing.append("current_multiple")
    else:
        number(current, "current_multiple", 0)
    if plan is None:
        plan = _manifest(m)
    missing.extend(plan["missing"])
    absent = [key for key in plan["missing"] if key == "fitted" or key.endswith(" perturbations")]
    if absent and any(t.get("plan_id") and t["plan_id"] != plan["plan_id"]
                      for t in m["scenarios"] + m["challenges"]):
        raise ValueError("mismatched plan_id, missing "+", ".join(absent)+". Restore the registration first.")

    def verify_set(name, tasks):
        supplied = {r["run_id"]: r for r in m[name]}
        rows = []
        for task in tasks:
            rid = task["run_id"]
            row = supplied.pop(rid, None)
            if row is None or any(m.get(k) is None for k in ("start", "end", "capital", "unit")):
                missing.append(rid)
                rows.append(dict(task, issues=["missing replay"]))
            else:
                checked = replay(row, task, m, missing, veto)
                parent = task.get("parent_id",rid)
                tag = "walk" if plan["plan_id"]==plan["walk_plan_id"] else "fixed"
                details = plan.get("price_checks",{}).get(parent,{})
                checked["price_checks"] = {s:stats[tag] for s,stats in details.items()}
                checked["invalid_prices"] = any(v["nonpositive"] for v in checked["price_checks"].values())
                if not base.get("trades"):
                    checked["issues"].append("baseline trade count")
                rows.append(checked)
        require(not supplied, f"unregistered runs {list(supplied)}")
        return rows

    rows = verify_set("scenarios", plan["tasks"])
    challenges = verify_set("challenges", plan["challenges"])
    compounds = [r for r in challenges if r["kind"] == "compound"]
    result = aggregate(rows, base.get("trades", 0), base.get("net"), base.get("worst"),
                       base.get("risk_control", {}), budget, verified, compounds)
    if result["drift"] is None:
        missing.append("risk thirds")
    if not base.get("trades"):
        result["minimum"] = None
    active = [r["level"] for r in rows if r["kind"]=="adaptive" and not r["issues"] and not r.get("invalid_prices") and
              r.get("trades",0)>=(result["minimum"] or 30)]
    for c in plan["coverage"].values():
        c["range_limit"] = max((v["minimum"] for v in c["levels"] if v["level"] in active), default=1)
    bound = min((c["range_limit"] for c in plan["coverage"].values()), default=1)
    result.update(plan_id=plan["plan_id"], coverage=plan["coverage"], current_multiple=current,
                  range_limit=bound, current_outside=current is not None and current > bound,
                  complete=sum(not r["issues"] for r in rows), required=len(rows))
    apply_challenges(m, base, result, challenges, missing)
    return result
