"""Development-only transfer checks and a separate downside-adjusted ordering."""
from bisect import bisect_right
from collections import defaultdict
from math import fsum, sqrt
from statistics import median


def compressed(value, ceiling):
    """Map the upper band continuously to the existing maximum."""
    start = .9 * ceiling
    if value <= start or ceiling == 1000:
        return value
    return min(ceiling, start + (value-start)*(ceiling-start)/(1000-start))


def states(bars):
    """Classify at session open. Never include the active session's range."""
    groups = defaultdict(list)
    for bar in bars:
        seq = groups[bar["symbol"]]
        if not seq or seq[-1]["start"] != bar["start"]:
            seq.append(dict(bar))
        g = seq[-1]
        g["high"] = max(g["high"],bar["high"])
        g["low"] = min(g["low"],bar["low"])
    result = {}
    for symbol,seq in groups.items():
        history = defaultdict(list)
        times, labels = [], []
        for g in seq:
            prev = history[g["session"]]
            label = None
            if len(prev) >= 65:
                label = "expansion" if median(prev[-5:]) > median(prev[-65:-5]) else "contraction"
            times.append(g["start"])
            labels.append(label)
            prev.append((g["high"]-g["low"])/g["open"])
        result[symbol] = times,labels
    return result


def mean(values):
    return fsum(values)/len(values) if values else 0.


def retained(current, reference):
    return min(1.,max(0.,current/reference)) if reference > 0 else 0.


def transfer(trades, bars, windows):
    ordered = sorted(trades,key=lambda t:(t["exit_at"],t["trade_id"]))
    lookup = states(bars)
    by_state = {"expansion":[],"contraction":[]}
    by_fold = {w["fold_id"]:[] for w in windows}
    returns = []
    for t in ordered:
        value = t["pnl"]/t["risk"]
        returns.append(value)
        by_fold[t["fold_id"]].append(value)
        times,labels = lookup[t["symbol"]]
        idx = bisect_right(times,t["signal_at"])-1
        if idx >= 0 and labels[idx]:
            by_state[labels[idx]].append(value)
    n = len(returns)
    early, late = mean(returns[:n//2]),mean(returns[n//2:])
    persistence = retained(late,early)
    positive = mean([mean(v)>0 for v in by_fold.values()])
    regimes = {}
    for key,values in by_state.items():
        ratio = retained(mean(values),mean(returns))
        regimes[key] = dict(n=len(values),mean_r=mean(values),retention=ratio,
                            credit=ratio*min(1,len(values)/20))
    weaker = min(r["credit"] for r in regimes.values())
    time_loss = 25*(1-persistence)+25*(1-positive)
    state_loss = 50*(1-weaker)
    removed = sorted([v for v in returns if v>0],reverse=True)[:3]
    downside = sqrt(mean([min(0,v)**2 for v in returns]))
    robust = (fsum(returns)-fsum(removed))/n
    return dict(n=n,early_r=early,late_r=late,retention=persistence,positive_share=positive,
                folds={k:dict(n=len(v),mean_r=mean(v)) for k,v in by_fold.items()},
                regimes=regimes,unclassified=n-sum(map(len,by_state.values())),
                time_loss=time_loss,state_loss=state_loss,removed_r=removed,
                downside_rms=downside,robust_mean_r=robust,research_index=robust/max(.1,downside))


def ranking(results):
    """Only rank valid, comparable studies. Exact ties share a competition rank."""
    from model import compare
    if not results or any(not compare(results[0],r)["comparable"] for r in results):
        return []
    rows = [dict(name=r["name"],index=r["review"]["transfer"]["research_index"],
                 position=i,official=r["total"],decision=r["summary"]["live_decision"])
            for i,r in enumerate(results)]
    rows.sort(key=lambda x:-x["index"])
    for i,row in enumerate(rows):
        row["rank"] = rows[i-1]["rank"] if i and rows[i-1]["index"]==row["index"] else i+1
    return rows
