# 交易策略評分卡

[English](README.md) · 繁體中文

**v3.0.0** 使用 Python 3.10 以上版本及標準函式庫，在本機評估回測。報告分別列出策略品質、驗證可信度、評級上限與實盤準備狀態。無須 API 金鑰，不連接券商或下單。

## 快速開始

```sh
git clone https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

合成範例的策略品質為 **63.0/100（C+ 級）**，驗證可信度為 **76.0/100**。成交延遲檢查未通過。可信度衡量證據覆蓋程度，已完成但未通過的檢查也算在內，不能用來估計獲利機率。

將[空白範本](skill/templates/metrics-template.json)另存為 `settings.json`。確認手續費與滑價、成交規則、參數是否凍結、前視偏誤檢查與樣本外證據。未知值保留 `null`。詳見[評分規則、公式與來源](skill/references/scorecard.md)及[技能使用說明](skill/SKILL.md)。

## v3.0.0 新功能與遷移

過去的最大回撤只涵蓋已發生的行情。v3 進一步檢查兩個問題。單筆風險會不會隨波動放大？哪一次情境重跑第一次觸及 10%、20%、30% 回撤？即使超過三倍波動，仍可加測更高倍數。程式不會推估未測區間的安全性。

| G 層 | 分數 | 實際檢查 |
| --- | ---: | --- |
| G1 初始風險 | 4 | 事前預算、上限驗證、P95、歷史與壓測最大值 |
| G2 波動適應 | 3 | 1.5、2、3 倍時的費後淨利與交易筆數 |
| G3 反向壓測 | 3 | 含基準及額外測點，記錄各回撤門檻首次觸及的倍數 |
| G4 跳空與成交 | 3 | 分別測試至少 2 倍的缺口與成交衝擊 |
| G5 風險漂移 | 2 | 最晚和最早三分之一交易的初始風險中位數比值 |

由[空白情境 CSV](skill/templates/scenarios-template.csv)開始，在原策略引擎改動行情或成交條件後重跑。若尚無壓測資料，省略該列。不要將歷史損益直接乘上倍數。下方指令只用合成範例，完整公式、資料規格、重測方式與解讀請看 [G 層操作手冊](skill/references/resilience.md)。

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios skill/templates/scenarios-example.csv --json
```

合成範例 G 得 13／15。基準回撤已達 22%，所以 `summary.resilience.first_hit_multiple` 的 10 與 20 都為 1，30 為 null。null 只表示尚未在有交易的測點觀測到，請同時查缺項、交易數和測試範圍。若有目前波動讀值，填入 `risk_control.current_multiple`。超出已測上界會提示補驗，技能本身不連線監控行情。

v2 設定仍可讀取。完全缺少 G 證據時，G 為 0、總分最多 85、品質最高 B+。請封存舊報告，再用同一套 v3 規則重算比較對象。驗證可信度由統計與穩健 30、G 證據 10、執行 20、凍結 10、樣本 10 及驗證方式 20 組成。詳見[版本紀錄](CHANGELOG.md)。

## 整體評估

每個已評分策略的結尾都會列出**整體得分／滿分 100**、策略品質（最終與原始等級）、驗證可信度（滿分 100）、交易執行（滿分 10）、七項檢查通過數、待解決問題及能否實盤。整體得分為 A 至 G 七層加總，F 已含交易執行，驗證可信度另列。G 層新增 15 分，會顯示壓測缺項、初始風險與首次觀測到的回撤門檻。

| `summary.live_decision` | 判斷條件 | 下一步 |
| --- | --- | --- |
| `not_ready` | 稽核否決或任一執行檢查失敗，即使高分也適用 | 目前不宜實盤，先修正失敗項目並重測 |
| `insufficient_evidence` | 輸入無效或不完整，或已評分但仍有缺證、警訊、評級限制或缺前瞻驗證 | 暫緩實盤，補齊證據並處理待解決問題 |
| `manual_review` | 已做前瞻驗證，列出的檢查全部完成且無待解決問題 | 可送人工審查策略品質、風險與作業限制，評分卡不授權實盤交易 |

上述範例的結論為 **63.0/100 · C+ 級 · 驗證可信度 76.0/100 · 交易執行 6/10（通過 4/7 項）· 目前不宜實盤**。成交延遲檢查未通過，原生平台對帳與模擬交易缺少證據。

文字報告在每個策略的結尾顯示整體評估。JSON 提供 `summary` 並保留原欄位，詳情見 `failed`、`missing`、`caps` 與 `notes`。輸入無效、必填資料不完整或稽核否決時不給分。退出碼 0 只表示已完成評分。

## 完整評測與版本比較

```sh
python -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --json
python -X utf8 skill/scripts/scorecard.py baseline.json candidate.json
```

第一條指令採用零報酬基準。除獨立的情境 CSV 外，CSV 模式必須提供 `--equity` 和 `--benchmark-pp`，其他 CSV 可依需求選用。計算結果會覆蓋 JSON 中的對應欄位。日期採 `YYYY-MM-DD`。[測試程式](tests/test_scorecard.py)會產生五種基礎輸入範例。[情境測試](tests/test_resilience.py)另外驗證第六種。

| 檔案 | 必填欄位 | 單位與順序 |
| --- | --- | --- |
| `equity.csv` | `date,equity` | 首列為開始前一天的本金，其後逐曆日列出日終權益 |
| `trades.csv` | `date,pnl,risk` | 平倉日、費後損益金額、初始風險金額。可加上市況欄位 `regime` |
| `candidates.csv` | `date` 加每個試驗各一欄 | 含目標策略的每日報酬率，以小數表示，日期須與權益報酬對齊 |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | 測試窗依時間排列且不重疊，樣本內外年化報酬率以小數表示 |
| `stress.csv` | `kind,variant,net,pf` | 原回測引擎重撮參數及成本變化後的淨利金額與獲利因子 |
| `scenarios.csv` | `kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall` | 波動、跳空和成交衝擊的獨立重跑結果 |

