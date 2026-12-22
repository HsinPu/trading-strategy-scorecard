"""Scorecard 4.1 policy. Derive measurements from the registered engine evidence."""
import math

from inputs import label, number, require


def clip(x):
    return max(0, min(1, x))


def selection_audit(m, b, missing):
    """Statistical correction and feedback from repeated selection are separate."""
    audit = m.get("selection_audit") or {}
    absent = [k for k in ("rounds", "walk_reused", "stress_reused", "trials", "source")
              if audit.get(k) is None]
    missing.extend("selection_audit."+k for k in absent)
    if b.get("trials_k") is not None and audit.get("trials") is not None:
        require(b["trials_k"] == audit["trials"], "selection_audit.trials disagrees with candidates")
    result = dict(audit, factor=None, history_discount=None, stress_discount=None)
    if not absent:
        repeated = audit["rounds"] >= 2 or audit["walk_reused"]
        history, stress = .25 * repeated, .25 * audit["stress_reused"]
        result.update(history_discount=history, stress_discount=stress, factor=1-history-stress)
    return result


def realized(fills, capital, budget):
    """Use the actual fee-adjusted loss and the positive ex-ante risk of each fill."""
    limit = capital * budget / 100 if budget else None
    n = len(fills)
    plan = sum(-t[2] > t[3] for t in fills)
    over = sum(-t[2] > limit for t in fills) if limit else None
    worst = min((t for t in fills if t[2] < 0), key=lambda t: (t[2], t[0]), default=None)
    loss = -worst[2] if worst else 0
    return dict(trades=n, over_plan=plan, over_budget=over, budget=limit,
                plan_rate=plan/n if n else None, budget_rate=over/n if n and limit else None,
                maximum_loss=loss, maximum_loss_pct=100*loss/capital,
                budget_multiple=loss/limit if limit and n else None,
                worst_fill=(dict(trade_id=worst[0], at=worst[1], loss=loss, risk=worst[3])
                            if worst else None))


def check_frictions(row, task, fills, out, issues):
    """Check per-fill total costs and separately reported realized entry and exit lags."""
    rid = task["run_id"]
    if task["kind"] != "compound":
        require("frictions" not in row, rid+" unexpected frictions")
        return
    if "frictions" not in row:
        issues.append("frictions")
        return
    records = row["frictions"]
    require(isinstance(records, list), rid+" frictions")
    by_id = {t[0]:t for t in fills}
    seen = set()
    base, paid = [], []
    for record in records:
        require(isinstance(record, list) and len(record)==5, rid+" friction shape")
        tid, cost, actual, entry, exit_ = record
        label(tid, "friction id")
        require(tid in by_id and tid not in seen, rid+" duplicate or foreign friction id")
        seen.add(tid)
        number(cost, "original all-in cost", 0)
        number(actual, "stressed all-in cost", 0)
        require(type(entry) is int and type(exit_) is int and
                entry == exit_ == task["delay_bars"], rid+" delay on both legs")
        require(cost > 0 and actual >= by_id[tid][4] and
                math.isclose(actual, cost*task["cost_multiple"], rel_tol=1e-10, abs_tol=1e-9),
                rid+" all-in cost mismatch")
        base.append(cost)
        paid.append(actual)
    if seen != set(by_id):
        issues.append("friction coverage")
    out["friction_summary"] = dict(checked=len(seen), original=math.fsum(base),
                                   stressed=math.fsum(paid), delay_each_leg=task["delay_bars"])


def actual_risk(m, b, g, compounds):
    budget = g["budget_pct"]
    base = None
    if b.get("trades") and m.get("capital"):
        fills = [(t["trade_id"], t["exit_at"], t["pnl"], t["risk"]) for t in m["trades"]]
        base = realized(fills, m["capital"], budget)
    accounts = {"baseline":base}
    accounts.update({r["run_id"]:r.get("realized") if not r["issues"] else None
                     for r in g["runs"] + compounds})
    before = g["scores"]["G1"]
    active = {k:v for k,v in accounts.items() if v and v["trades"]}
    details = dict(baseline=base, planned_points=before, factor=None, worst={},
                   complete=all(v is not None for v in accounts.values()))
    if budget and active:
        for field in ("plan_rate", "budget_rate", "budget_multiple"):
            key = min(active, key=lambda k:(-active[k][field], k))
            details["worst"][field] = dict(run_id=key, value=active[key][field])
        worst = details["worst"]
        if details["complete"]:
            details["factor"] = (.5 + .125*(1-worst["plan_rate"]["value"])
                                 + .125*(1-worst["budget_rate"]["value"])
                                 + .25*clip(2-worst["budget_multiple"]["value"]))
    g["actual_risk"] = details
    g["scores"]["G1"] = (0 if before == 0 else None if before is None or details["factor"] is None
                          else before*details["factor"])


