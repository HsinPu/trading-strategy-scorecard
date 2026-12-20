# Trading Strategy Scorecard 3.4.0

## 資料與稽核

Python 3.10 以上，標準函式庫。從技能目錄執行 `python -X utf8 scripts/scorecard.py templates/metrics-example.json`。加入 `--json` 取得各分項、指標與診斷。多份 JSON 依輸入順序逐一列出，同 profile 顯示與首份的差額，使用者需確認期間、資金與成本一致。若要重算輸出，取其中的 metrics 物件。版本間不得直接比較原始分數。

從 [空白範本](../templates/metrics-template.json) 開始。UTF-8 JSON，數值須有限，布林只能用 true 或 false。重複鍵、未知鍵、錯誤型別、非法範圍為 invalid，退出碼 2。必填缺漏為 incomplete，否決為 veto，兩者退出碼 1，均不計分。其餘缺測項計零並列出，與實測失敗分開。成功為 scored，退出碼 0。JSON 模式錯誤送 stderr。

- 必填布林 costs_included、lookahead_checked、has_oos、params_frozen、rules_clear、known_bias。前 3 項和 rules_clear 必須為真，known_bias 必須為假。含手續費和滑價、成交方式及前視偏誤檢查均須已確認。
- validation 選 historical（反覆研究的歷史前推）、untouched（從未用來選案）、forward（事前凍結後新增）或 none（否決）。fill_rule 選 next_open、next_bar_open、next_close 或 mixed_next_bar（另填 fill_details 說明例外）。same_close 否決。
- 必填年數 backtest_years、整數 trades 及 A 至 C 指標。年數低於 1、少於 30 筆、費後 expectancy_r 不正、profit_factor 小於 1.1、max_drawdown_pct 超過 50 均否決。最差月 worst_month_pct 用 −100 至 0，無虧損填 0。最大連虧 max_losing_streak 為整數。百分數 18 代表 18%，excess_return_pp 是年化減基準的百分點。DSR、PBO、前推正比率及 mc_*_rate 用 0 至 1，WFE 是倍數，可超過 1。
- profile 必填。execution 依下表填各項布林，通過 true、實測失敗 false、無證據 null。按順序對應 F1 至 F7。原生平台核對與事前模擬追蹤分開。評分器不連券商，無法驗證自述。資料有矛盾時先回頭對帳。

| profile | F1 | F2 | F3 | F4 | F5 | F6 | F7 |
|---|---|---|---|---|---|---|---|
| generic | capital | gap | delay | liquidity | data_gap | native | paper |
| stocks | cash_limit | corporate_actions | delay | liquidity | survivorship | native | paper |
| txf | margin | overnight_gap | delay | rollover | data_gap | native | paper |
| crypto_spot | cash_limit | flash_crash | delay | liquidity | exchange_outage | native | paper |
| crypto_perp | liquidation | funding | delay | liquidity | exchange_outage | native | paper |
| intraday | margin | session_close | delay | liquidity | data_gap | native | paper |
| portfolio | shared_capital | joint_drawdown | delay | correlation | data_gap | native | paper |

## 自動評測

欄位名稱區分大小寫，日期 YYYY-MM-DD。每份 CSV 第一列為欄名。CSV 對應的計算結果覆蓋 JSON 同名欄位。其餘欄位只應填入同一期同一策略的已確認資料。單次 CSV 只接受一個 JSON。

| 參數 | CSV 欄位 | 要求 |
|---|---|---|
| --equity | date,equity | 首列為開始前一天本金，其後逐曆日正權益（含浮動，休市日延用），另指定 --benchmark-pp 年化百分點 |
| --trades | date,pnl,risk | 平倉日排序、費後貨幣損益、正的初始貨幣風險。可加 regime 市況名稱 |
| --candidates | date,各候選代號 | 日期與權益報酬相同，含目標策略，不含首列本金日。每欄為日報酬小數，至少兩條不同路徑 |
| --folds | train_end,start,end,is_cagr,oos_cagr | 訓練結束早於測試窗，測試不重疊。兩側年化皆為小數。只用逐年當時可得的資訊 |
| --stress | kind,variant,net,pf | 外部引擎獨立重撮。cost 搭配 1.5x、2x，parameter 搭配唯一設定代號，至少各一組 |
| --scenarios | kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage[,plan_id] | [情境重撮](resilience.md)，可單獨搭配一份 JSON，覆蓋整個 scenarios 陣列 |
| --target-plan 與 --target-runs | scripts/target.py 的 JSON 和[點數情境 CSV](../templates/target-runs.csv) | 成對匯入或在 risk_control 內使用 target_plan 和 target_runs。完整方法見[目標波幅](resilience.md)。 |
| --volatility-plan | scripts/adaptive.py 輸出的 JSON | 搭配 --scenarios 核對逐場倍數和全表 plan_id，也可在 JSON 內使用 risk_control.volatility_plan 和含識別碼的 scenarios |

