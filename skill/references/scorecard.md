# 通用交易策略評比表 — 完整版（v1.6）

**v1.3 加入 GIGO 誠實性檢查（輸入稽核）**。v1.2 起為連續評分版：數值型指標以「錨點 → 分數」分段線性內插（夾在 0 與滿分之間，四捨五入到小數 1 位）；類別型欄位維持等級制。總分 100，等級含子等級。
五層權重：**A 獲利 18｜B 風控 24｜C 風險效率 18｜D 統計品質 20｜E 穩健性 20**。

## 0. 否決條款（任一不過 → 不評分）

1. Expectancy ≤ 0（含成本）
2. Profit Factor < 1.1
3. 交易樣本 < 30 筆或回測 < 1 年 → 資料不足，退回補做
4. 沒有樣本外（OOS）／walk-forward 驗證 → 退回補做
5. MaxDD > 50%（未加風控）→ 淘汰
6. 規則說不清、反覆改參數直到曲線漂亮 → 淘汰
7. 偷看未來（look-ahead）、存活者偏差等未修正 → 淘汰

## 0.5 輸入誠實性檢查（GIGO gate，v1.3）

評分前必須確認以下 3 項；任一不過 → **否決、退回補做、不給分**：

| 欄位 | 要求 | 不過時 |
|---|---|---|
| `costs_included` | `true`：回測已含手續費與滑價（並在 `roundtrip_cost_pct` 記下來回成本 %，資訊用） | 未確認 → 退回 |
| `fill_rule` | `next_open` 或 `next_close`：訊號在 K 線收盤確認、下一根成交 | `same_close`／`same_bar` → 視為 look-ahead 退回；未填 → 退回 |
| `lookahead_checked` | `true`：已檢查沒有用未來資料（訊號、指標、標準化都只用當下之前的資料） | 未確認 → 退回 |

- `params_frozen`（建議 `true`）：參數在回測前已凍結；`false` → 只出「註:」提醒過擬合，不扣分。
- **算術一致性檢查**（只出註記，不扣分）：
  - `t_stat` 應約等於 |Sharpe| × √年數（差超過 2 倍 → 提示）
  - 通常 Sortino ≥ Sharpe（若相反 → 提示）
  - MaxDD 應 ≥ |最大單月虧損|（若相反 → 提示）

## 內插規則

- 每項的錨點表列在下方（輸入值 → 分數），以「錨點」為準。
- 輸入值在兩個錨點之間 → 線性內插；小於最左錨點 → 取最左分數；大於最右錨點 → 取最右分數（0 或滿分）。
- 每項分數取到小數 1 位；總分＝各項加總後取 1 位小數。
- 例：MaxDD 22% → 錨點 15→6、25→4 → 6 + (22−15)/(25−15)×(4−6) = **4.6 分**。

## A. 獲利能力（18 分）

| 指標 | 錨點（輸入值 → 分數） |
|---|---|
| 超額年化報酬（百分點） | −3→0；1.5→3；6.5→6；15→9 |
| Expectancy（R／筆） | 0→0；0.075→1；0.225→3；0.45→5 |
| Profit Factor | 0.9→0；1.35→2；1.75→3；2.5→4 |

## B. 風險控制（24 分）

| 指標 | 錨點（輸入值 → 分數） |
|---|---|
| 最大回撤 MaxDD（%） | 0→9；10→9；15→6；25→4；35→2；45→0（>50 為否決） |
| 回撤持續時間（月） | 0→5；3→5；4.5→3；9→1；15→0 |
| 最大單月虧損（\|%\|） | 0→5；5→5；7.5→3；15→1；25→0 |
| 最大連敗（筆） | 0→5；5→5；6.5→3；10→1；15→0 |

## C. 風險調整效率（18 分）

| 指標 | 錨點（輸入值 → 分數） |
|---|---|
| Sharpe | 0.25→0；0.75→3；1.5→5；2.5→7（>3 標記疑似過擬合） |
| Sortino | 0.5→0；1.25→2；2.0→4；3.0→6 |
| Calmar | 0.125→0；0.375→1；0.75→3；1.5→5 |

## D. 統計品質（20 分）

