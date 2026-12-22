"""Evaluate one or more v4 bundles, or export the engine replay manifest."""
import argparse
import csv
import json
import sys
from pathlib import Path

from inputs import TABLES, VERSION, csv_rows, parse, require, validate
from model import GRADES, LAYER_MAX, compare, score
from replays import manifest
from transfer import ranking


def load(path, args):
    m = parse(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(m, dict) and m.get("version") != VERSION:
        raise ValueError("legacy input: use its original version or collect v4 settings, daily equity, "
                         "timed trades, regimes, checks, bars, both replay ladders, gap, execution, registered parameter and compound runs")
    validate(m)
    for name in TABLES:
        for filename in getattr(args, name, []) or []:
            m.setdefault(name, []).extend(csv_rows(name,filename))
    if args.walk_intraday:
        require("walk_account" in m, "walk_account required")
        m["walk_account"].setdefault("intraday",[]).extend(csv_rows("intraday", args.walk_intraday))
    return m


def evaluate(path, args):
    try:
        return score(load(path,args))
    except (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError, csv.Error) as e:
        raise ValueError(f"{path}: {e}") from e


def display(total):
    if total is None:
        return "—"
    digits = 2
    while digits < 15 and any((total < t) != (round(total,digits) < t) or
                              (total < t) != (round(total/10,digits+1) < t/10)
                              for t,_ in GRADES):
        digits += 1
    return f"{total:.{digits}f}/1000  {total/10:.{digits+1}f}/100"


def render(r):
    s = r["summary"]
    verdict = ("Failed (score withheld)" if r["status"]=="veto" else
               "Pending evidence" if r["status"]=="incomplete" else
               "Passed" if s["live_decision"]=="manual_review" else "Failed review gate")
    lines = [f"Evaluation summary  {r['name'] or 'Scorecard'} v{r['version']}",
             f"{verdict}  Official {display(s['overall_score'])}  Grade {s['quality_grade'] or '—'}  "
             f"Review {s['live_decision']}",
             f"Status {r['status']}  Raw grade {s['raw_grade'] or '—'}  Validation {s['validation']}  "
             f"Confidence {s['confidence']}/100  Execution {s['execution']}"]
    lines.append(f"Scope {s['scope']}  Subtotal {s['uncapped_score']}  Score caps {s['score_caps']}")
    report=r["review"]
    if report["transfer"]:
        lines.append(f"Adjusted {s['adjusted_score']}  Ceiling {s['ceiling']}  Transfer {report['transfer']}")
    lines.append("Selection exposure  "+str(report["selection"]))
    lines.append("Selection replays  "+str(report["training"]))
    lines.append("Costs  "+str({k:v for k,v in report["costs"].items() if k!="rows"}))
    lines.append("Recent 30/50  "+str(report["recent"]))
    lines.append("Real high volatility  "+str(report["real_high"]))
    lines.append("Stress limits  "+str(report["stress"]))
    for k in ("veto","missing","notes","caps"):
        if r[k]:
            lines.append(k+"  "+json.dumps(r[k],ensure_ascii=False))
    lines.append("Review reasons  "+", ".join(s["review_reasons"]))
    for layer, maximum in LAYER_MAX.items():
        value = r["layers"][layer]
        lines.append(f"{layer}  {value if value is not None else '—'}/{maximum}")
        for code, item in r["items"].items():
            if code[0] == layer:
                v = item["points"]
                lines.append(f"  {code} {item['field']}  {v if v is not None else '—'}/{item['maximum']} "
                             f"{item['state']}  {item['raw']} {item['unit']}")
    for key in ("selection_audit","sensitivity","reconciliation","stages","daily_path","first_hits","funding_event","first_shortfall_at","simulation"):
        if key in r["baseline"]:
            lines.append(key+"  "+str(r["baseline"][key]))
    lines.append("Checks  "+str(r["execution"]["items"]))
    lines.append("Margin  "+str(r["execution"]["margins"]))
    g = r["resilience"]
    lines.append(f"Plan {g['plan_id']}  runs {g['total_complete']}/{g['total_required']}  minimum {g['minimum']}")
    for k in ("actual_risk","g4_points","coverage","first_crossings","baseline_risk","current_multiple","range_limit"):
        lines.append(k+"  "+str(g[k]))
    for run in g["runs"] + g["challenges"]:
        lines.append(run["run_id"]+"  "+str({k:v for k,v in run.items() if k not in ("plan_id","market_id")}))
    d = r["dual"]
    lines.append(f"Combined coverage {d['total_complete']}/{d['total_required']}")
    lines.append("Walk diagnostics  "+str(r["diagnostics"]))
    if r["walk_resilience"]:
        lines.append("Walk margins  "+str(r["walk_execution"]["margins"]))
        lines.append("Walk stress  "+str(r["walk_resilience"]))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    p = Parser(description=__doc__)
    p.add_argument("metrics",nargs="+")
    for name in TABLES:
        flags = ["--"+name]
        if "_" in name:
            flags.append("--"+name.replace("_","-"))
        if name == "scenarios":
            flags.append("--target-runs")
        p.add_argument(*flags, dest=name, action="append", metavar="CSV")
    p.add_argument("--walk-intraday",metavar="CSV")
    p.add_argument("--plan",action="store_true",help="print schedules and engine paths as JSON")
    p.add_argument("--json",action="store_true")
    try:
        args = p.parse_args(argv)
        require(len(args.metrics)==1 or not (args.walk_intraday or any(getattr(args,n) for n in TABLES)),
                "batch mode requires self-contained bundles")
        if args.plan:
            require(len(args.metrics)==1,"one plan per call")
            obj = manifest(load(args.metrics[0],args), export=True)
            print(json.dumps(obj,allow_nan=False))
            return int(bool(obj["missing"]))
        results = [evaluate(path,args) for path in args.metrics]
        comparisons = [compare(results[0],r) for r in results[1:]]
        if args.json:
            obj = results[0] if len(results)==1 else dict(results=results,comparisons=comparisons,research_ranking=ranking(results))
            print(json.dumps(obj,allow_nan=False))
        else:
            print("\n\n".join(map(render,results)))
            if comparisons:
                print("Research ranking (no change to review eligibility)",ranking(results))
            for row in comparisons:
                print(row)
        return int(any(r["status"]!="scored" for r in results))
    except (ValueError,OSError,KeyError,TypeError,IndexError,ArithmeticError,csv.Error) as exc:
        error = dict(status="invalid",version=VERSION,error=str(exc))
        print(json.dumps(error) if "--json" in argv or "--plan" in argv else str(exc),file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
