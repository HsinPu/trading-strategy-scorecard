# 通用交易策略評比表 — 完整版（v1.1）

五層 100 分制：**A 獲利 18｜B 風控 24｜C 風險效率 18｜D 統計品質 20｜E 穩健性 20**。
先過否決條款，再逐項給分。v1.0 → v1.1 的異動見文末。

## 0. 否決條款（任一不過 → 不評分）

1. Expectancy ≤ 0（含成本）
2. Profit Factor < 1.1
3. 交易樣本 < 30 筆或回測 < 1 年 → 資料不足，退回補做
4. 沒有樣本外（OOS）／walk-forward 驗證 → 退回補做
5. MaxDD > 50%（未加風控）→ 淘汰
6. 規則說不清、反覆改參數直到曲線漂亮 → 淘汰
7. 偷看未來（look-ahead）、存活者偏差等未修正 → 淘汰

## A. 獲利能力（18 分）

| 指標 | 分數規則 |
|---|---|
| 超額年化報酬（策略 CAGR − 基準 CAGR，百分點） | ≥10 → 9；3-10 → 6；0-3 → 3；<0 → 0 |
| Expectancy（R／筆） | ≥0.30 → 5；0.15-0.30 → 3；0-0.15 → 1；≤0 → 0 |
| Profit Factor | ≥2.0 → 4；1.5-2.0 → 3；1.2-1.5 → 2；<1.2 → 0 |

## B. 風險控制（24 分）

| 指標 | 分數規則 |
|---|---|
| 最大回撤 MaxDD | ≤10% → 9；10-20% → 6；20-30% → 4；30-40% → 2；>40% → 0 |
| 回撤持續時間（回前高） | ≤3 月 → 5；3-6 → 3；6-12 → 1；>12 → 0 |
| 最大單月虧損 | ≤5% → 5；5-10% → 3；10-20% → 1；>20% → 0 |
| 最大連敗 | ≤5 筆 → 5；6-8 → 3；9-12 → 1；>12 → 0 |

## C. 風險調整效率（18 分）

| 指標 | 分數規則 |
|---|---|
| Sharpe | ≥2 → 7；1-2 → 5；0.5-1 → 3；<0.5 → 0（>3 標記疑似過擬合） |
| Sortino | ≥2.5 → 6；1.5-2.5 → 4；1-1.5 → 2；<1 → 0 |
| Calmar | ≥1.0 → 5；0.5-1.0 → 3；0.25-0.5 → 1；<0.25 → 0 |

## D. 統計品質（20 分）

| 指標 | 分數規則 |
|---|---|
| 交易筆數 | ≥100 → 5；50-99 → 3；30-49 → 1；<30 → 0 |
| **Deflated Sharpe Ratio（DSR）** | ≥0.95 → 5；0.90-0.95 → 2；<0.90 或未提供 → 0 |
| **System Quality Number（SQN）** | ≥2.5 → 4；2.0-2.5 → 2；1.6-2.0 → 1；<1.6 → 0 |
| 極端交易依賴（拿掉最賺 3 筆仍獲利） | 是 → 4；拿掉最賺 1 筆仍獲利 → 2；否 → 0 |
| **PBO（回測過擬合機率）** | <0.25 → 2；0.25-0.50 → 1；≥0.50 或未提供 → 0 |

## E. 穩健性（20 分）

| 指標 | 分數規則 |
|---|---|
| 樣本外／walk-forward 正報酬區段比例 | 100% → 5；≥2/3 → 3；≥1/2 → 1；<1/2 → 0 |
| **Walk-Forward Efficiency（WFE）** | ≥0.5 → 3；0.3-0.5 → 1；<0.3 或未提供 → 0 |
| 參數敏感度（±20% 參數變動的績效變化） | <30% → 4；30-60% → 2；一改就崩 → 0 |
| 成本壓力 | ×2 成本仍正 → 3；×1.5 仍正 → 1；只有 ×1 才正 → 0 |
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

## 新增欄位說明（v1.1）

- `backtest_years`：回測年數（<1 → 否決門檻）
- `trials_k`：試過的策略變體／參數組合數（算 DSR 用，請誠實記錄）
- `dsr`：Deflated Sharpe Ratio，0-1；≥0.95 才算撐過多重測試校正（Bailey & López de Prado）
- `sqn`：System Quality Number = Expectancy(R) ÷ R 標準差 × √N（N 上限 100）
- `pbo`：Probability of Backtest Overfitting，0-1；<0.5 才算可接受（Bailey et al. 2016，需多參數的 IS/OOS 結果矩陣）
- `wfe`：Walk-Forward Efficiency = 樣本外年化報酬 ÷ 樣本內年化報酬
- 資訊欄位（不計分）：`turnover_pm`（月均交易筆數）、`capacity_usdt`（估計可承受資金）
- `t_stat`：v1.0 遺留欄位；v1.1 不再計分，只保留記錄

### 怎麼得到這些值

