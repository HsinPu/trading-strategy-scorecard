"""Walk-forward evidence, paired deterioration, module quality and volatility coverage."""
import math
from copy import deepcopy
from datetime import date, timedelta
from statistics import median

from evidence import baseline, interval, pf
from inputs import keys, label, normalize, number, require
from margin import execution
from resilience import assess, clip


def registration(m, missing):
    spec = m.get("walk_spec") or {}
    keys(spec, ("source", "volatility_source", "windows", "modules"), "walk_spec")
    for key in ("source", "volatility_source"):
        if not spec.get(key):
            missing.append("walk_spec."+key)
        else:
            label(spec[key], key)
    windows, modules = spec.get("windows", []), spec.get("modules", [])
    require(isinstance(windows, list) and isinstance(modules, list), "walk_spec arrays")
    if len(windows) < 2:
        missing.append("at least two registered walk windows")
    if not modules:
        missing.append("registered modules")
    ids, previous = set(), None
    for w in windows:
        keys(w, ("train_end","start","end","fold_id","model_id"), "window")
        identity = label(w.get("fold_id"), "fold_id")
        label(w.get("model_id"), "model_id")
        require(identity not in ids, "duplicate fold_id")
        ids.add(identity)
        train, start, end = (date.fromisoformat(w[k]) for k in ("train_end","start","end"))
        require(train < start <= end and (previous is None or start == previous+timedelta(days=1)),
                "walk windows must be causal and contiguous")
        previous = end
    if windows and m.get("end"):
        require(windows[-1]["end"] == m["end"], "walk must cover final date")
    names = set()
    for module in modules:
        keys(module, ("id","bounds"), "module")
        key = label(module.get("id"), "module.id")
        require(key not in names, "duplicate module")
        names.add(key)
        bounds = module.get("bounds")
        require(isinstance(bounds, dict), "module bounds")
        if m.get("fitted") and not bounds:
            missing.append(key+" training bounds")
        for name, rule in bounds.items():
            label(name, "feature")
            keys(rule, ("min","max","values"), "training bounds")
            require(bool(rule), "empty bound")
            if "values" in rule:
                values = rule["values"]
                require(len(rule)==1 and isinstance(values,list) and values and
                        all(label(v,"category") for v in values), "categories")
            else:
                for x in rule.values():
                    number(x,"bound")
                require(rule.get("min",-math.inf)<=rule.get("max",math.inf), "bounds reversed")
    return windows, {r["id"]:r["bounds"] for r in modules}


def stats(rows):
    p = [t["pnl"] for t in rows]
    net = math.fsum(p)
    return dict(trades=len(p), net=net, pf=pf(p), per_trade=net/len(p) if p else None,
                wins=sum(x>0 for x in p))


def covered(features, bounds):
    keys(features, bounds, "order features")
    require(set(features)==set(bounds), "missing training feature")
    ok = True
    for name, rule in bounds.items():
        x = features[name]
        if "values" in rule:
            ok &= label(x,name) in rule["values"]
        else:
            ok &= rule.get("min",-math.inf) <= number(x,name) <= rule.get("max",math.inf)
    return ok


