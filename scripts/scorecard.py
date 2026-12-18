#!/usr/bin/env python3
"""Trading Strategy Scorecard - 0-100 universal strategy evaluation.

Usage:
    python scorecard.py <metrics.json>

Exit codes: 0 = scored, 1 = vetoed, 2 = usage error.
"""
import json
import sys


def score(m):
    """Return {'veto': [...]} or {'scores': {...}, 'total': int, 'grade': str, 'notes': [...]}."""
    veto = []
    if m.get("expectancy_r", 0) <= 0:
        veto.append("Expectancy <= 0（含成本後沒有優勢）")
    if m.get("profit_factor", 0) < 1.1:
        veto.append("Profit Factor < 1.1")
    if m.get("trades", 0) < 30:
        veto.append("交易樣本 < 30 筆（資料不足，退回補做）")
    if not m.get("has_oos", False):
        veto.append("沒有樣本外 / walk-forward 驗證（退回補做）")
    if m.get("max_drawdown_pct", 0) > 50:
        veto.append("MaxDD > 50%")
    if m.get("rules_clear", True) is False:
        veto.append("規則不清 / 反覆改參數")
    if m.get("known_bias", False) is True:
        veto.append("有未修正的偏誤（look-ahead / survivorship）")
    if veto:
        return {"veto": veto}

    s = {}
    notes = []

    e = float(m["excess_return_pp"])
    s["A1 超額年化報酬"] = 10 if e >= 10 else 6 if e >= 3 else 3 if e >= 0 else 0
    x = float(m["expectancy_r"])
    s["A2 Expectancy(R)"] = 5 if x >= 0.30 else 3 if x >= 0.15 else 1 if x > 0 else 0
    pf = float(m["profit_factor"])
    s["A3 Profit Factor"] = 5 if pf >= 2.0 else 4 if pf >= 1.5 else 2 if pf >= 1.2 else 0

    dd = float(m["max_drawdown_pct"])
    s["B1 MaxDD"] = 10 if dd <= 10 else 7 if dd <= 20 else 4 if dd <= 30 else 2 if dd <= 40 else 0
    d = float(m["drawdown_duration_months"])
    s["B2 回撤持續"] = 5 if d <= 3 else 3 if d <= 6 else 1 if d <= 12 else 0
    wm = abs(float(m["worst_month_pct"]))
    s["B3 最大單月虧損"] = 5 if wm <= 5 else 3 if wm <= 10 else 1 if wm <= 20 else 0
    ls = int(m["max_losing_streak"])
    s["B4 最大連敗"] = 5 if ls <= 5 else 3 if ls <= 8 else 1 if ls <= 12 else 0

    sh = float(m["sharpe"])
    s["C1 Sharpe"] = 8 if sh >= 2 else 6 if sh >= 1 else 3 if sh >= 0.5 else 0
    if sh > 3:
        notes.append("Sharpe > 3：標記疑似過擬合，需 DSR 等進一步驗證")
    so = float(m["sortino"])
    s["C2 Sortino"] = 6 if so >= 2.5 else 4 if so >= 1.5 else 2 if so >= 1 else 0
    ca = float(m["calmar"])
    s["C3 Calmar"] = 6 if ca >= 1.0 else 4 if ca >= 0.5 else 2 if ca >= 0.25 else 0

    tr = int(m["trades"])
    s["D1 交易筆數"] = 6 if tr >= 100 else 4 if tr >= 50 else 2 if tr >= 30 else 0
    t = float(m["t_stat"])
    s["D2 統計顯著性"] = 5 if t >= 2 else 2 if t >= 1 else 0
    rt = str(m["robust_without_top3"])
    s["D3 極端交易依賴"] = {"yes": 4, "partial": 2, "no": 0}.get(rt, 0)

    wf = float(m["walk_forward_positive_ratio"])
    s["E1 樣本外/走步"] = 6 if wf >= 1.0 else 4 if wf >= 2 / 3 else 2 if wf >= 0.5 else 0
    ps = str(m["param_sensitivity"])
    s["E2 參數敏感度"] = {"low": 5, "medium": 3, "high": 0}.get(ps, 0)
    cs = str(m["cost_stress"])
    s["E3 成本壓力"] = {"2x": 4, "1.5x": 2, "none": 0}.get(cs, 0)
    rg = str(m["regimes"])
    s["E4 跨市況"] = {"all": 3, "some": 1, "none": 0}.get(rg, 0)
    mc = str(m["monte_carlo"])
    s["E5 Monte Carlo"] = {"pass": 2, "weak": 1, "none": 0}.get(mc, 0)

    total = sum(s.values())
    grade = "A" if total >= 85 else "B" if total >= 70 else "C" if total >= 55 else "D"
    return {"scores": s, "total": total, "grade": grade, "notes": notes}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        m = json.load(f)
    r = score(m)
    name = m.get("name", "")
    if name:
        print(f"策略: {name}")
    if "veto" in r:
        print("否決 — 不評分:")
        for v in r["veto"]:
            print("  - " + v)
        return 1
    for k, v in r["scores"].items():
        print(f"{k:<18s} {v}")
    print(f"總分: {r['total']}/100  等級: {r['grade']}")
    for n in r.get("notes", []):
        print("註: " + n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
