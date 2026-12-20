"""Data-only adapter. Candidate columns contain daily decimal returns."""
import csv
import math
import random
import statistics as st
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations, groupby
from pathlib import Path
from margin import EXPOSURES
from resilience import CAPITAL_DD, COLUMNS, trade_risk

YEAR = 365.25


def rows(path, required, extra=False):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        if (len(header)!=len(set(header)) or not all(header) or not set(required)<=set(header)
                or (not extra and set(required)!=set(header))):
            raise ValueError(f"{path} expected columns {required}")
        data = list(reader)
        if not data or any(None in r or not all(r.values()) for r in data):
            raise ValueError(f"{path} empty or ragged CSV")
        return data


def number(x):
    v = float(x)
    if not math.isfinite(v):
        raise ValueError("nonfinite CSV number")
    return v


def streak(values):
    return max((len(list(g)) for loss,g in groupby(values,lambda x:x<0) if loss),default=0)


def periods(days, equity):
    # The first observation is opening capital on the preceding day.
    months = {d.strftime("%Y-%m"):v for d,v in zip(days,equity)}
    if (days[-1]+timedelta(days=1)).day != 1:
        months.pop(days[-1].strftime("%Y-%m"))
    levels = list(months.values())
    rolling = {}
    for k in (3,6,12,24):
        r = [b/a-1 for a,b in zip(levels,levels[k:])]
        rolling[k] = dict(windows=len(r),positive=sum(x>0 for x in r)/len(r),
                          worst_pct=min(r)*100) if r else None
    totals = {}
    for label, fn in [("month",lambda d:str(d)[:7]),("quarter",lambda d:f"{d.year}Q{(d.month-1)//3+1}"),
                      ("year",lambda d:str(d.year))]:
        pnl = defaultdict(float)
        for i,d in enumerate(days[1:],1):
            pnl[fn(d)] += equity[i]-equity[i-1]
        best = max(pnl,key=pnl.get)
        totals[label] = dict(best=best,net_without_best=sum(pnl.values())-pnl[best],
                             pnl=dict(pnl))
    return dict(rolling=rolling,concentration=totals)


def equity_metrics(path, benchmark):
    data = rows(path,["date","equity"])
    days = [date.fromisoformat(r["date"]) for r in data]
    e = [number(r["equity"]) for r in data]
    if min(e)<=0 or len(e)<3 or any((b-a).days!=1 for a,b in zip(days,days[1:])):
        raise ValueError("need positive daily equity with opening row and contiguous dates")
    returns = [b/a-1 for a,b in zip(e,e[1:])]
    months = {str(d)[:7]:v for d,v in zip(days[1:],e[1:])}
    monthly = [b/a-1 for a,b in zip([e[0]]+list(months.values()),months.values())]
    peak, start, dd, length, underwater = e[0],0,0,0,0
    cash_dd = 0
    for i,v in enumerate(e):
        if v>=peak:
            peak,start = v,i
        else:
            underwater += 1
            length = max(length,i-start)
            dd = max(dd,1-v/peak)
            cash_dd = max(cash_dd, peak - v)
    years = len(returns)/YEAR
    growth = (e[-1]/e[0])**(1/years)-1
    downside = math.sqrt(st.fmean(min(r,0)**2 for r in returns))
    if not downside or not st.stdev(returns):
        raise ValueError("undefined daily risk ratios")
    a = st.fmean(returns)*math.sqrt(YEAR)
    values = dict(backtest_years=years, excess_return_pp=growth*100-benchmark,
                  max_drawdown_pct=dd*100, drawdown_duration_months=length*12/YEAR,
                  worst_month_pct=100*min(0,min(monthly)), sharpe=a/st.stdev(returns),
                  sortino=a/downside, calmar=growth/dd)
    return values, dict(**periods(days,e),underwater=underwater/len(returns),
                        start=days[0].isoformat(),end=days[-1].isoformat(),
                        capital=e[0],net=e[-1]-e[0],benchmark_pp=benchmark,
                        drawdown_capital_pct=100 * cash_dd / e[0]),days,e,returns


