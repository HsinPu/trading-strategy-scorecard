"""Scorecard v4. Grade ceilings, evidence coverage and review are independent."""
import math

from anchors import ANCHORS, _interp
from challenges import selection_audit
from evidence import baseline
from inputs import AUDIT, CONTEXT, VERSION, digest, normalize
from margin import execution
from replays import _manifest
from review import policy
from transfer import compressed, transfer
from walkforward import walk_evidence, paired, stage_ceiling
from resilience import LABELS, assess, clip

POINTS = dict(A1=50, A2=40, A3=30,
              B1=70, B2=40, B3=35, B4=35,
              C1=40, C2=30, C3=30,
              D1=15, D2=30, D3=15, D4=30, D5=30,
              E1=40, E2=25, E3=35, E4=30, E5=25, E6=25,
              F1=20, F2=20, F3=20, F4=10, F5=10, F6=10, F7=10,
              G1=40, G2=50, G3=60, G4=30, G5=20)
LAYER_MAX = dict(A=120, B=180, C=100, D=120, E=180, F=100, G=200)
GRADES = [(950,"A+"), (900,"A"), (850,"A−"), (800,"B+"), (750,"B"),
          (700,"B−"), (650,"C+"), (600,"C"), (0,"D")]
ORDER = [label for _,label in GRADES]
FIELDS = ("excess_return_pp expectancy_r profit_factor max_drawdown_pct "
          "drawdown_duration_months worst_month_pct max_losing_streak sharpe sortino calmar "
          "trades dsr sqn top3 pbo walk_forward_positive_ratio wfe "
          "param_sensitivity costs regimes mc_dd95_pct").split()
NAMES = dict(zip(POINTS, FIELDS + ["capital", "market", "delay", "exposure", "data", "native", "paper"]
                 + list(LABELS)))
UNITS = dict(zip(POINTS, "pp R ratio pct months pct trades ratio ratio ratio trades probability SQN fraction probability fraction ratio pct runs fraction pct".split()))
EVIDENCE = ("dsr pbo sqn trials_k wfe walk_forward_positive_ratio param_sensitivity costs regimes top3 "
            "mc_dd95_pct mc_dd99_pct mc_loss_rate mc_ruin_rate mc_margin_rate").split()


def curve_score(code, x):
    curve = ANCHORS["PARAM" if code=="E3" else code]
    return POINTS[code]*(_interp(abs(x) if code=="B3" else x,curve)/max(y for _,y in curve))


def simulation_score(b):
    ratio = _interp(b["mc_dd95_pct"], [(0,1),(15,1),(30,.75),(50,.25),(75,0)])
    penalty = [("mc_dd99_pct",.2,100),("mc_loss_rate",.1,.2),
               ("mc_ruin_rate",.1,.05),("mc_margin_rate",.1,.1)]
    return 25*ratio*(.5+math.fsum(w*clip(1-b[k]/limit) for k,w,limit in penalty if b.get(k) is not None))


def sensitivity_score(b):
    """Scale the original E3 curve independently on regular and stressed markets."""
    values = []
    for name, weight in (("regular", 15), ("extreme", 20)):
        group = b["sensitivity"][name]
        group["maximum"] = weight
        if group["zero_component"] is None or b.get("net") is None or b["net"] <= 0:
            points = None
        elif group["zero_component"]:
            points = 0
        else:
            points = weight * (curve_score("E3", group["worst_pct"])/POINTS["E3"])
        group["points"] = points
        values.append(points)
    return math.fsum(values) if None not in values else None


def contribution(code, b):
    if code == "E3" and "sensitivity" in b:
        return sensitivity_score(b)
    if code in ("D2", "D5") and "selection_audit" in b:
        factor = b["selection_audit"]["factor"]
        if factor is None:
            return None
        v = b.get(NAMES[code])
        base = curve_score(code, v) if v is not None else 0
        b["selection_audit"][code] = dict(before=base, deduction=base*(1-factor), points=base*factor)
        return base*factor
    v = b.get(NAMES[code])
    if v is None:
        return 0 if code in ("D2","D5") else None
    if code == "D4":
        return 30*clip(v/.8)
    if code == "E4":
        return math.fsum(weight*clip(v[k]["retention"]) for k,weight in (("1.5x",10),("2x",20))
                         if v[k]["pf"] >= 1.1)
    if code == "E5":
        return 25*v
    if code == "E6":
        return simulation_score(b)
    return curve_score(code,v)


def grade(total):
    return next(label for t,label in GRADES if total >= t)


