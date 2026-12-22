"""Preregister the outer walk and verify exact deployable training samples."""
import math
from collections import Counter
from copy import deepcopy
from datetime import date

from costs import check_trade
from inputs import digest, keys, label, number, require, utc
from walkforward import covered, stats


def trial_ceiling(audit):
    """Grade policy, not an estimate of an effective number of independent trials."""
    if any(audit.get(k) is None for k in ("trials","rounds","walk_reused","stress_reused")):
        return None
    size = 10*min(10,len(str(audit["trials"]))-1)
    history = 25*int(audit["rounds"]>=2 or audit["walk_reused"])
    stress = 25*int(audit["stress_reused"])
    return dict(size=size,history=history,stress=stress,ceiling=799-size-history-stress)


def registration(m, windows, missing):
    spec = m.get("review_plan") or {}
    fields = ("mode","source","used_through","universe","training","batches")
    keys(spec,fields,"review_plan")
    for k in fields:
        if spec.get(k) is None:
            missing.append("review_plan."+k)
    mode = spec.get("mode")
    if mode is not None:
        require(mode in ("nested","static","reconstruction"),"selection mode")
    if spec.get("source") is not None:
        label(spec["source"],"selection procedure source")
    last = spec.get("used_through")
    if last is not None:
        require(date.fromisoformat(last).isoformat()==last and (not m.get("end") or last<=m["end"]),
                "selection cutoff")
    audit = m.get("selection_audit") or {}
    declared = all(audit.get(k) is not None for k in ("trials","rounds","source","walk_reused","stress_reused"))
    batches = spec.get("batches",[])
    require(isinstance(batches,list),"search batches")
    for b in batches:
        keys(b,("trials","source"),"search batch")
        require(type(b.get("trials")) is int and b["trials"]>0,"batch trials")
        label(b.get("source"),"batch source")
    if declared and "batches" in spec:
        require(len(batches)==max(1,audit["rounds"]) and
                sum(b["trials"] for b in batches)==audit["trials"],"search batches disagree with selection_audit")
    pool = spec.get("universe",[])
    require(isinstance(pool,list) and all(label(x,"candidate ID") for x in pool) and
            len(pool)==len(set(pool)) and "CASH" not in pool,"unique selection universe")
    if mode=="nested":
        for w in windows:
            span = (date.fromisoformat(w["end"])-date.fromisoformat(w["start"])).days+1
            require(span<=366, "nested test fold longer than one year")
        if windows and last:
            require(last<windows[0]["start"],"nested rule design after first test")
        require(len(pool)>1,"nested selection needs the full candidate list")
        if audit.get("trials") is not None:
            require(len(pool)==audit["trials"],"nested selection must replay every registered trial")
    elif mode:
        require(not pool,"candidate list only applies to nested selection")
    if mode=="static":
        require(not m.get("fitted") and len({w["model_id"] for w in windows})<=1,
                "static rules cannot be fitted or change models")
        if windows and last:
            require(last<windows[0]["start"],"static selection after deployment")
        require(not declared or not (audit.get("walk_reused") or audit.get("stress_reused") or audit["rounds"]>=2),
                "reused results require nested or reconstruction mode")
    terms = spec.get("training") or {}
    keys(terms,("min_trades","min_pf","min_expectancy"),"training requirements")
    if mode in ("nested","reconstruction"):
        for k in ("min_trades","min_pf","min_expectancy"):
            if terms.get(k) is None:
                missing.append("training."+k)
        if terms.get("min_trades") is not None:
            require(type(terms["min_trades"]) is int and terms["min_trades"]>=16,"min_trades >= 16")
        for k, floor in (("min_pf",1.1),("min_expectancy",0)):
            if terms.get(k) is not None:
                number(terms[k],k,floor)
    return {w["fold_id"]:prefix_identity(m["bars"],w["train_end"]) for w in windows}


def prefix_identity(bars, cutoff):
    subset = [b for b in bars if b["at"][:10]<=cutoff]
    return dict(prefix_id=digest(subset),bars=len(subset),train_end=cutoff,
                last_at=max((b["at"] for b in subset),default=None))


def rule_identity(model_id, module):
    return digest([model_id,module])


def materialize_candidates(bars, cutoff, universe, replay):
    """Trusted Python engine adapter only. No callback or expression is read from JSON.
    The supplied bars must already be UTC-normalized. No test bar or shared mutable buffer.
    """
    prefix = [b for b in bars if utc(b["at"])[:10]<=cutoff]
    return [dict(model_id=v,trades=replay(v,deepcopy(prefix))) for v in sorted(universe)]


