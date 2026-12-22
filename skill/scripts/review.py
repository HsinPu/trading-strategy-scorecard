"""v4.3 evidence, grade and point ceilings. Does not create an alternative total."""
import math
from costs import reconcile
from paths import ALTERNATIVES, real_high
from selection import trial_ceiling, verify


def rolling(rows, capital):
    """Closed trades ordered by exit, not signal. Rebase each window to unchanged initial capital."""
    if not capital or any(t.get("pnl") is None or not t.get("exit_at") for t in rows):
        return {}
    rows=sorted(rows,key=lambda t:(t["exit_at"],t["trade_id"]))
    report={}
    for n in (30,50):
        windows=[]
        for end in range(n,len(rows)+1):
            subset=rows[end-n:end]
            p=[t["pnl"] for t in subset]
            net=math.fsum(p)
            loss=-math.fsum(min(x,0) for x in p)
            pf=math.fsum(max(x,0) for x in p)/loss if loss else None
            high=cash=capital
            dd=peak=0
            for v in p:
                cash+=v
                high=max(cash,high)
                dd=max(dd,high-cash)
                peak=max(peak,(high-cash)/high*100)
            reasons=[]
            if net<=0:reasons.append("net <= 0")
            if pf is not None and pf<1.10:reasons.append("PF < 1.10")
            if dd>=.10*capital:reasons.append("closed drawdown >= 10% capital")
            windows.append(dict(first=subset[0]["trade_id"],last=subset[-1]["trade_id"],
                start=subset[0]["exit_at"],end=subset[-1]["exit_at"],n=n,net=net,pf=pf,dd=dd,
                capital_dd_pct=100*dd/capital,peak_dd_pct=peak,failed=reasons))
        bad=[r for r in windows if r["failed"]]
        report[str(n)]=dict(count=len(windows),failed=len(bad),first_failed=bad[0] if bad else None,
            latest=windows[-1] if windows else None,worst_net=min(windows,key=lambda r:r["net"],default=None),
            worst_dd=max(windows,key=lambda r:r["dd"],default=None))
    return report


def policy(m,plan,b,g,wg,checks,missing):
    accounts={"fixed":m["trades"]}
    if wg:
        accounts["walk"]=checks.pop("_normalized_trades")
    costs=reconcile(m,accounts,missing)
    train=verify(m,plan,accounts.get("walk",[]),missing)
    risk=trial_ceiling(b["selection_audit"])
    recent={tag:rolling(ts,m.get("capital")) for tag,ts in accounts.items()}
    real=real_high(m["bars"],accounts)
    caps,grades={},{}
    def restrict(issue,value,grade):
        caps[issue]=value
        grades[issue]=grade
    if b["phase"]=="historical":
        restrict("no independent period",799,"B")
        if risk and risk["ceiling"]<799:
            restrict("selection exposure",risk["ceiling"],"B")
    elif b["phase"]=="untouched":
        restrict("independent holdout only",899,"A−")
    if train["mode"]=="reconstruction":
        restrict("no nested selection",749,"B−")
    if train["failed"]:
        restrict("insufficient deployed training",749,"B−")
    if train["shared_failed"]:
        restrict("insufficient shared training",749,"B−")
    if costs["state"]=="mismatch":
        restrict("platform cost mismatch",749,"B−")
    elif costs["state"]!="platform":
        restrict("itemized platform costs unverified",849,"B+")
    for tag,windows in recent.items():
        failed=[k for k,v in windows.items() if v["latest"] and v["latest"]["failed"]]
        if failed:
            restrict(tag+" rolling failure "+"/".join(failed),749 if len(failed)==2 else 799,
                     "B−" if len(failed)==2 else "B")
        if any(not v["latest"] for v in windows.values()):
            restrict(tag+" recent sample too small",849,"B+")
    stress={}
    for tag,z in (("fixed",g),("walk",wg)):
        if not z:continue
        detail=stress[tag]=dict(invalid=[],thin=[],unchanged=[],weak=[],restricted=[],real_thin=[],real_weak=[])
        for r in z["runs"]+z["challenges"]:
            if r["kind"]=="parameter" or r["issues"]:continue
            rid=r["run_id"]
            if r.get("invalid_prices"):
                detail["invalid"].append(rid)
            if z["minimum"] is not None and r["trades"]<z["minimum"]:
                detail["thin"].append(rid)
            if any((s.get("blocked_fraction") or 0)>=.90 for s in r.get("price_checks",{}).values()):
                detail["restricted"].append(rid)
            if r["kind"] in ALTERNATIVES:
                if any(not s["changed_directions"] for s in r["price_checks"].values()):
                    detail["unchanged"].append(rid)
                if r["net"]<=0 or (r["pf"] is not None and r["pf"]<1.1):
                    detail["weak"].append(rid)
        for sym,v in real[tag].items():
            if v["thin"]:detail["real_thin"].append(sym)
            elif v["net"]<=0 or (v["pf"] is not None and v["pf"]<1.10):
                detail["real_weak"].append(sym)
        for kind,failed in detail.items():
            if failed:
                if kind in ("invalid","thin","restricted","unchanged"):
                    restrict(tag+" stress "+kind,749,"B−")
                else:
                    restrict(tag+" stress "+kind,799,"B")
    return dict(selection=risk,training=train,costs=costs,recent=recent,real_high=real,
                stress=stress,point_caps=caps,grade_caps=grades)
