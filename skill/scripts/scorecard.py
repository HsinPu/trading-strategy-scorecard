"""Trading Strategy Scorecard CLI and importable score(m)."""
import argparse
import csv
import math
import json
import sys
from pathlib import Path

from analytics import equity_metrics, trade_metrics, selection, stress, walk, scenario_rows, target_rows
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
    if args.volatility_plan:
        plan = json.loads(Path(args.volatility_plan).read_text(encoding="utf-8-sig"),
                          object_pairs_hook=strict_object)
        if not isinstance(plan, dict):
            raise ValueError("volatility plan must be an object")
        m["risk_control"] = dict(m.get("risk_control") or {}, volatility_plan=plan)
    if args.target_plan:
        points = json.loads(Path(args.target_plan).read_text(encoding="utf-8-sig"),
                            object_pairs_hook=strict_object)
        m["risk_control"] = dict(m.get("risk_control") or {}, target_plan=points,
                                 target_runs=target_rows(args.target_runs))
    if args.scenarios:
        m["risk_control"] = dict(m.get("risk_control") or {}, scenarios=scenario_rows(args.scenarios))
    audit["risk_sources"] = dict(distribution="trades" if args.trades else "settings",
                                 scenarios="csv" if args.scenarios else "settings")
    if (m.get("risk_control") or {}).get("target_plan") is not None:
        audit["risk_sources"]["target_runs"] = "csv" if args.target_runs else "settings"
    if args.equity:
        if args.benchmark_pp is None:
            raise ValueError("specify --benchmark-pp for equity mode")
        values,details,days,e,returns = equity_metrics(args.equity,args.benchmark_pp)
        audit["equity"]=details
        m["risk_control"] = dict(m.get("risk_control") or {},
                                 drawdown_capital_pct=details["drawdown_capital_pct"])
        m.update(values)
        if args.maintenance is not None and args.maintenance >= e[0]:
            raise ValueError("maintenance must be below opening capital")
        if args.trades:
            values,audit["trades"] = trade_metrics(args.trades,days,e[0],args.maintenance,args.runs,args.seed)
            values["risk_control"] = {**(m.get("risk_control") or {}), **values["risk_control"]}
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
    result = score(m, unreconciled_pnl=audit.get("unreconciled_pnl", 0))
    result["version"]=VERSION
    summary = result.pop("summary")
    return dict(**result, metrics=m, diagnostics=audit, summary=summary)


CHECK_NAMES = {
    "capital": "資金", "gap": "跳空", "delay": "成交延遲", "liquidity": "流動性",
    "data_gap": "行情缺漏", "native": "原生平台對帳", "paper": "模擬交易",
    "cash_limit": "現金限制", "corporate_actions": "公司行動", "survivorship": "存活偏誤",
    "margin": "保證金", "overnight_gap": "隔夜跳空", "rollover": "換月",
    "flash_crash": "閃崩", "exchange_outage": "交易所中斷", "liquidation": "強制平倉",
    "funding": "資金費率", "session_close": "收盤平倉", "shared_capital": "共用資金",
    "joint_drawdown": "組合回撤", "correlation": "相關性",
}


def conclusion(r):
    s = r["summary"]
    ex = s["execution"]
    g = s["resilience"]
    passed = len(ex["passed"])
    count = passed + len(ex["failed"]) + len(ex["missing"])
    lines = [
        "整體評估",
        f"整體得分  {s['overall_score']:.1f}/{s['max_score']}",
        f"策略品質  {s['quality_grade']} 級（原始等級 {s['raw_grade']}）",
        f"驗證可信度  {s['confidence']:.1f}/100（證據覆蓋程度）",
        f"風險壓測  {g['score']:.1f}/{g['max_score']}（G 層）",
        f"交易執行  {ex['score']:.1f}/{ex['max_score']}（通過 {passed}/{count} 項）",
    ]
    for key, label in (("failed", "未通過"), ("missing", "待補證據")):
        if ex[key]:
            lines.append(label + "  " + "、".join(CHECK_NAMES[k] for k in ex[key]))
    untested = [k for k in r["missing"] if k not in ex["missing"]]
    if untested:
        lines.append("缺少指標  " + "、".join(untested))
    validation = {"historical": "歷史前推", "untouched": "未參與選案的樣本外驗證",
                  "forward": "前瞻驗證"}[s["validation"]]
    if s["validation"] != "forward":
        validation += "，尚缺參數凍結後的前瞻驗證"
    lines.append("驗證方式  " + validation)
    decision = s["live_decision"]
    if decision == "not_ready":
        lines.append("能否實盤  目前不宜實盤。先修正未通過的執行項目並重測。")
    elif decision == "insufficient_evidence":
        lines.append("能否實盤  證據不足，暫緩實盤。請補齊缺項並複核警訊與評級限制。")
    else:
        lines.append("能否實盤  檢查已完成，可送人工審查。評分卡不授權實盤交易。")
    return lines


