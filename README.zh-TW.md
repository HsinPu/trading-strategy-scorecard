# 交易策略評分卡

**v4.1.0** · [English](README.md) · 繁體中文 · [版本紀錄](CHANGELOG.md) · [技能入口](skill/SKILL.md)

用同一套 33 項、滿分 1,000 的規則檢查不同市場的策略，另列證據可信度。原策略引擎負責重播，評分卡產生情境、核對結果並說明得失分。無法發出總分時仍保留可驗證細項。

## 評分總結｜合成範例

| 策略判定 | 正式得分（滿分 1,000） | 百分制（滿分 100） | 最終評級 | 實盤人工審查 |
|---|---:|---:|---|---|
| **通過** | **928.87** | **92.887** | A | 可送審 |

[合成策略](skill/templates/metrics-example.json)達到送審門檻，完成全部 19 次重播，且執行檢查皆通過。這是模擬前瞻驗證的範例，通過僅代表可送人工審查，不授權交易。

**驗證可信度**為 100／100，衡量範例的證據完整程度，與策略得分分開計算。

## 1. 安裝及執行

使用 Python 3.10 以上及標準函式庫。以下從專案根目錄執行。安裝到代理工具時，把 [skill](skill) 內容複製至技能目錄下的 trading-strategy-scorecard，保留 scripts、references、templates 和 tests。

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
python -B -X utf8 skill/scripts/demo.py sample
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json
```

上方單商品範例的 G 層風險控制得分為 181.504113／200。產生器會在指定目錄寫入完整 JSON、拆檔設定及 CSV，請使用新目錄。

## 2. 準備證據

從[空白設定](skill/templates/metrics-template.json)開始，核對[完整欄位規格](skill/references/scorecard.md)、[重播手冊](skill/references/resilience.md)及[合成輸入](skill/templates/metrics-example.json)。記錄策略、參數和來源識別、帳戶、UTC 日期、幣別、記帳精度、比較基準、實際成本、成交方式、商品報價單位、時區和點值。費用、偏誤、前視及選案範圍需本人確認。

可用同名 CSV 參數補入 JSON 的明細表。每筆交易須有唯一識別、訊號、送單、成交、平倉時間、費用、費後淨利、初始風險及訊號當時已知市況。時間帶時區偏移。每日權益從起始日前一天開始。期末減期初再扣淨入金，應等於平倉淨利加未平倉損益變化。盤中含倉版同步換入最大回撤、持續時間、Calmar 與兩種基準回撤，保留日終對照。

提供候選每日報酬、前推訓練與測試窗、參數與成本重撮、模擬設定和分範圍執行查驗。另列獨立樣本與前瞻資料首次使用時間。相同證據只計一次，衝突明細、重複鍵、錯誤單位及非有限數值均拒收。

新增 `selection_audit`。記錄同段歷史結果用於決策的批數 rounds、是否以歷史前推或壓測選案（walk_reused、stress_reused）、試驗數 trials 及出處 source。缺少稽核內容不發總分，試驗數與候選欄數不符則拒收。`fitted` 表示有無訓練模型。以 [perturbations](skill/templates/perturbations-template.csv) 登記全部部署擾動，若需訓練則同時登記重訓擾動，留存每次實際改動與訓練範圍。

## 3. 自適應及目標波幅重播

用 --plan 匯出各次重播的計畫與逐棒四價。原引擎重算進出場、委託、成交、費用、含倉權益與資金，保留 plan_id、market_id 和原始記錄。以 --scenarios 匯入基本[情境列](skill/templates/scenarios-template.csv)，評分時會從原始棒重建計畫核對。

自適應按商品及盤別分開，最近 5 場已完成高低差中位數為 a，再前 60 場為 b。對 1.5、2、3、5、10 五個 k 值，套用 **1 + (k − 1) × clamp(b/a, 0.25, 2)**。暖身及零波幅保留 k 並標示。當場高低只能影響後續場次。

每商品五個目標可填固定點數或凍結前參考價的百分比。200,000 的 10% 為 20,000 點。前五場最高減最低得 W，將 **max(1, 目標/W)** 套在原價差，保留跳空。使用逐棒合成收盤累積漲跌，跨場沿用起算價，達標後重設，視窗無效時清除。每個受壓商品須雙向達標。整段可跨日，情境無法預測發生日期或機率。

單商品五次目標重播。M ≥ 2 時共 5 × (M + 1) 次，每關聯合及各商品分測。取**同一次重播的 G2＋G3 最低合計**，所有情境均查資金不足與風險極值。另含跳空和執行各一次 2 倍壓力及所有事前指定加測。

每個參數都在原行情、自適應最高級、最高目標的聯合與各商品情境重跑。每個極端市場另做總成本 2 倍與進出各多延遲 1 棒、2 棒的兩組複合測試，重算成交與權益。從 `parent_id` 取同一行情，`--challenges` 傳回[重播明細](skill/templates/challenges-template.csv)，逐筆 `frictions` 核對原總成本、加倍後總成本及雙邊實際延遲。P 組參數與 H 組極端市場會多 `P × (1 + H) + 2 × H` 次重播。檢查 `total_complete / total_required`。任何必測情境資金不足都否決，缺件待補。

## 4. 配分

| 層 | 滿分 | 依編號排列的細項分數 |
| --- | ---: | --- |
| A | 120 | 50, 40, 30 |
| B | 180 | 70, 40, 35, 35 |
| C | 100 | 40, 30, 30 |
| D | 120 | 15, 30, 15, 30, 30 |
| E | 180 | 40, 25, 35, 30, 25, 25 |
| F | 100 | 20, 20, 20, 10, 10, 10, 10 |
| G | 200 | 40, 50, 60, 30, 20 |

A 獲利、B 回撤與損失、C 風險調整報酬、D 統計品質、E 穩健性、F 交易執行、G 風險控制。[17 條曲線](skill/scripts/anchors.py)保留原有 95 個節點，全程以未取整值加總。D4 扣前三大正贏單後，保留 80% 淨利得 30 分。E4 成本 1.5 倍及 2 倍各占 10 和 20 分，PF 達 1.10 再依淨利保留率給分。E5 按至少 30 筆且費後獲利的市況占比乘 25，空組留在分母。F 依商品、交易特性與共用帳戶合併檢查。

G1 查預算執行、P95、固定策略各帳極值與預算。確認未設預算時 G1 歸零，G2 用 3%。兩組波動各 55 分。G2 每關依費後淨利保留率取 5 分，單筆超過 3% 與預算中較低者即歸零。G3 當關 4 分、沿途 2 分，依序在 10%、15%、20%、25%、30% 歸零。每次至少 max(30, ceil(N/5)) 筆。薄樣本只扣該關，已發生回撤仍保留。G5 在 1.5 至 2 倍間由 20 線性降至 0。詳見[手算方式](skill/references/resilience.md)。

### v4.1.0 四項檢查

| 細項 | 證據與計分 |
| --- | --- |
| D2、D5 | DSR 保留全部試驗，PBO 使用相異路徑。兩項曲線原分各乘 `1 − 0.25 × I(rounds ≥ 2 或 walk_reused) − 0.25 × I(stress_reused)`。同一面向只扣一次，單批且未重用前推或壓測時不扣。 |
| E3 | 原行情 15 分，極端行情合計 20 分。費後淨利與同行情未擾動策略相比，各取最差絕對相對變幅。10% 內滿分、30% 得一半、60% 起零分，區間線性內插。任一配對樣本不足或非正淨利，所屬部分歸零。 |
| G1 | 先按執行上限、P95、最大初始風險及預算計 40 分。從未改參數各帳分別取最差超計畫比率 P、超預算比率 B 及最大虧損／預算 M。乘 `0.5 + 0.125(1−P) + 0.125(1−B) + 0.25 clip(2−M)`。初始風險超出預算仍整項歸零。 |
| G4 | 跳空、執行、自適應複合、目標複合各 7.5 分，每類取最差。費後淨利保留率乘回撤折減，25% 歸零。複合使用兩種回撤中較大者。 |

條件為真時 I 為 1，clip 限於 0 至 1。以上四項公式與門檻皆為專案規則。可從 `baseline.selection_audit`、`baseline.sensitivity`、`resilience.actual_risk` 及 `resilience.g4_points` 核對。

## 5. 資格與評級

| A+ | A | A− | B+ | B | B− | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ≥950 | ≥900 | ≥850 | ≥800 | ≥750 | ≥700 | ≥650 | ≥600 | <600 |

全期費後淨利確認非正、實測資金不足、核心稽核不過、同收盤成交、沒有驗證、未滿一年、少於 30 筆、PF 低於 1.10、期望值非正或原帳高點回撤超過 50% 時否決。必要證據不全列待補。兩種狀態均保留原因和可驗證細項。

歷史最高 B。獨立樣本滿 90 日且 30 筆最高 A−。凍結後新樣本滿 180 日且 50 筆最高 A+。跨界交易保留盯市損益，不算完整交易。合格驗證期打平或虧損最高 B。各限制同時套用，採最低上限，總分不變。

| 最高評級 | 觸發條件，符合任一項即適用 |
| --- | --- |
| A− | 全期 30 至 99 筆有效平倉，或 F6 原生平台、F7 模擬交易仍有未驗證項目 |
| B+ | G 低於 150 分、缺 DSR 或 PBO、未設單筆風險預算、G1 上限執行未驗證、最大單筆初始風險超過 3%，或已達最低樣本的驗證期費後獲利但 PF 低於 1.10 |
| B | 參數未凍結、PBO 達 50%、超過事前風險預算、最大單筆初始風險超過 5%、壓測回撤超過 25%、當下波動超出已測範圍，或 F2 至 F7 任一實測失敗 |
| C | 最大單筆初始風險超過 10%、壓測回撤超過 40%、蒙地卡羅破產率達 5%、保證金試算超過權益，或 F1 實測未通過但未確認資金不足 |
| D | 最大單筆初始風險超過 20%，或壓測回撤超過 60% |

## 6. 判讀輸出

每份報告先列[評分總結](skill/references/scorecard.md#評分總結)，每個策略與期間各一行。接著說明主因、驗證階段與可信度，再展開 A 至 G 各層和 33 個細項。遇到資金否決時，依可取得的紀錄列出情境、首次觸線時間、當時權益、資金線及缺口。

先用 `status` 確認有無正式分數，再用 `summary.live_decision` 判斷能否送人工審查。策略即使取得正式分數，也可能未通過送審門檻。

| 狀態 | 送審決定 | 策略判定 | 正式得分與最終評級 | CLI 結束碼 |
|---|---|---|---|---:|
| `scored` | `manual_review` | 通過，可送審 | 顯示兩種分數與評級 | 0 |
| `scored` | `not_ready` | 未通過，說明阻礙送審的原因 | 保留兩種分數與評級 | 0 |
| `scored` | `insufficient_evidence` | 未通過，待補驗 | 保留兩種分數與評級 | 0 |
| `veto` | `not_ready` | 未通過，優先列出否決原因 | 取消計分，不予評級 | 1 |
| `incomplete` | 見 `review_reasons` | 待補資料，列出缺項 | 尚無總分，尚未評級 | 1 |
| `invalid` | 尚無判定 | 輸入錯誤，寫入標準錯誤串流，指定 JSON 時可程式解析 | 未評分 | 2 |

從 `summary` 讀取 `overall_score`、`max_score`、`score_percent`、`raw_grade` 和 `quality_grade`。未核發總分時仍保留可驗證細項，不得用零分、可信度或局部加總代替。

未取整總分至少 850、最終評級至少 A−、前瞻驗證達標、所有適用的執行檢查通過，且無額外限制和未解警訊，才可送人工審查。任何結果都不授權交易。

## 7. 驗收與舊版遷移

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

[歷史範例](examples/README.md)請用 [v3.4.0 標記](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0)重現。保留原成績與版本，從原始檔及補跑的重播重建 v4。命令列可一次傳入多份完整 JSON，僅限版本、分母、權重、帳戶、期間、行情、成本與必測範圍一致且有正式成績者自動算分差。詳見[驗收紀錄](docs/acceptance-v4.1.md)。

v4.0.0 成績使用[原版](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0)及[原驗收紀錄](docs/acceptance-v4.md)。升級要從原行情重建計畫，加入選案稽核、擾動帳與複合重播。即使策略不變，跨版本結果也不能用來推斷策略報酬改變。

## 8. 參考來源與授權

下列 16 篇文獻與[來源索引](docs/README.md)提供績效衡量、統計及回測解讀的背景。五場跨度、5／60 場視窗、目標點數、倍率規則、配分、評級限制及範例費率均由本專案設定，尚未經跨市場校準。

| 出處 | 參考主題 | 本機存檔 |
| --- | --- | --- |
| Bailey, Borwein, López de Prado & Zhu · [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) | 過度擬合機率與 CSCV | [存檔](docs/references/bailey-backtest-overfitting.pdf) |
| Bailey & López de Prado · [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) | 多重試驗與非常態報酬 | [存檔](docs/references/bailey-deflated-sharpe.pdf) |
| Harvey & Liu · [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf) | 證據與統計顯著性 | [存檔](docs/references/harvey-liu-evaluating-trading-strategies.pdf) |
| CME Group · [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html) | 選案偏誤與回測限制 | [存檔](docs/references/cme-moving-beyond-backtests.md) |
| Portfolio Lab · [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio) | DSR 解讀 | [存檔](docs/references/portfoliolab-deflated-sharpe.md) |
| ml4trading · [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/) | DSR 實作說明 | [存檔](docs/references/ml4trading-deflated-sharpe.md) |
| Quant Memo · [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio) | 前推效率 | [存檔](docs/references/quantmemo-walk-forward-efficiency.md) |
| QuantMonitor · [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/) | 系統品質指標 | [存檔](docs/references/quantmonitor-sqn.md) |
| Wikipedia · [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio) | 夏普比率定義 | [存檔](docs/references/wikipedia-sharpe-ratio.md) |
| Investopedia · [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp) | 夏普比率解讀 | [存檔](docs/references/investopedia-good-sharpe.md) |
| TraderEdge · [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy) | 淨期望值與獲利因子 | [存檔](docs/references/traderedge-profit-factor.md) |
| BlockWest · [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained) | 風險與報酬衡量 | [存檔](docs/references/blockwest-performance-metrics.md) |
| Stratifyre · [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/) | 回測指標定義 | [存檔](docs/references/stratifyre-performance-metrics.md) |
| QuantPower · [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics) | 回測報告解讀 | [存檔](docs/references/quantpower-backtest-report.md) |
| StrategyQuant · [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/) | 排名與最佳化準則 | [存檔](docs/references/strategyquant-ranking.md) |
| TraderEdge · [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore) | 綜合評分的設計案例 | [存檔](docs/references/traderedge-edgescore.md) |

台指期每點價值可查臺灣期貨交易所的[臺股期貨契約規格](https://www.taifex.com.tw/cht/2/tX)，名目部位與保證金的關係可查[保證金訂定方式](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12)。保證金合成測例中的 10% 和 5% 僅供示範，正式研究須核對適用期間的費率及規則。

程式與技能依 [MIT 授權](LICENSE)發布。來源存檔的著作權歸原作者所有。本工具僅供研究。
