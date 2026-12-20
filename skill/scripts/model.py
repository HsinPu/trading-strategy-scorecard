"""Trading Strategy Scorecard v3.4.0. Pure scoring functions."""
import math
from resilience import COVERAGE_ITEMS, LABELS, assess, shortfalls, validate_risk
from anchors import ANCHORS, _interp

VERSION = "3.4.0"
LAYER_MAX = dict(A=12, B=20, C=10, D=13, E=20, F=10, G=15)
PROFILES = {
    "generic": "capital,gap,delay,liquidity,data_gap,native,paper",
    "stocks": "cash_limit,corporate_actions,delay,liquidity,survivorship,native,paper",
    "txf": "margin,overnight_gap,delay,rollover,data_gap,native,paper",
    "crypto_spot": "cash_limit,flash_crash,delay,liquidity,exchange_outage,native,paper",
    "crypto_perp": "liquidation,funding,delay,liquidity,exchange_outage,native,paper",
    "intraday": "margin,session_close,delay,liquidity,data_gap,native,paper",
    "portfolio": "shared_capital,joint_drawdown,delay,correlation,data_gap,native,paper",
}
CHECKS = ("costs_included", "lookahead_checked", "has_oos", "params_frozen",
          "rules_clear", "known_bias")
REQUIRED = ("backtest_years trades excess_return_pp expectancy_r profit_factor "
            "max_drawdown_pct drawdown_duration_months worst_month_pct "
            "max_losing_streak sharpe sortino calmar").split()
PROB = "dsr pbo walk_forward_positive_ratio mc_loss_rate mc_ruin_rate mc_margin_rate".split()
OPTIONAL = PROB + ("sqn wfe param_sensitivity mc_dd95_pct mc_dd99_pct trials_k "
                   "roundtrip_cost_pct capacity_usdt turnover_pm t_stat").split()
ENUM = {
    "profile": tuple(PROFILES),
    "fill_rule": ("next_open", "next_close", "next_bar_open", "mixed_next_bar", "same_close"),
    "validation": ("historical", "untouched", "forward", "none"),
    "regimes": ("all", "some", "none"),
    "cost_stress": ("2x", "1.5x", "none"),
    "robust_without_top3": ("yes", "partial", "no"),
}

GRADES = [(93, "A+"), (85, "A"), (78, "B+"), (70, "B"), (62, "C+"), (55, "C"), (0, "D")]
POINTS = dict(A1=5, A2=4, A3=3, B1=8, B2=4, B3=4, B4=4, C1=4, C2=3, C3=3,
              D1=2, D2=3, D3=2, D4=3, D5=3, E1=4, E2=3, E3=4, E4=3, E5=3, E6=3,
              F1=2, F2=2, F3=2, F4=1, F5=1, F6=1, F7=1, G1=4, G2=3, G3=3, G4=3, G5=2)
FIELDS = ("excess_return_pp expectancy_r profit_factor max_drawdown_pct "
          "drawdown_duration_months worst_month_pct max_losing_streak sharpe sortino calmar "
          "trades dsr sqn robust_without_top3 pbo walk_forward_positive_ratio wfe "
          "param_sensitivity cost_stress regimes mc_dd95_pct").split()


def validate(m):
    if not isinstance(m, dict):
        raise ValueError("expected a JSON object")
    validate_risk(m.get("risk_control"))
    allowed = {"risk_control"} | set(CHECKS) | set(REQUIRED+OPTIONAL) | set(ENUM) | {"name", "execution", "fill_details", "trial_sharpes_daily"}
    extra = set(m)-allowed
    if extra:
        raise ValueError(f"unknown keys {sorted(extra)}")
    samples = m.get("trial_sharpes_daily")
    if samples is not None:
        if (not isinstance(samples, list) or len(samples)<2 or
                any(type(x) not in (int,float) or not math.isfinite(x) for x in samples)):
            raise ValueError("trial_sharpes_daily needs at least two finite values")
        if m.get("trials_k") is not None and len(samples)!=m["trials_k"]:
            raise ValueError("trial_sharpes_daily length must match trials_k")
    for k in CHECKS:
        if m.get(k) is not None and type(m[k]) is not bool:
            raise ValueError(f"{k} must be boolean")
    for k in ("name", "fill_details"):
        if m.get(k) is not None and (not isinstance(m[k], str) or not m[k].strip()):
            raise ValueError(f"{k} must be nonempty text")
    for k, choices in ENUM.items():
        if m.get(k) is not None and m[k] not in choices:
            raise ValueError(f"{k} expects {choices}")
    for k in REQUIRED+OPTIONAL:
        x = m.get(k)
        if x is None:
            continue
        if type(x) not in (int, float) or not math.isfinite(x):
            raise ValueError(f"{k} must be a finite number")
        if k in ("trades", "max_losing_streak", "trials_k") and type(x) is not int:
            raise ValueError(f"{k} must be an integer")
        if k in PROB and not 0 <= x <= 1:
            raise ValueError(f"{k} must be in [0,1]")
        if k == "worst_month_pct" and not -100 <= x <= 0:
            raise ValueError("worst_month_pct must be in [-100,0]")
        if k not in ("excess_return_pp expectancy_r worst_month_pct sharpe sortino calmar "
                     "sqn wfe t_stat").split() and x < 0:
            raise ValueError(f"{k} cannot be negative")
    if m.get("trials_k") == 0:
        raise ValueError("trials_k must be positive")
    if (m.get("max_losing_streak") or 0) > (m.get("trades") or 0) and m.get("trades") is not None:
        raise ValueError("max_losing_streak exceeds trades")
    if m.get("mc_dd99_pct") is not None and m["mc_dd99_pct"] < (m.get("mc_dd95_pct") or 0):
        raise ValueError("mc_dd99_pct below mc_dd95_pct")
    ex = m.get("execution", {})
    if not isinstance(ex, dict):
        raise ValueError("execution must be an object")
    for key, value in ex.items():
        if key not in PROFILES.get(m.get("profile"), "").split(",") or not key:
            raise ValueError(f"unknown execution check {key}")
        if value is not None and type(value) is not bool:
            raise ValueError(f"{key} expects true, false or null")