以權益日終觀測計算 CAGR、最大回撤、最長水下日數、Sharpe、Sortino、Calmar。年化 365.25 日，風險比率以零為基準。日終資料不能驗證盤中回撤。完整月末計算 3／6／12／24 月滾動正報酬比與最差報酬，另列水下時間占比、最佳月季年移除後淨利、各期損益。移除交易或期間只做固定路徑診斷，不會重撮補位。逐筆另計最近 365 日 PF、去前三與前 1% 淨利，SQN 為平均 R 除樣本標準差乘 √min(N,100)。

以 [DSR](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) 近似計算，日 Sharpe 跨案標準差和試驗總數決定零均值下的門檻，並校正偏態及非超額峰度。填 dsr 時必須提供正整數 trials_k 和同長度的 trial_sharpes_daily 陣列（至少兩筆）。相關試驗、選案範圍不全或自相關會影響可信度。PBO 採 [CSCV](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf)，去重後等分 8、10、12、14 段，捨去尾端餘數。12 段計分，窮舉一半訓練一半測試，訓練 Sharpe 第一在測試平均名次不高於中位數算失敗，並列首名均分。這是選案風險診斷。WFE 用測試窗日數幾何加權的測試年化除訓練年化，分母須正。

Monte Carlo 使用固定貨幣損益、連續 1／5／10 筆有放回抽樣，按原筆數截斷。預設 --runs 10000、--seed 161，支援 100 至 100000 次。逐筆抽樣計分，另兩組與最大連敗、恢復等待筆數第 95 百分位供診斷。mc_loss_rate 為終值不高於本金的比例，mc_ruin_rate 為平倉權益曾不正，mc_margin_rate 為低於固定 --maintenance 金額。缺門檻留空。未模擬盤中追繳、強平或動態口數。

## 計分與限制

[錨點](../scripts/anchors.py) 分段線性內插後按下表各項滿分等比例換算，截在端點。分項四捨五入至一位後加總，詳細對應見 [model.py](../scripts/model.py)。

| 層 | 項目順序 | 分值 |
|---|---|---|
| A 獲利 | 超額年化、期望 R、PF | 5、4、3 |
| B 風控 | 最大回撤、回撤月數、最差月、連虧 | 8、4、4、4 |
| C 效率 | Sharpe、Sortino、Calmar | 4、3、3 |
| D 統計 | 交易數、DSR、SQN、去前三、PBO | 2、3、2、3、3 |
| E 穩健 | 正前推比、WFE、參數、成本、市況、抽樣 | 4、3、4、3、3、3 |
| F 執行 | 依 profile 對照 | 2、2、2、1、1、1、1 |
| G 資金風險與壓測 | 初始風險上限、波動適應、反向壓測、跳空與執行、風險漂移 | 4、3、3、3、2 |

[G 層計分細則與保證金](resilience.md)列出 v3.4.0 的評級限制。新版波動按同盤別已結束的場次自動調整，必測 1.5、2、3、5、10 五個等級，只測原組時 G2 與 G3 每關各 0.6 分。加測五個目標點數時，兩組各五關，每關各 0.3 分。目標組另須實測雙向移動。G2 檢查費後正淨利、至少 20% 基準筆數及單筆風險不超過 3% 與任何較低預算。G3 逐關要求沿途兩種回撤都低於 10%、20%、30%、30%、30%。最高單筆風險超過 20% 或任一波動情境回撤超過 60%，評級最高 D。確認資金不足或情境高點回撤達 100% 直接否決，優先於必填缺漏。