| 指標 | 錨點（輸入值 → 分數） |
|---|---|
| 交易筆數 | 30→0；40→1；75→3；125→5 |
| Deflated Sharpe Ratio（DSR） | 0.875→0；0.925→2；0.975→5 |
| System Quality Number（SQN） | 1.3→0；1.8→1；2.25→2；3.0→4 |
| 極端交易依賴（類別） | yes→4；partial→2；no→0 |
| PBO（回測過擬合機率） | 0→2；0.125→2；0.375→1；0.625→0 |

## E. 穩健性（20 分）

| 指標 | 錨點（輸入值 → 分數） |
|---|---|
| 樣本外正報酬比例 | 0.25→0；0.583→1；0.833→3；1→5 |
| Walk-Forward Efficiency（WFE） | 0.15→0；0.40→1；0.65→3 |
| 參數敏感度 | 類別：low→4／medium→2／high→0；或數字（±20% 參數變動的績效變化 %）：0→4；10→4；30→2；60→0 |
| 成本壓力（類別） | 2x→3；1.5x→1；none→0 |
| 跨市況（類別） | all→3；some→1；none→0 |
| Monte Carlo（類別） | pass→2；weak→1；none→0 |

## 等級（含子等級）

| 總分 | 等級 | 意義 |
|---|---|---|
| 93-100 | A+ | 可上真錢（小倉起步） |
| 85-92.9 | A | 可上真錢（小倉起步） |
| 78-84.9 | B+ | 可上，倉位先砍半觀察 |
| 70-77.9 | B | 可上，倉位先砍半觀察 |
| 62-69.9 | C+ | 只准模擬盤 |
| 55-61.9 | C | 只准模擬盤 |
| <55 | D | 淘汰 |

## 類型微調

- 趨勢型：勝率 30-45% 正常；看 PF／Expectancy，勿用勝率扣分
- 均值回歸：勝率 55-70% 正常
- 套利／高頻：另看換手率與容量（capacity）、成本敏感度
- 低頻（年交易 <20 筆）：Sharpe 不可靠，改以 Expectancy + Monte Carlo 為主

## 欄位說明

**GIGO 稽核欄位（v1.3）**
- `costs_included`（bool）：回測是否已含手續費＋滑價；`false`／缺 → 否決
- `roundtrip_cost_pct`（number）：來回成本 %（資訊用，例 0.2）
- `fill_rule`（string）：`next_open` / `next_close`；`same_close` → look-ahead 否決
- `lookahead_checked`（bool）：是否已檢查偷看未來
- `params_frozen`（bool）：參數是否在回測前凍結（false → 註記）

**基本欄位（v1.0）**
- `backtest_years`：回測年數（<1 → 否決門檻）
- `excess_return_pp`、`expectancy_r`、`profit_factor`、`max_drawdown_pct`、`drawdown_duration_months`、`worst_month_pct`、`max_losing_streak`、`sharpe`、`sortino`、`calmar`、`trades`、`t_stat`（v1.0 遺留，不計分）

**統計欄位（v1.1）**
- `trials_k`：試過的策略變體／參數組合數（算 DSR 用，請誠實記錄）
- `dsr`：Deflated Sharpe Ratio，0-1
- `sqn`：System Quality Number = Expectancy(R) ÷ R 標準差 × √N（N 上限 100）
- `pbo`：Probability of Backtest Overfitting，0-1
- `wfe`：Walk-Forward Efficiency = 樣本外年化報酬 ÷ 樣本內年化報酬
- 資訊欄位（不計分）：`turnover_pm`（月均交易筆數）、`capacity_usdt`（估計可承受資金）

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
- MinTRL = 達到指定信心水準所需的最短樣本長度
- DSR = 把 PSR 的門檻由 0 換成「K 次測試下預期的最大 Sharpe」→ 多重測試校正後仍顯著的機率
- Harvey–Liu haircut：把 Sharpe 換成 t 值、對多重測試校正 p 值再換回 Sharpe（例：SR 0.92、t=2.91 可被判不顯著）
- PBO／CSCV：Bailey et al. (2016)，最適樣本內策略在樣本外的表現分佈
- WFE = OOS 年化 ÷ IS 年化（≥50% 常當粗略門檻）
- Ulcer Index：回撤深度 × 時間；日線 <5 好、<10 可接受、>15 痛苦
- VaR／CVaR：正常壞日 vs 極端壞日的平均虧損

## 常見錯誤