def sensitivity(m, b, g, variants, missing):
    """Each perturbation is paired with the unchanged model on the identical market."""
    registered = {v["variant"]:v for v in m["perturbations"]}
    observed = {v["variant"]:v for v in m["stress"] if v["kind"] == "parameter"}
    require(not set(observed)-set(registered), "unregistered parameter result")
    parents = {r["run_id"]:r for r in g["runs"]}
    parents["baseline"] = b
    regular = {r["variant"]:r for r in variants if r["parent_id"] == "baseline"}
    groups = {"regular":[], "extreme":[]}
    for row in variants:
        key, parent_id = row["variant"], row["parent_id"]
        root = parent_id == "baseline"
        group = groups["regular" if root else "extreme"]
        parent, reference = parents[parent_id], regular[key]
        row["scope"] = registered[key]["scope"]
        if root:
            reported = observed.get(key, {})
            if reported.get("net") is None or not reported.get("source"):
                missing.append("regular parameter "+key)
                row["issues"].append("regular parameter result")
            elif "net" in row:
                require(abs(reported["net"]-row["net"]) <= m["unit"], "parameter net mismatch "+key)
                if row.get("pf") is not None and reported.get("pf") is not None:
                    require(math.isclose(reported["pf"], row["pf"], rel_tol=1e-6, abs_tol=1e-8),
                            "parameter PF mismatch "+key)
        if (row["issues"] or reference["issues"] or parent.get("issues") or
                parent.get("net") is None or "trades" not in parent or g["minimum"] is None):
            group.append(None)
            continue
        minimum = g["minimum"] if root else max(30, (reference["trades"]+4)//5)
        thin = row["trades"] < minimum or parent["trades"] < g["minimum"]
        net = parent["net"]
        deviation = 100*abs(row["net"]/net-1) if net > 0 else None
        disqualified = thin or net <= 0 or row["net"] <= 0 or row.get("invalid_prices",False)
        row.update(parent_net=net, minimum=minimum, thin=thin, deviation_pct=deviation,
                   zero_component=disqualified)
        group.append(row)
    result = {}
    for name, group in groups.items():
        detail = dict(required=len(group), complete=sum(r is not None for r in group),
                      worst_pct=None, worst_run=None, zero_component=None)
        if group and all(group):
            losing = [r for r in group if r["zero_component"]]
            valid = [r for r in group if r["deviation_pct"] is not None]
            if valid:
                worst = min(valid, key=lambda r: (-r["deviation_pct"], r["run_id"]))
                detail.update(worst_pct=worst["deviation_pct"], worst_run=worst["run_id"],
                              variant=worst["variant"], parent_id=worst["parent_id"])
            detail.update(zero_component=bool(losing), zero_runs=[r["run_id"] for r in losing])
        result[name] = detail
    b["sensitivity"] = result


def compound_points(g, b, compounds):
    """Worst account per class. Ordinary gap/execution retain their peak-DD rule."""
    parents = {r["run_id"]:r for r in g["runs"]}
    net = b.get("net")
    categories = {k:[] for k in ("gap", "execution", "compound_adaptive", "compound_target")}
    for r in g["runs"]:
        if r["kind"] in ("gap", "execution"):
            if r.get("G4") is not None:
                r["G4"] /= 2
            categories[r["kind"]].append(r)
    for r in compounds:
        group = "compound_"+parents[r["parent_id"]]["kind"]
        categories[group].append(r)
        if not r["issues"] and net is not None and net > 0 and g["minimum"] is not None:
            thin = r["trades"] < g["minimum"]
            retention = clip(r["net"]/net)
            r.update(thin=thin, retention=retention,
                     G4=0 if thin or r.get("invalid_prices") else 7.5*retention*clip(1-r["worst"]/25))
    chosen = {}
    for k, rows in categories.items():
        if rows and all(r.get("G4") is not None for r in rows):
            chosen[k] = min(rows, key=lambda r:(r["G4"], r["run_id"]))
    g["worst_g4"] = {k:r["run_id"] for k,r in chosen.items()}
    g["g4_points"] = {k:r["G4"] for k,r in chosen.items()}
    g["scores"]["G4"] = math.fsum(g["g4_points"].values()) if len(chosen)==4 else None


def apply_challenges(m, b, g, rows, missing):
    variants = [r for r in rows if r["kind"]=="parameter"]
    compounds = [r for r in rows if r["kind"]=="compound"]
    sensitivity(m, b, g, variants, missing)
    actual_risk(m, b, g, compounds)
    compound_points(g, b, compounds)
    g["max_stress_dd"] = max([g["max_stress_dd"]] + [r.get("worst", 0) for r in rows])
    g["challenge_required"] = len(rows)
    g["challenge_complete"] = sum(not r["issues"] for r in rows)
    g["total_required"] = g["required"] + g["challenge_required"]
    g["total_complete"] = g["complete"] + g["challenge_complete"]
    g["challenges"] = rows
