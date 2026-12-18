#!/usr/bin/env python3
"""Trading Strategy Scorecard v1.3 - universal 0-100 strategy evaluation.

v1.3: adds the GIGO / input-integrity gate (costs_included, fill_rule,
lookahead_checked) plus arithmetic consistency checks.
v1.2: continuous (piecewise-linear) scoring via anchor tables, 1 decimal,
and sub-grades (A+/A/B+/B/C+/C/D).
v1.1: DSR replaced the t-stat proxy; adds SQN, PBO, WFE and trials_k.

Usage:
    python scorecard.py <metrics.json>

Exit codes: 0 = scored, 1 = vetoed, 2 = usage error.
"""
import json
import sys

LAYER_MAX = {"A": 18, "B": 24, "C": 18, "D": 20, "E": 20}

# Anchor tables: (input value, score). Sorted by input value; linear interpolation
# between anchors; clamped to the first/last anchor outside the range.
ANCHORS = {
    "A1": [(-3.0, 0.0), (1.5, 3.0), (6.5, 6.0), (15.0, 9.0), (100.0, 9.0)],
    "A2": [(0.0, 0.0), (0.075, 1.0), (0.225, 3.0), (0.45, 5.0), (10.0, 5.0)],
    "A3": [(0.9, 0.0), (1.35, 2.0), (1.75, 3.0), (2.5, 4.0), (10.0, 4.0)],
    "B1": [(0.0, 9.0), (10.0, 9.0), (15.0, 6.0), (25.0, 4.0), (35.0, 2.0), (45.0, 0.0), (100.0, 0.0)],
    "B2": [(0.0, 5.0), (3.0, 5.0), (4.5, 3.0), (9.0, 1.0), (15.0, 0.0), (1000.0, 0.0)],
    "B3": [(0.0, 5.0), (5.0, 5.0), (7.5, 3.0), (15.0, 1.0), (25.0, 0.0), (1000.0, 0.0)],
    "B4": [(0.0, 5.0), (5.0, 5.0), (6.5, 3.0), (10.0, 1.0), (15.0, 0.0), (1000.0, 0.0)],
    "C1": [(0.0, 0.0), (0.25, 0.0), (0.75, 3.0), (1.5, 5.0), (2.5, 7.0), (100.0, 7.0)],
    "C2": [(0.0, 0.0), (0.5, 0.0), (1.25, 2.0), (2.0, 4.0), (3.0, 6.0), (100.0, 6.0)],
    "C3": [(0.0, 0.0), (0.125, 0.0), (0.375, 1.0), (0.75, 3.0), (1.5, 5.0), (100.0, 5.0)],
    "D1": [(30.0, 0.0), (40.0, 1.0), (75.0, 3.0), (125.0, 5.0), (1000000.0, 5.0)],
    "D2": [(0.80, 0.0), (0.875, 0.0), (0.925, 2.0), (0.975, 5.0), (1.0, 5.0)],
    "D3": [(1.0, 0.0), (1.3, 0.0), (1.8, 1.0), (2.25, 2.0), (3.0, 4.0), (100.0, 4.0)],
    "D5": [(0.0, 2.0), (0.125, 2.0), (0.375, 1.0), (0.625, 0.0), (1.0, 0.0)],
    "E1": [(0.0, 0.0), (0.25, 0.0), (0.583, 1.0), (0.833, 3.0), (1.0, 5.0)],
    "E2": [(0.0, 0.0), (0.15, 0.0), (0.40, 1.0), (0.65, 3.0), (1.0, 3.0), (100.0, 3.0)],
    "PARAM": [(0.0, 4.0), (10.0, 4.0), (30.0, 2.0), (60.0, 0.0), (1000.0, 0.0)],
}


def _interp(x, pts):
    """Piecewise-linear interpolation over (value, score) anchors, clamped at ends."""
    if x <= pts[0][0]:
        return float(pts[0][1])
    if x >= pts[-1][0]:
        return float(pts[-1][1])
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]
        x1, y1 = pts[i]
        if x <= x1:
            if x1 == x0:
                return float(y1)
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return float(pts[-1][1])


def _r1(v):
    return round(v + 1e-9, 1)


def _f(m, key, default=0.0):
    v = m.get(key, default)
    if v is None:
        return float(default)
    return float(v)