def limits(b, g, f, frozen, g_total):
    caps = {}
    if b["phase"] == "historical":
        caps["historical"] = "B"
    if b["phase"] == "untouched":
        caps["untouched"] = "A−"
    if g_total is not None and g_total < 150:
        caps["G below 150"] = "B+"
    if 30 <= b.get("trades",0) < 100:
        caps["fewer than 100"] = "A−"
    for code in f["unknown"]:
        if code in ("F6","F7"):
            caps[code+" unverified"] = "A−"
    for code in f["failed"]:
        caps[code+" failed"] = "C" if code=="F1" else "B"
    if any(not r["passed"] for r in f["margins"]):
        caps["projected margin above equity"] = "C"
    for k in ("dsr","pbo"):
        if b.get(k) is None:
            caps[k+" missing"] = "B+"
    if g["budget_pct"] == 0:
        caps["no budget"] = "B+"
    elif g["limit_verified"] is not True:
        caps["limit unverified" if g["limit_verified"] is None else "limit failed"] = "B+"
    if g["breach"]:
        caps["budget breach"] = "B"
    if frozen is False:
        caps["not frozen"] = "B"
    if b.get("pbo",0) >= .5:
        caps["PBO >= 50%"] = "B"
    if b.get("mc_ruin_rate",0) >= .05:
        caps["ruin >= 5%"] = "C"
    if g["current_outside"]:
        caps["volatility outside tested range"] = "B"
    for stage, s in b["stages"].items():
        if s["eligible"]:
            if s["net"] <= 0:
                caps[stage+" nonpositive"] = "B"
            elif s["pf"] is not None and s["pf"] < 1.1:
                caps[stage+" low PF"] = "B+"
    for k, pairs in (("max_risk_pct", [(3,"B+"), (5,"B"), (10,"C"), (20,"D")]),
                     ("max_stress_dd", [(25,"B"), (40,"C"), (60,"D")])):
        for threshold, ceiling in pairs:
            if g[k] > threshold:
                caps[f"{k} > {threshold}%"] = ceiling
    return caps


def decision(status, total, final, caps, phase, failed, notes):
    reasons = list(caps)+list(notes)+list(failed)
    if phase != "forward":
        reasons.append("forward validation required")
    if status != "scored":
        reasons.append(status)
    else:
        if total < 850:
            reasons.append("below 850")
        if ORDER.index(final)>2:
            reasons.append("below A−")
    if status == "veto" or failed:
        return "not_ready", reasons
    return ("insufficient_evidence" if reasons else "manual_review"), reasons


def comparison_key(m):
    fields = [k for k in CONTEXT if k not in ("strategy_id","params_id","frozen_at","source")]
    settings = {k:m.get(k) for k in fields+["version","assets","extra","regimes","simulation","portfolio"]}
    settings.update(walk_spec=m.get("walk_spec"), intraday=bool(m["intraday"]),
                    review_plan=m.get("review_plan"),cost_spec=m.get("cost_spec"))
    settings.update(perturbations=m["perturbations"], fitted=m.get("fitted"),
                    selection={k:v for k,v in (m.get("selection_audit") or {}).items() if k!="source"})
    settings.update(funding_line=m.get("funding_line"),weights=POINTS, bars=digest(m["bars"]), risk={k:v for k,v in
                    m.get("risk_control",{}).items() if k not in ("limit_source","limit_verified")})
    return digest(settings)


def compare(a, b):
    why = []
    if a.get("version") != VERSION or b.get("version") != VERSION:
        why.append("version")
    if any(x.get("summary",{}).get("max_score") != 1000 or x.get("schema_version") != 4 for x in (a,b)):
        why.append("schema or denominator")
    if any(x.get("status") != "scored" for x in (a,b)):
        why.append("no official score")
    if not a.get("comparison_key") or a.get("comparison_key") != b.get("comparison_key"):
        why.append("different scope, account, cost, market or rules")
    return dict(comparable=False, reasons=why) if why else dict(comparable=True, delta=b["total"]-a["total"])


def score(settings):
    m = normalize(settings)
    return _score_normalized(m, _manifest(m))


