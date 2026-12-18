---
name: trading-strategy-scorecard
description: Score strategy backtests 0-100: veto gates, grades A+ to D.
version: 1.6.0
author: HsinPu, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [trading, backtest, scoring, risk, strategy-evaluation]
    related_skills: []
---

# Trading Strategy Scorecard (v1.6)

把任何交易策略或回測報告變成可比較的 0-100 分：先過 7 條否決條款＋GIGO 誠實性檢查，再算五層加權分數（A 獲利 18／B 風控 24／C 風險效率 18／D 統計品質 20／E 穩健性 20），最後給 A+ 到 D 等級。v1.2 起為連續評分（錨點線性內插、1 位小數）＋子等級；v1.3 加入輸入誠實性檢查（GIGO gate）與算術一致性檢查；v1.4 補上其他 AI agent 的 adapter（CLAUDE.md／GEMINI.md／Copilot／Cursor／Aider）與使用說明；v1.5 把 repo 重構為「根目錄＝說明＋範例，`skill/`＝真正的 skill」——安裝時把整個 `skill/` 資料夾複製到 skills 目錄即可。只做評比，不下單，不是投資建議。

## 這個 skill 做什麼

- **一句話**：給它一份交易策略的回測結果（JSON），它先擋掉不合格的，再給 0-100 分與等級。
- **輸入**：`templates/metrics-template.json` 的欄位（Sharpe、MaxDD、PF、DSR、SQN、PBO、WFE…＋GIGO 稽核欄位）
- **流程**：① 否決條款（期望值 ≤0、PF <1.1、樣本 <30 筆、無 OOS、MaxDD >50%…）→ ② GIGO 稽核（含成本、下一根成交、檢查 look-ahead）→ ③ 五層 100 分制逐項線性內插計分 → ④ 等級 A+～D
- **輸出**：總分（1 位小數）、等級、各層小計（A/B/C/D/E）、最弱項、一致性警訊、下一步建議
- **用途**：判斷「這策略能不能上真錢」、比較兩版策略誰更好、追蹤改版有沒有進步
- **不做**：不下單、不產生策略、不保證報酬；不是投資建議

## When to Use

- 有人問「這策略好不好」「這回測能不能上真錢」，或要比較兩套以上策略
- 拿到 backtest 報告（CAGR、Sharpe、MaxDD、PF、DSR…）要打分、分級、排名
- 需要可重複、可比較的評估標準

Don't use for: 下單執行、報明牌、單一指標定義查詢。

## Procedure

1. **先過 GIGO gate**：確認 `costs_included`（含手續費＋滑價，最好記 `roundtrip_cost_pct`）、`fill_rule`（只能是 next_open 或 next_close；same_close＝look-ahead）、`lookahead_checked` 三個欄位為 true/合格；`params_frozen` 建議 true。使用者沒確認就先問，**不要幫他填 true**。
2. 收集輸入欄位 → 格式見 `templates/metrics-template.json`，示範見 `templates/metrics-example.json`；完整錨點表與公式見 `references/scorecard.md`。
3. 用 `terminal` 跑：`python scripts/scorecard.py <metrics.json>`。
4. 輸出含 `veto` → 直接回報否決原因，不給分，並指出要補什麼（例如 OOS 驗證、成本設定、成交規則）。
5. 否則回報：稽核 PASS、總分/100（1 位小數）、等級（含子等級）、各層小計、最弱一層（最低分項目）、下一步建議、以及 `註:` 的一致性警訊。

Completion criterion: 回覆必須含 總分、等級、否決狀態、最弱項。

## Quick Reference

- 否決條款：Expectancy ≤ 0｜PF < 1.1｜trades < 30｜回測 < 1 年｜無 OOS/WFA｜MaxDD > 50%｜規則不清｜未修正偏誤
- GIGO gate（v1.3）：`costs_included=true`｜`fill_rule` ∈ {next_open, next_close}（same_close → look-ahead 否決）｜`lookahead_checked=true`｜未過 → 否決退回
- 等級：93-100 A+｜85-92.9 A｜78-84.9 B+｜70-77.9 B｜62-69.9 C+｜55-61.9 C｜<55 D
- 連續評分：輸入值在錨點間線性內插、取 1 位小數（例 MaxDD 22% → 4.6 分）
- 常用錨點：Sharpe 2.5→7、1.5→5、0.75→3；PF 2.5→4、1.75→3、1.35→2；DSR 0.975→5、0.925→2；SQN 3.0→4、2.25→2；PBO 0.125→2、0.375→1；WFE 0.65→3、0.40→1
- 樣本 <100 筆算暫定；成本必含（手續費＋滑價）；trials_k 要誠實記錄

## Pitfalls

- 單看勝率或 Sharpe 會誤判（70% 勝率也能虧錢）；一定用整張表
- 趨勢型勝率 30-45% 是常態，不要因勝率低扣分——用 Expectancy／PF；均值回歸 55-70% 正常
- 低頻（一年 <20 筆）Sharpe 不可靠 → 以 Expectancy + Monte Carlo 為主
- t-stat 沒校正「試了很多次」；DSR / PBO 才是校正後的版本；沒有 trials_k 的 DSR 沒有意義
- 稽核欄位是**自我聲明**，腳本查不到回測本身；腳本能查的是算術一致性（t_stat ≈ Sharpe×√年數、Sortino ≥ Sharpe、MaxDD ≥ |最大單月|）→ 出現「註:」就要回頭核對資料
- 最徹底的 GIGO 預防＝用自己的回測程式產出數字（訊號只用收盤前資料、下一根開盤成交、自動扣費、自動記 trials_k）
- v1.2 與 v1.1 錨點校正不同（同案例 65 → 60.4）：跨版本不可直接比分數
- 類別型欄位不做內插；`param_sensitivity` 可改填數字（±20% 參數變動的績效變化 %）取得更細分數
- 缺 dsr / sqn / pbo / wfe 欄位時腳本給 0 分並註明；不要自己心算代替
- 回測漂亮≠可交易：參數敏感度、成本×2、拿掉最賺 3 筆、walk-forward 都要過
- 沒有 OOS 是「未完成」不是「高分」

## Verification

- Sanity check：跑 `templates/metrics-example.json` 應先印「稽核: PASS」、再得 **60.4 分、C 級**（A 9.5/18、B 14.4/24、C 9.9/18、D 11.7/20、E 14.9/20）
- 回覆前檢查：含總分、等級、最弱項與否決狀態
