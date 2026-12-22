"""Deterministic educational engine for integration tests only. No market or broker data."""
import argparse
import csv
from copy import deepcopy
import json
from datetime import date, timedelta
from pathlib import Path

from inputs import AUDIT, NESTED, TABLES, VERSION
from margin import checklist
from replays import manifest


def side(paths, s, j):
    # Direction at the next open uses only the previous completed candle.
    if not j:
        return 1
    _,o,h,l,_ = paths[s][j-1]
    return 1 if h+l>=2*o else -1


def replay(paths, capital, cost=1, gap=1, skip=0):
    """Trade one unit per symbol from open to close with no within-bar feedback."""
    cash = capital
    fills, equity = [], []
    for j, bars in enumerate(zip(*paths.values())):
        at = bars[0][0]
        for s, (_,o,h,l,c) in zip(paths,bars):
            if skip and j%skip==0:
                continue
            direction = side(paths,s,j)
            entry = o+direction*(gap-1)*.5
            pnl = direction*(c-entry)-cost
            cash += pnl
            fills.append([s+str(j),at,pnl,24+cost,cost])
        equity.append([at,cash])
    return fills,equity


def delayed(paths, capital, delay, multiple):
    """New signals while an entry or exit is pending are ignored for this example."""
    cash = capital
    fills, equity, receipts = [], [], []
    pending = {}
    next_signal = 0
    cost = 1 * multiple
    for j, bars in enumerate(zip(*paths.values())):
        at = bars[0][0]
        if j == next_signal:
            next_signal += 1 + 2*delay
            if j + 2*delay < min(map(len, paths.values())):
                pending = {s:(j, None) for s in paths}
        floating = 0
        for s, (_, o, _, _, c) in zip(paths, bars):
            if s not in pending:
                continue
            signal, entry = pending[s]
            if j == signal + delay:
                pending[s] = (signal, o)
                entry = o
            if entry is None:
                continue
            if j == signal + 2*delay:
                pnl = side(paths,s,signal)*(c-entry)-cost
                cash += pnl
                tid = s+str(signal)
                fills.append([tid, at, pnl, 24+cost, cost])
                receipts.append([tid, 1, cost, delay, j-(signal+delay)])
                del pending[s]
            else:
                floating += side(paths,s,signal)*(c-entry)-cost
        equity.append([at, cash+floating])
    return fills, equity, receipts