def simulate(p, capital, maintenance, block, runs, seed):
    rng = random.Random(seed)
    dds, streaks, droughts = [],[],[]
    losses = ruined = calls = 0
    if len(p)<block:
        raise ValueError("block exceeds trades")
    for _ in range(runs):
        sample = []
        while len(sample)<len(p):
            k = rng.randrange(len(p)-block+1)
            sample.extend(p[k:k+block])
        sample = sample[:len(p)]
        high = low = cash = capital
        dd = age = duration = 0
        for x in sample:
            cash += x
            low = min(low,cash)
            high = max(high,cash)
            dd = max(dd,1-cash/high)
            age = age+1 if cash<high else 0
            duration = max(age,duration)
        dds.append(dd*100)
        streaks.append(streak(sample))
        droughts.append(duration)
        losses += cash<=capital
        ruined += low<=0
        calls += maintenance is not None and low<maintenance
    def q(x,p=.95):
        return sorted(x)[math.ceil(runs*p)-1]
    return dict(mc_dd95_pct=q(dds),mc_dd99_pct=q(dds,.99),mc_loss_rate=losses/runs,
                mc_ruin_rate=ruined/runs,mc_margin_rate=calls/runs if maintenance is not None else None,
                streak95=q(streaks),underwater_trades95=q(droughts))


def trade_metrics(path,days,capital,maintenance,runs,seed):
    data = rows(path,["date","pnl","risk"],True)
    dates = [date.fromisoformat(r["date"]) for r in data]
    if dates!=sorted(dates) or dates[0]<=days[0] or dates[-1]>days[-1]:
        raise ValueError("trade dates must be ordered and within equity interval")
    p = [number(t["pnl"]) for t in data]
    risk = [number(t["risk"]) for t in data]
    if min(risk)<=0 or min(p)>=0 or len(p)<2:
        raise ValueError("need positive risk and defined profit factor")
    r = [x/y for x,y in zip(p,risk)]
    if not st.stdev(r):
        raise ValueError("undefined SQN")
    n = len(p)
    remove = lambda k: sum(sorted(p)[:-k])
    values = dict(trades=n,expectancy_r=st.fmean(r),max_losing_streak=streak(p),
                  profit_factor=sum(max(x,0) for x in p)/-sum(min(x,0) for x in p),
                  sqn=st.fmean(r)/st.stdev(r)*math.sqrt(min(100,n)),
                  robust_without_top3="yes" if remove(3)>0 else "partial" if remove(1)>0 else "no")
    sim = {k:simulate(p,capital,maintenance,k,runs,seed) for k in (1,5,10) if k<=n}
    for k,v in sim[1].items():
        if k.startswith("mc_"):
            values[k] = v
    groups = defaultdict(list)
    if "regime" in data[0]:
        for t,x in zip(data,p):
            groups[t["regime"]].append(x)
        full = len(groups)>=3 and all(len(g)>=30 and sum(g)>0 for g in groups.values())
        values["regimes"] = "all" if full else "some" if any(sum(g)>0 for g in groups.values()) else "none"
    recent = [x for d,x in zip(dates,p) if (days[-1]-d).days<365]
    loss = -sum(min(x,0) for x in recent)
    values["risk_control"], risk_details = trade_risk(dates, risk, p, capital)
    return values,dict(risk_control=risk_details,net=sum(p),without_top3=remove(3),without_top1pct=remove(math.ceil(.01*n)),
                       recent_pf=sum(max(x,0) for x in recent)/loss if loss else None,
                       groups={k:[len(g),sum(g)] for k,g in groups.items()},
                       simulation=sim,runs=runs,seed=seed,maintenance=maintenance)