資料齊全時，JSON 報告包含 3／6／12／24 個月滾動績效、獲利集中度、每組 1／5／10 筆的重抽樣結果、DSR、四種 CSCV 分段下的 PBO 及 WFE。提供 `--trades` 時，可用 `--maintenance` 設定固定維持保證金，金額須大於零且低於期初本金。日終權益無法還原盤中回撤，僅靠已平倉交易也無法重現新成交。

第二條指令比較不同策略版本，每份指標 JSON 對應一個版本。請使用相同期間、本金、成本與模式。若使用已儲存的 JSON 報告，先取出其中的 `metrics` 物件。

## 配分與評級上限

用 `profile` 選擇執行檢查模式。可選通用（`generic`）、股票（`stocks`）、台指期（`txf`）、加密現貨（`crypto_spot`）、永續合約（`crypto_perp`）、當沖（`intraday`）或投資組合（`portfolio`）。

| 策略品質構面 | 配分 |
| --- | ---: |
| A · 獲利能力 | 12 |
| B · 回撤與虧損控制 | 20 |
| C · 風險調整效率 | 10 |
| D · 統計品質 | 13 |
| E · 穩健性 | 20 |
| F · 實際交易驗證 | 10 |
| G · 資金風險與壓力測試 | 15 |

| 原始等級 | A+ | A | B+ | 僅歷史驗證、缺 DSR 或 PBO、G 缺證或低於 12、上限未驗證、最大初始風險 >3%、目前波動超出有交易的最高測點 |
| B | 參數未凍結、少於 100 筆、PBO ≥50%、初始風險超預算或 >5%、波動情境在 (1, 2] 倍內回撤 >25% |
| C | 資金檢查失敗、模擬破產率 ≥5%、波動情境在 (1, 2] 倍內回撤 >40% |

任一情境出現資金不足或回撤 ≥100% 時直接否決，無分數。

多項條件同時成立時，最嚴格的上限決定最終評級，原始分數不變。權重與上限為研究預設值，尚未經跨市場校準。

| 最高評級 | 任一條件成立即適用 |
| --- | --- |
| B+ | 僅有歷史前推、缺少 DSR 或缺少 PBO |
| B | 參數未凍結、交易少於 100 筆或 PBO ≥ 50% |
| C | 資金檢查未通過或模擬破產率 ≥ 5% |

## 來源

指標定義、門檻與方法說明取自公開來源；存檔副本（2026-12-18 擷取）放在 [`docs/`](docs/README.md)：

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/) · [存檔](docs/references/stratifyre-performance-metrics.md)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html) · [存檔](docs/references/cme-moving-beyond-backtests.md)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy) · [存檔](docs/references/traderedge-profit-factor.md)
- TraderEdge — [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore) · [存檔](docs/references/traderedge-edgescore.md)
- StrategyQuant — [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/) · [存檔](docs/references/strategyquant-ranking.md)
- QuantMonitor — [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/) · [存檔](docs/references/quantmonitor-sqn.md)
- Quant Memo — [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio) · [存檔](docs/references/quantmemo-walk-forward-efficiency.md)
- Portfolio Lab — [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio) · [存檔](docs/references/portfoliolab-deflated-sharpe.md)
- Bailey, Borwein, López de Prado & Zhu — [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) · [存檔](docs/references/bailey-backtest-overfitting.pdf)
- Bailey & López de Prado — [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) · [存檔](docs/references/bailey-deflated-sharpe.pdf)
- Harvey & Liu — [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf) · [存檔](docs/references/harvey-liu-evaluating-trading-strategies.pdf)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/) · [存檔](docs/references/blockwest-performance-metrics.md)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics) · [存檔](docs/references/quantpower-backtest-report.md)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio) · [存檔](docs/references/wikipedia-sharpe-ratio.md)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/) · [存檔](docs/references/ml4trading-deflated-sharpe.md)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp) · [存檔](docs/references/investopedia-good-sharpe.md)

權重、錨點、profile、評級上限與分數門檻為本專案的研究預設，非取自單一來源。存檔副本版權屬原作者。

## 從 v1.6 升級

- 用新範本重建輸入。設定 `profile`、`validation` 和適用的 `execution` 檢查項目。蒙地卡羅與參數敏感度改填數值。若提供 DSR，須附上 `trials_k` 和長度相符的 `trial_sharpes_daily` 陣列。
- 使用 JSON 布林值與有限數值。以 18% 為例，機率欄位填 `0.18`，百分比欄位填 `18`。缺少核心風控資料時無法評分。請勿跨版本直接比較總分。
- 退出碼 `0` 表示已評分，`1` 表示資料不完整或遭否決，`2` 表示輸入無效。

## 安裝與測試

將完整的[技能目錄](skill)複製到代理程式的技能資料夾，命名為 `trading-strategy-scorecard/`。專案內的 Codex 使用 `.agents/skills/`。各代理程式的介接設定遵循 [AGENTS.md](AGENTS.md)。重新散布時請附上 [MIT 授權](LICENSE)。

請在倉庫根目錄執行測試。

```sh
python -B -X utf8 -m unittest discover -s tests -v
```

回報問題時請附上合成資料與 Python 版本，切勿公開帳戶資料。僅供研究使用。

來源存檔在 [docs/](docs/README.md)。
