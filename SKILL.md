---
name: trading-strategy-scorecard
description: Score any trading strategy 0-100 with veto gates.
version: 1.2.0
author: HsinPu, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [trading, backtest, scoring, risk, strategy-evaluation]
    related_skills: []
---

# Trading Strategy Scorecard (v1.2)

把任何交易策略或回測報告變成可比較的 0-100 分：先過 7 條否決條款，再算五層加權分數（A 獲利 18／B 風控 24／C 風險效率 18／D 統計品質 20／E 穩健性 20），最後給 A+ 到 D 等級。v1.2 為連續評分版：數值指標以錨點分段線性內插、取到小數 1 位，類別型欄位維持等級制，並提供子等級（A+/A/B+/B/C+/C/D）。只做評比，不下單，不是投資建議。

## When to Use

- 有人問「這策略好不好」「這回測能不能上真錢」，或要比較兩套以上策略
- 拿到 backtest 報告（CAGR、Sharpe、MaxDD、PF、DSR…）要打分、分級、排名
- 需要可重複、可比較的評估標準

Don't use for: 下單執行、報明牌、單一指標定義查詢。

## Procedure

1. 收集輸入欄位 → 格式見 `templates/metrics-template.json`，示範見 `templates/metrics-example.json`；完整錨點表與公式見 `references/scorecard.md`。
2. 用 `terminal` 跑：`python scripts/scorecard.py <metrics.json>`。
3. 輸出含 `veto` → 直接回報否決原因，不給分，並指出要補什麼（例如 OOS 驗證、加大樣本）。
4. 否則回報：總分/100（1 位小數）、等級（含子等級）、各層小計、最弱一層（最低分項目）、下一步建議（依等級）。

Completion criterion: 回覆必須含 總分、等級、否決狀態、最弱項。

## Quick Reference

- 否決條款：Expectancy ≤ 0｜PF < 1.1｜trades < 30｜回測 < 1 年｜無 OOS/WFA｜MaxDD > 50%｜規則不清｜未修正偏誤
- 等級：93-100 A+｜85-92.9 A｜78-84.9 B+｜70-77.9 B｜62-69.9 C+｜55-61.9 C｜<55 D
- 連續評分：輸入值在錨點間線性內插、取 1 位小數（例 MaxDD 22% → 4.6 分）
- 常用錨點：Sharpe 2.5→7、1.5→5、0.75→3；PF 2.5→4、1.75→3、1.35→2；DSR 0.975→5、0.925→2；SQN 3.0→4、2.25→2；PBO 0.125→2、0.375→1；WFE 0.65→3、0.40→1
- 樣本 <100 筆算暫定；成本必含（手續費＋滑價）；trials_k 要誠實記錄

## Pitfalls

- 單看勝率或 Sharpe 會誤判（70% 勝率也能虧錢）；一定用整張表
- 趨勢型勝率 30-45% 是常態，不要因勝率低扣分——用 Expectancy／PF；均值回歸 55-70% 正常
- 低頻（一年 <20 筆）Sharpe 不可靠 → 以 Expectancy + Monte Carlo 為主
- t-stat 沒校正「試了很多次」；DSR / PBO 才是校正後的版本；沒有 trials_k 的 DSR 沒有意義
- v1.2 與 v1.1 錨點校正不同（同案例 65 → 60.4）：跨版本不可直接比分數
- 類別型欄位不做內插；`param_sensitivity` 可改填數字（±20% 參數變動的績效變化 %）取得更細分數
- 缺 dsr / sqn / pbo / wfe 欄位時腳本給 0 分並註明；不要自己心算代替
- 回測漂亮≠可交易：參數敏感度、成本×2、拿掉最賺 3 筆、walk-forward 都要過
- 沒有 OOS 是「未完成」不是「高分」

## Verification

- Sanity check：跑 `templates/metrics-example.json` 應得 **60.4 分、C 級**（A 9.5/18、B 14.4/24、C 9.9/18、D 11.7/20、E 14.9/20）
- 回覆前檢查：含總分、等級、最弱項與否決狀態
