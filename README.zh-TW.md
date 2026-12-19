# 交易策略評分卡

[English](README.md) · 繁體中文

**v3.1.0** 使用 Python 3.10 以上版本及標準函式庫，在本機評估回測。報告分別列出策略品質、驗證可信度、評級上限與實盤準備狀態。無須 API 金鑰，不連接券商或下單。

## 快速開始

```sh
git clone --branch v3.1.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

合成範例的策略品質為 **63.0/100（C+ 級）**，驗證可信度為 **76.0/100**。成交延遲檢查未通過。可信度衡量證據覆蓋程度，已完成但未通過的檢查也算在內，不能用來估計獲利機率。

將[空白範本](skill/templates/metrics-template.json)另存為 `settings.json`。確認手續費與滑價、成交規則、參數是否凍結、前視偏誤檢查與樣本外證據。未知值保留 `null`。詳見[評分規則、公式與來源](skill/references/scorecard.md)及[技能使用說明](skill/SKILL.md)。

## v3.1.0 收緊哪些波動評分規則

壓測仍有獲利，單筆風險卻可能超出預算。v3.1.0 會檢查**每個波動倍數下的最大單筆初始風險**，並衡量**回撤吃掉多少期初本金**。七個構面的配分維持不變，總分仍為 100 分。[版本紀錄](CHANGELOG.md) · [G 層操作手冊](skill/references/resilience.md)

| G 層項目 | 滿分 | 得分條件 |
| --- | ---: | --- |
| G1 初始風險 | 4 | 檢查事前預算、上限是否有效、初始風險第 95 百分位數與最大值。只要超出預算，G1 歸零。 |
| G2 波動適應 | 3 | 1.5、2、3 倍各 1 分。扣費後淨利須為正、交易筆數至少達基準的 20%，且最大單筆初始風險未超標。 |
| G3 回撤門檻 | 3 | 直到 1.5、2、3 倍為止，兩種回撤都必須分別低於 10%、20%、30%，每關各 1 分。 |
| G4 跳空與成交 | 3 | 兩類各自至少測到 2 倍。該類所有測點都符合獲利、交易筆數及高點回撤條件，才得 1.5 分。 |
| G5 風險漂移 | 2 | 後三分之一與前三分之一交易的初始風險中位數相比，倍數 ≤1.5 得 2 分，超過 1.5 至 2 得 1 分，超過 2 得 0 分。 |

### 為什麼壓測賺錢還會扣分？

**G2** 取事前單筆風險預算與期初本金 3% 之中的較低值，剛好等於上限仍通過。沒填預算時，G2 仍採 3%，G1 會列為缺證。假設基準有 150 筆交易、預算為 2%，2 倍波動情境除了扣費後賺錢，還要至少交易 30 筆，且最大單筆初始風險不超過 2%。額外倍數有助於發現超標，不另加 G2 分數。

**G3** 以 `C` 表示期初本金、`E` 表示當下含倉權益、`H` 表示截至當下的權益最高值，高點從期初本金開始計算。每個時間點都計算兩種回撤，再各自取最大值。

| 衡量方式 | 公式 | 權益路徑 100 → 80 → 200 → 170 |
| --- | --- | --- |
| 相對權益高點的回撤 | `max(100 × (H − E) / H)` | 第一次下跌最深，為 20% |
| 相對期初本金的回撤 | `max(100 × (H − E) / C)` | 第二次下跌金額最大，占期初本金 30% |

回撤等於門檻就算觸及。每一關都從基準 1 倍往上查，途中若加測 1.75 倍且有交易，也要納入。即使之後回撤縮小，仍保留首次觸及的倍數。該關以內的核心測點都要至少有基準 20% 的交易筆數，且沿途有交易的測點與基準都要有兩種回撤。零成交與交易過少要分開檢查。

### 淨利相同時，風險升高會扣幾分？

以下指令都使用合成資料。[第二份 CSV](examples/volatility-stress.csv) 只改動 2 倍波動那一列的兩個數字。最大單筆初始風險從 1.7% 升到 2.1%，超過 2% 預算。本金回撤從 25% 升到 30%。高點回撤仍是 24%，扣費後淨利同為 5,400，交易筆數同為 61 筆。

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios skill/templates/scenarios-example.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
```

| v3.1.0 合成範例 | G1 | G2 | G3 | G4 | G5 | G 合計 | 策略品質 | 驗證可信度 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 標準範例 | 4 | 3 | 1 | 3 | 2 | 13/15 | 63.0/100 · C+ | 76.0/100 |
| 2 倍時風險升高 | 0 | 2 | 0 | 3 | 2 | 7/15 | 57.0/100 · C | 76.0/100 |

