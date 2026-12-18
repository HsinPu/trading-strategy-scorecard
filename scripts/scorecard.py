#!/usr/bin/env python3
"""Trading Strategy Scorecard v1.1 - universal 0-100 strategy evaluation.

v1.1: DSR replaces the t-stat proxy; adds SQN, PBO, WFE and trials_k.

Usage:
    python scorecard.py <metrics.json>

Exit codes: 0 = scored, 1 = vetoed, 2 = usage error.
"""
import json
import sys

LAYER_MAX = {"A": 18, "B": 24, "C": 18, "D": 20, "E": 20}


def _f(m, key, default=0.0):
    v = m.get(key, default)
    if v is None:
        return float(default)
    return float(v)


def score(m):
    veto = []
    if _f(m, "expectancy_r") <= 0:
        veto.append("Expectancy <= 0（含成本後沒有優勢）")
    if _f(m, "profit_factor") < 1.1:
        veto.append("Profit Factor < 1.1")
    if int(m.get("trades", 0) or 0) < 30:
        veto.append("交易樣本 < 30 筆（資料不足，退回補做）")
    if m.get("backtest_years") is not None and float(m["backtest_years"]) < 1:
        veto.append("回測期間 < 1 年（資料不足，退回補做）")
    if not m.get("has_oos", False):
        veto.append("沒有樣本外 / walk-forward 驗證（退回補做）")
    if _f(m, "max_drawdown_pct") > 50:
        veto.append("MaxDD > 50%")
    if m.get("rules_clear", True) is False:
        veto.append("規則不清 / 反覆改參數")
    if m.get("known_bias", False) is True:
        veto.append("有未修正的偏誤（look-ahead / survivorship）")
    if veto:
        return {"veto": veto}

    s = {}
    notes = []

    e = _f(m, "excess_return_pp")
    s["A1 超額年化報酬"] = 9 if e >= 10 else 6 if e >= 3 else 3 if e >= 0 else 0
    x = _f(m, "expectancy_r")
    s["A2 Expectancy(R)"] = 5 if x >= 0.30 else 3 if x >= 0.15 else 1 if x > 0 else 0
    pf = _f(m, "profit_factor")
    s["A3 Profit Factor"] = 4 if pf >= 2.0 else 3 if pf >= 1.5 else 2 if pf >= 1.2 else 0

    dd = _f(m, "max_drawdown_pct")
    s["B1 MaxDD"] = 9 if dd <= 10 else 6 if dd <= 20 else 4 if dd <= 30 else 2 if dd <= 40 else 0
    d = _f(m, "drawdown_duration_months")
    s["B2 回撤持續"] = 5 if d <= 3 else 3 if d <= 6 else 1 if d <= 12 else 0
    wm = abs(_f(m, "worst_month_pct"))
    s["B3 最大單月虧損"] = 5 if wm <= 5 else 3 if wm <= 10 else 1 if wm <= 20 else 0
    ls = int(m.get("max_losing_streak", 0) or 0)
    s["B4 最大連敗"] = 5 if ls <= 5 else 3 if ls <= 8 else 1 if ls <= 12 else 0

    sh = _f(m, "sharpe")
    s["C1 Sharpe"] = 7 if sh >= 2 else 5 if sh >= 1 else 3 if sh >= 0.5 else 0
    if sh > 3:
        notes.append("Sharpe > 3：標記疑似過擬合，需 DSR/PBO 進一步驗證")
    so = _f(m, "sortino")
    s["C2 Sortino"] = 6 if so >= 2.5 else 4 if so >= 1.5 else 2 if so >= 1 else 0
    ca = _f(m, "calmar")
    s["C3 Calmar"] = 5 if ca >= 1.0 else 3 if ca >= 0.5 else 1 if ca >= 0.25 else 0

    tr = int(m.get("trades", 0) or 0)
    s["D1 交易筆數"] = 5 if tr >= 100 else 3 if tr >= 50 else 1 if tr >= 30 else 0

    dsr = m.get("dsr")
    if dsr is None:
        s["D2 DSR"] = 0
        notes.append("缺 dsr 欄位：請提供 Deflated Sharpe Ratio（0-1，需 trials_k）")
    else:
        dsr = float(dsr)
        s["D2 DSR"] = 5 if dsr >= 0.95 else 2 if dsr >= 0.90 else 0
        if m.get("trials_k") is None:
            notes.append("有 dsr 但缺 trials_k（試過幾個變體）— 請補上以便覆核")

    sqn = m.get("sqn")
    if sqn is None:
        s["D3 SQN"] = 0
        notes.append("缺 sqn 欄位（System Quality Number）")
    else:
        sqn = float(sqn)
        s["D3 SQN"] = 4 if sqn >= 2.5 else 2 if sqn >= 2.0 else 1 if sqn >= 1.6 else 0

    rt = str(m.get("robust_without_top3", "no"))
    s["D4 極端交易依賴"] = {"yes": 4, "partial": 2, "no": 0}.get(rt, 0)

    pbo = m.get("pbo")
    if pbo is None:
        s["D5 PBO"] = 0
        notes.append("缺 pbo 欄位（Probability of Backtest Overfitting，0-1）")
    else:
        pbo = float(pbo)
        s["D5 PBO"] = 2 if pbo < 0.25 else 1 if pbo < 0.50 else 0

    wf = _f(m, "walk_forward_positive_ratio")
    s["E1 樣本外/走步"] = 5 if wf >= 1.0 else 3 if wf >= 2 / 3 else 1 if wf >= 0.5 else 0

    wfe = m.get("wfe")
    if wfe is None:
        s["E2 WFE"] = 0
        notes.append("缺 wfe 欄位（Walk-Forward Efficiency = OOS 年化 / IS 年化）")
    else:
        wfe = float(wfe)
        s["E2 WFE"] = 3 if wfe >= 0.5 else 1 if wfe >= 0.3 else 0

    ps = str(m.get("param_sensitivity", "high"))
    s["E3 參數敏感度"] = {"low": 4, "medium": 2, "high": 0}.get(ps, 0)
    cs = str(m.get("cost_stress", "none"))
    s["E4 成本壓力"] = {"2x": 3, "1.5x": 1, "none": 0}.get(cs, 0)
    rg = str(m.get("regimes", "none"))
    s["E5 跨市況"] = {"all": 3, "some": 1, "none": 0}.get(rg, 0)
    mc = str(m.get("monte_carlo", "none"))
    s["E6 Monte Carlo"] = {"pass": 2, "weak": 1, "none": 0}.get(mc, 0)

    total = sum(s.values())
    grade = "A" if total >= 85 else "B" if total >= 70 else "C" if total >= 55 else "D"
    layers = {L: sum(v for k, v in s.items() if k.startswith(L)) for L in LAYER_MAX}
    return {"scores": s, "layers": layers, "layer_max": LAYER_MAX,
            "total": total, "grade": grade, "notes": notes}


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
    print("---")
    for L, mx in r["layer_max"].items():
        print(f"{L} 層: {r['layers'][L]}/{mx}")
    print(f"總分: {r['total']}/100  等級: {r['grade']}")
    info = {k: m.get(k) for k in ("trials_k", "backtest_years", "turnover_pm", "capacity_usdt")
            if m.get(k) is not None}
    if info:
        print("資訊:", ", ".join(f"{k}={v}" for k, v in info.items()))
    for n in r.get("notes", []):
        print("註: " + n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