def grade_of(total):
    if total >= 93:
        return "A+"
    if total >= 85:
        return "A"
    if total >= 78:
        return "B+"
    if total >= 70:
        return "B"
    if total >= 62:
        return "C+"
    if total >= 55:
        return "C"
    return "D"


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

    # --- v1.3 GIGO / input-integrity gate ---
    if m.get("costs_included") is not True:
        veto.append("未確認回測已含手續費與滑價（costs_included）→ 退回補做")
    fr = str(m.get("fill_rule", "")).strip().lower()
    if fr in ("same_close", "same_bar", "close"):
        veto.append("成交假設用同根收盤（look-ahead）→ 退回補做")
    elif fr not in ("next_open", "next_close", "next_bar_open"):
        veto.append("成交假設未填（fill_rule 應為 next_open 或 next_close）→ 退回補做")
    if m.get("lookahead_checked") is not True:
        veto.append("未確認已檢查偷看未來（lookahead_checked）→ 退回補做")

    if veto:
        return {"veto": veto}

    s = {}
    notes = []

    if m.get("params_frozen") is False:
        notes.append("params_frozen=false：參數未凍結，注意過擬合")

    s["A1 超額年化報酬"] = _r1(_interp(_f(m, "excess_return_pp"), ANCHORS["A1"]))
    s["A2 Expectancy(R)"] = _r1(_interp(_f(m, "expectancy_r"), ANCHORS["A2"]))
    s["A3 Profit Factor"] = _r1(_interp(_f(m, "profit_factor"), ANCHORS["A3"]))

    s["B1 MaxDD"] = _r1(_interp(_f(m, "max_drawdown_pct"), ANCHORS["B1"]))
    s["B2 回撤持續"] = _r1(_interp(_f(m, "drawdown_duration_months"), ANCHORS["B2"]))
    s["B3 最大單月虧損"] = _r1(_interp(abs(_f(m, "worst_month_pct")), ANCHORS["B3"]))
    s["B4 最大連敗"] = _r1(_interp(int(m.get("max_losing_streak", 0) or 0), ANCHORS["B4"]))

    sh = _f(m, "sharpe")
    s["C1 Sharpe"] = _r1(_interp(sh, ANCHORS["C1"]))
    if sh > 3:
        notes.append("Sharpe > 3：標記疑似過擬合，需 DSR/PBO 進一步驗證")
    s["C2 Sortino"] = _r1(_interp(_f(m, "sortino"), ANCHORS["C2"]))
    s["C3 Calmar"] = _r1(_interp(_f(m, "calmar"), ANCHORS["C3"]))

    s["D1 交易筆數"] = _r1(_interp(int(m.get("trades", 0) or 0), ANCHORS["D1"]))

    dsr = m.get("dsr")
    if dsr is None:
        s["D2 DSR"] = 0.0
        notes.append("缺 dsr 欄位：請提供 Deflated Sharpe Ratio（0-1，需 trials_k）")
    else:
        s["D2 DSR"] = _r1(_interp(float(dsr), ANCHORS["D2"]))
        if m.get("trials_k") is None:
            notes.append("有 dsr 但缺 trials_k（試過幾個變體）— 請補上以便覆核")

    sqn = m.get("sqn")
    if sqn is None:
        s["D3 SQN"] = 0.0
        notes.append("缺 sqn 欄位（System Quality Number）")
    else:
        s["D3 SQN"] = _r1(_interp(float(sqn), ANCHORS["D3"]))

    rt = str(m.get("robust_without_top3", "no"))
    s["D4 極端交易依賴"] = {"yes": 4.0, "partial": 2.0, "no": 0.0}.get(rt, 0.0)

    pbo = m.get("pbo")
    if pbo is None:
        s["D5 PBO"] = 0.0
        notes.append("缺 pbo 欄位（Probability of Backtest Overfitting，0-1）")
    else:
        s["D5 PBO"] = _r1(_interp(float(pbo), ANCHORS["D5"]))

    s["E1 樣本外/走步"] = _r1(_interp(_f(m, "walk_forward_positive_ratio"), ANCHORS["E1"]))

    wfe = m.get("wfe")
    if wfe is None:
        s["E2 WFE"] = 0.0
        notes.append("缺 wfe 欄位（Walk-Forward Efficiency = OOS 年化 / IS 年化）")
    else:
        s["E2 WFE"] = _r1(_interp(float(wfe), ANCHORS["E2"]))

    ps = m.get("param_sensitivity")
    if isinstance(ps, (int, float)) and not isinstance(ps, bool):
        s["E3 參數敏感度"] = _r1(_interp(float(ps), ANCHORS["PARAM"]))
    else:
        s["E3 參數敏感度"] = {"low": 4.0, "medium": 2.0, "high": 0.0}.get(str(ps), 0.0)

    cs = str(m.get("cost_stress", "none"))
    s["E4 成本壓力"] = {"2x": 3.0, "1.5x": 1.0, "none": 0.0}.get(cs, 0.0)
    rg = str(m.get("regimes", "none"))
    s["E5 跨市況"] = {"all": 3.0, "some": 1.0, "none": 0.0}.get(rg, 0.0)
    mc = str(m.get("monte_carlo", "none"))
    s["E6 Monte Carlo"] = {"pass": 2.0, "weak": 1.0, "none": 0.0}.get(mc, 0.0)

    # --- arithmetic consistency checks (warn only) ---
    yrs = m.get("backtest_years")
    ts = m.get("t_stat")
    if yrs and float(yrs) > 0 and ts is not None and sh != 0:
        exp_t = abs(sh) * float(yrs) ** 0.5
        if exp_t > 0 and (float(ts) > 2 * exp_t or float(ts) < 0.5 * exp_t):
            notes.append(f"t_stat 與 Sharpe×√年數 不一致（預期 ≈ {exp_t:.1f}）— 請確認")
    if _f(m, "sortino") < sh:
        notes.append("Sortino 小於 Sharpe — 通常 Sortino ≥ Sharpe，請確認數字")
    if _f(m, "max_drawdown_pct") < abs(_f(m, "worst_month_pct")):
        notes.append("MaxDD 小於最大單月虧損 — 數字可能不一致")

    total = round(sum(s.values()), 1)
    layers = {L: round(sum(v for k, v in s.items() if k.startswith(L)), 1) for L in LAYER_MAX}
    return {"scores": s, "layers": layers, "layer_max": LAYER_MAX,
            "total": total, "grade": grade_of(total), "notes": notes}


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
    print("稽核: PASS（含成本、下一根成交、look-ahead 已檢查）")
    for k, v in r["scores"].items():
        print(f"{k:<18s} {v}")
    print("---")
    for L, mx in r["layer_max"].items():
        print(f"{L} 層: {r['layers'][L]}/{mx}")
    print(f"總分: {r['total']}/100  等級: {r['grade']}")
    info = {k: m.get(k) for k in ("trials_k", "backtest_years", "roundtrip_cost_pct", "turnover_pm", "capacity_usdt")
            if m.get(k) is not None}
    if info:
        print("資訊:", ", ".join(f"{k}={v}" for k, v in info.items()))
    for n in r.get("notes", []):
        print("註: " + n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