- **DSR**：把 trials_k（K）、報酬序列長度、偏態、峰度、Sharpe 丟進 Deflated Sharpe 計算（例：ml4trading 的 `deflated_sharpe_ratio()`、Portfolio Lab 的計算器）。K=1（完全沒調參數）時 DSR 接近 PSR。
- **PBO**：用 CSCV（組合對稱交叉驗證）在「多組參數的 IS/OOS 表現矩陣」上算；只有一個變體時填 null 或略過。
- **WFE**：walk-forward 各段 OOS 年化平均 ÷ IS 年化平均；常見粗略門檻 ≥50%。
- **SQN**：用逐筆 R 倍數算，N 上限 100。

## 定義與公式速查

- CAGR = (期末/期初)^(1/年) − 1
- MaxDD = 最大峰谷跌幅
- Sharpe =（年化報酬 − 無風險利率）÷ 年化波動率
- Sortino = 超額報酬 ÷ 下行偏差
- Calmar = CAGR ÷ |MaxDD|
- Profit Factor = 總獲利 ÷ |總虧損|
- Expectancy = 勝率 × 平均賺 − 敗率 × 平均賠（以 R 計）
- R 倍數 = 損益 ÷ 該筆風險金額
- SQN = Expectancy(R) ÷ 交易報酬標準差 × √N（N 上限 100；2.5-2.9 good、3-5 excellent、≥7 疑過擬合）
- PSR = Φ[(SR̂ − SR*) × √(T−1) ÷ √(1 − 偏態×SR̂ + (峰度−1)/4×SR̂²)]（Bailey & López de Prado）
- MinTRL = 要達到指定信心水準所需的最短樣本長度
- DSR = 把 PSR 的門檻由 0 換成「K 次測試下預期的最大 Sharpe」→ 多重測試校正後仍顯著的機率
- Harvey–Liu haircut：把 Sharpe 換成 t 值、對多重測試校正 p 值再換回 Sharpe（例：SR 0.92、t=2.91 可被判不顯著）
- PBO／CSCV：Bailey et al. (2016)，最適樣本內策略在樣本外的表現分佈
- WFE = OOS 年化 ÷ IS 年化（≥50% 常當粗略門檻）
- Ulcer Index：回撤深度 × 時間；日線 <5 好、<10 可接受、>15 痛苦
- VaR／CVaR：正常壞日 vs 極端壞日的平均虧損

## 常見錯誤

- 只看總報酬／勝率／Sharpe 單項
- 沒扣成本、滑價
- 樣本太小就下結論（<100 筆都算暫定）
- 用同一段資料調參又驗證（要 walk-forward／OOS）
- 測很多參數組合挑最好那組卻沒做 DSR／PBO（選擇偏差）
- 拿 t-stat 當最終顯著性：沒校正「試了很多次」
- 沒記錄 trials_k → DSR 無意義
- 把最佳幾筆大賺當常態（拿掉後轉虧＝脆弱）

## 來源

- Stratifyre — Performance Metrics: https://stratifyre.com/docs/backtesting/performance-metrics/
- CME Group — Moving Beyond the Illusion of Backtests: https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html
- TraderEdge — Profit Factor, Win Rate & Expectancy: https://traderedge.app/blog/profit-factor-win-rate-expectancy
- TraderEdge — What Is EdgeScore: https://traderedge.app/blog/what-is-edgescore
- StrategyQuant — Ranking (Fitness): https://strategyquant.com/doc-new/ranking/
- BlockWest — Measuring performance: https://blockwest.co/learn/trading-performance-metrics-explained/
- QuantPower — Read a Strategy Backtest Report: https://quantpower.tech/backtest-performance-metrics
- QuantMonitor — System Quality Number (SQN): https://quantmonitor.net/system-quality-number-sqn/
- Quant Memo — Walk-Forward Efficiency Ratio: https://quantmemo.com/concepts/walk-forward-efficiency-ratio
- Portfolio Lab — Deflated Sharpe ratio: https://portfolio-lab.net/knowledge/deflated-sharpe-ratio
- Bailey et al. — The Probability of Backtest Overfitting: https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf
- Harvey & Liu — Evaluating Trading Strategies: https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf
- Wikipedia — Sharpe ratio: https://en.wikipedia.org/wiki/Sharpe_ratio
- ml4trading — Deflated Sharpe Ratio: https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/
- Investopedia — What's a Good Sharpe Ratio: https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp

註：指標定義與常見門檻取自上述公開來源；權重、分數級距、否決條款與等級線為本專案設計。

## 變更紀錄

**v1.1（2026-12-17）**
- 權重調整：A 20→18、B 25→24、C 20→18、D 15→20、E 20→20（總分仍 100）
- D2 統計顯著性：t-stat 代理 → DSR ≥ 0.95（需 `trials_k`）
- 新增 D3 SQN（4 分）、D5 PBO（2 分）、E2 WFE（3 分）
- 新增欄位：`backtest_years`、`trials_k`、`dsr`、`sqn`、`pbo`、`wfe`；資訊欄 `turnover_pm`、`capacity_usdt`
- 新增否決門檻：`backtest_years < 1`

**v1.0**
- 初版：五層 20/25/20/15/20，18 項指標

## 示範算例（65 分 C 級，v1.1）

輸入見 `templates/metrics-example.json`；執行 `python scripts/scorecard.py templates/metrics-example.json`：
A 11/18、B 13/24、C 12/18、D 12/20、E 17/20 → 總分 65 → C 級（只准模擬盤）。