def generate(profiles=("generic",), traits=(), *, dense=False, nested=False):
    first = 60 if nested else 30
    capital = 12000
    start = date(2020,1,1)
    days = [str(start+timedelta(days=i)) for i in range((478+30*nested) if dense else 400)]
    m = dict(version=VERSION,schema_version=4,max_score=1000,name="Synthetic test only",strategy_id="example",params_id="fixed",
             account="demo",currency="USD",unit=.01,source="demo.py",frozen_at=days[174]+"T00:00:00Z",
             timezone="UTC",fill_rule="next_open",costs="1 per unit",sizing="one per symbol",benchmark_pp=0,
             capital=capital,start=days[0],end=days[-1],validation="historical",base_shortfall=False,
             fitted=False, perturbations=[dict(variant="skip", scope="deployment", change="skip every 31st bar")],
             selection_audit=dict(rounds=1, walk_reused=False, stress_reused=False, trials=3,
                                  source="demo.py synthetic single batch"),
             risk_control=dict(budget_status="declared",budget_pct=2,limit_verified=True,
                               limit_source="synthetic boundary test",current_multiple=1),
             simulation=dict(runs=100,seed=161,maintenance=100),regimes=["low","medium","high"],
             assets=[],bars=[],trades=[],candidates=[],stress=[],scenarios=[],base_exposures={},
             stages=[dict(stage_id="forward",strategy_id="example",params_id="fixed",
                          start=days[200],end=days[-1],first_seen_at=days[200]+"T16:00:00Z",
                          unused=True,source="synthetic clock")])
    m.update({k:k!="known_bias" for k in AUDIT})
    m.update(review_plan=dict(mode="static",source="demo.py constant synthetic rule",
         used_through=days[first-1],universe=[],training={},batches=[dict(trials=3,source="demo fixture")]),
         cost_spec=dict(basis="platform",source="synthetic matched unit test",rates={},
                   alignment=dict(clock=["UTC"]*2,volume=["unused"]*2,roll=["cash"]*2)),
         platform_costs=[],selection_replays=[])
    paths = {}
    for i,profile in enumerate(profiles):
        s = f"X{i}"
        a = dict(symbol=s,market="demo",profile=profile,traits=list(traits),tick=.01,point_value=1,
                 timezone="UTC",mode="points",targets=[2,4,6,8,10],anchor=10000)
        if i:
            a.update(mode="percent",targets=[.02,.04,.06,.08,.1],reference_price=10000,
                     reference_at=days[0]+"T00:00:00Z")
        if profile in ("txf","crypto_perp","intraday") or "margin" in traits:
            a.update(rates=dict(initial_rate_pct=10,maintenance_rate_pct=5))
            m["base_exposures"][s]=dict(entry_leverage=2,holding_leverage=3)
        m["assets"].append(a)
        m["cost_spec"]["rates"][s]=dict(fee=1,slippage=0)
        paths[s]=[]
        for j,d in enumerate(days[::3]):
            close = 10000+(-12 if j%4==1 else 15+(j+i)%5)
            at = d+"T16:00:00+00:00"
            m["bars"].append(dict(symbol=s,start=d+"T08:00:00Z",session="day",at=at,
                                  open=10000,high=10020+5*dense+j//5,low=9980,close=close))
            paths[s].append([at,10000,10020+5*dense+j//5,9980,close])
    fills,curve = replay(paths,capital)
    for i,(tid,at,pnl,risk,fees) in enumerate(fills):
        d = at[:10]
        m["trades"].append(dict(trade_id=tid,symbol=list(paths)[i%len(paths)],signal_at=d+"T08:00:00Z",
                               order_at=d+"T08:01:00Z",entry_at=d+"T09:00:00Z",exit_at=at,
                               units=1,gross=pnl+fees,slippage=0,
                               pnl=pnl,fees=fees,risk=risk,regime=m["regimes"][i%3],classified_at=d+"T07:00:00Z"))
    m["platform_costs"]=[dict(source="synthetic test ledger",
         **{k:t[k] for k in ("trade_id","symbol","signal_at","entry_at","exit_at","units","gross","fees","slippage","pnl")})
         for t in m["trades"]]
    cash = capital
    values = {t[:10]:v for t,v in curve}
    m["equity"] = [dict(date=str(start-timedelta(days=1)),equity=capital,flow=0,open_pnl=0)]
    for i,d in enumerate(days):
        last, cash = cash, values.get(d,cash)
        m["equity"].append(dict(date=d,equity=cash,flow=0,open_pnl=0))
        m["candidates"].append(dict(date=d,original=cash/last-1,inverse=last/cash-1,repeat=cash/last-1))
    m["walk"]=[]
    for j,stop in ((first,150),(150,275),(275,len(days))):
        split = m["equity"][j]["equity"]
        m["walk"].append(dict(train_end=days[j-1],start=days[j],end=days[stop-1],
                              is_cagr=(split/capital)**(365.25/j)-1,
                              oos_cagr=(1+(m["equity"][stop]["equity"]-split)/capital)**(365.25/(stop-j))-1))
    m["walk_spec"] = dict(source="synthetic fixed rule", volatility_source="prior bar absolute move",
        modules=[dict(id="entry",bounds={"prior_move":{"min":0}})],
        windows=[dict(fold_id=str(i),model_id="fixed",**{k:r[k] for k in ("train_end","start","end")})
                 for i,r in enumerate(m["walk"])])
    for i,t in enumerate(m["trades"]):
        j = i//len(paths)
        prev = paths[t["symbol"]][j-1]
        vol = abs(prev[-1]-prev[1]) if j else 15
        t.update(module_id="entry", observed_at=t["signal_at"],features={"prior_move":vol},
                 stop_distance=24,volatility=vol)
    for variant, cost, skip in (("1.5x",1.5,0),("2x",2,0),("skip",1,31)):
        results,_ = replay(paths,capital,cost,skip=skip)
        pnl = [f[2] for f in results]
        m["stress"].append(dict(kind="parameter" if skip else "cost",variant=variant,net=sum(pnl),
                                pf=sum(max(0,v) for v in pnl)/-sum(min(0,v) for v in pnl),source="demo.py"))
    m["execution"] = [dict(scope=s,check=k,result=True,source="synthetic fixture") for s,k in checklist(m)]
    if nested:
        if len(profiles)!=1:
            raise ValueError("nested demonstration uses one synthetic asset")
        from selection import build_nested
        m["review_plan"].update(mode="nested",source="demo.py three registered rules",
             universe=["original","inverse","repeat"],training=dict(min_trades=16,min_pf=1.10,min_expectancy=0))
        m["walk_spec"]["source"]="demo.py repeated selection using training prefixes"
        m["selection_replays"]=build_nested(m,training_trades,training_modules)
        for w,rec in zip(m["walk_spec"]["windows"],m["selection_replays"],strict=True):
            w["model_id"]=rec["model_id"]
            assert w["model_id"]=="original"
        # The two long rules tie on this market. Rebuild the short rule's daily return series.
        short={t["exit_at"][:10]:t["pnl"] for t in training_trades("inverse",m["bars"])}
        cash=capital
        for r in m["candidates"]:
            pnl=short.get(r["date"],0)
            r["inverse"]=pnl/cash
            cash+=pnl
    return rerun(m)


def training_trades(model_id, prefix):
    """No timestamps or labels from held-out bars are supplied to this toy engine."""
    result=[]
    for j,b in enumerate(prefix):
        prior=prefix[j-1] if j else None
        long = not prior or prior["high"]+prior["low"]>=2*prior["open"]
        direction = 1 if long or model_id=="repeat" else -1
        if model_id=="inverse":
            direction=-direction
        gross=direction*(b["close"]-b["open"])
        result.append(dict(trade_id=b["symbol"]+str(j),symbol=b["symbol"],signal_at=b["start"],
          entry_at=b["start"][:10]+"T09:00:00Z",exit_at=b["at"],gross=gross,units=1,fees=1,slippage=0,
          pnl=gross-1,features={"prior_move":abs(prior["close"]-prior["open"]) if prior else 15}))
    return result


def training_modules(model_id, prefix):
    trades=training_trades(model_id,prefix)
    return {"entry":dict(trades=trades,shared=deepcopy(trades))}


def rerun(m):
    plan = manifest(m, export=True)
    m["scenarios"], m["challenges"] = [], []
    markets = {task["run_id"]: task["prices"] for task in plan["tasks"]}
    markets["baseline"] = markets["execution"]
    for task in plan["tasks"]:
        paths = task.pop("prices")
        task.pop("directions")
        task.pop("walk_directions")
        gap = task["level"] if task["kind"]=="gap" else 1
        cost = task["level"] if task["kind"]=="execution" else 1
        fills, path = replay(paths,m["capital"],cost,gap)
        m["scenarios"].append(dict(task, source="demo.py",fills=fills,path=path,shortfall=False,
                                   exposures=m["base_exposures"],open_change=0,shock=(gap-1)*.5+cost-1))
    for task in plan["challenges"]:
        task.pop("directions")
        task.pop("walk_directions")
        paths = markets[task["parent_id"]]
        if task["kind"] == "parameter":
            fills, path = replay(paths, m["capital"], skip=31)
            if task["parent_id"] == "baseline":
                # Derive the fixture's summary again when tests replace the market.
                pnls = [t[2] for t in fills]
                loss = -sum(min(0, x) for x in pnls)
                for row in m["stress"]:
                    if row["kind"] == "parameter" and row["variant"] == task["variant"]:
                        row.update(net=sum(pnls), pf=sum(max(0,x) for x in pnls)/loss if loss else None)
        else:
            fills, path, task["frictions"] = delayed(paths, m["capital"], task["delay_bars"],
                                                       task["cost_multiple"])
        m["challenges"].append(dict(task, source="demo.py", fills=fills, path=path, shortfall=False,
                                    exposures=m["base_exposures"], open_change=0))
    windows = m["walk_spec"]["windows"]
    start = windows[0]["start"]
    active = lambda paths: {s:[b for b in bars if b[0][:10]>=start] for s,bars in paths.items()}
    w = dict(plan_id=plan["walk_plan_id"],source="demo.py active replay",base_shortfall=False,
             base_exposures=m["base_exposures"],trades=[],equity=[],stress=[],scenarios=[],challenges=[])
    for trade in m["trades"]:
        if trade["signal_at"][:10]>=start:
            window = next(x for x in windows if x["start"]<=trade["signal_at"][:10]<=x["end"])
            w["trades"].append(dict(trade,fold_id=window["fold_id"],model_id=window["model_id"]))
    original = m["equity"][(date.fromisoformat(start)-date.fromisoformat(m["start"])).days:]
    w["equity"] = [dict(r,equity=r["equity"]-original[0]["equity"]+m["capital"]) for r in original]
    for key in ("scenarios","challenges"):
        for task in m[key]:
            row = deepcopy(task)
            row["plan_id"] = plan["walk_plan_id"]
            paths = active(markets[task.get("parent_id",task["run_id"])])
            if row["kind"]=="compound":
                fills,path,row["frictions"] = delayed(paths,m["capital"],row["delay_bars"],row["cost_multiple"])
            else:
                fills,path = replay(paths,m["capital"],row["level"] if row["kind"]=="execution" else 1,
                                    row["level"] if row["kind"]=="gap" else 1,
                                    31 if row["kind"]=="parameter" else 0)
            row.update(fills=fills,path=path)
            w[key].append(row)
    for variant,cost,skip in (("1.5x",1.5,0),("2x",2,0),("skip",1,31)):
        rows,_ = replay(active(markets["baseline"]),m["capital"],cost,skip=skip)
        p = [t[2] for t in rows]
        loss = -sum(min(v,0) for v in p)
        w["stress"].append(dict(kind="parameter" if skip else "cost",variant=variant,net=sum(p),
                                pf=sum(max(0,v) for v in p)/loss if loss else None,source="demo walk"))
    m["walk_account"]=w
    return m


def write_bundle(m, folder):
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"full.json").write_text(json.dumps(m,allow_nan=False)+"\n",encoding="utf8")
    config = dict(m)
    for name in TABLES:
        rows = config.pop(name,[])
        if not rows:
            continue
        with (folder/(name+".csv")).open("w",encoding="utf8",newline="") as file:
            writer = csv.DictWriter(file,fieldnames=sorted(set().union(*rows)))
            writer.writeheader()
            for row in rows:
                writer.writerow({k:json.dumps(v,separators=(",",":")) if k in NESTED else v
                                 for k,v in row.items()})
    (folder/"settings.json").write_text(json.dumps(config,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--nested",action="store_true",help="include all candidate selection receipts")
    p.add_argument("--dense",action="store_true",help="extend the synthetic sample")
    args=p.parse_args()
    write_bundle(generate(dense=args.dense,nested=args.nested),args.directory)