def samples_constant(m):
    values = m.get("trial_sharpes_daily")
    return values and min(values)==max(values)


def grade(total):
    return next(label for threshold,label in GRADES if total >= threshold)


def score(m, *, unreconciled_pnl=0):
    """Return the score and one decision after all input checks."""
    if type(unreconciled_pnl) not in (int, float) or not math.isfinite(unreconciled_pnl):
        raise ValueError("unreconciled_pnl must be finite")
    result = _score(m, unreconciled_pnl)
    result["summary"] = summarize(result, m.get("validation"))
    return result


def summarize(result, validation):
    """Keep coverage separate from points. No outcome authorizes trading."""
    if result["status"] == "veto":
        return dict(live_decision="not_ready", veto=result["veto"])
    if result["status"] == "incomplete":
        return dict(live_decision="insufficient_evidence", missing=result["missing"])

    checks = [label for code, label in result["labels"].items() if code.startswith("F")]
    failed = result["failed"]
    missing = result["missing"]
    execution = dict(
        score=result["layers"]["F"], max_score=LAYER_MAX["F"],
        passed=[k for k in checks if k not in failed and k not in missing],
        failed=failed, missing=[k for k in checks if k in missing],
    )
    decision = {"failed": "not_ready", "incomplete": "insufficient_evidence",
                "checks complete": "manual_review"}[result["readiness"]]
    return dict(overall_score=result["total"], max_score=sum(LAYER_MAX.values()),
                quality_grade=result["grade"], raw_grade=result["raw_grade"],
                confidence=result["confidence"], execution=execution,
                resilience=dict(score=result["layers"]["G"], max_score=LAYER_MAX["G"],
                                **result["resilience"]),
                validation=validation, readiness=result["readiness"],
                live_decision=decision)


