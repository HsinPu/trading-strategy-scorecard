"""Reconstruct the unlevered evidence ledger and validation cohorts."""
import math
from datetime import date, timedelta
from statistics import fmean, stdev

from analytics import YEAR, equity_metrics, selection, simulate, streak, walk
from inputs import instant, require, number, label
from resilience import funding_event, path_stats, trade_risk


def pf(p):
    loss = -math.fsum(min(0, x) for x in p)
    return math.fsum(max(0, x) for x in p)/loss if loss else None


def interval(ledger, trades, start, end, unit):
    prior = (date.fromisoformat(start)-timedelta(days=1)).isoformat()
    first, last = ledger[prior], ledger[end]
    flow = math.fsum(v["flow"] for d, v in ledger.items() if start <= d <= end)
    net = last["equity"]-first["equity"]-flow
    selected = [t for t in trades if start <= t["exit_at"][:10] <= end]
    closed = math.fsum(t["pnl"] for t in selected)
    change = last["open_pnl"]-first["open_pnl"]
    difference = net-closed-change
    complete = [t for t in selected if start <= t["signal_at"][:10]]
    return dict(start=start, end=end, opening=first["equity"], closing=last["equity"], flow=flow,
                net=net, closed=closed, open_change=change, difference=difference, tolerance=unit,
                reconciled=abs(difference) <= unit, trades=len(complete), carried=len(selected)-len(complete),
                pf=pf([t["pnl"] for t in complete]))


def cohorts(m, ledger, trades, notes):
    phase = "historical"
    stages = {}
    for s in m["stages"]:
        name = s["stage_id"]
        require(name in ("untouched", "forward"), "stage_id")
        if any(k not in s for k in ("start", "end", "first_seen_at", "unused", "source",
                                    "params_id", "strategy_id")) or not m.get("frozen_at"):
            notes.append(name+" stage evidence missing")
            continue
        start, end = s["start"], s["end"]
        require(m["start"] <= start <= end <= m["end"], "stage period")
        require(all(start > v["end"] or end < v["start"] for v in stages.values()), "stage overlap")
        days = (date.fromisoformat(end)-date.fromisoformat(start)).days+1
        d = interval(ledger, trades, start, end, m["unit"])
        independent = (s["unused"] and m.get("params_frozen") is True and
                       s["first_seen_at"] > m["frozen_at"] and
                       all(s[k] == m.get(k) for k in ("params_id", "strategy_id")))
        used = (m.get("review_plan") or {}).get("used_through")
        independent = independent and bool(used) and start>used
        if used and start<=used:
            notes.append(name+" overlaps model selection")
        if name == "forward":
            independent = independent and start > m["frozen_at"][:10] and s["first_seen_at"][:10] >= start
        min_days, minimum = (90, 30) if name == "untouched" else (180, 50)
        passed = independent and d["reconciled"] and days >= min_days and d["trades"] >= minimum
        stages[name] = dict(s, **{k:v for k,v in d.items() if k not in s}, days=days,
                            independent=independent, eligible=passed)
        if not d["reconciled"]:
            notes.append(name+" reconciliation")
        if passed and phase != "forward":
            phase = name
    return phase, stages


def daily(m, base, missing, veto):
    ledger = {r["date"]:r for r in m["equity"]}
    if not ledger or any(m.get(k) is None for k in ("start","end","benchmark_pp","unit","capital")):
        missing.append("daily ledger")
        return {}
    start, end = map(date.fromisoformat, (m["start"],m["end"]))
    require(start <= end, "reversed period")
    days = [start+timedelta(days=i) for i in range(-1,(end-start).days+1)]
    if list(ledger) != list(map(str, days)) or any(len(x) < 4 for x in ledger.values()):
        missing.append("contiguous daily equity, flow and open_pnl")
        return {}
    capital = m["capital"]
    require(m["equity"][0]["equity"] == capital and m["equity"][0]["flow"] == 0, "opening equity")
    adjusted, flows, flow = [], {}, 0
    for d, item in ledger.items():
        flow += item["flow"]
        flows[d] = flow
        adjusted.append(dict(date=d, equity=item["equity"]-flow))
    path = [(r["date"], r["equity"]) for r in adjusted]
    base["daily_path"] = path_stats(path, capital)
    actual = [(d+"T23:59:59.999999+00:00",item["equity"]) for d,item in ledger.items()]
    actual.extend((r["at"], r["equity"]) for r in m["intraday"])
    base["funding_event"] = funding_event(sorted(actual), m.get("funding_line"), m.get("first_shortfall_at"))
    if base["funding_event"]:
        veto.append("baseline capital shortfall")
    if any(r["equity"] <= 0 for r in ledger.values()):
        veto.append("base equity depleted")
    base["backtest_years"] = (len(days)-1)/YEAR
    if len(days) >= 3 and min(v for _,v in path) > 0 and any(a[1]>b[1] for a,b in zip(path,path[1:])):
        values, details, days, _, returns = equity_metrics(adjusted, m["benchmark_pp"])
        base.update(values, daily=details)
        if m["candidates"]:
            require(all(set(c) == set(m["candidates"][0]) for c in m["candidates"]), "candidate columns")
            stats, selection_info = selection(m["candidates"], days, returns)
            base.update(stats, selection=selection_info)
    if m["walk"]:
        base.update(walk(m["walk"],days), folds=m["walk"])
    if m["intraday"]:
        full = {d+"T23:59:59.999999+00:00":v for d,v in path}
        for row in m["intraday"]:
            at = row["at"]
            require(m["start"] <= at[:10] <= m["end"] and at not in full, "intraday time")
            if row["equity"] <= 0:
                veto.append("intraday equity depleted "+at)
            full[at] = row["equity"]-flows[at[:10]]
        path = sorted(full.items())
        high, anchor, duration = capital, path[0][0], 0
        for at, value in path:
            if value >= high:
                high, anchor = value, at
            else:
                duration = max(duration, (instant(at)-instant(anchor)).total_seconds())
        base["drawdown_duration_months"] = duration*12/(86400*YEAR)
    stats = path_stats(path, capital)
    base.update(stats, max_drawdown_pct=stats["drawdown_pct"])
    if "excess_return_pp" in base and stats["drawdown_pct"]:
        base["calmar"] = (base["excess_return_pp"]+m["benchmark_pp"])/stats["drawdown_pct"]
    return ledger


