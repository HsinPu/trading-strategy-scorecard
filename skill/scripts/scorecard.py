"""Trading Strategy Scorecard CLI and importable score(m)."""
import argparse
import csv
import math
import json
import sys
from pathlib import Path

from analytics import equity_metrics, trade_metrics, selection, stress, walk
from model import VERSION, LAYER_MAX, POINTS, PROFILES, score, validate


def strict_object(items):
    result = {}
    for k,v in items:
        if k in result:
            raise ValueError(f"duplicate key {k}")
        result[k]=v
    return result


def evaluate(path, args):
    m = json.loads(Path(path).read_text(encoding="utf-8-sig"),object_pairs_hook=strict_object)
    validate(m)
    audit = {}
    if args.equity:
        if args.benchmark_pp is None:
            raise ValueError("specify --benchmark-pp for equity mode")
        values,details,days,e,returns = equity_metrics(args.equity,args.benchmark_pp)
        audit["equity"]=details
        m.update(values)
        if args.maintenance is not None and args.maintenance >= e[0]:
            raise ValueError("maintenance must be below opening capital")
        if args.trades:
            values,audit["trades"] = trade_metrics(args.trades,days,e[0],args.maintenance,args.runs,args.seed)
            m.update(values)
            audit["unreconciled_pnl"] = details["net"]-audit["trades"]["net"]
        if args.candidates:
            values,audit["selection"] = selection(args.candidates,days,returns)
            m.update(values)
            m["trial_sharpes_daily"]=audit["selection"].pop("trial_sharpes_daily")
        if args.folds:
            m.update(walk(args.folds,days))
        if args.stress:
            m.update(stress(args.stress,details["net"]))
    result=score(m)
    if result["status"]=="scored" and abs(audit.get("unreconciled_pnl",0))>.01:
        result["notes"].append("Reconcile trade P&L and change in equity.")
        if result["readiness"]=="checks complete":
            result["readiness"]="incomplete"
    result["version"]=VERSION
    return dict(**result,metrics=m,diagnostics=audit)


def render(r):
    if r["status"]!="scored":
        return r["status"]+" — "+", ".join(r.get("missing") or r.get("veto"))
    lines = [f"{r['name'] or 'Strategy'}  v{VERSION}  稽核 PASS",
             f"品質 {r['total']:.1f}/100  {r['grade']}  原始等級 {r['raw_grade']}",
             f"驗證可信度 {r['confidence']:.1f}/100  實盤準備 {r['readiness']}"]
    if "delta_from_first" in r:
        lines.append(f"相對首份 {r['delta_from_first']:+.1f}")
    for layer,points in r["layers"].items():
        lines.append(f"{layer}  {points:.1f}/{LAYER_MAX[layer]}")
        for k,v in r["scores"].items():
            if k.startswith(layer):
                lines.append(f"  {k} {r['labels'][k]}  {v:.1f}/{POINTS[k]}")
    lines.append(f"最弱層 {r['weakest']}  最低項 {r['weakest_item']}")
    for field in ("caps","missing","failed","notes"):
        if r[field]:
            lines.append(f"{field} — {r[field]}")
    lines.append("僅供研究，非投資建議。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        if "--json" in sys.argv:
            self.exit(2, json.dumps(dict(status="invalid",error=message))+"\n")
        super().error(message)


def main():
    p=Parser(description=__doc__)
    p.add_argument("metrics",nargs="+",help="one JSON file or several versions to compare")
    for flag in ("trades","equity","candidates","folds","stress"):
        p.add_argument("--"+flag,metavar="CSV")
    p.add_argument("--benchmark-pp",type=float)
    p.add_argument("--maintenance",type=float)
    p.add_argument("--runs",type=int,default=10000)
    p.add_argument("--seed",type=int,default=161)
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    if any(getattr(args,k) is not None for k in ("trades","candidates","folds","stress","benchmark_pp")) and not args.equity:
        p.error("CSV mode requires --equity")
    if args.equity and len(args.metrics)!=1:
        p.error("evaluate CSV separately before comparison")
    if not 100<=args.runs<=100000 or (args.maintenance is not None and
            (not math.isfinite(args.maintenance) or args.maintenance<=0 or not args.trades)):
        p.error("runs must be 100..100000 and maintenance requires trades and a positive finite value")
    try:
        results=[evaluate(path,args) for path in args.metrics]
        if len(results)>1:
            first=results[0]
            for r in results:
                if (first['status']==r['status']=='scored' and
                        first['metrics']['profile']==r['metrics']['profile']):
                    r['delta_from_first']=round(r['total']-first['total'],1)
        if args.json:
            print(json.dumps(results[0] if len(results)==1 else results,
                             ensure_ascii=False,allow_nan=False,indent=2))
        else:
            print("\n\n".join(map(render,results)))
        return int(any(r["status"]!="scored" for r in results))
    except (ValueError,OSError,ArithmeticError,csv.Error) as exc:
        print(json.dumps({"status":"invalid","error":str(exc)}) if args.json else str(exc),file=sys.stderr)
        return 2


if __name__=="__main__":
    if hasattr(sys.stderr,"reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