def render(r):
    if r["status"] != "scored":
        reasons = ", ".join(r.get("missing") or r["veto"])
        verdict = "稽核否決，不宜實盤" if r["status"] == "veto" else "資料不足，暫緩實盤"
        return f"{r['status']} — {reasons}\n整體得分  未評分\n能否實盤  {verdict}"
    lines = [f"{r['name'] or 'Strategy'}  v{VERSION}  輸入稽核通過"]
    if "delta_from_first" in r:
        lines.append(f"相對首份 {r['delta_from_first']:+.1f}")
    for layer,points in r["layers"].items():
        lines.append(f"{layer}  {points:.1f}/{LAYER_MAX[layer]}")
        for k,v in r["scores"].items():
            if k.startswith(layer):
                lines.append(f"  {k} {r['labels'][k]}  {v:.1f}/{POINTS[k]}")
    g = r["resilience"]
    target = g["target_stress"]
    if target:
        lines.append("目標波幅壓測  點數與壓力等級分開計算，G2 和 G3 各分一半")
        for item in target["observations"]:
            label = f"  {item['target_points']:g} 點"
            if "trades" in item:
                label += (f"  上漲／下跌 {item['up_moves']}/{item['down_moves']} 波  "
                          f"成交 {item['trades']} 筆  最大初始風險 {item['max_risk_pct']:.2f}%  "
                          f"高點／本金回撤 {item['drawdown_pct']:.2f}%／{item['drawdown_capital_pct']:.2f}%")
            lines.append(label + "  " + ", ".join(item["issues"]))
        for key in ("g2_pass", "g3_pass", "first_hit_points", "first_capital_hit_points"):
            lines.append(f"  {key}  {target[key]}")
    else:
        lines.append("目標波幅未測  沿用原波動配分")
    schedule = g["volatility_schedule"]
    if schedule["mode"] == "adaptive":
        lines.append("自適應波動壓測  下列 x 代表壓力等級，各場實際倍數不同")
        for name, counts in schedule["groups"].items():
            lines.append(f"  {name}  自適應 {counts['adaptive']} 場，暖身 {counts['warmup']} 場，"
                         f"波幅中位數為零 {counts['zero_range']} 場")
        for level in schedule["levels"]:
            lines.append(f"  {level['level']:g}x 實際倍數 最小／中位／最大  "
                         f"{level['minimum']:.3f}／{level['median']:.3f}／{level['maximum']:.3f}")
        lines.append(f"跨場共同上界  {schedule['range_limit']:.3f} 倍")
    else:
        lines.append("固定倍數波動壓測")
    for label, key in (("波動必測", "required_multiples"), ("G2 通過", "g2_pass"),
                       ("G3 通過", "g3_pass")):
        lines.append(label + "  " + (", ".join(f"{x:g}x" for x in g[key]) or "無"))
    margin = g["margin_stress"]
    if margin:
        lines.append("保證金壓測  原始／維持需求占當時權益")
        for item in margin["observations"]:
            lines.append(f"  {item['multiple']:g}x  {item['initial_pct']:.2f}% / "
                         f"{item['maintenance_pct']:.2f}%")
        if margin["over_capacity"]:
            lines.append("假設保證金超過權益  " +
                         ", ".join(f"{x:g}x" for x in margin["over_capacity"]))
        if margin["missing"]:
            lines.append("缺少保證金資料  " + ", ".join(margin["missing"]))
    active_label = "有交易的波動壓力等級  " if schedule["mode"] == "adaptive" else "波動壓測有效倍數  "
    lines.append(active_label + (", ".join(f"{x:g}x" for x in g["active_multiples"]) or "缺少有交易的情境"))
    lines.append(f"波動情境逐筆風險門檻  {g['volatility_risk_limit_pct']:g}%")
    if g["volatility_over_limit"]:
        lines.append("單筆風險超標  " + ", ".join(f"{x:g}x" for x in g["volatility_over_limit"]))
    for label, key in (("權益高點回撤", "first_hit_multiple"), ("回撤金額占期初本金", "first_capital_hit_multiple")):
        for d, x in g[key].items():
            state = "已測點未觸及" if g["active_multiples"] else "缺少壓測"
            if key == "first_capital_hit_multiple" and g["missing_capital_multiples"]:
                state = "缺少本金回撤資料"
            lines.append(f"{label} ≥ {d}%  " + (f"首次觀測於 {x:g}x" if x is not None else state))
    if g["peak_risk_pct"] is not None:
        lines.append(f"最大初始風險占本金  {g['peak_risk_pct']:.3f}%")
    if g["risk_drift"] is not None:
        lines.append(f"末段／初段風險中位數  {g['risk_drift']:.3f} 倍")
    if g["current_multiple"] is not None:
        lines.append(f"目前波動  {g['current_multiple']:g}x" +
                     ("（超出已測上界）" if g["outside_range"] else ""))
    if g["revalidation_required"]:
        lines.append("風險證據需補驗或重測")
    lines.append(f"最弱層 {r['weakest']}  最低項 {r['weakest_item']}")
    if r["caps"]:
        lines.append("評級上限  " + "、".join(f"{k} ({v})" for k, v in r["caps"].items()))
    for note in r["notes"]:
        lines.append("警訊  " + note)
    lines.extend(["僅供研究，非投資建議。", ""])
    lines.extend(conclusion(r))
    return "\n".join(lines)