def cscv(paths, blocks):
    width = len(paths[0])//blocks
    if width<2:
        raise ValueError("need at least two days per block")
    size = blocks//2*width
    moments = []
    for p in paths:
        chunks = [p[i*width:(i+1)*width] for i in range(blocks)]
        sums = [math.fsum(chunk) for chunk in chunks]
        squares = [math.fsum(v*v for v in chunk) for chunk in chunks]
        moments.append((sums,squares,math.fsum(sums),math.fsum(squares)))

    def rank_value(a,b):
        if size*b-a*a<=0:
            raise ValueError("constant split, cannot rank by Sharpe")
        return round(a/math.sqrt(size*b-a*a),13)

    failures = 0
    for selected in combinations(range(blocks),blocks//2):
        train, test = [],[]
        for a,b,x,y in moments:
            u = math.fsum(a[i] for i in selected)
            v = math.fsum(b[i] for i in selected)
            train.append(rank_value(u,v))
            test.append(rank_value(x-u,y-v))
        best = max(train)
        winners = [v for t,v in zip(train,test) if t==best]
        failures += sum(2*sum(x<v for x in test)+test.count(v)<=len(test)
                        for v in winners)/len(winners)
    return failures/math.comb(blocks,blocks//2)


def selection(path, days, target):
    data = rows(path,["date"],True)
    if [date.fromisoformat(t["date"]) for t in data]!=days[1:]:
        raise ValueError("candidate dates must match daily returns")
    columns = [c for c in data[0] if c!="date"]
    trials = [tuple(number(t[c]) for t in data) for c in columns]
    unique = list(dict.fromkeys(trials))
    if len(unique)<2 or min(map(min,unique))<=-1:
        raise ValueError("need at least two distinct return paths above -1")
    if not any(all(math.isclose(a,b,abs_tol=1e-10) for a,b in zip(t,target)) for t in unique):
        raise ValueError("target missing from candidates")
    k,n = len(trials),len(target)
    sr = [st.fmean(t)/st.stdev(t) for t in trials]
    normal = st.NormalDist()
    gamma = 0.5772156649015329
    hurdle = st.stdev(sr)*((1-gamma)*normal.inv_cdf(1-1/k)+gamma*normal.inv_cdf(1-1/(k*math.e)))
    mean,sigma = st.fmean(target),st.pstdev(target)
    z = [(r-mean)/sigma for r in target]
    skew,kurt = [st.fmean(x**i for x in z) for i in (3,4)]
    ratio = mean/st.stdev(target)
    se = math.sqrt((1-skew*ratio+(kurt-1)*ratio**2/4)/(n-1))
    pbo = {s:cscv(unique,s) for s in (8,10,12,14)}
    return dict(trials_k=k,dsr=normal.cdf((ratio-hurdle)/se),pbo=pbo[12]),dict(
        paths=len(unique),pbo_by_blocks=pbo,trial_sharpes_daily=sr,hurdle_daily=hurdle,
        skew=skew,kurtosis=kurt)


def walk(path,days):
    folds = rows(path,["train_end","start","end","is_cagr","oos_cagr"])
    previous = days[0]
    a = b = n = wins = 0
    for f in folds:
        train,start,end = [date.fromisoformat(f[k]) for k in ("train_end","start","end")]
        if not days[0]<=train<start<=end<=days[-1] or start<=previous:
            raise ValueError("walk windows overlap or use future data")
        previous = end
        length = (end-start).days+1
        a += math.log1p(number(f["is_cagr"]))*length
        b += math.log1p(number(f["oos_cagr"]))*length
        n += length
        wins += number(f["oos_cagr"])>0
    if a<=0:
        raise ValueError("nonpositive aggregate training CAGR")
    return dict(wfe=math.expm1(b/n)/math.expm1(a/n),walk_forward_positive_ratio=wins/len(folds))


def stress(path,net):
    # Accept externally replayed fills. Do not scale a fixed trade list.
    data = rows(path,["kind","variant","net","pf"])
    variants = set()
    deltas = []
    costs = {}
    for r in data:
        key = (r["kind"],r["variant"])
        amount,pf = number(r["net"]),number(r["pf"])
        if key in variants or pf<0:
            raise ValueError("duplicate stress case or negative PF")
        variants.add(key)
        if key[0]=="parameter":
            deltas.append(abs(amount/net-1)*100)
        elif key[0]=="cost" and key[1] in ("1.5x","2x"):
            costs[key[1]] = amount>0 and pf>=1.1
        else:
            raise ValueError(f"unknown stress case {key}")
    if not deltas or not costs or net<=0:
        raise ValueError("stress needs positive baseline, cost and parameter reruns")
    return dict(param_sensitivity=max(deltas),
                cost_stress=next((k for k in ("2x","1.5x") if costs.get(k)),"none"))

def scenario_rows(path):
    """Read one actual engine rerun per unique kind and multiple."""
    data = rows(path, COLUMNS, extra=True)
    if set(data[0]).difference(COLUMNS, (CAPITAL_DD, *EXPOSURES, "plan_id")):
        raise ValueError("unknown scenario columns")
    for row in data:
        for key in (CAPITAL_DD, *EXPOSURES):
            if key in row:
                row[key] = number(row[key])
        for key in ("multiple", "drawdown_pct", "net", "max_risk_pct"):
            row[key] = number(row[key])
        row["trades"] = int(row["trades"])
        if row["capital_shortfall"] not in ("true", "false"):
            raise ValueError("capital_shortfall expects true or false")
        row["capital_shortfall"] = row["capital_shortfall"] == "true"
    return data


def target_rows(path):
    from target import RECORD
    data = rows(path, RECORD)
    for row in data:
        for key in RECORD:
            if key in ("plan_id", "capital_shortfall"):
                continue
            if key in ("trades", "up_moves", "down_moves"):
                row[key] = int(row[key])
            else:
                row[key] = number(row[key])
        if row["capital_shortfall"] not in ("true", "false"):
            raise ValueError("capital_shortfall expects true or false")
        row["capital_shortfall"] = row["capital_shortfall"] == "true"
    return data
