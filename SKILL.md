---
name: trading-strategy-scorecard
description: Score any trading strategy 0-100 with veto gates.
version: 1.0.0
author: HsinPu, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [trading, backtest, scoring, risk, strategy-evaluation]
    related_skills: []
---

# Trading Strategy Scorecard

把任何交易策略或回測報告變成可比較的 0-100 分：先過 7 條否決條款，再算五層加權分數（獲利 20／風控 25／風險效率 20／統計品質 15／穩健性 20），最後給 A-D 等級。只做評比，不下單，不是投資建議。

## When to Use

- 有人問「這策略好不好」「這回測能不能上真錢」，或要比較兩套以上策略
- 拿到 backtest 報告（CAGR、Sharpe、MaxDD、PF…）要打分、分級、排名
- 需要可重複、可比較的評估標準

Don't use for: 下單執行、報明牌、單一指標定義查詢。

## Procedure

1. 收集輸入欄位 → 格式見 `templates/metrics-template.json`，示範見 `templates/metrics-example.json`；完整定義、門檻與公式見 `references/scorecard.md`。
2. 用 `terminal` 跑：`python scripts/scorecard.py <metrics.json>`。
3. 輸出含 `veto` → 直接回報否決原因，不給分，並指出要補什麼（例如 OOS 驗證、加大樣本）。
4. 否則回報：總分/100、等級、最弱一層（最低分項目）、下一步建議（依 A/B/C/D）。

Completion criterion: 回覆必須含 總分、等級、否決狀態、最弱項。

## Quick Reference

- 否決條款：Expectancy ≤ 0｜PF < 1.1｜trades < 30｜無 OOS/WFA｜MaxDD > 50%｜規則不清｜未修正偏誤
- 等級：85-100 A（可上真錢，小倉起步）｜70-84 B（可上，倉位砍半）｜55-69 C（只可模擬盤）｜<55 D（淘汰）
- 常用門檻：Sharpe 1-2 好／≥2 很好／>3 標記疑似過擬合；PF 1.2-1.5 邊際、1.5-2 好、≥2 很好；MaxDD ≤20% 舒適、>30% 難扛；含成本、100 筆以上的 PF 1.2-2.0 才是現實可交易區間
- 樣本 <100 筆算暫定；成本必含（手續費＋滑價）

## Pitfalls

- 單看勝率或 Sharpe 會誤判（70% 勝率也能虧錢）；一定用整張表
- 趨勢型勝率 30-45% 是常態，不要因勝率低扣分——用 Expectancy／PF；均值回歸 55-70% 正常
- 低頻（一年 <20 筆）Sharpe 不可靠 → 以 Expectancy + Monte Carlo 為主
- 門檻是預設、可調；比較策略時必須用同一組權重與成本假設
- 回測漂亮≠可交易：參數敏感度、成本×2、拿掉最賺 3 筆、walk-forward 都要過
- 沒有 OOS 是「未完成」不是「高分」

## Verification

- Sanity check：跑 `templates/metrics-example.json` 應得 65 分、C 級
- 回覆前檢查：含總分、等級、最弱項與否決狀態