def modules_report(trades, bounds, windows, active, missing):
    groups = {name:[] for name in bounds}
    outside = {name:[] for name in bounds}
    ratios = {}
    for t in trades:
        if any(k not in t for k in ("module_id","features","observed_at","volatility","stop_distance",
                                    "order_at","signal_at","symbol","pnl")):
            missing.append("order-level module and volatility evidence")
            continue
        name = t["module_id"]
        require(name in bounds, "unregistered module")
        require(t["observed_at"] <= t["order_at"], "future order evidence")
        if active:
            require(any(t.get("fold_id")==w["fold_id"] and w["start"]<=t["signal_at"][:10]<=w["end"]
                        for w in windows), "walk fold does not match decision")
        groups[name].append(t)
        if not covered(t["features"], bounds[name]):
            outside[name].append(t)
        vol = t["volatility"]
        require(vol>0 and t["stop_distance"]>0, "positive stop distance and volatility")
        ratios.setdefault((name,t["symbol"]), []).append((vol,t["trade_id"],t["stop_distance"]/vol))
    result, scales = {}, []
    for name, rows in groups.items():
        report = stats(rows)
        folds = {}
        for w in windows:
            folds[w["fold_id"]] = stats([t for t in rows if w["start"]<=t["signal_at"][:10]<=w["end"]])
        positive = sum(f["net"]>0 for f in folds.values())
        eligible = len(rows)>=30 and report["net"]>0 and (report["pf"] is None or report["pf"]>=1.1)
        report.update(folds=folds, profitable_folds=positive,
                      reliability=positive/len(windows) if eligible else 0,
                      coverage=1-len(outside[name])/len(rows) if rows else 0,
                      outside=stats(outside[name]),outside_ids=[t["trade_id"] for t in outside[name]])
        result[name] = report
    for (name,symbol), values in sorted(ratios.items()):
        # Split on measured volatility, not calendar years or the sign of the trade.
        values.sort()
        k = len(values)//3
        low = median(t[2] for t in values[:k]) if k else None
        high = median(t[2] for t in values[-k:]) if k else None
        flat = values[0][0] == values[-1][0]
        factor = min(high/low,low/high) if k and not flat else 0
        scales.append(dict(module=name,symbol=symbol,n=len(values),third=k,low_ratio=low,high_ratio=high,
                           constant_volatility=flat,factor=factor))
    return dict(modules=result,stop_scales=scales,
                stop_factor=min((s["factor"] for s in scales),default=0),
                coverage=min(r["coverage"] for r in result.values()),
                reliability=min(r["reliability"] for r in result.values()))


def deterioration(m, w, windows, missing):
    ledger = {r["date"]:r for r in w["equity"]}
    if not all(m.get(k) for k in ("capital","unit")) or not ledger or not m["walk"]:
        missing.append("paired fold ledger")
        return {}
    if any(not account["trades"] or any(not t.get("signal_at") or not t.get("exit_at") or
            t.get("pnl") is None for t in account["trades"]) for account in (m,w)):
        missing.append("paired trade net and timestamps")
        return {}
    if any(any(k not in fold for k in ("train_end","start","end","is_cagr","oos_cagr")) for fold in m["walk"]):
        missing.append("paired fold values")
        return {}
    require(len(windows)==len(m["walk"]), "walk fold count")
    data = []
    for registered, fold in zip(windows,m["walk"]):
        require(all(fold[k]==registered[k] for k in ("train_end","start","end")), "walk fold dates")
        a,b = fold["start"],fold["end"]
        row = interval(ledger,w["trades"],a,b,m["unit"])
        days = (date.fromisoformat(b)-date.fromisoformat(a)).days+1
        implied = math.expm1(math.log1p(fold["oos_cagr"])*days/365.25)*m["capital"]
        if not row["reconciled"] or abs(implied-row["net"])>m["unit"]+1e-8:
            missing.append("walk fold reconciliation "+registered["fold_id"])
        data.append(dict(registered,days=days,net=row["net"],trades=row["trades"],
                         training_cagr=fold["is_cagr"],walk_cagr=fold["oos_cagr"],implied=implied))
    fixed = stats([t for t in m["trades"] if w["start"]<=t["signal_at"][:10]<=w["end"]])
    walk = stats(w["trades"])
    def retention(k):
        return clip((walk[k] or 0)/fixed[k]) if (fixed[k] or 0)>0 else 0
    # Remove each test window in turn. Use the same training/test pair and day weights as WFE.
    ratios = {}
    for omitted in data:
        kept = [row for row in data if row is not omitted]
        def weighted(key):
            return math.expm1(math.fsum(math.log1p(row[key])*row["days"] for row in kept)/
                              sum(row["days"] for row in kept))
        train = weighted("training_cagr")
        ratios[omitted["fold_id"]] = weighted("walk_cagr")/train if train>0 else 0
    return dict(fixed=fixed,walk=walk,windows=data,net_retention=retention("net"),
                expectancy_retention=retention("per_trade"),omit_wfe=ratios,
                factor=min(retention("net"),retention("per_trade")))