def baseline(m, missing, veto, notes):
    b = dict(phase="historical", stages={})
    ledger = daily(m, b, missing, veto)
    if m.get("base_shortfall"):
        veto.append("baseline capital shortfall")
        if not m.get("first_shortfall_at"):
            missing.append("first_shortfall_at")
    b.update(first_shortfall_at=m.get("first_shortfall_at"), base_shortfall=m.get("base_shortfall"))
    if m.get("profit_factor") is not None:
        b["profit_factor"] = m["profit_factor"]
    trades = m["trades"]
    times = ("signal_at", "order_at", "entry_at", "exit_at")
    if not trades or any(any(k not in t for k in (*times, "symbol", "pnl", "fees", "risk")) for t in trades):
        missing.append("trade ledger")
        return b
    symbols = {a["symbol"] for a in m["assets"]}
    for t in trades:
        require(t["symbol"] in symbols and t["risk"] > 0 and t["fees"] >= 0, "trade terms")
        ts = [instant(t[k]) for k in times]
        require(ts == sorted(ts), "reversed trade timestamps")
        if m.get("fill_rule") in ("next_open","next_bar_open","next_close","mixed_next_bar"):
            require(ts[0] < ts[2], "fill before next bar")
        if m.get("start") and m.get("end"):
            require(m["start"] <= t["exit_at"][:10] <= m["end"], "trade outside evaluation")
    trades.sort(key=lambda t:(t["exit_at"], t["trade_id"]))
    p = [t["pnl"] for t in trades]
    ratio = pf(p)
    if ratio is not None and "profit_factor" in b:
        require(math.isclose(ratio,b["profit_factor"],abs_tol=1e-12), "conflicting profit_factor")
    returns = [t["pnl"]/t["risk"] for t in trades]
    b.update(trades=len(trades), profit_factor=ratio, expectancy_r=fmean(returns),
             max_losing_streak=streak(p), fees=math.fsum(t["fees"] for t in trades))
    if len(p)>1 and stdev(returns):
        b["sqn"] = fmean(returns)/stdev(returns)*math.sqrt(min(100,len(p)))
    if ledger:
        rec = interval(ledger, trades, m["start"], m["end"], m["unit"])
        b.update(reconciliation=rec)
        if rec["reconciled"]:
            b["net"] = rec["net"]
            if rec["net"] <= 0:
                veto.append("nonpositive verified baseline")
        else:
            missing.append("baseline reconciliation")
        b["phase"], b["stages"] = cohorts(m, ledger, trades, notes)
    if m.get("capital"):
        opening = sorted(trades,key=lambda r:(r["entry_at"],r["trade_id"]))
        risk, annual = trade_risk([instant(t["entry_at"]).date() for t in opening],
                                  [t["risk"] for t in opening], [t["pnl"] for t in opening], m["capital"])
        b.update(risk_control=risk, risk_details=annual)
        sim = m.get("simulation",{})
        if all(k in sim for k in ("runs","seed","maintenance")):
            runs, seed = sim["runs"], sim["seed"]
            require(type(runs) is int and runs > 0 and type(seed) is int, "runs / seed")
            number(sim["maintenance"], "maintenance", 0)
            results = {str(k):simulate(p,m["capital"],sim["maintenance"],k,runs,seed)
                       for k in (1,5,10) if len(p)>=k}
            b.update(simulation=dict(sim, results=results), **results["1"])
    b["winners"] = [{k:t[k] for k in ("trade_id","pnl")} for t in
                    sorted((t for t in trades if t["pnl"]>0), key=lambda x:-x["pnl"])[:3]]
    names = m.get("regimes",[])
    if len(names) >= 3 and all(t.get("regime") and t.get("classified_at") for t in trades):
        groups = {k:[] for k in names}
        for t in trades:
            require(t["regime"] in groups and t["classified_at"] <= t["signal_at"], "regime timing or ID")
            groups[t["regime"]].append(t["pnl"])
        b["groups"] = {k:dict(trades=len(v),net=math.fsum(v)) for k,v in groups.items()}
        b["regimes"] = sum(len(v)>=30 and math.fsum(v)>0 for v in groups.values())/len(names)
    net = b.get("net")
    costs, variants = {}, {}
    for r in m["stress"]:
        require(r["kind"] in ("parameter","cost"), "stress kind")
        if not all(k in r for k in ("source","net")) or (r["kind"]=="cost" and "pf" not in r):
            missing.append("stress "+r["variant"])
            continue
        require(r.get("pf", 0)>=0, "stress PF")
        if r["kind"] == "parameter":
            variants[r["variant"]] = r["net"]
        else:
            require(r["variant"] in ("1.5x","2x"), "cost variant")
            costs[r["variant"]] = r
    b["stress"] = m["stress"]
    if net is not None and net > 0:
        b["top3"] = (net-math.fsum(r["pnl"] for r in b["winners"]))/net
        if variants:
            b["param_sensitivity"] = max(abs(v/net-1)*100 for v in variants.values())
        if len(costs)==2:
            b["costs"] = {k:dict(v, retention=v["net"]/net) for k,v in costs.items()}
    return b