def invalid_message(message, as_json):
    if as_json:
        return json.dumps(dict(status="invalid", error=message,
                               summary=dict(live_decision="insufficient_evidence")))
    return f"{message}\n整體得分  未評分\n能否實盤  輸入無效，暫緩實盤"


class Parser(argparse.ArgumentParser):
    def error(self, message):
        if "--json" in sys.argv:
            self.exit(2, invalid_message(message, True) + "\n")
        super().error(invalid_message(message, False))


def main():
    p=Parser(description=__doc__)
    p.add_argument("metrics",nargs="+",help="one JSON file or several versions to compare")
    for flag in ("trades","equity","candidates","folds","stress"):
        p.add_argument("--"+flag,metavar="CSV")
    p.add_argument("--target-plan", metavar="JSON", help="schedule prepared by target.py")
    p.add_argument("--target-runs", metavar="CSV", help="paired point-target reruns")
    p.add_argument("--volatility-plan", metavar="JSON", help="schedule prepared by adaptive.py")
    p.add_argument("--scenarios", metavar="CSV", help="external volatility, gap and execution reruns")
    p.add_argument("--benchmark-pp",type=float)
    p.add_argument("--maintenance",type=float)
    p.add_argument("--runs",type=int,default=10000)
    p.add_argument("--seed",type=int,default=161)
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    if any(getattr(args,k) is not None for k in ("trades","candidates","folds","stress","benchmark_pp")) and not args.equity:
        p.error("CSV mode requires --equity")
    if args.volatility_plan and not args.scenarios:
        p.error("--volatility-plan requires --scenarios")
    if bool(args.target_plan) != bool(args.target_runs):
        p.error("supply --target-plan and --target-runs together")
    if (args.equity or args.scenarios or args.target_runs) and len(args.metrics)!=1:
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
        print(invalid_message(str(exc), args.json), file=sys.stderr)
        return 2


if __name__=="__main__":
    if hasattr(sys.stderr,"reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