def _score(m, unreconciled_pnl):
    validate(m)
    shortfall = shortfalls(m)
    if shortfall:
        return dict(status="veto", veto=["capital shortfall: " + x for x in shortfall])
    audit = list(CHECKS)+["profile", "validation", "fill_rule"]
    if m.get("fill_rule") == "mixed_next_bar":
        audit.append("fill_details")
    required = audit + REQUIRED
    if m.get("dsr") is not None:
        required.extend(["trials_k","trial_sharpes_daily"])
    missing = [k for k in required if m.get(k) is None]
    if missing:
        return dict(status="incomplete", missing=missing)
    veto = [key for key in ("costs_included","lookahead_checked","has_oos","rules_clear") if not m[key]]
    if m["known_bias"]:
        veto.append("known_bias")
    if m["fill_rule"] == "same_close":
        veto.append("same_close")
    if m["validation"] == "none":
        veto.append("no validation")
    for k, bad in [("expectancy_r", m["expectancy_r"] <= 0), ("profit_factor", m["profit_factor"] < 1.1),
                   ("backtest_years", m["backtest_years"] < 1), ("trades", m["trades"] < 30),
                   ("max_drawdown_pct", m["max_drawdown_pct"] > 50)]:
        if bad:
            veto.append(k)
    if veto:
        return dict(status="veto", veto=veto)
    ex = dict(m.get("execution", {}))
    keys = PROFILES[m["profile"]].split(",")
    risk_ratios, report, caps, warnings = assess(m)
    # The margin screen can only restrict F1. Keep the original declaration in metrics.
    margin = report["margin_stress"]
    if margin:
        original = ex.get(keys[0])
        margin["declared_capital_check"] = original
        if margin["passed"] is False or (original is True and margin["passed"] is None):
            ex[keys[0]] = margin["passed"]
        margin["effective_capital_check"] = ex.get(keys[0])
    labels = dict(zip(POINTS, FIELDS+keys))
    ratios = {}
    missing = []
    notes = []
    for code, key in labels.items():
        v = (ex if code[0]=="F" else m).get(key)
        if v is None:
            missing.append(key)
            ratios[code] = 0
        elif code.startswith("F"):
            ratios[code] = int(v)
        elif code in ("D4", "E4", "E5"):
            ratios[code] = {"yes":1,"partial":.5,"no":0,"none":0,"2x":1,
                            "1.5x":1/3,"all":1,"some":1/3}[v]
        elif code == "E6":
            risk = _interp(v, [(0,1),(15,1),(30,.75),(50,.25),(75,0)])
            ratios[code] = risk
        else:
            curve = ANCHORS["PARAM" if code=="E3" else code]
            ratios[code] = _interp(abs(v) if code=="B3" else v, curve)/max(y for x,y in curve)
    for k in ("mc_dd99_pct","mc_loss_rate","mc_ruin_rate","mc_margin_rate"):
        if m.get(k) is None:
            missing.append(k)
    if m.get("mc_dd95_pct") is not None:
        # Half the evidence weight is the tail drawdown. Missing subtests earn no credit.
        ratios["E6"] *= .5 + sum(weight * max(0,1-m[k]/limit) for k,weight,limit in [
            ("mc_dd99_pct",.2,100),("mc_loss_rate",.1,.2),("mc_ruin_rate",.1,.05),
            ("mc_margin_rate",.1,.1)] if m.get(k) is not None)
    labels.update(zip(risk_ratios, LABELS))
    ratios.update(risk_ratios)
    missing.extend(report["missing"])
    notes.extend(warnings)
    scores = {k:round(v*POINTS[k]+1e-10,1) for k,v in ratios.items()}
    layers = {l:round(sum(v for k,v in scores.items() if k[0]==l),1) for l in LAYER_MAX}
    total = round(sum(layers.values()),1)
    if layers["G"] < 12:
        caps["G below 12/15"] = "B+"
        report["revalidation_required"] = True
    if m["validation"] == "historical":
        caps["historical only"] = "B+"
    if not m["params_frozen"]:
        caps["parameters not frozen"] = "B"
    if m["trades"] < 100:
        caps["small sample"] = "B"
    if m.get("pbo") is None or m.get("dsr") is None:
        caps["selection evidence incomplete"] = "B+"
    if (m.get("pbo") or 0) >= .5:
        caps["PBO >= 50%"] = "B"
    if m.get("trials_k") and samples_constant(m):
        notes.append("No dispersion across trial Sharpes. Check trial coverage.")
    if (m.get("dsr") or 0) >= .975 and (m.get("pbo") or 0) >= .4:
        notes.append("High DSR and elevated PBO. Review trial dependence and selection.")
    if m["max_drawdown_pct"] == 0 and m["drawdown_duration_months"] > 0:
        notes.append("Positive underwater duration with zero drawdown.")
    if m["max_drawdown_pct"] < abs(m["worst_month_pct"]):
        notes.append("Check drawdown and monthly return conventions.")
    if m["sortino"] < m["sharpe"] or m["sharpe"] > 3:
        notes.append("Review risk-adjusted return inputs.")
    if m.get("t_stat") is not None and m["sharpe"]:
        ratio = abs(m["t_stat"]/m["sharpe"])/math.sqrt(m["backtest_years"])
        if not .5 <= ratio <= 2:
            notes.append("Check t-statistic annualization.")
    if m.get("mc_margin_rate") is not None and m["mc_margin_rate"]>0:
        notes.append("Simulated equity fell below the supplied maintenance threshold.")
    if ex.get(keys[0]) is False or (m.get("mc_ruin_rate") or 0) >= .05:
        caps["capital risk"] = "C"
    if abs(unreconciled_pnl) > .01:
        notes.append("Reconcile trade P&L and change in equity.")
    raw = grade(total)
    grades = [g for _,g in GRADES]
    final = max([raw,*caps.values()],key=grades.index)
    evidence = ["dsr","pbo","sqn","trials_k","wfe","walk_forward_positive_ratio",
                "param_sensitivity","cost_stress","regimes","robust_without_top3",
                "mc_dd95_pct","mc_dd99_pct","mc_loss_rate","mc_ruin_rate","mc_margin_rate"]
    count = COVERAGE_ITEMS + (5 if report["target_stress"] else 0)
    confidence = (30*sum(m.get(k) is not None for k in evidence)/len(evidence)
                  + 10*(count-len(report["missing"]))/count
                  + 20*sum(ex.get(k) is not None for k in keys)/len(keys)
                  + 10*m["params_frozen"] + min(10,m["trades"]/10)
                  + {"historical":5,"untouched":15,"forward":20}[m["validation"]])
    failed = [k for k in keys if ex.get(k) is False]
    ready = ("failed" if failed else "incomplete" if missing or caps or notes or
             m["validation"]!="forward" else "checks complete")
    weakest = min(layers,key=lambda l:layers[l]/LAYER_MAX[l])
    return dict(status="scored",version=VERSION,name=m.get("name"),total=total,
                raw_grade=raw,grade=final,confidence=round(confidence,1),readiness=ready,
                caps=caps,notes=notes,missing=missing,failed=failed,weakest=weakest,
                weakest_item=labels[min(ratios,key=ratios.get)],layers=layers,scores=scores,
                labels=labels, resilience=report)
