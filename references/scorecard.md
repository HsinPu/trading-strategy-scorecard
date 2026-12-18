# 通用交易策略評比表 — 完整版（v1.0）

五層 100 分制：A 獲利 20｜B 風控 25｜C 風險效率 20｜D 統計品質 15｜E 穩健性 20。
先過否決條款，再逐項給分。

## 0. 否決條款（任一不過 → 不評分）

1. Expectancy ≤ 0（含成本）
2. Profit Factor < 1.1
3. 交易樣本 < 30 筆或回測 < 1 年 → 資料不足，退回補做
4. 沒有樣本外（OOS）／walk-forward 驗證 → 退回補做
5. MaxDD > 50%（未加風控）→ 淘汰
6. 規則說不清、反覆改參數直到曲線漂亮 → 淘汰
7. 偷看未來（look-ahead）、存活者偏差等未修正 → 淘汰

## A. 獲利能力（20 分）

| 指標 | 分數規則 |
|---|---|
| 超額年化報酬（策略 CAGR − 基準 CAGR，百分點） | ≥10 → 10；3-10 → 6；0-3 → 3；<0 → 0 |
| Expectancy（R／筆） | ≥0.30 → 5；0.15-0.30 → 3；0-0.15 → 1；≤0 → 0 |
| Profit Factor | ≥2.0 → 5；1.5-2.0 → 4；1.2-1.5 → 2；<1.2 → 0 |

## B. 風險控制（25 分）

| 指標 | 分數規則 |
|---|---|
| 最大回撤 MaxDD | ≤10% → 10；10-20% → 7；20-30% → 4；30-40% → 2；>40% → 0 |
| 回撤持續時間（回前高） | ≤3 月 → 5；3-6 → 3；6-12 → 1；>12 → 0 |
| 最大單月虧損 | ≤5% → 5；5-10% → 3；10-20% → 1；>20% → 0 |
| 最大連敗 | ≤5 筆 → 5；6-8 → 3；9-12 → 1；>12 → 0 |

## C. 風險調整效率（20 分）

| 指標 | 分數規則 |
|---|---|
| Sharpe | ≥2 → 8；1-2 → 6；0.5-1 → 3；<0.5 → 0（>3 得 8 分但標記疑似過擬合） |
| Sortino | ≥2.5 → 6；1.5-2.5 → 4；1-1.5 → 2；<1 → 0 |
| Calmar | ≥1.0 → 6；0.5-1.0 → 4；0.25-0.5 → 2；<0.25 → 0 |

## D. 統計品質（15 分）

| 指標 | 分數規則 |
|---|---|
| 交易筆數 | ≥100 → 6；50-99 → 4；30-49 → 2；<30 → 0 |
| 統計顯著性（t ≥ 2 或 DSR ≥ 0.95） | 是 → 5；t 1-2 → 2；<1 → 0 |
| 極端交易依賴（拿掉最賺 3 筆仍獲利） | 是 → 4；拿掉最賺 1 筆仍獲利 → 2；否 → 0 |

## E. 穩健性（20 分）

| 指標 | 分數規則 |
|---|---|
| 樣本外／walk-forward 正報酬區段比例 | 100% → 6；≥2/3 → 4；≥1/2 → 2；<1/2 → 0 |
| 參數敏感度（±20% 參數變動的績效變化） | <30% → 5；30-60% → 3；一改就崩 → 0 |
| 成本壓力 | ×2 成本仍正 → 4；×1.5 仍正 → 2；只有 ×1 才正 → 0 |
| 跨市況 | 牛/熊/盤整全測且不崩 → 3；只靠單一市況 → 1；沒分段 → 0 |
| Monte Carlo | 破產機率 <1% 且 95% 分位 MaxDD 可接受 → 2；有做但不理想 → 1；沒做 → 0 |

## 等級

| 總分 | 等級 | 意義 |
|---|---|---|
| 85-100 | A | 可上真錢（小倉起步） |
| 70-84 | B | 可上，倉位先砍半觀察 |
| 55-69 | C | 只准模擬盤 |
| <55 | D | 淘汰 |

## 類型微調

- 趨勢型：勝率 30-45% 正常；看 PF／Expectancy，勿用勝率扣分
- 均值回歸：勝率 55-70% 正常
- 套利／高頻：另看換手率與容量（capacity）、成本敏感度
- 低頻（年交易 <20 筆）：Sharpe 不可靠，改以 Expectancy + Monte Carlo 為主

## 定義與公式速查

- CAGR = (期末/期初)^(1/年) − 1
- MaxDD = 最大峰谷跌幅
- Sharpe =（年化報酬 − 無風險利率）÷ 年化波動率
- Sortino = 超額報酬 ÷ 下行偏差
- Calmar = CAGR ÷ |MaxDD|
- Profit Factor = 總獲利 ÷ |總虧損|
- Expectancy = 勝率 × 平均賺 − 敗率 × 平均賠（以 R 計）
- R 倍數 = 損益 ÷ 該筆風險金額
- SQN = Expectancy ÷ 交易報酬標準差 × √交易筆數（2.5-2.9 好、3-5 極佳、>7 疑過擬合）
- Deflated Sharpe Ratio（DSR）> 0.95 → 撐過多重測試校正
- Ulcer Index：回撤深度 × 時間；日線 <5 好、<10 可接受、>15 痛苦
- VaR／CVaR：正常壞日 vs 極端壞日的平均虧損

## 常見錯誤

- 只看總報酬／勝率／Sharpe 單項
- 沒扣成本、滑價
- 樣本太小就下結論（<100 筆都算暫定）
- 用同一段資料調參又驗證（要 walk-forward／OOS）
- 測很多參數組合挑最好那組卻沒做 DSR（選擇偏差）
- 把最佳幾筆大賺當常態（拿掉後轉虧＝脆弱）

## 來源

- Stratifyre — Performance Metrics: https://stratifyre.com/docs/backtesting/performance-metrics/
- CME Group — Moving Beyond the Illusion of Backtests: https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html
- TraderEdge — Profit Factor, Win Rate & Expectancy: https://traderedge.app/blog/profit-factor-win-rate-expectancy
- BlockWest — Measuring performance: https://blockwest.co/learn/trading-performance-metrics-explained/
- QuantPower — Read a Strategy Backtest Report: https://quantpower.tech/backtest-performance-metrics
- Wikipedia — Sharpe ratio: https://en.wikipedia.org/wiki/Sharpe_ratio
- ml4trading — Deflated Sharpe Ratio: https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/
- Investopedia — What's a Good Sharpe Ratio: https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp

註：指標定義與常見門檻取自上述公開來源；權重、分數級距、否決條款與等級線為本專案設計（v1.0）。

## 示範算例（65 分 C 級）

輸入見 `templates/metrics-example.json`；執行 `python scripts/scorecard.py templates/metrics-example.json`：
A 6+3+2=11｜B 4+3+3+3=13｜C 6+4+4=14｜D 4+2+4=10｜E 4+5+4+3+1=17 → 總分 65 → C 級（只准模擬盤）。