def qualified(summary, terms):
    return (summary["trades"]>=terms["min_trades"] and
            summary["per_trade"]>terms["min_expectancy"] and
            (summary["pf"] is None or summary["pf"]>=terms["min_pf"]))


def choose(results):
    """Largest fee-adjusted net per closed trade. Stable ID tie break, otherwise stay flat."""
    ids = [k for k,r in results.items() if r["qualified"]]
    return min(ids,key=lambda k:(-results[k]["per_trade"],k)) if ids else "CASH"


def _sample(m, rows, window, terms, module=None):
    require(isinstance(rows,list),"training trades")
    regular = "trade_id symbol signal_at entry_at exit_at pnl gross units fees slippage".split()
    ids = set()
    for t in rows:
        keys(t,regular+["features","turnover"],"training trade")
        for k in regular:
            require(k in t,"missing training "+k)
        tid = label(t["trade_id"],"training trade ID")
        require(tid not in ids,"repeated training trade")
        ids.add(tid)
        signal,entry,exit_ = (utc(t[k]) for k in ("signal_at","entry_at","exit_at"))
        require(m["start"]<=signal[:10] and signal<=entry<=exit_ and
                exit_[:10]<=window["train_end"]<window["start"],"training labels outside cutoff")
        require(t["symbol"] in m["cost_spec"]["rates"],"unknown training symbol")
        if m.get("fill_rule") in ("next_open","next_close","next_bar_open","mixed_next_bar"):
            require(signal<entry,"training fill before next bar")
        if module is not None:
            require(covered(t.get("features"),module["bounds"]),"training outside deployed bounds")
        require(check_trade(t,m["cost_spec"]["rates"],m["unit"],"training "+tid),"training costs")
    result = stats(rows)
    return dict(result,qualified=qualified(result,terms),
                orders_id=digest(sorted(rows,key=lambda t:t["trade_id"])))


def _joint_id(trades):
    # Module receipts contain additional features. Match each joint fill and both cost legs.
    rows = [{k:v for k,v in t.items() if k!="features"} for t in trades]
    return digest(sorted(rows,key=lambda t:t["trade_id"]))


def build_nested(settings, replay, deployment):
    """Run a predeclared annual (or shorter) inner selection on physical prefixes.

    replay(model_id, prefix) returns every closed training trade of a candidate.
    deployment(model_id, prefix) returns {module_id: {trades: [...], shared: [...]}}.
    The latter orders must reassemble the selected account. No callback comes from input.
    Call this before running the outer account. Pass only the selected ID to each fold.
    """
    from inputs import normalize
    from walkforward import registration as walk_plan
    m = normalize(settings)
    missing=[]
    windows,_ = walk_plan(m,missing)
    prefix_ids = registration(m,windows,missing)
    spec = m["review_plan"]
    require(spec["mode"]=="nested" and not missing,"complete nested design required")
    modules = {z["id"]:z for z in m["walk_spec"]["modules"]}
    rows=[]
    for w in windows:
        end = w["train_end"]
        candidates = materialize_candidates(m["bars"],end,spec["universe"],replay)
        scores = {x["model_id"]:_sample(m,x["trades"],w,spec["training"]) for x in candidates}
        winner = choose(scores)
        support = []
        if winner!="CASH":
            prefix = [deepcopy(b) for b in m["bars"] if b["at"][:10]<=end]
            details = deployment(winner,prefix)
            require(isinstance(details,dict) and details and set(details)<=set(modules),"training modules")
            for k in sorted(details):
                keys(details[k],("trades","shared"),"module training records")
                support.append(dict(module_id=k,rule_id=rule_identity(winner,modules[k]),**details[k]))
        rows.append(dict(fold_id=w["fold_id"],model_id=winner,source=spec["source"],
                         prefix_id=prefix_ids[w["fold_id"]]["prefix_id"],candidates=candidates,
                         active_modules=[t["module_id"] for t in support],modules=support))
    for row,w in zip(rows,windows):
        w["model_id"]=row["model_id"]
    m["selection_replays"]=rows
    verify(m,dict(prefixes=prefix_ids),[],missing)
    require(not missing,"incomplete nested evidence: "+str(missing))
    return rows