超出預算使 G1 少 4 分、G2 少 1 分。兩組在基準時就已觸及 10% 與 20%，只有第二組的本金回撤觸及 30%，因此再少了 G3 剩下的 1 分。兩組提供的證據項目相同，可信度維持不變。這 6 分是同一版評分卡換兩組資料的差距。固定第二組資料只換評分版本，則從 v3.0.0 的 59.0 分降至 57.0 分，**相差 2 分**。

### 如何閱讀 JSON 與判斷何時補測

查看 `summary.resilience`。第二組的 `volatility_risk_limit_pct` 為 2，`volatility_over_limit` 為 `[2]`。在 `"30"` 這一欄，`first_hit_multiple` 為 `null`，`first_capital_hit_multiple` 為 2。數字 1 代表基準已觸及，`null` 代表目前沒有觀測到觸及。解讀前要一併查看 `missing`、`missing_capital_multiples`、`inactive` 與 `low_participation`。

`risk_control.current_multiple` 要用和壓測相同的波動指標與參考期間。假設目前波動達 4 倍，有交易的最高測點只有 3 倍，`outside_range` 與 `revalidation_required` 就會是 true，評級最高 B+。此時應維持原規則不變，用原引擎擴大測試範圍，再檢視新結果。技能只讀取提供的資料，無法判定未測範圍是否安全。

## 從 v3.0.0 或 v2 升級

1. 保留報告的原始版號。重跑時統一評估期間、期初本金、成本、成交規則和權益取樣頻率。可從[空白評分設定](skill/templates/metrics-template.json)與[情境 CSV](skill/templates/scenarios-template.csv)開始。
2. 在基準填入 `max_drawdown_pct` 與 `risk_control.drawdown_capital_pct`。使用 `--equity` 時，兩項都會由每日權益重算。每日資料可能漏掉盤中回撤，各情境也要用同一頻率重算兩項。百分比 2% 請填 2。
3. 改動行情或成交條件後，用原引擎重跑訊號、委託、停損、成本與權益。每列加入 `drawdown_capital_pct`，未測的情境省略。直接放大歷史損益無法重現新成交。`--scenarios` 會完整取代 JSON 裡的情境清單，`--stress` 仍用於成本與參數壓測。
4. 舊 JSON 與七欄 CSV 仍能讀取。缺少本金回撤時，受影響的 G3 關卡無法得分。CSV 加上第八欄後，每列都要填數字。本金回撤不得小於高點回撤，其中一項為零時另一項也須為零。缺值請從原始權益序列重算。
5. 各候選要用同一版本比較。G 層以 15 項證據分配可信度的 10 分，包含基準與三個核心波動測點的本金回撤。完全沒有 G 層證據時，G 得零分，總分最高 85，評級最高 B+。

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
| `scenarios.csv` | `kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct` | 波動、跳空和成交衝擊的獨立重跑結果 |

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

| 原始等級 | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 最低分數 | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

同時觸發多個上限時採最嚴格者，數字分數維持原值。這些研究門檻尚未經跨市場校準。下表的波動回撤限制適用於大於 1 倍、直到含 2 倍的所有波動測點，包含額外加測的倍數，兩種回撤取較大者。

| 最高評級 | 符合任一條件即適用 |
| --- | --- |
| B+ | 僅歷史驗證、缺 DSR 或 PBO、G 缺必要證據、G 低於 12/15、風險上限未驗證、最大初始風險 >3%，或目前波動高於有交易的最高測點（基準 1 倍） |
| B | 參數未凍結、交易少於 100 筆、PBO ≥50%、最大初始風險超出預算或 >5%，或上述區間內的波動回撤 >25% |
| C | 資金檢查未通過、模擬破產率 ≥5%，或上述區間內的波動回撤 >40% |

任一情境確認資金不足或高點回撤 ≥100%，就**停止評分**。若只有本金回撤達 100%，因權益高點可能已高於期初本金，單憑這個數值無法判定資金耗盡。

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

升級現有安裝時，請一起更新整套技能檔案，個人設定與報告另存於安裝目錄外。核對 [VERSION](VERSION)、[技能版號](skill/SKILL.md)與[計分程式](skill/scripts/model.py)一致後，在倉庫根目錄執行兩組測試。

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

回報問題時請附上合成資料與 Python 版本，切勿公開帳戶資料。僅供研究使用。

來源存檔在 [docs/](docs/README.md)。