def walk_evidence(m, plan, missing, veto, notes):
    windows, bounds = registration(m,missing)
    data = m.get("walk_account")
    if not data or len(windows)<2 or not bounds:
        missing.append("walk_account and walk_spec")
        return {},None,None,{}
    tables = "trades equity intraday stress scenarios challenges base_exposures base_shortfall first_shortfall_at".split()
    keys(data, tables+["plan_id","source"], "walk_account")
    if not data.get("source") or data.get("base_shortfall") is None or not data.get("plan_id"):
        missing.append("walk_account provenance and funding")
    if data.get("source"):
        label(data["source"], "walk_account.source")
    if data.get("plan_id"):
        require(data["plan_id"]==plan["walk_plan_id"], "mismatched walk plan_id")
    shared = "version assets regimes unit benchmark_pp capital risk_control simulation funding_line fill_rule execution perturbations fitted portfolio".split()
    context = {k:m[k] for k in shared if k in m}
    w = normalize(dict(context, **{k:data[k] for k in tables if k in data},
                       start=windows[0]["start"],end=windows[-1]["end"]))
    if bool(m["intraday"]) != bool(w["intraday"]):
        missing.append("paired intraday evidence")
    if w.get("first_shortfall_at"):
        require(w.get("base_shortfall") and w["start"]<=w["first_shortfall_at"][:10]<=w["end"],
                "walk baseline shortfall time")
    sub = deepcopy(plan)
    sub["plan_id"] = plan["walk_plan_id"]
    for task in sub["tasks"]+sub["challenges"]:
        task.update(plan_id=sub["plan_id"], directions=task["walk_directions"])
    absent,fail,alerts = [],[],[]
    wb = baseline(w,absent,fail,alerts)
    wf = execution(w,absent)
    wg = assess(w,wb,absent,fail,sub)
    for dest,src in ((missing,absent),(veto,fail),(notes,alerts)):
        dest.extend("walk "+x for x in src)
    evidence = dict(source=data.get("source"),spec=m["walk_spec"])
    if wb.get("reconciliation",{}).get("reconciled"):
        evidence["deterioration"] = deterioration(m,w,windows,missing)
    for key,account in (("fixed",m),("walk",w)):
        evidence[key] = modules_report(account["trades"],bounds,windows,key=="walk",missing)
    evidence["coverage"] = min(evidence[k]["coverage"] for k in ("fixed","walk"))
    evidence["stop_factor"] = min(evidence[k]["stop_factor"] for k in ("fixed","walk"))
    evidence["_normalized_trades"] = w["trades"]
    return wb,wf,wg,evidence


def paired(g, wg, evidence):
    dual = dict(total_complete=g["total_complete"]+(wg["total_complete"] if wg else 0),
                total_required=2*g["total_required"],scores=dict.fromkeys(g["scores"]),selected=[],g4={})
    if wg is None:
        return dual
    scores = dual["scores"]
    for key in ("G1","G5"):
        p = [r["scores"][key] for r in (g,wg)]
        if None not in p:
            scores[key] = min(p)
    if scores["G5"] is not None:
        scores["G5"] *= evidence["stop_factor"]
    if len(g["selected"])==len(wg["selected"])==10:
        for a,b in zip(g["selected"],wg["selected"]):
            require((a["kind"],a["index"])==(b["kind"],b["index"]), "unpaired levels")
            source, row = min((("fixed",a),("walk",b)),key=lambda t:t[1]["G2"]+t[1]["G3"])
            dual["selected"].append(dict(row,account=source))
        for key in ("G2","G3"):
            scores[key] = math.fsum(r[key] for r in dual["selected"])
    for k in sorted(g["g4_points"].keys() & wg["g4_points"].keys()):
        name, row = min((("fixed",g),("walk",wg)),key=lambda t:t[1]["g4_points"][k])
        dual["g4"][k] = dict(account=name,points=row["g4_points"][k],run_id=row["worst_g4"][k])
    if len(dual["g4"])==4:
        scores["G4"] = math.fsum(v["points"] for v in dual["g4"].values())
    return dual


def stage_ceiling(stages):
    caps = {}
    for key,stage in stages.items():
        if stage["eligible"]:
            if stage["net"]<=0:
                caps[key+" nonpositive"] = 799
            elif stage["pf"] is not None and stage["pf"]<1.1:
                caps[key+" low PF"] = 849
    return caps
