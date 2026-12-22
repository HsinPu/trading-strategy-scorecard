"""Independent all-in cost checks. Never infer an itemized broker bill from a net total."""
import math
from datetime import date

from inputs import keys, label, number, require

TRADE_COST = "units gross fees slippage pnl".split()


def registration(m, missing):
    spec = m.get("cost_spec") or {}
    keys(spec, ("basis", "source", "rates", "alignment"), "cost_spec")
    for k in ("basis", "source", "rates"):
        if not spec.get(k):
            missing.append("cost_spec."+k)
    if spec.get("source"):
        label(spec["source"], "cost source")
    if spec.get("basis"):
        require(spec["basis"] in ("platform","aggregate","assumed"), "cost basis")
    alignment = spec.get("alignment") or {}
    keys(alignment, ("clock","volume","roll"), "platform and engine alignment")
    for key in ("clock","volume","roll"):
        if key in alignment:
            pair = alignment[key]
            require(isinstance(pair,list) and len(pair)==2 and all(label(v,key) for v in pair),
                    "expected engine and platform "+key)
        elif spec.get("basis")=="platform":
            missing.append("platform alignment "+key)
    rates = spec.get("rates") or {}
    symbols = {a["symbol"] for a in m["assets"]}
    keys(rates, symbols, "cost rates")
    for s in sorted(symbols):
        if s not in rates:
            missing.append("cost terms "+s)
            continue
        r = rates[s]
        fields = ("fee", "slippage", "fee_bps", "slippage_bps")
        keys(r, fields, "cost terms")
        if not all(k in r for k in fields[:2]):
            missing.append("round-trip costs "+s)
        for k, x in r.items():
            number(x, "cost "+k, 0)
    return spec


def check_trade(t, rates, unit, key):
    """Reconcile pre-friction gross less both costs. A unit is a currency tick, not a budget."""
    r = rates.get(t.get("symbol"), {})
    if not all(t.get(k) is not None for k in TRADE_COST) or not all(k in r for k in ("fee","slippage")):
        return False
    for k in TRADE_COST:
        number(t[k], key+" "+k)
    require(t["units"]>0 and min(t["fees"],t["slippage"])>=0, key+" cost signs")
    if any(r.get(k,0)>0 for k in ("fee_bps","slippage_bps")) and not t.get("turnover"):
        return False
    turnover = number(t.get("turnover",0), key+" turnover", 0)
    for k, field in (("fee","fees"),("slippage","slippage")):
        expected = r[k]*t["units"]+r.get(k+"_bps",0)*turnover/10000
        require(abs(expected-t[field])<=unit/2+1e-8, key+" "+k+" disagrees with schedule")
    require(abs(t["gross"]-t["fees"]-t["slippage"]-t["pnl"])<=unit/2+1e-8, key+" gross-to-net cost mismatch")
    return True


def reconcile(m, accounts, missing):
    spec = m.get("cost_spec") or {}
    unit = m.get("unit")
    mode = spec.get("basis")
    out = dict(basis=mode, source=spec.get("source"), state="unverified", accounts={}, rows=[])
    if not mode or not unit or not m.get("start") or not m.get("end"):
        return out
    prior_missing = len(missing)
    for tag, trades in accounts.items():
        checked = sum(all(t.get(k) for k in ("symbol","signal_at","entry_at","exit_at")) and
                      check_trade(t, spec.get("rates") or {}, unit, tag+" "+t["trade_id"]) for t in trades)
        if checked != len(trades):
            missing.append(tag+" gross and cost ledger")
        else:
            out["accounts"][tag] = dict(checked=checked, **{
                k:math.fsum(t[k] for t in trades) for k in TRADE_COST})
    fixed = accounts["fixed"]
    rows = m["platform_costs"]
    out["alignment_differences"] = [k for k,pair in sorted((spec.get("alignment") or {}).items()) if pair[0]!=pair[1]]
    if mode=="assumed":
        require(not rows,"unexpected platform evidence with assumed costs")
        return out
    if not rows or not fixed or "fixed" not in out["accounts"]:
        missing.append("platform cost evidence")
        return out
    def same(x, y):
        return abs(x-y)<=unit/2+1e-8
    if mode=="aggregate":
        previous = None
        covered = 0
        for r in rows:
            keys(r, ("start","end","trades","pnl","source"), "aggregate statement")
            if any(k not in r for k in ("start","end","source","pnl","trades")):
                missing.append("aggregate statement fields")
                continue
            start,end = (date.fromisoformat(r[k]) for k in ("start","end"))
            require(m["start"]<=r["start"]<=r["end"]<=m["end"] and
                    start.isoformat()==r["start"] and end.isoformat()==r["end"] and
                    (previous is None or start>previous), "platform period or overlap")
            previous = end
            require(type(r["trades"]) is int and r["trades"]>=0,"platform count")
            group = [t for t in fixed if r["start"]<=t["exit_at"][:10]<=r["end"]]
            covered += len(group)
            net = math.fsum(t["pnl"] for t in group)
            gross = math.fsum(t["gross"] for t in group)
            units = math.fsum(t["units"] for t in group)
            match = len(group)==r["trades"] and same(net,r["pnl"])
            out["rows"].append(dict(r, matched=match, engine_count=len(group),engine_net=net,
                gross=gross,units=units,difference=net-r["pnl"],
                implied_per_unit=(gross-r["pnl"])/units if units and len(group)==r["trades"] else None))
        if covered!=len(fixed):
            missing.append("platform period coverage")
            return out
    else:
        expected = {t["trade_id"]:t for t in fixed}
        fields = ["trade_id","symbol","signal_at","entry_at","exit_at","source",*TRADE_COST]
        for r in rows:
            keys(r, fields, "platform fill")
            if any(k not in r for k in fields):
                missing.append("platform fill fields")
                continue
            t = expected.pop(r["trade_id"],None)
            require(t is not None,"foreign platform trade")
            require(r["units"]>0 and min(r["fees"],r["slippage"])>=0 and
                    same(r["gross"]-r["fees"]-r["slippage"],r["pnl"]),"platform gross-to-net")
            require(r["signal_at"]<=r["entry_at"]<=r["exit_at"],"platform timestamps")
            match = (all(t.get(k)==r[k] for k in ("symbol","signal_at","entry_at","exit_at","units")) and
                     all(same(t[k],r[k]) for k in TRADE_COST[1:]))
            out["rows"].append(dict(trade_id=r["trade_id"],matched=match,source=r["source"],
                difference=t["pnl"]-r["pnl"]))
        if expected:
            missing.append("platform trade coverage")
            return out
    if out["alignment_differences"] or any(not r["matched"] for r in out["rows"]):
        out["state"] = "mismatch"
    elif (out["rows"] and spec.get("source") and len(missing)==prior_missing and
          (mode!="platform" or len(spec.get("alignment") or {})==3)):
        out["state"] = mode
    return out
