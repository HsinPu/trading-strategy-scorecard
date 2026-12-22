"""Two prefix-stable counterfactuals plus genuine, lagged high-volatility cohorts."""
from bisect import bisect_right
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from inputs import number, require

ALTERNATIVES = ("inverse","rotation")


def counterfactual(bars, kind, tick):
    """Reciprocal return or alternating forward/inverse blocks. Time and OHLC order survive."""
    require(kind in ALTERNATIVES,"path kind")
    rows = []
    tick = Decimal(str(tick))
    previous_session = direction = None
    previous_price = last = Decimal(str(bars[0]["open"]))
    index = -1
    for b in bars:
        if b["start"]!=previous_session:
            previous_session = b["start"]
            index+=1
            sign = -1 if kind=="inverse" or index//5%2 else 1
            if sign!=direction:
                direction = sign
                raw_base,base = previous_price,last
        def price(k):
            raw = Decimal(str(b[k]))
            value = base*raw/raw_base if sign>0 else base*raw_base/raw
            return float((value/tick).quantize(Decimal(1),rounding=ROUND_HALF_UP)*tick)
        order = ("open","high","low","close") if sign>0 else ("open","low","high","close")
        rows.append([b["at"],*(price(k) for k in order)])
        previous_price = Decimal(str(b["close"]))
        last = max(tick,Decimal(str(rows[-1][-1])))
    return rows


def inspect_path(path,bars,asset,first_active):
    """Record invalid raw quotes before protecting price-positive engines. Never credit a repair."""
    cap = asset.get("entry_ceiling")
    if cap is not None:
        require(number(cap,"entry ceiling")>0,"entry ceiling")
    def blank():
        return dict(bars=0,nonpositive=0,minimum_raw=None,first_invalid=None,
                    entry_ceiling=cap,above_ceiling=0,changed_directions=0,moves=0)
    a,w = blank(),blank()
    prev = None
    for i,(p,b) in enumerate(zip(path,bars,strict=True)):
        at,o,h,l,c = p
        require(at==b["at"] and l<=min(o,c)<=max(o,c)<=h,"synthetic candle")
        if l<=0:
            p[1:] = [max(asset["tick"],x) for x in p[1:]]
        for z in ((a,w) if first_active and at[:10]>=first_active else (a,)):
            z["bars"]+=1
            z["minimum_raw"] = l if z["minimum_raw"] is None else min(z["minimum_raw"],l)
            z["nonpositive"]+=int(l<=0)
            if l<=0 and not z["first_invalid"]:
                z["first_invalid"]=at
            if cap is not None:
                z["above_ceiling"]+=int(c>cap)
            if z["bars"]>1:
                old=b["close"]-bars[i-1]["close"]
                new=p[-1]-prev
                z["moves"]+=1
                z["changed_directions"]+=int(old*new<0)
        prev=p[-1]
    for z in (a,w):
        z["blocked_fraction"] = z["above_ceiling"]/z["bars"] if cap and z["bars"] else None
    return dict(fixed=a,walk=w)


def real_high(bars, accounts):
    """Use the preceding same-clock range relative to 60 earlier complete sessions."""
    from walkforward import stats
    series = defaultdict(list)
    for b in bars:
        groups = series[b["symbol"]]
        if not groups or groups[-1]["start"]!=b["start"]:
            groups.append(dict(start=b["start"],clock=b["session"],open=b["open"],hi=b["high"],lo=b["low"]))
        g = groups[-1]
        g.update(hi=max(g["hi"],b["high"]),lo=min(g["lo"],b["low"]))
    result = {key:{} for key in accounts}
    for symbol,groups in sorted(series.items()):
        history = defaultdict(list)
        for g in groups:
            past = history[g["clock"]]
            g["flag"] = None
            if len(past)>=61:
                reference=sorted(past[-61:-1])
                level=reference[44]
                g["flag"] = past[-1]>=level and past[-1]>0 and reference[-1]>reference[0]
            past.append((g["hi"]-g["lo"])/g["open"])
        times=[g["start"] for g in groups]
        for tag, trades in accounts.items():
            own=[t for t in trades if t.get("symbol")==symbol and t.get("signal_at") and t.get("pnl") is not None]
            high,unknown=[],0
            for t in own:
                at=t["signal_at"]
                k=bisect_right(times,at)-1
                # Use the last session already opened. Its future closing timestamp
                # cannot determine whether an order belongs to a high-volatility cohort.
                if k<0 or groups[k]["flag"] is None:
                    unknown+=1
                elif groups[k]["flag"]:
                    high.append(t)
            minimum=max(30,(len(own)+4)//5)
            result[tag][symbol]=dict(stats(high), total=len(own), unclassified=unknown,
              minimum=minimum, thin=len(high)<minimum, ids=[t["trade_id"] for t in high])
    return result