def _score_normalized(m, plan):
    """Internal: complete the score with the manifest built from these normalized inputs."""
    required = AUDIT + ["validation","base_shortfall"] + [k for k in CONTEXT if k not in ("fill_details","frozen_at")]
    if m.get("params_frozen"):
        required.append("frozen_at")
    if m.get("fill_rule") == "mixed_next_bar":
        required.append("fill_details")
    missing = [k for k in required if m.get(k) is None]
    if m.get("first_shortfall_at") and m.get("start") and m.get("end"):
        if not m["start"] <= m["first_shortfall_at"][:10] <= m["end"]:
            raise ValueError("baseline shortfall time outside account period")
    if m.get("first_shortfall_at") and not m.get("base_shortfall"):
        raise ValueError("base_shortfall contradicts timestamp")
    if not m["assets"]:
        missing.append("assets")
    veto = [k for k in ("costs_included","lookahead_checked","has_oos","rules_clear") if m.get(k) is False]
    if m.get("known_bias"):
        veto.append("known_bias")
    if m.get("fill_rule") == "same_close":
        veto.append("same_close")
    if m.get("validation") == "none":
        veto.append("no validation")
    notes = list(m.get("warnings",[]))
    b = baseline(m, missing, veto, notes)
    b["selection_audit"] = selection_audit(m, b, missing)
    f = execution(m, missing)
    g = assess(m,b,missing,veto,plan)
    wb,wf,wg,checks = walk_evidence(m,plan,missing,veto,notes)
    walk_trades = checks.get("_normalized_trades")
    dual = paired(g,wg,checks)
    if wf:
        # The execution checklist is common. Leverage is recomputed on both accounts.
        for code, value in wf["values"].items():
            if value is False or (value is None and f["values"][code] is True):
                f["values"][code] = value
        for key in ("failed","unknown"):
            f[key] = sorted(set(f[key]+wf[key]))
        f["state"] = "failed" if f["failed"] else "incomplete" if f["unknown"] else "passed"
    review = policy(m,plan,b,g,wg,checks,missing)
    training = review["training"]
    if review["costs"]["state"]!="platform":
        for execution_report in (f,wf):
            if execution_report and execution_report["values"]["F6"] is True:
                execution_report["values"]["F6"] = None
                execution_report["items"]["F6"].append(dict(scope="account",check="platform cost reconciliation",
                                                            source="cost_spec",result=None))
                execution_report["unknown"] = sorted(set(execution_report["unknown"]+["F6"]))
                execution_report["state"] = "failed" if execution_report["failed"] else "incomplete"
    if checks.get("coverage",1)<1:
        notes.append("signals outside registered training support or absent module")
    if checks and checks["walk"]["reliability"]==0:
        notes.append("weak or undersampled walk module")
    if wb.get("mc_margin_rate",0)>0:
        notes.append("walk simulated maintenance shortfall")
    for k, test in (("trades",lambda x:x<30),("backtest_years",lambda x:x<1),
                    ("profit_factor",lambda x:x<1.1),("expectancy_r",lambda x:x<=0),
                    ("max_drawdown_pct",lambda x:x>50)):
        for prefix, account in (("",b),("walk ",wb)):
            if account.get(k) is None:
                missing.append(prefix+k)
            elif test(account[k]) and not (k in ("profit_factor","expectancy_r") and
                                           not account.get("reconciliation",{}).get("reconciled")):
                veto.append(prefix+k)
    if b.get("mc_margin_rate",0)>0:
        notes.append("simulated maintenance shortfall")
    if b.get("dsr",0)>=.975 and b.get("pbo",0)>=.4:
        notes.append("selection evidence conflict")
    if g["limit_verified"] is False:
        notes.append("limit check failed")
    raw_g = [dict(fixed=g["actual_risk"],walk=wg["actual_risk"] if wg else None),
             dual["selected"],dual["selected"],dual["g4"],
             dict(fixed=g["drift"],walk=wg["drift"] if wg else None,stop_factor=checks.get("stop_factor"))]
    items, scores = {}, {}
    for code, maximum in POINTS.items():
        key = NAMES[code]
        if code.startswith("G"):
            raw, points, origin = raw_g[int(code[1])-1], dual["scores"][code], "paired stress"
        elif code.startswith("F"):
            raw = f["values"][code]
            points, origin = maximum*int(raw is True), "execution"
        else:
            active = code[0] in "ABC" or code in ("D1","D3","D4","E4","E5","E6")
            source = wb if active else b
            raw, points, origin = source.get(key), contribution(code,source), "walk" if active else "baseline"
            if code == "E3":
                origin = "paired parameter replays"
                raw = {}
                points = None
                if wg:
                    contribution(code,wb)
                    for name in ("regular","extreme"):
                        pair = [(k,t["sensitivity"][name]) for k,t in (("fixed",b),("walk",wb))]
                        if all(row["points"] is not None for _,row in pair):
                            owner, group = min(pair,key=lambda t:t[1]["points"])
                            raw[name] = dict(group,account=owner)
                    if len(raw)==2:
                        points = math.fsum(v["points"] for v in raw.values())
            if code in ("D3","E1","E2"):
                origin = "walk and registered evidence"
                factor = None
                if checks:
                    if code=="D3":
                        if training["supported_ratio"] is not None:
                            factor = min(checks["coverage"],training["supported_ratio"])
                    if code=="E1":
                        factor = checks["walk"]["reliability"]
                    if code=="E2" and checks.get("deterioration") and raw is not None:
                        data = checks["deterioration"]
                        factor = data["factor"]*int(training["full_selection"])
                        points = curve_score(code,min(raw,*data["omit_wfe"].values()))
                raw = dict(metric=raw,factor=factor,before_factor=points)
                points = None if None in (factor,points) else factor*points
            if code in ("D2", "D5"):
                origin = "selection_audit"
        state = "unknown" if raw is None or points is None else "verified"
        if points is None:
            if b.get("net",1)<=0 and code in ("D4","E3","E4","G2","G4"):
                state = "not_applicable"
            else:
                missing.append(code+" "+key)
        if code in f["unknown"] or (code=="G1" and g["budget_pct"] and g["limit_verified"] is None):
            state = "partial"
        if code in f["failed"]:
            state = "failed"
        items[code] = dict(rule=code, field=key, raw=raw, points=points, maximum=maximum,
                           unit="matched pairs" if code=="E3" else UNITS.get(code,"check" if code.startswith("F") else "see resilience"),
                           state=state, source=origin)
        scores[code] = points
    layers = {}
    for l in LAYER_MAX:
        values = [v for k,v in scores.items() if k[0]==l]
        layers[l] = math.fsum(values) if None not in values else None
    status = "veto" if veto else "incomplete" if missing else "scored"
    caps = limits(b,g,f,m.get("params_frozen"),layers["G"])
    if wg:
        wb_limits = dict(wb,phase=b["phase"],dsr=b.get("dsr"),pbo=b.get("pbo",0))
        for key,value in limits(wb_limits,wg,wf,m.get("params_frozen"),layers["G"]).items():
            if key not in caps:
                caps["walk "+key] = value
    if checks.get("coverage",1)<1:
        caps["training support"] = "B"
    if checks and checks["walk"]["reliability"]==0:
        caps["walk module"] = "B"
    point_caps = stage_ceiling(b["stages"])
    point_caps.update(review["point_caps"])
    caps.update(review["grade_caps"])
    subtotal = adjusted = ceiling = None
    review["transfer"] = None
    total = raw_grade = final = percent = None
    if status == "scored":
        subtotal = math.fsum(scores.values())
        detail = review["transfer"] = transfer(walk_trades,m["bars"],m["walk_spec"]["windows"])
        adjusted = max(0.,subtotal-detail["time_loss"]-detail["state_loss"])
        ceiling = min(point_caps.values(),default=1000)
        total = compressed(adjusted,ceiling)
        percent = total/10
        raw_grade = grade(total)
        final = max([raw_grade,*caps.values()], key=ORDER.index)
    observed = {k for k in EVIDENCE if b.get(k) is not None}
    if b["selection_audit"]["factor"] is None:
        observed.difference_update(("dsr", "pbo"))
    if scores["E3"] is None:
        observed.discard("param_sensitivity")
    coverage = dict(statistics=30*len(observed)/len(EVIDENCE),
                    stress=10*dual["total_complete"]/dual["total_required"], execution=20*(7-len(f["unknown"]))/7,
                    frozen=10*int(m.get("params_frozen") is True), sample=min(10,wb.get("trades",0)/10),
                    validation={"historical":5,"untouched":15,"forward":20}[b["phase"]]
                    if m.get("validation") not in (None,"none") else 0)
    confidence = round(math.fsum(coverage.values()),1)
    decision_code, reasons = decision(status,total,final,caps,b["phase"],f["failed"],notes)
    if g["limit_verified"] is False:
        decision_code = "not_ready"
    summary = dict(scope="research_only" if b["phase"]=="historical" or not training["full_selection"] else b["phase"],
                   capped_by=[k for k,v in point_caps.items() if total is not None and ceiling==v and total<adjusted],
                   uncapped_score=subtotal,adjusted_score=adjusted,ceiling=ceiling,score_caps=point_caps,overall_score=total,max_score=1000,score_percent=percent,raw_grade=raw_grade,
                   quality_grade=final,caps=caps,confidence=confidence,validation=b["phase"],
                   execution=f["state"],resilience=layers["G"],live_decision=decision_code,
                   review_reasons=list(dict.fromkeys(reasons+veto+missing)))
    return dict(version=VERSION,schema_version=4,name=m.get("name"),status=status,summary=summary,total=total,
                raw_grade=raw_grade,grade=final,confidence=confidence,coverage=coverage,
                caps=caps,notes=notes,missing=sorted(set(missing)),veto=sorted(set(veto)),items=items,
                layers=layers,scores=scores,baseline=b,execution=f,resilience=g,review=review,
                walk_baseline=wb,walk_resilience=wg,walk_execution=wf,diagnostics=checks,dual=dual,
                context={k:m.get(k) for k in CONTEXT + AUDIT + ["assets","funding_line","regimes","risk_control","fitted","perturbations","selection_audit","review_plan","cost_spec"]},comparison_key=comparison_key(m))