- 只看總報酬／勝率／Sharpe 單項
- 沒扣成本、滑價（v1.3 起 costs_included 未確認直接退回）
- 訊號與成交同根 K 線（look-ahead）；正確是收盤確認、下一根成交
- 樣本太小就下結論（<100 筆都算暫定）
- 用同一段資料調參又驗證（要 walk-forward／OOS）
- 測很多參數組合挑最好那組卻沒做 DSR／PBO（選擇偏差）
- 沒記錄 trials_k → DSR 無意義
- 拿 v1.1 和 v1.2 的分數直接比（錨點校正不同）
- 把最佳幾筆大賺當常態（拿掉後轉虧＝脆弱）
- 把稽核欄位當裝飾：腳本只能查算術一致性，回測本身要老實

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

註：指標定義與常見門檻取自上述公開來源；權重、錨點、否決條款與等級線為本專案設計。

## 變更紀錄

**v1.6（2026-12-17）**
- 改清楚 SKILL.md 的 description（改為 "Score strategy backtests 0-100: veto gates, grades A+ to D."）
- SKILL.md 新增「這個 skill 做什麼」段落（輸入／流程／輸出／用途／不做）
- 評分邏輯不變

**v1.5（2026-12-17）**
- repo 重構：真正的 skill 移入 `skill/`（SKILL.md、references/、scripts/、templates/）；根目錄只留 README、AGENTS.md、agent adapters、examples、LICENSE
- 安裝方式改為把 `skill/` 資料夾複製到 `~/.hermes/skills/trading/trading-strategy-scorecard`
- 評分邏輯、權重、錨點皆不變（示範仍 60.4 C）

**v1.4（2026-12-17）**
- 只加文件：README/AGENTS 補上其他 AI agent 的使用說明（Claude Code、Copilot、Cursor、Gemini CLI、Windsurf、Cline、OpenCode、Antigravity、Aider）與 adapter 檔（CLAUDE.md、GEMINI.md、.github/copilot-instructions.md、.cursor/rules/scorecard.mdc、.aider.conf.yml）
- 評分邏輯、權重、錨點皆不變

**v1.3（2026-12-17）**
- 新增 GIGO 輸入誠實性檢查：`costs_included`、`fill_rule`、`lookahead_checked` 任一不過 → 否決退回；`same_close` 成交 = look-ahead
- 新增 `roundtrip_cost_pct`（資訊）、`params_frozen`（false → 註記）
- 新增算術一致性檢查（註記）：t_stat vs |Sharpe|×√年數、Sortino ≥ Sharpe、MaxDD ≥ |最大單月虧損|
- 輸出多一行「稽核: PASS（含成本、下一根成交、look-ahead 已檢查）」
- 分數與權重不變（示範仍 60.4 C）

**v1.2（2026-12-17）**
- 數值型指標改為錨點線性內插（1 位小數）；類別型維持等級制
- 新增子等級：A+（93+）／A（85+）／B+（78+）／B（70+）／C+（62+）／C（55+）／D
- `param_sensitivity` 可填數字（±20% 參數變動的績效變化 %）
- 錨點以 v1.1 級距中點校正 → 同一示範 v1.1 65 分 → v1.2 60.4 分（跨版本不可直接比）
- 欄位、否決條款、五層權重（18/24/18/20/20）不變

**v1.1（2026-12-17）**
- 權重調整：A 20→18、B 25→24、C 20→18、D 15→20、E 20→20
- D2 統計顯著性：t-stat 代理 → DSR ≥ 0.95（需 `trials_k`）
- 新增 D3 SQN（4 分）、D5 PBO（2 分）、E2 WFE（3 分）
- 新增欄位：`backtest_years`、`trials_k`、`dsr`、`sqn`、`pbo`、`wfe`；資訊欄 `turnover_pm`、`capacity_usdt`
- 新增否決門檻：`backtest_years < 1`

**v1.0**
- 初版：五層 20/25/20/15/20，18 項指標

## 示範算例（v1.3，60.4 分 C 級）

輸入見 `templates/metrics-example.json`；執行 `python scripts/scorecard.py templates/metrics-example.json`：
先印「稽核: PASS」→ A 9.5/18、B 14.4/24、C 9.9/18、D 11.7/20、E 14.9/20 → 總分 60.4 → C 級（只准模擬盤）。