def verify(m, plan, walk, missing):
    """Reconstruct the ranking and the actual support at every enabled module and fold."""
    spec = m.get("review_plan") or {}
    mode = spec.get("mode")
    out = dict(mode=mode, source=spec.get("source"), used_through=spec.get("used_through"),
               folds=[], supported_ratio=None, qualifying_windows=None, failed=[], shared_failed=[], full_selection=False)
    if not mode or not m.get("walk_spec") or not m.get("unit") or not m.get("start"):
        return out
    windows = m["walk_spec"].get("windows",[])
    modules = {a["id"]:a for a in m["walk_spec"].get("modules",[])}
    replays = {s["fold_id"]:s for s in m["selection_replays"]}
    terms = spec.get("training") or {}
    if not windows or not modules:
        return out
    if mode=="static":
        require(not replays,"static rules must not submit refits")
        for t in walk:
            require(t.get("model_id")==windows[0]["model_id"],"static walk model")
        out.update(supported_ratio=1,qualifying_windows=1,full_selection=True)
        return out
    if any(terms.get(k) is None for k in ("min_trades","min_pf","min_expectancy")) or not (m.get("cost_spec") or {}).get("rates"):
        return out
    active,good = Counter(),Counter()
    valid_windows = 0
    for w in windows:
        key = w["fold_id"]
        rec = replays.pop(key,None)
        if rec is None or any(rec.get(k) is None for k in
            ("model_id","source","prefix_id","modules","active_modules","candidates")):
            missing.append("selection replay "+key)
            continue
        prefix = plan["prefixes"][key]
        require(prefix["bars"] and prefix["prefix_id"]==rec["prefix_id"] and w["model_id"]==rec["model_id"],
                "selection prefix or model mismatch "+key)
        ids = rec["active_modules"]
        require(isinstance(ids,list) and set(ids)<=set(modules) and len(set(ids))==len(ids),"active modules")
        require(bool(ids)==(w["model_id"]!="CASH"),"cash fold must have no active modules")
        for t in walk:
            if t.get("fold_id")==key:
                require(t.get("model_id")==w["model_id"] and t.get("module_id") in ids,
                        "walk used a different model or inactive module")
        candidates = {}
        require(isinstance(rec["candidates"],list),"selection candidates")
        for c in rec["candidates"]:
            keys(c,("model_id","trades"),"selection candidate")
            cid = label(c.get("model_id"),"candidate model")
            require(cid in spec["universe"] and cid not in candidates,"unregistered or duplicate candidate")
            candidates[cid] = _sample(m,c.get("trades"),w,terms)
        if set(candidates)!=set(spec["universe"]):
            missing.append("incomplete candidate pool "+key)
            continue
        if mode=="nested":
            require(choose(candidates)==w["model_id"],"winner not selected by frozen net per trade")
            if m.get("walk") and m.get("capital"):
                fold = next((r for r in m["walk"] if r["start"]==w["start"]),None)
                if fold and "is_cagr" in fold:
                    days = (date.fromisoformat(w["train_end"])-date.fromisoformat(m["start"])).days+1
                    implied = math.expm1(math.log1p(fold["is_cagr"])*days/365.25)*m["capital"]
                    expected = candidates.get(w["model_id"],{}).get("net",0)
                    require(abs(implied-expected)<=m["unit"]+1e-8,"selected training window net")
        samples,joint = {},[]
        require(isinstance(rec["modules"],list),"module replays")
        for t in rec["modules"]:
            keys(t,("module_id","rule_id","trades","shared"),"deployed module sample")
            mid = t.get("module_id")
            require(mid in ids and mid not in samples,"inactive or duplicate training module")
            require(t.get("rule_id")==rule_identity(w["model_id"],modules[mid]),"deployment rule mismatch")
            if t.get("trades") is None or t.get("shared") is None:
                missing.append("isolated and shared module training "+key+" "+mid)
                continue
            samples[mid] = _sample(m,t["trades"],w,terms,modules[mid])
            shared = samples[mid]["shared"] = _sample(m,t["shared"],w,terms,modules[mid])
            joint.extend(t["shared"])
            if not shared["qualified"]:
                out["shared_failed"].append([key,mid])
            active[mid]+=1
            if samples[mid]["qualified"]:
                good[mid]+=1
            else:
                out["failed"].append([key,mid])
        if set(samples)!=set(ids):
            missing.append("deployed training modules "+key)
            continue
        require(len(joint)==len({t["trade_id"] for t in joint}),"duplicate shared training trade")
        if mode=="nested" and ids:
            selected = next(x for x in rec["candidates"] if x["model_id"]==w["model_id"])
            require(_joint_id(joint)==_joint_id(selected["trades"]),"shared training differs from selected account")
        valid_windows += int(bool(ids) and all(s["qualified"] for s in samples.values()))
        out["folds"].append(dict(**prefix,fold_id=key,model_id=w["model_id"],source=rec["source"],
                                 modules=samples,candidates=candidates))
    require(not replays,"unregistered selection folds")
    if len(out["folds"])==len(windows):
        by_module = {mid:good[mid]/active[mid] for mid in sorted(active)}
        out.update(by_module=by_module,supported_ratio=min(by_module.values(),default=0),
                   qualifying_windows=valid_windows/len(windows),full_selection=mode=="nested")
    return out