`txf`、`intraday`、`crypto_perp` 須以 `risk_control.margin_stress` 與情境槓桿檢查 F1，其他 profile 可選用。F1 在假設原始或維持保證金需求超過當時權益時失敗。仍保留 `metrics.execution` 原始聲明，結論以 `summary.execution` 的有效狀態為準。缺少保證金資料無法通過。無 G 證據時 G 為零，評級最高 B+。

去前三仍賺 yes，僅去一筆仍賺 partial 給一半，其餘 no。參數用擾動淨利相對正基準最大絕對變化百分數。成本 2x 通過給 3、僅 1.5x 給 1，需淨利正且 PF ≥1.1。市況至少三組、各至少 30 筆且皆賺為 all 給 3，部分賺 some 給 1，均未通過 none 給 0。抽樣 95% 回撤在 15、30、50、75% 對應滿分比例 1、0.75、0.25、0，再乘 0.5 加上四個加權保留比例的總和。四項為 99% 回撤、終值虧損、破產、維持金不足，權重 0.2、0.1、0.1、0.1，分別從零線性扣至 100%、20%、5%、10%，缺項不加分。

原始 A+、A、B+、B、C+、C 門檻依序 93、85、78、70、62、55，以下 D。歷史前推或缺 DSR／PBO 最高 B+，少於 100 筆、未凍結或 PBO ≥0.5 最高 B，資金檢查失敗或抽樣破產率 ≥5% 最高 C。與 [G 層上限](resilience.md)合併後採最低上限，保留原分。

驗證可信度代表證據覆蓋程度，非成功機率。15 個統計與穩健欄位覆蓋占 30，G 層 19 項（加入目標後為 24 項）證據覆蓋占 10，七個執行檢查覆蓋占 20，凍結 10，樣本每 10 筆 1 分上限 10，歷史／未見／前瞻各 5／15／20。失敗也是已測證據。任何執行失敗為 failed，缺項、警訊、評級限制或尚無前瞻為 incomplete。checks complete 僅表示已完成列出的檢查。全部錨點、權重與限制是研究預設，尚無跨市場外部校準。僅供研究，非投資建議。

## 結尾與實盤判斷

每個策略的文字報告以整體評估收尾。JSON 與 Python 的 `score(m)` 提供 `summary`。已評分時，`overall_score` 等於原輸出的 `total`，`max_score` 為 100。`quality_grade` 為套用上限後的策略品質等級，`raw_grade` 為原始等級。`confidence` 單獨列出，已計入 F 的執行分數不再加一次。`execution` 提供 `score`、`max_score` 和 `passed`、`failed`、`missing` 三份清單。通過項目數與加權分數分別顯示。`resilience` 列出 G 分數、缺項、各門檻首次觸及的波動倍數及補驗狀態。

依下列順序解讀 `live_decision`，稽核結果與執行準備狀態分開處理。

1. 輸入無效或必填缺漏為 `insufficient_evidence`，稽核否決為 `not_ready`。均不給分，不得代填零分。
2. 已評分但執行檢查有失敗時，`readiness` 為 `failed`，判為 `not_ready`。同時列出其他缺證，先處理失敗項目。
3. 其餘缺證、警訊、評級限制或缺少前瞻驗證時，`readiness` 為 `incomplete`，判為 `insufficient_evidence`。CSV 逐筆淨利與權益變化差額絕對值超過 0.01 時也會加入警訊。僅重送 `metrics` 無法重建此對帳，保留原始報告並以 CSV 重跑。
4. 僅在 `checks complete` 時列為 `manual_review`。可交人工審查策略品質與風險，評分卡不核准實盤。

## 來源

指標定義、門檻與方法說明取自以下公開來源（存檔副本與索引見 repo 的 `docs/README.md`）：

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy)
- TraderEdge — [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore)
- StrategyQuant — [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/)
- QuantMonitor — [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/)
- Quant Memo — [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio)
- Portfolio Lab — [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio)
- Bailey, Borwein, López de Prado & Zhu — [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf)
- Bailey & López de Prado — [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf)
- Harvey & Liu — [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp)

註：權重、錨點、否決條款、profile 與等級線為本專案研究預設。
